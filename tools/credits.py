"""Staff roll in English: DATA.DAT group 6 chunk 5, one 256 x 12288 picture, 1 bit per pixel, low bit first.

    python -X utf8 tools/credits.py        # check, and write original | English to work/gfx/en/credits_N.png

script/credits.tsv has one row per printed line, top to bottom; `=` keeps the original pixels.
Every English line sits on the middle of the Japanese one, so the scroll's timing doesn't change.
"""
import csv

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from disc import ROOT, read_file

OFFSET, SIZE, WIDTH = 0x2000800, 0x60000, 256
FONT = ROOT / "fonts/LiberationSansNarrow-Bold.ttf"
ROLE_END, NAME_START = 124, 146  # cast list: role, dots, voice


def lines(picture):
    """[(top, bottom)] of each printed line: inked rows, split at 4 or more empty ones."""
    inked = np.flatnonzero(picture.any(axis=1))
    cuts = np.flatnonzero(np.diff(inked) > 4)
    return list(zip(inked[np.r_[0, cuts + 1]], inked[np.r_[cuts, len(inked) - 1]] + 1))


def rows():
    with (ROOT / "script/credits.tsv").open(encoding="utf-8", newline="") as f:
        return [r["en"] for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)]


def patch(data, log=None):
    """Draw the English roll into data (a bytearray of DATA.DAT); returns (original, English) arrays."""
    raw = np.frombuffer(bytes(data[OFFSET:OFFSET + SIZE]), np.uint8)
    before = np.unpackbits(raw, bitorder="little").reshape(-1, WIDTH)
    spans, english = lines(before), rows()
    if len(spans) != len(english):
        raise ValueError(f"{len(spans)} lines in the roll, {len(english)} in credits.tsv")
    image = Image.fromarray(before * 255)
    pen = ImageDraw.Draw(image)
    pen.fontmode = "1"
    font = ImageFont.truetype(FONT, 12)
    for (top, bottom), text in zip(spans, english):
        if text == "=":
            continue
        pen.rectangle((0, top, WIDTH - 1, bottom - 1), fill=0)
        middle = (top + bottom) // 2 + 4  # baseline that centres the capitals on the old line
        if " .... " in text:
            role, name = text.split(" .... ")
            parts = ((ROLE_END, role, "rs"), ((ROLE_END + NAME_START) // 2, "....", "ms"), (NAME_START, name, "ls"))
        else:
            parts = ((WIDTH // 2, text, "ms"),)
        for x, part, anchor in parts:
            left, _, right, _ = pen.textbbox((x, middle), part, font, anchor)
            if left < 4 or right > WIDTH - 4:
                raise ValueError(f"too wide ({left}..{right}): {text!r}")
            pen.text((x, middle), part, 255, font, anchor)
    after = (np.asarray(image) > 0).astype(np.uint8)
    data[OFFSET:OFFSET + SIZE] = np.packbits(after, axis=1, bitorder="little").tobytes()
    if log is not None:
        log.append((OFFSET, raw.tobytes(), bytes(data[OFFSET:OFFSET + SIZE]), "staff roll"))
    return before, after


def main():
    before, after = patch(bytearray(read_file("DATA.DAT")))
    out = ROOT / "work/gfx/en"
    out.mkdir(parents=True, exist_ok=True)
    spans = lines(before)
    for n, first in enumerate(range(0, len(spans), 90)):
        columns = []
        for at in range(first, min(first + 90, len(spans)), 45):
            pairs = [np.hstack([p[a - 2:max(b, a + 12) + 4] for p in (before, after)]) for a, b in spans[at:at + 45]]
            columns.append(np.vstack(pairs))
        height = max(len(c) for c in columns)
        sheet = np.hstack([np.pad(c, ((0, height - len(c)), (0, 12))) for c in columns])
        Image.fromarray(sheet * 255).save(out / f"credits_{n}.png")
    print(f"{len(spans)} credit lines, {sum(t != '=' for t in rows())} in English, sheets in work/gfx/en")


if __name__ == "__main__":
    main()
