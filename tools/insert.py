"""Build marker text from the extracted rows. Keep all script addresses relative to the original for IDs."""
import json
import re
import struct
import subprocess

import credits
import gfx
import layout
import moviesub
from disc import ROOT
from letters import font
from strings import (COUNT, GROUP4_LBA, GROUP4_TABLE, SCRIPT, SCRIPT_SIZE, continued, instructions, script,
                     script_offset, targets)

MARKERS = ROOT / "work/marker"
ASM = ROOT / "tools/english.asm"
FULL_WIDTH = {n: n + 0xFEE0 for n in range(33, 127)} | {32: 0x3000}
MOVIE_TABLE = 0x8005A000 - 0x8000F800  # movieTable in english.asm, as a file offset
COMMAND = re.compile(r"\{(color|speed):([0-9A-F]{2})\}")
SAMPLE = " The quick brown fox jumps over the lazy dog."
ASCII = "".join(map(chr, range(32, 127))) + "  "


def pairs(text):
    """Two printable letters per 14px sprite. The high byte must never alias an opcode."""
    if any(not 32 <= ord(c) <= 126 for c in text):
        raise ValueError(f"unencodable text: {text!r}")
    data = bytearray((text + " " * (len(text) % 2)).encode("ascii"))
    for i in range(0, len(data), 2):
        data[i] += 0x7c
    return bytes(data)


def encode(text):
    out = bytearray()
    for i, line in enumerate(re.split("([\n\f])", text)):
        if i % 2:
            out.append(13 if line == "\n" else 12)  # 0C waits for a button and clears the page
            continue
        start = 0
        for m in COMMAND.finditer(line):
            out.extend(pairs(line[start:m.start()]))
            out.extend((1 if m[1] == "speed" else 2, int(m[2], 16)))
            start = m.end()
        out.extend(pairs(line[start:]))
    return bytes(out)


def group(row):
    p = row["offset"]
    if row["box"] in ("dialogue", "choice", "toggle", "save_title", "progress"):
        return row["box"]
    if p == 0x3eb14 or 0x5d838 <= p <= 0x5d860:
        return "prompt"
    if row["box"] == "chapter":
        return "chapter"
    if row["box"] in ("item", "vibration"):
        return "item"
    if p == 0x5d8cc:
        return "overwrite"
    return "card"


def fill(tag, width):
    return (tag + SAMPLE)[:width-1] + "M" if width > len(tag) else tag


def marker(row, full=False):
    tag = "[" + row["id"][-4:] + "]"
    box = group(row)
    if box == "save_title":
        # System metadata, parsed by BIOS. english.asm writes the English positions: slot at 18, episode at 21:23.
        return "［Ｄ８０８］ＥＩＪＩ　ＭＡＲＫＥＲ（Ａ）　　０"
    if box == "overwrite":
        return tag + " Overwrite? " + "Yes /  No   "
    if box not in ("choice", "dialogue"):
        limit = dict(toggle=6, item=28, progress=18, chapter=20,card=26, prompt=22)[box]
        return fill(tag, min(limit, row["max"] & ~1))
    if box == "choice":
        return fill(tag, 32 if row["id"].startswith("s10") and row["choice"] == 0x542a else
                    min(24, max(len(tag), row["bytes"])))
    if row["id"] in ("s10_272A", "s10_31CF"):
        start = 0 if row["id"] == "s10_272A" else 50
        test = ASCII[start:start+50]
        return "\n".join([tag + test[:22], test[22:50], fill(tag, 28)])
    if row["id"] == "s10_3213":
        line = fill(tag, 28)
        return "\n".join([line, line[:8] + "{color:02}" + line[8:18] + "{color:00}" + line[18:], line])
    if row["id"] == "s10_0FCF":
        return tag + " Odd!"
    lines = []
    for line in row["jp"].split("{br}"):
        count = len(COMMAND.sub("", line))
        width = 28 if full else max(6, min(28, 2 * count - 4))
        text = fill(tag, width) if count else ""
        # Keep the same commands and lead/trail colour changes around the test text.
        before = after = ""
        for m in COMMAND.finditer(line):
            if COMMAND.sub("", line[:m.start()]):
                after += m[0]
            else:
                before += m[0]
        lines.append(before + text + after)
    return "\n".join(lines)


def stress_rows(rows, buf):
    """Spend spare space on full-width pages without moving any sector boundary."""
    labels = targets(buf)
    end = list(instructions(buf, labels[0], len(buf), len(labels), last=True))[-1][1]
    result = [marker(r) for r in rows]
    spare = len(buf) - end - sum(len(encode(s)) - r["bytes"] for r, s in zip(rows, result))
    # Prefer longer pages close to the limit. The rest keep their IDs and shorter filler.
    upgrades = []
    for i, row in enumerate(rows):
        longer = marker(row, full=True)
        if longer != result[i]:
            upgrades.append((len(encode(longer)) - len(encode(result[i])), i, longer))
    for cost, i, longer in sorted(upgrades):
        if cost <= spare:
            result[i] = longer
            spare -= cost
    return result


def relocate(buf, rows, grow=False):
    """Return the rebuilt chunk tail and a mapping for the debug viewer. grow: may outgrow its original sectors."""
    labels = targets(buf)
    base = labels[0]
    end = list(instructions(buf, base, len(buf), len(labels), last=True))[-1][1]
    out = bytearray(buf[:base])
    mapping = {}
    pos = base
    widths = {}
    for row, payload in rows:
        a = row["offset"]
        if a < pos:
            raise ValueError(f'{row["id"]}: overlapping edits')
        for p in range(pos, a+1):
            mapping[p] = len(out) + p - pos
        out.extend(buf[pos:a])
        out.extend(payload)
        pos = a + row["bytes"]
        if "choice" in row:
            key = row["choice"]
            widths[key] = max(widths.get(key, 0), len(payload) // 2)
    for p in range(pos, end+1):
        mapping[p] = len(out) + p - pos
    out.extend(buf[pos:end])
    for p, width in widths.items():
        out[mapping[p]+1] = width
    for p in [*range(4, 0x404, 4), *range(0x408, base, 4)]:
        old = struct.unpack_from("<I", buf, p)[0] + base
        struct.pack_into("<I", out, p, mapping[old] - base)
    if targets(out) != [mapping[p] for p in labels]:
        raise ValueError("label relocation failed")
    capacity = SCRIPT_SIZE if grow else min(SCRIPT_SIZE, len(buf))
    if len(out) > capacity:
        raise ValueError(f'script needs {len(out)} bytes, capacity {capacity}')
    return out if grow else out.ljust(len(buf), b"\0"), mapping


def english(row):
    """The row's shipped text in encode() form, an [id] tag while it has none."""
    if not row["en"]:
        return "[" + row["id"][-4:] + "]"
    return layout.lay_out(row["en"]) if row["box"] == "dialogue" else row["en"]


def chains(rows, buf):
    """Lists of row ids that share one screen (strings.continued)."""
    follows = continued(buf, rows)
    jp = {r["id"]: r["jp"] for r in rows}
    out = []
    for head in sorted(follows.keys() - set(follows.values())):
        chain = [head]
        while chain[-1] in follows:
            if not jp[chain[-1]].endswith("{br}"):  # a mid-line join would need the column carried too
                raise ValueError(f"{chain[-1]}: continued in the middle of a line")
            chain.append(follows[chain[-1]])
        out.append(chain)
    if sum(len(c) - 1 for c in out) != len(follows):
        raise ValueError("branching continuation")
    return out


def screen(rows, buf):
    """{id: shipped text} for one scenario, rows that share a screen laid out together."""
    by = {r["id"]: r for r in rows}
    out = {i: english(r) for i, r in by.items()}
    for chain in chains(rows, buf):
        out.update(zip(chain, layout.compose([by[i]["en"] or english(by[i]) for i in chain])))
    return out


def assemble(tree):
    """Run english.asm in the tree. Returns ([write record], {label: address}), both read from armips' listing: an
    address assembled twice is listed, and so recorded, twice."""
    exe_path = tree / "SLPS_018.69"
    original = exe_path.read_bytes()
    subprocess.run([ROOT / "tools/armips/armips.exe", ASM, "-erroronwarning", "-temp", "armips.txt"],
                   cwd=tree, check=True)
    exe, writes, labels = exe_path.read_bytes(), [], {}
    for line in (tree / "armips.txt").read_text(encoding="utf-8-sig", errors="replace").splitlines():
        found = re.match(r"([0-9A-F]{8}) +(.+?) +;", line)
        if not found or found[1] == "FFFFFFFF":
            continue
        address, what = int(found[1], 16), found[2]
        if what.endswith(":"):
            labels[what[:-1]] = address
            continue
        if what.startswith(".incbin"):
            size = (tree / what.split('"')[1]).stat().st_size
        elif what.split()[0] in (".org", ".close"):  # .psx and .open are at FFFFFFFF
            continue
        elif what.startswith("."):
            raise ValueError(f"unknown directive in the armips listing: {what}")
        else:
            size = 4
        a = address - 0x8000F800
        writes.append((a, original[a:a+size], exe[a:a+size], f"asm {address:#x} {what}"))
    return writes, labels


def put(log, buf, offset, payload, by):
    log.append((offset, bytes(buf[offset:offset+len(payload)]), bytes(payload), by))
    buf[offset:offset+len(payload)] = payload


def patch_english(tree, lba):
    """Write `en` into the tree. Group 4 no longer fits its sectors, so it moves to SCRIPT.DAT at `lba`: the EXE
    holds one sector table per group (relative to a constant), so new table values are the whole change.
    Returns ({file: [(offset, original, written, writer)]} for romdiff.check, the asm's {label: address})."""
    exe_path, dat_path = tree / "SLPS_018.69", tree / "DATA.DAT"
    data = bytearray(dat_path.read_bytes())
    data_log = []
    gfx.patch(data, data_log)  # before the script chunks are copied: some hold pictures
    credits.patch(data, data_log)
    (tree / "letters.bin").write_bytes(font())
    exe_log, labels = assemble(tree)
    exe = bytearray(exe_path.read_bytes())
    for row in json.loads((ROOT / "script/system.json").read_text(encoding="utf8")):
        a, length = row["offset"], row["max"] + 1
        if row["box"] == "save_title":  # the BIOS shows it: full-width Shift-JIS; english.asm moves the digits
            payload = english(row).translate(FULL_WIDTH).encode("cp932")
            if payload[36:40] != "Ａ）".encode("cp932") or len(payload) != 46:  # the offsets english.asm writes
                raise ValueError(f'{row["id"]}: the slot letter must be the 19th of 23 characters, then ")"')
        else:
            payload = encode(english(row))
        if len(payload) >= length:
            raise ValueError(f'{row["id"]}: slot exceeded')
        put(exe_log, exe, a, payload.ljust(length, b"\0"), row["id"])
    moved, view, sectors = bytearray(), {}, []
    for n in range(COUNT):
        rows = json.loads((ROOT / f"script/s{n:02}.json").read_text(encoding="utf8"))
        start = script_offset(exe, n)
        buf = script(data, exe, n)
        text = screen(rows, buf)
        tail, mapping = relocate(buf, [(r, encode(text[r["id"]])) for r in rows], grow=True)
        sectors.append(len(moved) // 2048)
        moved += data[start:start+SCRIPT] + tail
        moved += bytes(-len(moved) % 2048)
        for r in rows:
            view[r["id"]] = [mapping.get(r["message"]), mapping[r["offset"]], mapping[r["offset"] + r["bytes"]]]
    sectors.append(len(moved) // 2048)
    first, last = script_offset(exe, 0), script_offset(exe, COUNT - 1)
    last += SCRIPT + len(script(data, exe, COUNT - 1))
    for entry in [e for e in data_log if first <= e[0] < last]:  # copied with their script; here they are only blanked
        data_log.remove(entry)
        data[entry[0]:entry[0] + len(entry[1])] = entry[1]
    put(data_log, data, first, bytes(last - first), "old scripts")  # nothing may still read the old copy
    put(exe_log, exe, GROUP4_TABLE, struct.pack(f"<{COUNT+1}I", *(lba - GROUP4_LBA + s for s in sectors)),
        "script sector table")
    movies = bytearray(22 * 8)
    for n, block in moviesub.build().items():  # movie text follows the script
        struct.pack_into("<2I", movies, 8 * n, lba + len(moved) // 2048, len(block) // 2048)
        moved += block
    put(exe_log, exe, MOVIE_TABLE, movies, "movie table")
    (tree / "SCRIPT.DAT").write_bytes(moved)
    (ROOT / "work/view_en.json").write_text(json.dumps(view), encoding="utf8")
    exe_path.write_bytes(exe)
    dat_path.write_bytes(data)
    return {"SLPS_018.69": exe_log, "DATA.DAT": data_log}, labels


def patch(tree):
    """The phase 5 marker disc."""
    exe_path, dat_path = tree / "SLPS_018.69", tree / "DATA.DAT"
    data = bytearray(dat_path.read_bytes())
    (tree / "letters.bin").write_bytes(font())
    assemble(tree)
    exe = bytearray(exe_path.read_bytes())
    exe[MOVIE_TABLE:MOVIE_TABLE + 22 * 8] = bytes(22 * 8)  # no movie text on the marker disc
    MARKERS.mkdir(exist_ok=True)
    text, view = [], {}
    for n in range(-1, COUNT):
        name = "system" if n < 0 else f"s{n:02}"
        items = []
        rows = json.loads((ROOT / "script" / f"{name}.json").read_text(encoding="utf8"))
        if n >= 0:
            buf = script(data, exe, n)
            markers = stress_rows(rows, buf)
        else:
            markers = [marker(row) for row in rows]
        for row, en in zip(rows, markers, strict=True):
            box = group(row)
            if COMMAND.findall(row["jp"]) != COMMAND.findall(en):
                raise ValueError(f'{row["id"]}: changed command sequence')
            if box == "dialogue":
                for line in en.split("\n"):
                    width = len(encode(line)) - 2 * len(COMMAND.findall(line))
                    if width > 28:
                        raise ValueError(f'{row["id"]}: pair padding overflows line')
            payload = en.encode("cp932") if box == "save_title" else encode(en)
            if n < 0:
                a, length = row["offset"], row["max"]+1
                if len(payload) >= length:
                    raise ValueError(f'{row["id"]}: slot exceeded')
                exe[a:a+length] = payload.ljust(length, b"\0")
            else:
                items.append((row, payload))
            if box != "save_title":
                jp = COMMAND.sub("", row["jp"]).replace("{br}", r"\n")
                drawn = COMMAND.sub("", en).replace("\n", r"\n")
                text.append("\t".join([row["id"], box, jp, drawn]))
        if n >= 0:
            payload, mapping = relocate(buf, items)
            a = script_offset(exe, n) + SCRIPT
            data[a:a+len(buf)] = payload
            for row, raw in items:
                p = row["offset"]
                if payload[mapping[p]:mapping[p]+len(raw)] != raw:
                    raise ValueError(f'{row["id"]}: misplaced text')
                view[row["id"]] = [mapping.get(row["message"]), mapping[p], mapping[p+row["bytes"]]]
    (MARKERS / "text.tsv").write_text("\n".join(text) + "\n", encoding="utf8")
    (MARKERS / "view.json").write_text(json.dumps(view), encoding="utf8")
    exe_path.write_bytes(exe)
    dat_path.write_bytes(data)
