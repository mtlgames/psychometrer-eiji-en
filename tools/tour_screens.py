"""Everything the text tour (tools/tour.py) can't show, on the built disc: menus, card messages, the city map, every
redrawn picture on its real screen, the staff roll, a save loaded back, the title and game over.

    python -X utf8 tools/tour_screens.py [job ..]     # work/qa/cover/{menus,pictures}/<job>/, sheets in work/qa/tour/
    python -X utf8 tools/tour_screens.py --check      # re-check the last run's shots and redraw the sheets
    python -X utf8 tools/tour_screens.py --jp         # the original disc: sheets in work/qa/tour_jp/, nothing checked

Every menu text drawn is compared pixel by pixel at the place the game was asked to draw it. The rest goes to the
reviewers' sheets only. `load`, `labels` and `messages*` read the memory card that `save` writes.
"""
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import tour
from disc import ROOT
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool

JP = "--jp" in sys.argv
CUE = ROOT / "rom/Psychometrer Eiji (Japan).cue" if JP else tour.CUE
OUT = ROOT / "work/qa/jp_screens" if JP else tour.COVER
SHEETS = ROOT / ("work/qa/tour_jp" if JP else "work/qa/tour")
CARD = OUT / "menus/save/memcard1.mcd"
BLANK = OUT / "blank.mcd"  # a card that was never formatted
START = 60  # frames between the shots of a picture job

# Rooms: 29 <chunk of group 0> 00 enters, 29 FE <view> turns the camera. Stills: 05 00 <chunk of group 3>.
ROOMS = {"alley": (16, 0), "cd_shop": (20, 1), "ryuen_outside": (21, 2), "ryuen_front": (23, 0), "ryuen_hall": (23, 1),
         "ryuen_sign": (23, 5), "tv_board": (27, 5), "tv_board_2": (28, 1), "tv_board_3": (28, 2), "hose_far": (69, 2),
         "hose_near": (69, 3)}
STILLS = {"phone": 1, "magazine": 38, "gate": 48, "street": 51, "gate_night": 57, "evidence_door": 67, "posters": 68,
          "note": 79, "street_night": 88, "elevator": 90}


def menu(frames, scene="s01", **values):
    return {"script": "menus", "frames": frames, "every": 0, "vars": {**({"SCENE": scene} if scene else {}), **values}}


def scene(frames, name="s03", every=0, **values):
    return {"script": "scene", "frames": frames, "every": every, "vars": {"SCENE": name, **values}}


JOBS = {
    "save": menu(8000, MENU="save", CHAPTER=6),
    "format": menu(8000, MENU="save"),
    "load": menu(4500, None, MENU="load") | {"every": 60},
    "labels": menu(9000, MENU="labels", FROM=0, TO=68),
    "messages1": menu(9000, MENU="messages", FROM=0, TO=12, SLOT=0),
    "messages2": menu(9000, MENU="messages", FROM=0, TO=12, SLOT=1),
    "items1": menu(9000, "s10_menu", MENU="items", FROM=1, TO=24),
    "items2": menu(9000, "s10_menu", MENU="items", FROM=25, TO=41),
    "map": scene(3700, every=50, CODE="2B 00 00", PRESS=",".join(  # past all seven places
        f"{300 + 100 * i} {key}" for i, key in enumerate(["up"] * 3 + ["down"] * 6))),
    "game_over": scene(6500, "s35", every=100, PRESS="1 up"),
    "credits": scene(9000, every=100, STAFF=1),
    **{f"room_{k}": scene(2700, every=START, CODE=f"29 {room:02X} 00 29 FE {view:02X}") for k, (room, view) in ROOMS.items()},
    **{f"still_{k}": scene(2700, every=START, CODE=f"05 00 {n:02X}") for k, n in STILLS.items()},
}
NEEDS_CARD = {"load", "labels", "messages1", "messages2"}


def place(name):
    return OUT / ("menus" if JOBS[name]["script"] == "menus" else "pictures") / name


def run(name):
    job, folder = JOBS[name], place(name)
    folder.mkdir(parents=True, exist_ok=True)
    for old in [*folder.glob("*.png"), folder / "memcard1.mcd"]:
        old.unlink(missing_ok=True)
    cmd = [sys.executable, "-X", "utf8", Path(SCRIPTS) / "emu.py", CUE, "--out", folder, "--debugger",
           "--script", "tools/debug/warp.lua", "--script", f"tools/debug/{job['script']}.lua", "--frames", str(job["frames"])]
    for key, value in job["vars"].items():
        cmd += ["--var", f"{key}={value!r}"]
    if job["every"]:
        cmd += ["--shot-every", str(job["every"])]
    if name in NEEDS_CARD:
        cmd += ["--sav", CARD]
    if name == "format":
        BLANK.write_bytes(bytes(0x20000))
        cmd += ["--sav", BLANK]
    return run_cmd(cmd, folder.with_suffix(".log"), 600)


TEXTS = {r["offset"]: r for r in json.loads((ROOT / "script/system.json").read_text(encoding="utf8"))}


def drawn(name):
    """{shot: {EXE offset: drawn right, letter for letter}} of the texts the game was asked to draw before each shot."""
    log = place(name) / "log.txt"
    out = {}
    if JP or JOBS[name]["script"] != "menus" or not log.exists():
        return out
    for shot, offset, x, y, colour in re.findall(r"^UI (\S+) (\w+) (\d+) (\d+) (\d+)$", log.read_text(), re.M):
        row = TEXTS.get(int(offset, 16))
        path = place(name) / f"{shot}.png"
        if not row or not path.exists():
            continue
        with Image.open(path) as image:
            px = image.convert("RGB").load()
        want = tour.letters(row["en"], int(x), int(y), 15, int(colour))
        tinted = row["box"] == "toggle" or "Yes" in row["en"]  # by the pulsing highlight
        out.setdefault(shot, {})[row["offset"]] = bool(want) and all(
            px[p] == tour.COLOURS[c] or tinted and min(px[p]) >= 90 for p, c in want.items())
    return out


def menu_problems(names):
    """Menu texts the game was asked to draw that no shot shows right."""
    seen, right = {}, set()
    for name in names:
        for shot, texts in drawn(name).items():
            for offset, ok in texts.items():
                seen.setdefault(offset, f"{name}/{shot}")
                if ok:
                    right.add(offset)
    return [f"{TEXTS[o]['id']} {TEXTS[o]['en']!r}: not drawn right in {at}" for o, at in seen.items() if o not in right], right


def sheet(name, tiles, crop=(0, 0, 256, 240), across=2, down=2, zoom=2):
    """Numbered sheets of (label, shot) tiles."""
    w, h = (crop[2] - crop[0]) * zoom, (crop[3] - crop[1]) * zoom + 14
    for old in SHEETS.glob(f"{name}_[0-9][0-9].png"):
        old.unlink()
    for k in range(0, len(tiles), across * down):
        part = tiles[k:k + across * down]
        out = Image.new("RGB", (across * (w + 8) - 8, -(-len(part) // across) * h), "black")
        draw = ImageDraw.Draw(out)
        for i, (label, shot) in enumerate(part):
            x, y = i % across * (w + 8), i // across * h
            with Image.open(shot) as image:
                out.paste(image.convert("RGB").crop(crop).resize((w, h - 14), Image.NEAREST), (x, y + 14))
            draw.text((x + 2, y + 1), label, fill="yellow")
        target = SHEETS / f"{name}_{k // (across * down) + 1:02}.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        out.save(target)


def shots(name, pattern="[!f]*.png"):
    """A job's shots; of name, name-2, .. (the same screen again) the one that shows most of its texts."""
    texts, groups = drawn(name), {}
    for p in sorted(place(name).glob(pattern), key=lambda p: p.stem):
        groups.setdefault(p.stem.split("-")[0], []).append(p)
    return [(f"{name} {k}", max(g, key=lambda p: sum(texts.get(p.stem, {}).values()))) for k, g in groups.items()]


def distinct(tiles, lit=0.02):
    """Drop black frames and repeats of the picture before."""
    out, last = [], None
    for label, path in tiles:
        with Image.open(path) as image:
            small = image.convert("L").resize((64, 60))
        data = small.tobytes()
        if sum(v > 40 for v in data) < lit * len(data):
            continue
        if last is None or sum(abs(a - b) > 24 for a, b in zip(data, last)) > 0.01 * len(data):
            out.append((label, path))
            last = data
    return out


def sheets():
    sheet("menus/save", shots("save") + shots("format", "format*.png") + shots("load"), down=3)
    sheet("menus/labels", shots("labels"), (0, 40, 256, 90), down=10)
    sheet("menus/messages", shots("messages1") + shots("messages2"), (0, 150, 256, 240), down=7)
    sheet("menus/items", shots("items1") + shots("items2"), (0, 190, 256, 240), down=10)
    sheet("menus/items_screen", (shots("items1") + shots("items2"))[::24], down=1)
    sheet("pictures/map", distinct(shots("map", "f00[23]*.png")), down=2)
    sheet("pictures/game_over", distinct(shots("game_over", "f00[456]*.png"))[-2:], down=1)
    sheet("pictures/credits", shots("credits", "f00[2-9]*.png")[2:], down=4)
    pictures = [(n, place(n) / "f002700.png") for n in JOBS if n.startswith(("room_", "still_"))]
    sheet("pictures/scene", [(n, p) for n, p in pictures if p.exists()], across=1, down=1, zoom=4)


def main(args):
    names = [a for a in args if not a.startswith("--")] or list(JOBS)
    if "--check" not in args:
        first = [n for n in names if n not in NEEDS_CARD]
        results = run_pool(first, run)
        results |= run_pool([n for n in names if n in NEEDS_CARD], run)
        failed = {k: v for k, v in results.items() if v != "ok"}
        if failed:
            raise SystemExit(f"screen tour: runs failed: {failed}, see {OUT}")
    sheets()
    if JP:
        return 0
    bad, right = menu_problems(JOBS)
    print("\n".join(bad))
    print(f"screen tour: {len(right)} menu texts right, {len(bad)} wrong")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
