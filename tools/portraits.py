"""Portrait ids (first operand of script op 0E) as a labelled contact sheet, for docs/speakers.tsv.

    python -X utf8 tools/portraits.py work/recon/portraits   # sheet_N.png, 32 portraits each

EXE 0x8004E87C holds 28 ids per scenario: the cells (7 x 4, 36x64 px) of the TIM at the start of its group 4 chunk.
"""
import struct
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw

from disc import read_file
from strings import COUNT, SCRIPT, instructions, script, script_offset, targets
from timdump import rgb

TABLE = 0x8004E87C - 0x80010000 + 0x800


def main(out):
    data, exe = read_file("DATA.DAT"), read_file("SLPS_018.69")
    crops, uses = {}, Counter()
    for n in range(COUNT):
        ids = exe[TABLE + 28 * n:TABLE + 28 * n + 28]
        # The image block length is wrong in the original (0x3C00C), so parse() rejects it: 256x256, 8bpp.
        head = data[script_offset(exe, n):][:SCRIPT]
        sheet = Image.frombytes("P", (256, 256), head[0x220:])
        sheet.putpalette([c for v in struct.unpack_from("<256H", head, 0x14) for c in rgb(v)])
        buf = script(data, exe, n)
        labels = targets(buf)
        for p, _, op, _ in instructions(buf, labels[0], len(buf), len(labels), last=True):
            if op == 14:
                uses[buf[p + 1]] += 1
                if buf[p + 1] in ids:
                    i = ids.index(buf[p + 1])
                    x, y = i % 7 * 36, i // 7 * 64
                    crops.setdefault(buf[p + 1], (n, sheet.crop((x, y, x + 36, y + 64))))
    out.mkdir(parents=True, exist_ok=True)
    ids = sorted(uses)
    for k in range(0, len(ids), 32):
        page = Image.new("RGB", (8 * 120, 4 * 215), "white")
        draw = ImageDraw.Draw(page)
        for j, i in enumerate(ids[k:k + 32]):
            x, y = j % 8 * 120, j // 8 * 215
            if i in crops:
                page.paste(crops[i][1].convert("RGB").resize((108, 192), Image.NEAREST), (x, y + 14))
            draw.text((x, y), f"{i:02X} x{uses[i]} s{crops[i][0] if i in crops else '--'}", fill="black")
        page.save(out / f"sheet_{k // 32}.png")
    print(f"{len(ids)} ids, no crop: {[f'{i:02X}' for i in ids if i not in crops]}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
