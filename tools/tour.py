"""Text tour: every script message, page and choice drawn by the game on the built disc, shot and checked.

    python -X utf8 tools/tour.py [s01 s02 ..]     # all 36 scenarios by default
    python -X utf8 tools/tour.py --check [s01 ..] # only re-check the shots of the last run and redraw the sheets

Per scenario, under work/qa/cover/sNN/: plan.txt (what tools/debug/tour.lua draws), pNNNN.png, log.txt.
The check compares each shot pixel by pixel with the page that script/ and tools/layout.py say it should be: the right
letters in the right place and colour, nothing else in their colours. Reviewers' sheets: work/qa/tour/sNN/.

work/qa/cover/strings.tsv lists every text of the build for textcover.py, texts.tsv its English. Addresses there and in the TEXT lines:
(scenario + 1) * 0x10000 + offset in the rebuilt script, or the EXE file offset (+ 0x1000000) for system texts.
"""
import json
import re
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import build
import insert
from disc import ROOT, read_file
from letters import ROWS
from skill import SCRIPTS
from strings import COUNT, instructions, script, targets

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool

CUE = ROOT / "build" / build.SHEET
COVER = ROOT / "work/qa/cover"
SHEETS = ROOT / "work/qa/tour"
TEXT_X, TEXT_Y, STEP = 46, 166, 16
BOX = (46, 164, 244, 214)         # where dialogue letters may be: right of the portrait, above the page arrow
COLOURS = {0: (246, 246, 246), 1: (255, 65, 65), 2: (65, 255, 65)}
SYSTEM = 0x1000000
GLYPHS = [[(x, y + 1) for y, bits in enumerate(bytes.fromhex(row)) for x in range(5) if bits & (16 >> x)]
          for row in ROWS]


class Scenario:
    """The tour's plan for one script: `items` are what one 0E message (or a lone choice) draws."""
    def __init__(self, n):
        data, exe = read_file("DATA.DAT"), read_file("SLPS_018.69")
        self.n, self.name = n, f"s{n:02}"
        self.rows = json.loads((ROOT / f"script/{self.name}.json").read_text(encoding="utf8"))
        buf = script(data, exe, n)
        self.text = insert.screen(self.rows, buf)
        _, self.moved = insert.relocate(buf, [(r, insert.encode(self.text[r["id"]])) for r in self.rows], grow=True)
        self.chained = {i for chain in insert.chains(self.rows, buf) for i in chain[:-1]}
        labels = targets(buf)
        messages = [p for p, _, op, _ in instructions(buf, labels[0], len(buf), len(labels), last=True) if op == 14]
        self.items, last = [], None
        for r in self.rows:
            # A row no message command leads to (reached by a jump) borrows the portrait of the message before it.
            message = r["message"] if r["message"] is not None else max(
                (p for p in messages if p < r["offset"]), default=messages[0])
            choice = r.get("choice")
            if choice is None:
                if r["message"] is None or r["message"] != last or self.items[-1]["choice"]:
                    self.items.append({"message": message, "rows": [], "choice": None, "options": []})
                self.items[-1]["rows"].append(r)
                last = r["message"]
            else:
                if not self.items or self.items[-1]["choice"] not in (None, choice):
                    self.items.append({"message": message, "rows": [], "choice": None, "options": []})
                self.items[-1]["choice"] = choice
                self.items[-1]["options"].append(r)

    def plan(self):
        out = []
        for item in self.items:
            words = [f"{self.moved[item['message']]:X}"]
            for r in item["rows"]:
                words.append(f"{self.moved[r['offset']]:X}-{self.moved[r['offset'] + r['bytes']]:X}"
                             + "+" * (r["id"] in self.chained))
            if item["choice"]:
                words.append(f"@{self.moved[item['choice']]:X}")
                words += [f"={self.moved[r['offset']]:X}" for r in item["options"]]
            out.append(" ".join(words))
        return "\n".join(out) + "\n"

    def screens(self):
        """[(ids, dialogue text, options, colour it starts in)] in the order the tour shoots them."""
        out = []
        for item in self.items:
            ids, body = [], ""
            for i, r in enumerate(item["rows"]):
                ids.append(r["id"])
                body += self.text[r["id"]]
                if r["id"] in self.chained:
                    continue
                colour = 0
                for page in body.split("\f"):
                    out.append((ids, page, [], colour))
                    colour = colour_after(page, colour)
                ids, body = [], ""
            if item["choice"]:
                # The list opens over its prompt, unless a page wait comes between them.
                last = item["rows"][-1] if item["rows"] else None
                joined = last and last["offset"] + last["bytes"] == item["choice"]
                prompt = out.pop() if joined else ([], "", [], 0)
                out.append((prompt[0] + [r["id"] for r in item["options"]], prompt[1],
                            [self.text[r["id"]] for r in item["options"]], prompt[3]))
        return out


def colour_after(text, colour=0):
    """The colour in force at the end of `text`: a page break doesn't reset it."""
    codes = re.findall(r"\{color:(..)\}", text)
    return int(codes[-1], 16) if codes else colour


def letters(text, x, y, step, colour=0):
    """{(x, y): colour number} of a text's ink, {} for spaces."""
    ink = {}
    for row, line in enumerate(text.split("\n")):
        at, kind = x, None
        for i, part in enumerate(insert.COMMAND.split(line)):
            if i % 3 == 1:
                kind = part
            elif i % 3 == 2:
                colour = int(part, 16) if kind == "color" else colour
            else:
                for c in part + " " * (len(part) % 2):
                    for dx, dy in GLYPHS[ord(c) - 32]:
                        ink[at + dx, y + step * row + dy] = colour
                    at += 7
    return ink


def option_place(options):
    """(x, y, right, bottom) of the first letter and the window of a choice list (0x80014170)."""
    columns = max(len(insert.encode(o)) // 2 for o in options)
    width, height = 14 * columns + 8, 15 * len(options) + 8
    x, y = (256 - width) // 2, (160 - height + 8) // 2
    return x + 4, y + 4, x + width, y + height


def compare(shot, page, options, colour):
    """What is wrong on one shot, or None."""
    with Image.open(shot) as image:
        image = image.convert("RGB")
        if image.size != (256, 240):
            return f"size {image.size}"
        px = image.load()
        want = letters(page, TEXT_X, TEXT_Y, STEP, colour)
        wrong = [p for p, c in want.items() if px[p] != COLOURS[c]]
        x0, y0, x1, y1 = BOX
        stray = [(x, y) for y in range(y0, y1) for x in range(x0, x1)
                 if (x, y) not in want and px[x, y] in COLOURS.values()]
        if options:
            x, y, right, bottom = option_place(options)
            want = letters("\n".join(options), x, y, 15)
            # The pulsing highlight tints the first, selected option.
            wrong += [p for p in want if px[p] != COLOURS[0] and not (p[1] < y + 15 and min(px[p]) >= 110)]
            stray += [(a, b) for b in range(y + 15, bottom - 2) for a in range(x - 2, right - 2)
                      if (a, b) not in want and px[a, b] == COLOURS[0]]
        if wrong or stray:
            return f"{len(wrong)} letter pixels missing {wrong[:2]}, {len(stray)} extra {stray[:2]}"


def sheets(scenario, screens, folder):
    """Dialogue boxes at 2x, 2 across; pages with a choice as whole screens."""
    out = SHEETS / scenario.name
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    boxes, whole = [], []
    for i, (ids, _, options, _) in enumerate(screens, 1):
        (whole if options else boxes).append((i, ids))
    for kind, tiles, crop, rows in (("text", boxes, (0, 156, 256, 240), 9), ("choice", whole, (0, 0, 256, 240), 3)):
        w, h = 512, (crop[3] - crop[1]) * 2 + 14
        for k in range(0, len(tiles), 2 * rows):
            part = tiles[k:k + 2 * rows]
            sheet = Image.new("RGB", (2 * w + 8, -(-len(part) // 2) * h), "black")
            draw = ImageDraw.Draw(sheet)
            for j, (i, ids) in enumerate(part):
                x, y = j % 2 * (w + 8), j // 2 * h
                with Image.open(folder / f"p{i:04}.png") as shot:
                    sheet.paste(shot.convert("RGB").crop(crop).resize((w, h - 14), Image.NEAREST), (x, y + 14))
                draw.text((x + 2, y + 1), f"#{i} {ids[0]}", fill="yellow")
            sheet.save(out / f"{kind}_{k // (2 * rows) + 1:02}.png")


def check(scenario):
    folder = COVER / scenario.name
    screens = scenario.screens()
    log = (folder / "log.txt").read_text(encoding="utf8")
    if f"TOUR_DONE {len(screens)}\n" not in log:
        return [f"{scenario.name}: {len(re.findall('^(?:PAGE|CHOICE)', log, re.M))} of {len(screens)} screens"]
    bad = []
    for i, (ids, page, options, colour) in enumerate(screens, 1):
        problem = compare(folder / f"p{i:04}.png", page, options, colour)
        if problem:
            bad.append(f"{scenario.name} p{i:04} {ids[0]}: {problem}")
    sheets(scenario, screens, folder)
    return bad


def strings_table():
    """Every text of the build with its address, from the rebuilt layout."""
    view = json.loads((ROOT / "work/view_en.json").read_text())
    out = [f"{i}\t{(int(i[1:3]) + 1) * 0x10000 + at[1]:X}" for i, at in view.items()]
    system = json.loads((ROOT / "script/system.json").read_text(encoding="utf8"))
    out += [f"{r['id']}\t{SYSTEM + r['offset']:X}" for r in system]
    COVER.mkdir(parents=True, exist_ok=True)
    (COVER / "strings.tsv").write_text("\n".join(out) + "\n", encoding="utf8")
    # The same texts as drawn, for qa_gate.py: which scenarios a text change touches.
    texts = [f"{i}\t{json.dumps(t)}" for n in range(COUNT) for i, t in Scenario(n).text.items()]
    texts += [f"{r['id']}\t{json.dumps(r['en'])}" for r in system]
    (COVER / "texts.tsv").write_text("\n".join(["id\ten", *texts]) + "\n", encoding="utf8")


def main(args):
    names = [a for a in args if a != "--check"] or [f"s{n:02}" for n in range(COUNT)]
    todo = {name: Scenario(int(name[1:])) for name in names}
    strings_table()

    def run(name):
        folder = COVER / name
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copy(COVER / "strings.tsv", folder)  # its log keeps the addresses of its own build
        for old in folder.glob("*.png"):  # emu.py leaves shots a script named
            old.unlink()
        (folder / "plan.txt").write_text(todo[name].plan())
        cmd = [sys.executable, "-X", "utf8", Path(SCRIPTS) / "emu.py", CUE, "--out", folder, "--debugger",
               "--script", "tools/debug/warp.lua", "--script", "tools/debug/tour.lua", "--var", f"SCENE='{name}'",
               "--var", f"CH_ID={todo[name].n + 1}", "--var", f"PLAN='{(folder / 'plan.txt').as_posix()}'",
               "--frames", str(9000 + 90 * len(todo[name].screens()))]
        return run_cmd(cmd, COVER / f"{name}.log", 600)

    if "--check" not in args:
        # The longest first, or one of them runs alone at the end.
        results = run_pool(sorted(todo, key=lambda k: -len(todo[k].rows)), run)
        failed = {k: v for k, v in results.items() if v != "ok"}
        if failed:
            raise SystemExit(f"text tour: runs failed: {failed}, see {COVER}")
    bad = [p for s in todo.values() for p in check(s)]
    print("\n".join(bad))
    print(f"text tour: {sum(len(s.screens()) for s in todo.values())} screens of {len(todo)} scenarios, {len(bad)} wrong")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
