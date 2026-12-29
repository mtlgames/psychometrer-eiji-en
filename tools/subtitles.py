"""Movie text: subtitles (script/movies.tsv) and overlays for Japanese inside the picture (script/movie_signs.tsv).

    python -X utf8 tools/subtitles.py check                 # timing, reading speed, line fit, rectangles
    python -X utf8 tools/subtitles.py preview [work/movies]  # signs over their frames: work/gfx/en/movie_signs.png
                                                             # (needs mNN.str there: tools/movies.py)

Overlays are for drawing at run time, so no movie frame goes in the patch. `first`..`last` are frames (15 a second),
x0 y0 x1 y1 the rectangle to fill with `paper` (movie pixels, 320 x 176), `|` a line break, colours RRGGBB.
`align` is center, left, or down (centred, turned to read down a vertical sign). Size 8 is the pixel font Tiny5.
`jp` holds the labels a row translates, `／` between them: tools/verify.py matches them to docs/re/graphics.md.
`en` has one field per label, `／` between them too (shown as `|` in an overlay, `, ` in a subtitle).
"""
import csv
import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from disc import ROOT

FPS, WIDTH, HEIGHT = 15, 320, 176
LETTERS, LINES, SECONDS, SPEED = 40, 2, 1.0, 15.0  # the skill's limits for voiced movies
MARGIN = 16  # title-safe border on each side
INDENT = 2  # left-aligned overlays start this far inside their rectangle
SIZE = 14  # subtitle letters: over 1/15 of the picture height
FRAMES = dict(zip((f"m{n:02}" for n in range(1, 22)), (  # pictures in each movie, decoded with ffmpeg
    921, 304, 206, 441, 580, 679, 670, 521, 218, 1107, 3013, 1193, 1181, 525, 429, 862, 1241, 1500, 564, 522, 1420)))
# The player stops at its own frame count (EXE 0x8004FC78) less 5; that count is 4 short for m15.
UNSHOWN = {"m15": 9}


def table(name):
    with (ROOT / "script" / name).open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    joiner = {"movies.tsv": ", ", "movie_signs.tsv": "|"}.get(name)
    return [compose(r, joiner) for r in rows] if joiner else rows


def labels(row):
    return row["jp"].split("／")


def compose(row, joiner):
    """`en` holds one field per label of `jp`, `／` between them: join them as shown, keep the fields to check."""
    parts = row["en"].split("／")
    return row | {"en": joiner.join(parts), "parts": parts}


def missing_english(row):
    parts = row.get("parts", [row["en"]])
    return len(parts) != len(labels(row)) or not all(p.split(": ")[-1].strip() for p in parts)


def font(size):
    return ImageFont.truetype(str(ROOT / f"fonts/{'Tiny5' if size == 8 else 'LiberationSansNarrow-Bold'}.ttf"), size)


def width(text, size=SIZE):
    return font(size).getlength(text)


def wrap(text):
    """Lines of at most LETTERS. A last line of one word takes company from the line before, unless it is a sentence."""
    lines = textwrap.wrap(text, LETTERS, break_on_hyphens=False)
    for columns in range(LETTERS - 1, LETTERS // 2, -1):
        if len(lines) == 1 or " " in lines[-1] or lines[-2][-1] in ".!?":
            break
        shorter = textwrap.wrap(text, columns, break_on_hyphens=False)
        if len(shorter) > len(lines):
            break
        lines = shorter
    return lines


def cue_problems(rows):
    bad, last = [], ("", 0.0)
    for r in rows:
        start, end, en = float(r["start"]), float(r["end"]), r["en"]
        lines = wrap(en)
        why = []
        if not (en and en.isascii() and r["speaker"] and r["sure"] in ("", "?")):
            why.append("empty or non-ASCII field")
        if missing_english(r):
            why.append("a label without its English")
        if (r["movie"], start) < last:
            why.append("overlaps the cue before")
        shown = (FRAMES[r["movie"]] - UNSHOWN.get(r["movie"], 5)) / FPS
        if not 0 <= start < end <= shown + 0.005:
            why.append(f"outside what the game plays of the movie, {shown:.2f} s")
        if end - start < SECONDS - 1e-6:
            why.append(f"{end - start:.2f} s on screen, at least {SECONDS}")
        elif len(en) / (end - start) > SPEED + 1e-6:
            why.append(f"{len(en) / (end - start):.1f} letters a second, at most {SPEED:.0f}")
        if len(lines) > LINES:
            why.append(f"{len(lines)} lines of {LETTERS}, at most {LINES}")
        why += [f"{width(s):.0f} px wide: {s!r}" for s in lines if width(s) > WIDTH - 2 * MARGIN]
        bad += [f"{r['movie']} {r['start']}: {w}" for w in why]
        last = (r["movie"], end)
    return bad


def step(size):
    return size + 1


def sign_problems(rows):
    bad = []
    for n, r in enumerate(rows):
        first, last, x0, y0, x1, y1, size = (int(r[k]) for k in ("first", "last", "x0", "y0", "x1", "y1", "size"))
        lines = r["en"].split("|")
        why = []
        if not (r["jp"] and r["en"].isascii() and all(lines)):
            why.append("empty or non-ASCII text")
        if missing_english(r):
            why.append("a label without its English")
        if not (0 <= first <= last < FRAMES[r["movie"]] and 0 <= x0 < x1 <= WIDTH and 0 <= y0 < y1 <= HEIGHT
                and r["align"] in ("center", "left", "down")):
            why.append("bad frames, rectangle or align")
        wide, high = (y1 - y0, x1 - x0) if r["align"] == "down" else (x1 - x0, y1 - y0)
        if len(lines) * step(size) > high:
            why.append("too tall")
        room = wide - (INDENT if r["align"] == "left" else 0)
        why += [f"{width(s, size):.0f} px, room for {room}: {s!r}" for s in lines if width(s, size) > room]
        for q in rows[:n]:
            if (q["movie"] == r["movie"] and int(q["first"]) <= last and first <= int(q["last"]) and int(q["x0"]) < x1
                    and x0 < int(q["x1"]) and int(q["y0"]) < y1 and y0 < int(q["y1"])):
                why.append(f"overlaps {q['en']!r}")
        bad += [f"{r['movie']} frame {first}: {w}" for w in why]
    return bad


def draw(frame, r):
    """One overlay on a picture, as the run-time drawing should look."""
    x0, y0, x1, y1, size = (int(r[k]) for k in ("x0", "y0", "x1", "y1", "size"))
    wide, high = (y1 - y0, x1 - x0) if r["align"] == "down" else (x1 - x0, y1 - y0)
    plate, lines = Image.new("RGB", (wide, high), "#" + r["paper"]), r["en"].split("|")
    pen = ImageDraw.Draw(plate)
    pen.fontmode = "1"
    top = (high - len(lines) * step(size)) // 2
    base = size - 1 if size == 8 else size  # Tiny5 has a deep descent
    for n, s in enumerate(lines):
        x = INDENT if r["align"] == "left" else wide // 2
        pen.text((x, top + n * step(size) + base), s, "#" + r["ink"], font(size), "ls" if r["align"] == "left" else "ms")
    frame.paste(plate.transpose(Image.Transpose.ROTATE_270) if r["align"] == "down" else plate, (x0, y0))


def preview(folder):
    rows = table("movie_signs.tsv")
    cells = []
    for movie, at in sorted({(r["movie"], int(r["first"])) for r in rows}):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", folder / f"{movie}.str", "-an", "-vf",
                              f"select=eq(n\\,{at})", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             check=True, capture_output=True).stdout
        before = Image.frombytes("RGB", (WIDTH, HEIGHT), raw)
        after = before.copy()
        for r in rows:
            if r["movie"] == movie and int(r["first"]) <= at <= int(r["last"]):
                draw(after, r)
        cells += [before, after]
    sheet = Image.new("RGB", (4 * WIDTH, -(-len(cells) // 4) * HEIGHT))
    for n, cell in enumerate(cells):
        sheet.paste(cell, (n % 4 * WIDTH, n // 4 * HEIGHT))
    out = ROOT / "work/gfx/en/movie_signs.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"{len(cells) // 2} frames, original | English, in {out}")


def check():
    cues, signs = table("movies.tsv"), table("movie_signs.tsv")
    bad = cue_problems(cues) + sign_problems(signs)
    print(f"{len(cues)} subtitles, {len(signs)} overlays, {len(bad)} problems")
    print("\n".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["check"]:
        sys.exit(check())
    if sys.argv[1:2] != ["preview"]:
        sys.exit(__doc__)
    preview(Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / "work/movies"))
