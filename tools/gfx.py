"""English versions of the Japanese drawn into the art (docs/re/graphics.md). Drawn at build time from the original.

    python -X utf8 tools/gfx.py        # check, and write gfx pairs (original | English) to work/gfx/en/

Every image is an uncompressed 8-bit TIM in DATA.DAT with a 256-colour palette. Changed pixels take the nearest
colour of that palette, so size, palette and offsets never change. Coordinates are image pixels.
A quad is four corners: top left, top right, bottom right, bottom left (signs hang in perspective).
"""
import struct
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

from disc import ROOT, read_file

SANS, NARROW, SERIF = "LiberationSans-Bold", "LiberationSansNarrow-Bold", "LiberationSerif-Bold"
HAND, BRUSH, TINY = "PatrickHand-Regular", "KaushanScript-Regular", "Tiny5"
SCALE = 8  # text is drawn this much larger, then warped and averaged down


def box(x0, y0, x1, y1):
    return (x0, y0), (x1, y0), (x1, y1), (x0, y1)


def mask_of(size, quad):
    mask = Image.new("L", size)
    ImageDraw.Draw(mask).polygon(quad, fill=255)
    return np.array(mask) > 0


def fill(im, quad, colour):
    ImageDraw.Draw(im).polygon(quad, fill=colour)


def erase(im, quad, ink, near=60, grow=1):
    """Rub out strokes: pixels within `near` of a colour in `ink`, grown by `grow`, take their neighbours' average."""
    a = np.array(im).astype(float)
    hole = np.zeros(a.shape[:2], bool)
    for colour in ink:
        hole |= np.abs(a - colour).max(axis=2) <= near
    for _ in range(grow):
        p = np.pad(hole, 1)
        hole = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    hole &= mask_of(im.size, quad)
    if not hole.any():
        raise ValueError(f"nothing to erase in {quad}")
    known = ~hole
    a[hole] = 0
    while not known.all():
        k, v = np.pad(known, 1).astype(float), np.pad(a, ((1, 1), (1, 1), (0, 0)))
        count = sum(k[1+dy:k.shape[0]-1+dy, 1+dx:k.shape[1]-1+dx] for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        total = sum(v[1+dy:v.shape[0]-1+dy, 1+dx:v.shape[1]-1+dx] for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        ready = ~known & (count > 0)
        a[ready] = total[ready] / count[ready][:, None]
        known |= ready
    im.paste(Image.fromarray(a.round().astype("uint8")))


def font(name, size):
    return ImageFont.truetype(str(ROOT / f"fonts/{name}.ttf"), size)


def text(im, quad, lines, name, colour, leading=1.0, align="center", stretch=1.6, embolden=0):
    """Fit the lines into the quad (letters at most `stretch` times wider than drawn) and warp them onto it."""
    def length(a, b):
        return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5
    w = round((length(quad[0], quad[1]) + length(quad[3], quad[2])) / 2 * SCALE)
    h = round((length(quad[0], quad[3]) + length(quad[1], quad[2])) / 2 * SCALE)
    f = font(name, 200)
    boxes = [f.getbbox(s, anchor="ls") for s in lines]
    top, low = min(b[1] for b in boxes), max(b[3] for b in boxes)
    step = round((low - top) * leading)
    wide = max(b[2] - b[0] for b in boxes)
    ink = Image.new("L", (wide, step * (len(lines) - 1) + low - top))
    d = ImageDraw.Draw(ink)
    for i, (s, b) in enumerate(zip(lines, boxes)):
        x = -b[0] + {"left": 0, "center": (wide - b[2] + b[0]) // 2}[align]
        d.text((x, i * step - top), s, font=f, fill=255, anchor="ls", stroke_width=embolden, stroke_fill=255)
    k = h / ink.height
    size = min(w, round(ink.width * k * stretch)), h
    flat = Image.new("L", (w, h))
    ink = ink.resize(size, Image.LANCZOS)
    flat.paste(ink, (0 if align == "left" else (w - ink.width) // 2, 0))
    # Solve the projective map from picture to flat text.
    rows, right = [], []
    for (x, y), (u, v) in zip([(p[0] * 4, p[1] * 4) for p in quad], [(0, 0), (w, 0), (w, h), (0, h)]):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        right += [u, v]
    k = np.linalg.solve(np.array(rows, float), np.array(right, float))
    big = flat.transform((im.width * 4, im.height * 4), Image.PERSPECTIVE, tuple(k), Image.BICUBIC)
    im.paste(Image.new("RGB", im.size, colour), mask=big.resize(im.size, Image.BOX))


def crisp(im, x, y, string, name, size, colour, outline=None, width=None):
    """Hard-edged text with its top left at x, y; centred when width is given. Returns its pixel width."""
    f = font(name, size)
    ink = Image.new("1", (im.width, size * 2))
    d = ImageDraw.Draw(ink)
    d.fontmode = "1"
    d.text((2, 2), string, font=f, fill=1)
    b = ink.getbbox()
    w = b[2] - b[0]
    if width is not None:
        if w > width:
            raise ValueError(f"{string!r}: {w}px, room for {width}")
        x += (width - w) // 2
    ink = ink.crop((b[0], 0, b[2], size * 2))
    if outline:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                im.paste(outline, (x + dx, y + dy), ink)
    im.paste(colour, (x, y), ink)
    return w


# ---- one function per image; the Japanese it replaces is in docs/re/graphics.md ----

def places(im):
    """Map labels: the game cuts 92x20 cells at (0, 64 + 20n)."""
    names = ("Eiji's House", "Shima's Place", "Police HQ", "Shibuya Center-gai", "Kairinji High",
             "D-TOWN Entrance", "D-TOWN Manhole")
    fill(im, box(0, 64, 91, 203), (0, 0, 0))
    for i, name in enumerate(names):
        crisp(im, 1, 64 + 20 * i + 1, name, NARROW, 12, (248, 248, 248), (184, 128, 104), width=90)


def title(im):
    """Copyright lines. The year stays from the original."""
    erase(im, box(51, 200, 245, 232), [(176, 176, 176)], near=8, grow=0)
    for y, line in ((203, "Yuma Ando / Masashi Asaki / OLM Digital"), (217, "Kodansha / On Dimand")):
        crisp(im, 53, y - 1, line, NARROW, 12, (176, 176, 176))


def magazine(im):
    fill(im, box(7, 8, 226, 22), (24, 24, 24))
    fill(im, box(14, 24, 255, 51), (72, 72, 72))
    text(im, box(12, 10, 222, 20), ["A Heroic Death to Save Citizens"], SANS, (232, 232, 232), stretch=1.2)
    text(im, box(15, 27, 252, 49), ["Tragedy of an Elite Policewoman"], NARROW, (248, 248, 248), stretch=1.2)
    fill(im, box(134, 57, 248, 159), (240, 240, 240))
    body = ("Beauties die young, they say.", "So did Sergeant Maki Arikawa.", "She died with the bomber in", "the Kodan Bank siege.",
            "", "One of the ablest officers of", "the Metropolitan Police, she", "gave her life for the hostages",
            "and saved the honor of a force", "dogged by scandal.", "", "This spring she had become", "engaged to her superior.",
            "Let no one squander what she", "died to protect.")
    for i, line in enumerate(body):
        if line:
            crisp(im, 137, 56 + round(i * 6.75), line, TINY, 8, (72, 72, 72))


def note(im):
    page = ((8, 32), (84, 41), (82, 78), (3, 78))
    erase(im, page, [(240, 112, 128), (240, 140, 152), (240, 170, 176)], near=42, grow=1)
    fill(im, ((9, 31), (52, 36), (84, 45), (82, 77), (4, 77), (5, 60)), (248, 248, 248))
    for quad, line in ((((13, 31), (74, 38), (73, 48), (12, 41)), "We got a"),
                       (((9, 42), (82, 50), (81, 60), (8, 52)), "SUPER-DUPER secret!"),
                       (((8, 54), (80, 62), (79, 70), (7, 62)), "Watch this tape"),
                       (((6, 65), (78, 72), (77, 79), (5, 73)), "in PAL!")):
        text(im, quad, [line], HAND, (240, 88, 112), stretch=1.0, embolden=6)


def elevator(im):
    fill(im, box(152, 99, 193, 111), (168, 36, 28))
    text(im, box(153, 102, 193, 109), ["OUT OF ORDER"], NARROW, (216, 200, 184))
    for area in (box(153, 147, 194, 159), box(186, 172, 201, 177), box(152, 123, 194, 131)):
        erase(im, area, [(72, 72, 64)], near=76, grow=1)
    text(im, box(152, 124, 194, 131), ["Do not use"], SANS, (56, 64, 48), stretch=1.1)
    text(im, box(149, 145, 199, 160), ["This elevator is", "out of service."], SANS, (56, 64, 48), leading=1.3,
         stretch=1.1)
    text(im, box(166, 171, 200, 178), ["Management"], SANS, (56, 64, 48), stretch=1.0)


def evidence(im):
    fill(im, ((32, 38), (155, 12), (155, 52), (32, 70)), (48, 48, 48))
    text(im, ((37, 45), (151, 23), (151, 43), (37, 62)), ["EVIDENCE ROOM"], SANS, (136, 152, 152), stretch=1.0)


def posters(im):
    yellow = ((79, 139), (104, 143), (104, 159), (79, 155))
    fill(im, yellow, (136, 120, 24))
    text(im, ((80, 140), (104, 144), (104, 150), (80, 146)), ["GUN LAW"], NARROW, (24, 24, 16), embolden=8)
    text(im, ((80, 148), (104, 152), (104, 158), (80, 154)), ["MONTH"], NARROW, (24, 24, 16), embolden=8)
    fill(im, ((117, 142), (147, 148), (147, 157), (117, 151)), (184, 184, 184))
    text(im, ((117, 142), (147, 148), (147, 153), (117, 147)), ["TRAFFIC"], NARROW, (40, 40, 40), embolden=6)
    text(im, ((117, 149), (147, 155), (147, 160), (117, 154)), ["SAFETY"], NARROW, (40, 40, 40), embolden=6)


GOLD = (176, 112, 40)


def sign_front(im):
    erase(im, ((24, 60), (146, 46), (146, 84), (24, 106)), [(168, 104, 40), (184, 128, 72), (200, 152, 104)], near=36)
    text(im, ((40, 60), (132, 48), (132, 58), (40, 72)), ["Cantonese Seafood"], SERIF, GOLD, stretch=1.0)
    text(im, ((28, 74), (140, 58), (140, 82), (28, 102)), ["Ryuen"], BRUSH, GOLD)


def sign_room(im):
    erase(im, ((67, 71), (109, 51), (109, 64), (67, 82)), [(168, 104, 40), (184, 128, 72), (200, 152, 104)], near=36)
    text(im, ((69, 72), (109, 53), (109, 63), (69, 82)), ["Ryuen"], BRUSH, GOLD)


def sign_hall(im):
    erase(im, box(122, 121, 157, 135), [(176, 120, 48), (184, 136, 72), (192, 152, 104)], near=36)
    text(im, box(124, 123, 155, 134), ["Ryuen"], BRUSH, GOLD)


def sign_outside(im):
    fill(im, ((56, 57), (97, 64), (97, 75), (56, 66)), (88, 12, 12))
    text(im, ((59, 57), (95, 65), (95, 75), (59, 67)), ["Ryuen"], BRUSH, (208, 160, 56), embolden=6)


def alley(im):
    fill(im, box(0, 60, 26, 73), (184, 176, 168))
    text(im, box(1, 62, 25, 71), ["MEAT"], SANS, (56, 24, 16))
    fill(im, box(168, 52, 201, 66), (8, 88, 88))
    text(im, box(169, 53, 200, 58), ["HAPPY"], SANS, (224, 208, 200))
    text(im, box(169, 61, 200, 66), ["LOANS"], SANS, (224, 208, 200))
    hood = ((86, 214), (90, 185), (101, 186), (97, 215))
    erase(im, hood, [(56, 56, 56), (104, 104, 104)], near=60)
    text(im, ((88, 212), (91, 187), (99, 188), (96, 213)), ["POLICE"], SANS, (48, 48, 48), stretch=1.2)


def board(area, letters):
    def draw(im):
        erase(im, area, [(40, 40, 40), (100, 100, 100)], near=70)
        text(im, letters, ["CITY TV"], SANS, (64, 64, 64), stretch=1.5)
    return draw


def hose_far(im):
    erase(im, box(45, 56, 65, 60), [(40, 40, 56), (72, 72, 96)], near=40)
    text(im, box(46, 56, 65, 60), ["HOSE"], SANS, (24, 24, 32), stretch=1.3)
    erase(im, box(88, 54, 105, 59), [(40, 40, 56), (72, 72, 96)], near=40)
    text(im, box(88, 54, 105, 59), ["FIRE"], SANS, (24, 24, 32), stretch=1.3)


def hose_near(im):
    erase(im, box(131, 170, 191, 182), [(16, 16, 24), (56, 56, 80)], near=44)
    text(im, box(134, 172, 190, 180), ["FIRE HOSE"], SANS, (16, 16, 24), stretch=1.2)


def school(night):
    def draw(im):
        paper, ink = ((24, 40, 56), (8, 16, 24)) if night else ((144, 160, 136), (72, 88, 64))
        fill(im, box(64, 162, 107, 168), paper)
        text(im, box(64, 162, 108, 169), ["KAIRINJI HIGH"], NARROW, ink, embolden=4)
    return draw


def phone(im):
    erase(im, ((158, 98), (180, 101), (179, 108), (158, 105)), [(136, 136, 128)], near=56)
    text(im, ((159, 98), (180, 102), (179, 108), (158, 104)), ["RECORD"], NARROW, (96, 96, 88))


def ramen(paper, ink):
    """The one readable shop sign of the street: it hangs vertically, so the English runs down it."""
    def draw(im):
        fill(im, box(82, 83, 88, 137), paper)
        text(im, ((89, 85), (89, 136), (82, 136), (82, 85)), ["HOT RAMEN"], SANS, ink, stretch=1.4)
    return draw


def stand(im):
    fill(im, box(207, 118, 229, 121), (184, 200, 112))
    text(im, box(208, 118, 229, 122), ["NEW CDs"], SANS, (16, 16, 16), stretch=1.4)


def cap(cell):
    """The police cap of portrait 3D: cell `cell` (7 across, 36x64) of a scenario's portrait sheet."""
    def draw(im):
        x, y = cell % 7 * 36, cell // 7 * 64
        for row in range(y, y + 7):
            im.paste(im.getpixel((x + 6, row)), (x + 7, row, x + 28, row + 1))
        crisp(im, x + 5, y - 2, "POLICE", TINY, 8, (168, 112, 48), width=26)
    return draw


IMAGES = {
    0x18EC800: ramen((136, 176, 176), (112, 48, 64)), 0x1A5A000: ramen((48, 128, 160), (32, 16, 72)),
    0x369CEC: stand, 0x1FC8370: places, 0x1F551C0: title, 0x1846000: magazine, 0x1A29800: note, 0x1A74000: elevator,
    0x19E4800: evidence, 0x19F4000: posters, 0x481C54: sign_front, 0x4331F0: sign_room, 0x442970: sign_hall,
    0x3C6BC4: sign_outside, 0x2CB1AC: alley,
    0x579B30: board(box(121, 64, 152, 69), box(123, 64, 151, 69)),
    0x55AE14: board(box(94, 111, 129, 117), box(97, 112, 127, 117)),
    0x588DCC: board(box(110, 96, 144, 101), box(112, 96, 142, 101)),
    0xA4F6C8: hose_far, 0xA5E9AC: hose_near, 0x18BE000: school(False), 0x1949800: school(True),
    0x16C1800: phone, 0x1D5D7E8: phone,
    0x1AC5800: cap(14), 0x1AE9800: cap(18), 0x1B95000: cap(17), 0x1C08000: cap(16),
}


def redraw(data, offset, draw):
    """(original, English) pictures; writes the new indices into data."""
    if data[offset:offset+8] != b"\x10\0\0\0\x09\0\0\0":
        raise ValueError(f"no 8-bit TIM at {offset:#x}")
    clut = struct.unpack_from("<256H", data, offset + 20)
    width, height = struct.unpack_from("<HH", data, offset + 0x21C)
    width *= 2
    start = offset + 0x220
    old = np.frombuffer(bytes(data[start:start+width*height]), np.uint8).reshape(height, width)
    palette = np.array([[(v >> s & 31) << 3 for s in (0, 5, 10)] for v in clut], np.uint8)
    before = Image.fromarray(palette[old])
    after = before.copy()
    draw(after)
    changed = np.array(ImageChops.difference(before, after)).any(axis=2)
    want = np.array(after).astype(int)[changed]
    # Colour 0000 is transparent on the PlayStation: use it only where pure black was asked for.
    cost = ((want[:, None, :] - palette.astype(int)[None]) ** 2).sum(axis=2)
    clear = np.array([v == 0 for v in clut])
    cost[np.ix_(want.any(axis=1), clear)] = 1 << 30
    new = old.copy()
    new[changed] = cost.argmin(axis=1)
    data[start:start+width*height] = new.tobytes()
    return before, Image.fromarray(palette[new])


def patch(data, log=None):
    for offset, draw in IMAGES.items():
        width, height = struct.unpack_from("<HH", data, offset + 0x21C)
        a, b = offset + 0x220, offset + 0x220 + width * 2 * height
        old = bytes(data[a:b])
        redraw(data, offset, draw)
        if log is not None:
            log.append((a, old, bytes(data[a:b]), f"picture {offset:#x}"))


def main():
    out = ROOT / "work/gfx/en"
    out.mkdir(parents=True, exist_ok=True)
    data = bytearray(read_file("DATA.DAT"))
    for offset, draw in IMAGES.items():
        before, after = redraw(data, offset, draw)
        after.save(out / f"{offset:X}.png")
        pair = Image.new("RGB", (before.width * 2 + 4, before.height), "red")
        pair.paste(before, (0, 0))
        pair.paste(after, (before.width + 4, 0))
        pair.save(out / f"pair_{offset:X}.png")
    print(f"{len(IMAGES)} images redrawn, pairs in {out}")


if __name__ == "__main__":
    sys.exit(main())
