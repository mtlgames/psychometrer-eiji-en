"""Phase 7 gate: tools/check.py, docs/polish.md ticked, a fresh build, and no write outside the allowed ranges.

    python -X utf8 tools/check_build.py
"""
import json
import struct
import subprocess
import sys

import numpy as np

import build
import credits
import gfx
from disc import ROOT, TRACK1, _sectors, read_file
from insert import MOVIE_TABLE
from strings import COUNT, GROUP4_TABLE, SCRIPT, script, script_offset

BUILT = ROOT / "build" / build.IMAGE
RAW = 2352


def exe_offset(address):
    return address - 0x8000F800


def files(track):
    """{name: (lba, size)} of the root directory."""
    with open(track, "rb") as f:
        pvd = _sectors(f, 16, 2048)
        directory = _sectors(f, *struct.unpack_from("<I4xI", pvd, 158))
    found, o = {}, 0
    while o < len(directory):
        n = directory[o]
        if not n:
            o = (o // 2048 + 1) * 2048
            continue
        if not directory[o + 25] & 2:
            name = directory[o + 33:o + 33 + directory[o + 32]].decode().split(";")[0]
            found[name] = struct.unpack_from("<I4xI", directory, o + 2)
        o += n
    return found


def outside(old, new, allowed):
    """Offsets that differ and lie in none of the (start, end) ranges."""
    if len(old) != len(new):
        raise SystemExit(f"size changed: {len(old)} to {len(new)}")
    changed = np.frombuffer(old, np.uint8) != np.frombuffer(new, np.uint8)
    for start, end in allowed:
        changed[start:end] = False
    return np.flatnonzero(changed).tolist()


def exe_ranges():
    hooks = [(0x80011748, 8), (0x80039E5C, 8), (0x8003B1E8, 4), (0x8003B6D0, 4)]
    hooks += [(a, 4) for a in (0x80048024, 0x80048030, 0x8004807C, 0x80048084, 0x80048090, 0x800480A0,
                               0x800480AC, 0x800480B8, 0x800480C4)]
    hooks.append((0x800584F8, 0x80064000 - 0x800584F8))  # dead kanji bitmaps: glyphs, movie code and buffers
    ranges = [(exe_offset(a), exe_offset(a) + n) for a, n in hooks]
    ranges.append((GROUP4_TABLE, GROUP4_TABLE + 4 * (COUNT + 1)))
    ranges.append((MOVIE_TABLE, MOVIE_TABLE + 22 * 8))
    rows = json.loads((ROOT / "script/system.json").read_text(encoding="utf8"))
    return ranges + [(r["offset"], r["offset"] + r["max"] + 1) for r in rows]


def data_ranges(exe, data):
    first = script_offset(exe, 0)  # the old script chunks are zeroed: SCRIPT.DAT holds them
    last = script_offset(exe, COUNT - 1) + SCRIPT + len(script(data, exe, COUNT - 1))
    ranges = [(first, last), (credits.OFFSET, credits.OFFSET + credits.SIZE)]
    for offset in gfx.IMAGES:
        width, height = struct.unpack_from("<HH", data, offset + 0x21C)
        ranges.append((offset + 0x220, offset + 0x220 + width * 2 * height))
    return ranges


def check_disc():
    before, after = files(TRACK1), files(BUILT)
    # ENDING.DA names the audio track, which starts later by what SCRIPT.DAT adds. The game finds it in the
    # disc's track list (CdGetToc at 0x80022EF0); tools/build.py compares the track itself.
    audio = before.pop("ENDING.DA")
    lba, size = after["SCRIPT.DAT"]
    bad = [] if after["ENDING.DA"] == (audio[0] + (size + 2047) // 2048, audio[1]) else [
        f"ENDING.DA: {audio} became {after['ENDING.DA']}"]
    bad += [f"{n}: extent {before[n]} became {after.get(n)}" for n in before if before[n] != after.get(n)]
    if set(after) - set(before) != {"SCRIPT.DAT", "ENDING.DA"}:
        bad.append(f"new files: {sorted(set(after) - set(before))}")
    exe, data = read_file("SLPS_018.69"), read_file("DATA.DAT")
    allowed = {"SLPS_018.69": exe_ranges(), "DATA.DAT": data_ranges(exe, data)}
    with TRACK1.open("rb") as old, BUILT.open("rb") as new:
        for name, (lba, size) in before.items():
            if name in allowed:
                stray = outside(read_file(name), read_file(name, BUILT), allowed[name])
                if stray:
                    bad.append(f"{name}: {len(stray)} bytes written outside the ranges, first at {stray[0]:#x}")
                continue
            old.seek(lba * RAW)
            new.seek(lba * RAW)
            # Movie and voice sectors are longer than 2,048 bytes, so compare them whole.
            left = (size + 2047) // 2048 * RAW
            while left:
                step = min(left, 1 << 24)
                if old.read(step) != new.read(step):
                    bad.append(f"{name}: sectors differ")
                    break
                left -= step
    print(f"disc: {len(before)} files compared, {len(bad)} problems")
    print("\n".join(bad))
    return bad


def main():
    subprocess.run([sys.executable, "-X", "utf8", "tools/check.py"], cwd=ROOT, check=True)
    ticks = (ROOT / "docs/polish.md").read_text(encoding="utf-8").count("\n- [ ]")
    if ticks:
        raise SystemExit(f"docs/polish.md: {ticks} unticked")
    build.build()
    return 1 if check_disc() else 0


if __name__ == "__main__":
    sys.exit(main())
