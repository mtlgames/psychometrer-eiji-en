"""Phase 7 gate: docs/polish.md ticked and tools/check.py, whose --disc step is this file: build, then check the disc.

    python -X utf8 tools/check_build.py          the gate
    python -X utf8 tools/check_build.py --disc   fresh build, written files, box and Japanese scans

The disc is checked four ways: no write outside the declared ranges, every written file equal to one made again from
the original disc, the build's write log against both (romdiff: overwritten, doubled or unlogged writes), and a
readback that follows the built EXE tables to the hooks, text, movie blocks and pictures.
"""
import json
import re
import struct
import subprocess
import sys
import tempfile
from functools import cache
from pathlib import Path

import numpy as np

import build
import credits
import gfx
import insert
import layout
import moviesub
from disc import ROOT, TRACK1, _sectors, find_file, read_file
from insert import MOVIE_TABLE
from skill import SCRIPTS
from strings import (COUNT, GROUP4_LBA, GROUP4_TABLE, SCRIPT, instructions, script, script_offset, targets)

BUILT = ROOT / "build" / build.IMAGE
RAW = 2352
# The original bytes at every hook: another disc revision, or a moved address, fails here and not in game.
HOOKS = {0x800464FC: "0100422443c80200", 0x80011748: "2a081302eeff2014",0x80039E5C: "ffff44302b088100", 0x8003B1E8: "b8a3000c",
         0x8003B6D0: "1d97000c", 0x80048024: "71f722a0", 0x80048030: "71f722a0", 0x8004807C: "76f722a0",
         0x80048084: "74f722a0", 0x80048090: "77f722a0", 0x800480A0: "75f722a0", 0x800480AC: "76f722a0",
         0x800480B8: "77f722a0", 0x800480C4: "79f722a0"}
CALLS = {0x80011748: "menunext", 0x80039E5C: "selectpair", 0x8003B1E8: "movieload", 0x8003B6D0: "moviedraw"}
KANJI, KANJI_END =0x800584F8, 0x80064000  # dead kanji bitmaps: glyphs, movie code and buffers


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


def system_rows():
    return json.loads((ROOT / "script/system.json").read_text(encoding="utf8"))


def exe_ranges():
    """One range per writer; they may not overlap. The movie table is Python's, inside the asm's kanji space."""
    ranges = [(exe_offset(a), exe_offset(a) + len(old) // 2) for a, old in HOOKS.items()]
    table = (MOVIE_TABLE, MOVIE_TABLE + 22 * 8)
    ranges += [(exe_offset(KANJI), table[0]), table, (table[1], exe_offset(KANJI_END))]
    ranges.append((GROUP4_TABLE, GROUP4_TABLE + 4 * (COUNT + 1)))
    return ranges + [(r["offset"], r["offset"] + r["max"] + 1) for r in system_rows()]


def picture_ranges(data):
    out = [(credits.OFFSET, credits.OFFSET + credits.SIZE)]
    for offset in gfx.IMAGES:
        width, height = struct.unpack_from("<HH", data, offset + 0x21C)
        out.append((offset + 0x220, offset + 0x220 + width * 2 * height))
    return out


def old_scripts(exe, data):
    """The old script chunks are zeroed: SCRIPT.DAT holds them."""
    last = script_offset(exe, COUNT - 1) + SCRIPT + len(script(data, exe, COUNT - 1))
    return script_offset(exe, 0), last


def overlaps(ranges):
    ranges = sorted(ranges)
    return [f"writes overlap at {b[0]:#x}" for a, b in zip(ranges, ranges[1:]) if b[0] < a[1]]


def script_lba():
    lba, size = find_file("XA.DAT")
    return lba + size // 2048


@cache
def expected():
    """(written files, write log, asm labels), made again from the original disc: what the built disc must match."""
    with tempfile.TemporaryDirectory(dir=ROOT / "work") as tmp:
        tree = Path(tmp)
        for name in ("SLPS_018.69", "DATA.DAT"):
            (tree / name).write_bytes(read_file(name))
        writes, labels = insert.patch_english(tree, script_lba())
        return {name: (tree / name).read_bytes() for name in ("SLPS_018.69", "DATA.DAT", "SCRIPT.DAT")}, writes, labels


def required_pictures(original):
    """(DATA.DAT redrawn one picture at a time, {name: (start, end)}), the list taken from the survey and the staff
    roll, not from what gfx.patch loops over."""
    survey = (ROOT / "docs/re/graphics.md").read_text(encoding="utf8")
    reference, ranges = bytearray(original), {}
    for found in re.findall(r"^\| G\d\d \| (0x[0-9A-F]+) \|.*\| redrawn \|", survey, re.M):
        offset = int(found, 16)
        gfx.redraw(reference, offset, gfx.IMAGES[offset])
        width, height = struct.unpack_from("<HH", original, offset + 0x21C)
        ranges[f"picture {offset:#x}"] = (offset + 0x220, offset + 0x220 + width * 2 * height)
    credits.patch(reference)
    ranges["staff roll"] = (credits.OFFSET, credits.OFFSET + credits.SIZE)
    return reference, ranges


def moved(exe, span):
    """A picture in the head of a script chunk goes to SCRIPT.DAT with it; readback compares it there."""
    return any(script_offset(exe, n) <= span[0] and span[1] <= script_offset(exe, n) + SCRIPT for n in range(COUNT))


def written(built, writes, labels):
    """Problems between the write log and the files: a write overwritten, doubled or unlogged, a required picture
    nobody wrote, and a hook that doesn't jump to its assembled routine."""
    sys.path.append(SCRIPTS)
    import romdiff

    bad = [f"{name}: {error}" for name, log in writes.items()
           for error in romdiff.check(read_file(name), built[name], [], log)[0]]
    _, ranges = required_pictures(read_file("DATA.DAT"))
    drawn = {by for *_, by in writes["DATA.DAT"]} - {"old scripts"}
    old_exe = read_file("SLPS_018.69")
    in_place = {name for name, span in ranges.items() if not moved(old_exe, span)}
    bad += [f"{name}: in only one of the survey and the write log" for name in sorted(drawn ^ in_place)]
    for address, label in CALLS.items():
        word, = struct.unpack_from("<I", built["SLPS_018.69"], exe_offset(address))
        if word >> 26 not in (2, 3) or 0x80000000 | (word & 0x3FFFFFF) << 2 != labels.get(label):
            bad.append(f"EXE {address:#x}: does not jump to {label}")
    return bad


def decode(payload):
    """insert.encode backwards, colour and speed commands dropped."""
    out, i = [], 0
    while i < len(payload):
        b = payload[i]
        if b in (0x0C, 0x0D):
            out.append("\f" if b == 0x0C else "\n")
            i += 1
            continue
        if b not in (1, 2):
            out.append(chr(b - 0x7C) + chr(payload[i + 1]))
        i += 2
    return "".join(out)


def letters(text):
    return "".join(layout.visible(text.replace("{br}", " ").replace("{page}", " ")).split())


def read_chunk(old, new, rows):
    """Problems in one rebuilt script against the original: tables, bytecode and every row's text."""
    bad = []
    labels, built = targets(old), targets(new)  # raises on a bad label or event table
    if len(labels) != len(built) or old[:4] != new[:4]:
        return [f"{len(built)} labels, the original {len(labels)}"]
    text = insert.screen(rows, old)
    choice_width = {}
    for r in rows:
        if "choice" in r:
            choice_width[r["choice"]] = max(choice_width.get(r["choice"], 0), len(insert.encode(text[r["id"]])) // 2)
    source = bytearray(old)
    for p, width in choice_width.items():
        source[p + 1] = width
    a, b, moved, drawn = labels[0], built[0], {}, {}
    end = list(instructions(old, labels[0], len(old), len(labels), last=True))[-1][1]
    for r in sorted(rows, key=lambda r: r["offset"]) + [{"offset": end, "bytes": 0, "id": None}]:
        gap = source[a:r["offset"]]
        moved.update((a + i, b + i) for i in range(len(gap) + 1))
        if new[b:b + len(gap)] != gap:
            return bad + [f"bytecode changed before {r['id'] or 'the end'} (original {a:#x}, built {b:#x})"]
        a, b = r["offset"] + r["bytes"], b + len(gap)
        if r["id"] is None:
            break
        payload = insert.encode(text[r["id"]])
        if new[b:b + len(payload)] != payload:
            return bad + [f"{r['id']}: text differs"]
        drawn[r["id"]] = decode(new[b:b + len(payload)])
        if letters(drawn[r["id"]]) != letters(r["en"]):
            bad.append(f"{r['id']}: inserted letters differ from the English")
        b += len(payload)
    if any(new[b:]):
        bad.append("bytes after the last command")
    if [moved.get(p) for p in labels] != built:
        bad.append("a label does not point at its command")
    events = [[labels[0] + v for v in struct.unpack_from("<256I", buf, 4)] for buf in (old, new)]
    if [labels.index(v) for v in events[0]] != [built.index(v - labels[0] + built[0]) for v in events[1]]:
        bad.append("an event does not point at its label")
    for chain in insert.chains(rows, old):
        bad += [f"{chain[0]}: {p}" for p in layout.overflows("".join(drawn[i] for i in chain))]
    return bad


def readback(exe, data, script_dat):
    """Problems found by following the built EXE's tables into SCRIPT.DAT and DATA.DAT."""
    bad = []
    old_exe, old_data = read_file("SLPS_018.69"), read_file("DATA.DAT")
    bad += [f"EXE {a:#x}: not the original bytes, {old}" for a, old in HOOKS.items()
            if old_exe[exe_offset(a):exe_offset(a) + len(old) // 2].hex() != old]
    for r in system_rows():
        slot = exe[r["offset"]:r["offset"] + r["max"] + 1].split(b"\0")[0]
        if r["box"] == "save_title":
            same = slot == insert.english(r).translate(insert.FULL_WIDTH).encode("cp932")
        else:
            same = letters(decode(slot)) == letters(r["en"])
        if not same:
            bad.append(f"{r['id']}: EXE string differs")

    pictures, ranges = required_pictures(old_data)
    bad += [f"{name}: not the redraw" for name, (a, b) in ranges.items()
            if pictures[a:b] == old_data[a:b] or data[a:b] != pictures[a:b] and not moved(old_exe, (a, b))]

    lba = script_lba()
    table = [GROUP4_LBA + s - lba for s in struct.unpack_from(f"<{COUNT + 1}I", exe, GROUP4_TABLE)]
    if table[0] != 0 or any(a >= b for a, b in zip(table, table[1:])) or table[-1] * 2048 > len(script_dat):
        return bad + [f"bad script sector table {table}"]
    for n in range(COUNT):
        chunk = script_dat[table[n] * 2048:table[n + 1] * 2048]
        start = script_offset(old_exe, n)
        rows = json.loads((ROOT / f"script/s{n:02}.json").read_text(encoding="utf8"))
        if chunk[:SCRIPT] != pictures[start:start + SCRIPT]:
            bad.append(f"s{n:02}: chunk head differs")
        try:
            bad += [f"s{n:02}: {p}" for p in read_chunk(script(old_data, old_exe, n), chunk[SCRIPT:], rows)]
        except (ValueError, IndexError) as error:
            bad.append(f"s{n:02}: {error}")

    blocks, at = moviesub.build(), table[-1]
    for n in range(22):
        sector, count = struct.unpack_from("<2I", exe, MOVIE_TABLE + 8 * n)
        block = blocks.get(n, b"")
        want = (lba + at, len(block) // 2048) if block else (0, 0)
        if (sector, count) != want or script_dat[(sector - lba) * 2048:][:count * 2048] != block:
            bad.append(f"movie {n}: block differs")
        at += len(block) // 2048
    if at * 2048 != len(script_dat):
        bad.append(f"SCRIPT.DAT: {len(script_dat)} bytes, its tables cover {at * 2048}")
    return bad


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
    if lba != script_lba():
        bad.append(f"SCRIPT.DAT at sector {lba}, not {script_lba()}")
    exe, data = read_file("SLPS_018.69"), read_file("DATA.DAT")
    files_made, writes, labels = expected()
    built = {name: read_file(name, BUILT) for name in files_made}
    bad += overlaps(exe_ranges()) + overlaps(picture_ranges(data))
    allowed = {"SLPS_018.69": exe_ranges(), "DATA.DAT": [old_scripts(exe, data), *picture_ranges(data)]}
    for name, ranges in allowed.items():
        stray = outside(read_file(name), built[name], ranges)
        if stray:
            bad.append(f"{name}: {len(stray)} bytes written outside the ranges, first at {stray[0]:#x}")
    bad += [f"{name}: not the bytes the build writes" for name, want in files_made.items() if built[name] != want]
    bad += written(built, writes, labels)
    bad += readback(built["SLPS_018.69"], built["DATA.DAT"], built["SCRIPT.DAT"])
    with TRACK1.open("rb") as old, BUILT.open("rb") as new:
        for name, (lba, size) in before.items():
            if name in allowed:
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
    return bad + scans(built)


def scans(built):
    """The box gate over the English as drawn, and Japanese left in the EXE and the rebuilt scripts."""
    sys.path.append(SCRIPTS)
    import jp_left

    def kana(b, i):
        # Kana only: the English letter pairs share the kanji lead bytes, never 82 or 83.
        return jp_left.sjis_char(b, i) if i < len(b) and b[i] in (0x82, 0x83) else 0

    text = []
    for path in sorted((ROOT / "script").glob("s*.json")):  # the scenarios and system.json
        rows = json.loads(path.read_text(encoding="utf8"))
        for r in rows:
            if r["box"] == "save_title":  # drawn by the BIOS; its length is fixed by insert.patch_english
                continue
            jp = insert.COMMAND.sub("", r["jp"]).replace("{br}", r"\n")
            drawn = insert.COMMAND.sub("", insert.english(r)).replace("\f", r"\n").replace("\n", r"\n")
            text.append("\t".join([r["id"], insert.group(r), jp, drawn]))
    (ROOT / "work/text_en.tsv").write_text("\n".join(text) + "\n", encoding="utf8")
    boxes = subprocess.run([sys.executable, "-X", "utf8", Path(SCRIPTS) / "boxes.py", "work/text_en.tsv",
                            "docs/boxes.tsv"], cwd=ROOT)
    bad = ["box gate failed"] if boxes.returncode else []

    exe, moved = built["SLPS_018.69"], built["SCRIPT.DAT"]
    slots = [(r["offset"], r["offset"] + r["max"] + 1) for r in system_rows()]
    lba = script_lba()
    table = [GROUP4_LBA + s - lba for s in struct.unpack_from(f"<{COUNT + 1}I", exe, GROUP4_TABLE)]
    scripts = [(table[n] * 2048 + SCRIPT, table[n + 1] * 2048) for n in range(COUNT)]
    for name, blob, ranges in (("EXE string", exe, slots), ("script", moved, scripts)):
        for lo, hi in ranges:
            bad += [f"Japanese in {name} at {a:#x}" for a, _ in jp_left.scan(blob, kana, lo, hi, 2)]
    print(f"scans: {len(bad)} problems")
    print("\n".join(bad[:50]))
    return bad


def main():
    if "--disc" in sys.argv:
        build.build()
        return 1 if check_disc() else 0
    ticks = (ROOT / "docs/polish.md").read_text(encoding="utf-8").count("\n- [ ]")
    if ticks:
        raise SystemExit(f"docs/polish.md: {ticks} unticked")
    return subprocess.run([sys.executable, "-X", "utf8", "tools/check.py"], cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main())
