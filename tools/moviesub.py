"""Movie subtitles and picture text as the data tools/english.asm draws at run time (no movie frame changes).

One block per movie, whole sectors, loaded to DATA_AT when it starts: u32 count, then `count` records of
first, last (frames), x, y (from the top of the 320x240 screen), w, h, paper, ink (15-bit colours), u32 offset of
a 1-bit picture of w*h pixels (bit 0 of the first word is the top left pixel, rows are not padded).
"""
import struct
import textwrap

import numpy as np
from PIL import Image, ImageDraw

import subtitles

# Both inside the Japanese kanji bitmaps of the EXE, which English text never draws (docs/re/text.md, Movies).
DATA_AT, STAGE_AT = 0x8005B000, 0x8005F000
DATA_MAX, STAGE_MAX = STAGE_AT - DATA_AT, 0x5000
TOP = (240 - subtitles.HEIGHT) // 2  # the picture's first screen line; the bar under it is TOP lines high
BAR = TOP + subtitles.HEIGHT
RECORD = struct.Struct("<8HI")
WHITE = 0x7FFF


def colour(rgb):
    r, g, b = bytes.fromhex(rgb)
    return r >> 3 | (g >> 3) << 5 | (b >> 3) << 10


def cue(row):
    """A subtitle, white in the black bar under the picture."""
    bar = Image.new("L", (subtitles.WIDTH, TOP))
    pen = ImageDraw.Draw(bar)
    pen.fontmode = "1"
    for n, line in enumerate(textwrap.wrap(row["en"], subtitles.LETTERS)):
        pen.text((subtitles.WIDTH // 2, 13 + n * 15), line, 255, subtitles.font(subtitles.SIZE), "ms")
    left, _, right, _ = bar.getbbox()
    left, right = left & ~1, (right + 1) & ~1  # LoadImage moves whole words
    lines = bar.getbbox()[3]
    first, last = round(float(row["start"]) * subtitles.FPS), round(float(row["end"]) * subtitles.FPS) - 1
    return (first, last, left, BAR, right - left, lines, 0, WHITE), np.array(bar)[:lines, left:right] > 0


def sign(row):
    """An overlay: the same drawing as the preview, cut to its rectangle."""
    x0, y0, x1, y1 = (int(row[k]) for k in ("x0", "y0", "x1", "y1"))
    frame = Image.new("RGB", (subtitles.WIDTH, subtitles.HEIGHT))
    subtitles.draw(frame, row)
    bits = (np.array(frame)[y0:y1, x0:x1] == list(bytes.fromhex(row["ink"]))).all(axis=2)
    if bits.shape[1] % 2:
        bits = np.pad(bits, ((0, 0), (0, 1)))
    return (int(row["first"]), int(row["last"]), x0, TOP + y0, bits.shape[1], y1 - y0,
            colour(row["paper"]), colour(row["ink"])), bits


def block(items):
    head, pictures = bytearray(struct.pack("<I", len(items))), bytearray()
    start = 4 + RECORD.size * len(items)
    for fields, bits in items:
        h, w = bits.shape
        if (w, h) != fields[4:6] or w * h * 2 > STAGE_MAX or fields[2] + w > subtitles.WIDTH:
            raise ValueError(f"movie text does not fit: {fields}")
        head += RECORD.pack(*fields, start + len(pictures))
        packed = np.packbits(bits, bitorder="little").tobytes()
        pictures += packed + bytes(-len(packed) % 4)
    out = head + pictures
    if len(out) > DATA_MAX:
        raise ValueError(f"movie text block of {len(out)} bytes, {DATA_MAX} free")
    return bytes(out + bytes(-len(out) % 2048))


def build():
    """{movie number: block}."""
    items = {}
    for row in subtitles.table("movies.tsv"):
        items.setdefault(int(row["movie"][1:]), []).append(cue(row))
    for row in subtitles.table("movie_signs.tsv"):
        items.setdefault(int(row["movie"][1:]), []).append(sign(row))
    return {n: block(found) for n, found in sorted(items.items())}
