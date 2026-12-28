"""Read files from the original disc's data track, and find the script blocks in DATA.DAT.

Formats: docs/re/text.md.
"""
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRACK1 = ROOT / "rom" / "Psychometrer Eiji (Japan) (Track 1).bin"


def _sectors(f, lba, size):
    out = bytearray()
    for i in range((size + 2047) // 2048):
        f.seek((lba + i) * 2352 + 24)
        out += f.read(2048)
    return bytes(out[:size])


def read_file(name, track=TRACK1):
    """Bytes of a root-directory file (Mode 2 Form 1 files only, not XA.DAT)."""
    with open(track, "rb") as f:
        return _sectors(f, *find_file(name, track))


def find_file(name, track=TRACK1):
    """(LBA, size in bytes) of a root-directory file."""
    with open(track, "rb") as f:
        pvd = _sectors(f, 16, 2048)
        lba, size = struct.unpack_from("<I4xI", pvd, 156 + 2)
        d = _sectors(f, lba, size)
        o = 0
        while o < len(d):
            n = d[o]
            if not n:
                o = (o // 2048 + 1) * 2048
                continue
            if d[o + 33 : o + 33 + d[o + 32]] == f"{name};1".encode():
                return struct.unpack_from("<I4xI", d, o + 2)
            o += n
    raise FileNotFoundError(name)


def script_blocks(data):
    """[(offset, offsets_table)] of every script block in DATA.DAT."""
    found = []
    o = data.find(b"\0\0\0\0", 0x408)
    while o != -1:
        p = o - 0x408
        o = data.find(b"\0\0\0\0", o + 1)
        if p % 4 or p + 0x40C > len(data) or data[p + 3] or data[p + 0x406] or data[p + 0x407]:
            continue
        x, n = struct.unpack_from("<I", data, p)[0], struct.unpack_from("<I", data, p + 0x404)[0]
        if not (x < 64 and 0 < n < 2000 and p + 0x408 + 4 * n <= len(data)):
            continue
        t = struct.unpack_from(f"<{n}I", data, p + 0x408)
        if t[0] == 0 and all(a < b < 0x40000 for a, b in zip(t, t[1:])):
            found.append((p, t))
    return found
