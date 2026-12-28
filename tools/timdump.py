"""Find every TIM image in a file, drop duplicates, render contact sheets.

    python -X utf8 tools/timdump.py work/recon/tree/DATA.DAT work/recon/tim

Writes OUT/index.tsv (offset, size, bpp, w, h, copies) and OUT/sheet_NNN.png, cells labelled with the offset.
shortcut: 4/8bpp images use their first CLUT only; check a wrong-looking one by hand.
"""
import hashlib
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw


def rgb(v):
    return ((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3)


def parse(d, o):
    """(image, byte length) for a TIM at o, or None."""
    if o + 20 > len(d):
        return None
    flags = struct.unpack_from("<I", d, o + 4)[0]
    if flags not in (0x02, 0x08, 0x09):
        return None
    p, clut = o + 8, None
    if flags & 8:
        n, _, _, cw, ch = struct.unpack_from("<IHHHH", d, p)
        if not (cw and ch and n == 12 + cw * ch * 2 and p + n <= len(d)):
            return None
        clut = [rgb(v) for v in struct.unpack_from(f"<{cw}H", d, p + 12)]
        p += n
    if p + 12 > len(d):
        return None
    n, _, _, w, h = struct.unpack_from("<IHHHH", d, p)
    if not (0 < w <= 1024 and 0 < h <= 512 and n == 12 + w * h * 2 and p + n <= len(d)):
        return None
    pix = d[p + 12 : p + n]
    mode = flags & 3
    if mode == 2:
        vals = struct.unpack(f"<{w * h}H", pix)
        data, width = [rgb(v) for v in vals], w
    else:
        if mode == 0:
            idx = [x for b in pix for x in (b & 15, b >> 4)]
            width = w * 4
        else:
            idx = list(pix)
            width = w * 2
        clut = (clut or []) + [(255, 0, 255)] * 256
        data = [clut[i] for i in idx]
    im = Image.new("RGB", (width, h))
    im.putdata(data)
    return im, p + n - o


def main(src, out):
    d = Path(src).read_bytes()
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    seen, rows, o = {}, [], d.find(b"\x10\0\0\0")
    while o != -1:
        got = parse(d, o)
        if got:
            im, n = got
            key = hashlib.sha1(d[o : o + n]).digest()
            if key in seen:
                seen[key][-1] += 1
            else:
                seen[key] = [o, n, im, 1]
                rows.append(seen[key])
        o = d.find(b"\x10\0\0\0", o + 4)
    with open(out / "index.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("offset\tsize\tw\th\tcopies\n")
        for off, n, im, c in rows:
            f.write(f"{off:#x}\t{n}\t{im.width}\t{im.height}\t{c}\n")
    # shelf-pack into 1280-wide sheets
    sheet, x, y, row, num = None, 0, 0, 0, 0
    for off, n, im, c in rows:
        if im.width > 640:
            im = im.resize((640, max(1, im.height * 640 // im.width)))
        cw, ch = max(im.width, 56) + 4, im.height + 14
        if x + cw > 1280:
            x, y, row = 0, y + row, 0
        if sheet is None or y + ch > 1280:
            if sheet:
                sheet.save(out / f"sheet_{num:03d}.png")
                num += 1
            sheet, x, y, row = Image.new("RGB", (1280, 1280), (90, 0, 90)), 0, 0, 0
        ImageDraw.Draw(sheet).text((x, y), f"{off:x}", fill=(255, 255, 0))
        sheet.paste(im, (x, y + 12))
        x, row = x + cw, max(row, ch)
    if sheet:
        sheet.save(out / f"sheet_{num:03d}.png")
        num += 1
    print(f"{len(rows)} unique TIMs ({sum(r[3] for r in rows)} total), {num} sheets")


if __name__ == "__main__":
    main(*sys.argv[1:3])
