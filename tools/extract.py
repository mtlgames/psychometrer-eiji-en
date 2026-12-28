"""Extract original Japanese and prove byte coverage against the verified disc.

    python -X utf8 tools/extract.py table   # print the source codec
    python -X utf8 tools/extract.py dump    # create missing script files only
    python -X utf8 tools/extract.py check   # verify even after translation
"""
import argparse
import collections
import json
import re

import check_rom
from disc import ROOT, read_file
from strings import COUNT, GLYPH, SCRIPT, instructions, japanese, script, script_offset, spans, targets

SCRIPT_DIR = ROOT / "script"
CONTROLS = {1: ("speed", 2), 2: ("color", 2), 13: ("br", 1)}
PAIR = rb"[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]"
DOUBLE = re.compile(rb"(?=(" + PAIR + PAIR + rb"))")
# Two coordinate pairs in the operands of 1F. Check these independently of the walker.
COORDS = {(16, 0x23EB), (16, 0x25A0)}


def exe_slots(exe):
    """(offset, exclusive end including NUL/padding, group), in file order."""
    for start, end, box in (
        (0x3EB14, 0x3EB2C, "vibration"),
        (0x5D5A0, 0x5D788, "card"),
        (0x5D808, 0x5D838, "save_title"),
        (0x5D838, 0x5D8EC, "card"),
    ):
        while start < end:
            stop = (exe.index(0, start, end) + 4) & ~3
            if stop > end:
                raise ValueError("misaligned EXE pool")
            yield start, stop, box
            start = stop
    for start, count, stride, box in (
        (0x5DA8B, 2, 31, "vibration"),
        (0x5DAC9, 39, 31, "item"),
        (0x5DFD0, 35, 33, "progress"),
        (0x5E453, 34, 33, "chapter"),
        (0x5E920, 4, 8, "toggle"),
    ):
        for p in range(start, start + count * stride, stride):
            yield p, p + stride, box


def system_text(exe):
    for start, stop, box in exe_slots(exe):
        end = exe.index(0, start, stop)
        if end == start or (end - start) % 2 or any(exe[end:stop]):
            raise ValueError(f"bad EXE slot at {start:#x}")
        info = {"box": box, "max": stop - start - 1}
        if box == "save_title":
            info["dynamic"] = {"slot": 24, "episode": 30}
        yield start, end, info


def scene_text(buf):
    for span in spans(buf):
        info = {"box": span.box, "max": None, "label": span.label, "message": span.message}
        if span.choice is not None:
            info.update(choice=span.choice, columns=buf[span.choice + 1], target=span.target)
        yield span.start, span.end, info


def banks(data, exe):
    yield "system", exe, list(system_text(exe))
    for n in range(COUNT):
        buf = script(data, exe, n)
        yield f"s{n:02}", buf, list(scene_text(buf))


def source_codes(groups):
    codes = set()
    for name, buf, fields in groups:
        for a, b, info in fields:
            p = a
            while p < b:
                if info["box"] == "dialogue" and buf[p] in CONTROLS:
                    p += CONTROLS[buf[p]][1]
                else:
                    code = buf[p:p + 2]
                    if not re.fullmatch(PAIR, code) or len(code.decode("cp932")) != 1:
                        raise ValueError(f"{name} invalid glyph at {p:#x}")
                    codes.add(code)
                    p += 2
            if p != b:
                raise ValueError(f"{name} truncated text at {a:#x}")
    return codes


def print_table(codes):
    print("# SLPS-01869 original CP932 glyphs and inline commands")
    for op, (name, size) in CONTROLS.items():
        arg = f":{size - 1}" if size > 1 else ""
        print(f"{op:02X}={{{name}{arg}}}")
    for code in sorted(codes):
        print(f"{code.hex().upper()}={code.decode('cp932')}")


def rows(table, name, buf, fields, lang):
    for a, b, info in fields:
        jp, used = table.decode(buf, a, b - a)
        key = f"{name}_{a:04X}"
        if used != b - a or "[" in jp or table.encode(jp) != buf[a:b]:
            raise ValueError(f"{key}: incomplete codec or round trip")
        yield {"id": key, "offset": a, "bytes": b - a, "jp": jp, lang: "", **info, "status": "todo", "notes": ""}


def verify_file(path, expected, buf, table, lang):
    actual = json.loads(path.read_text(encoding="utf-8-sig"))
    if len(actual) != len(expected):
        raise ValueError(f"{path}: expected {len(expected)} rows, got {len(actual)}")
    for got, row in zip(actual, expected):
        for key, value in row.items():
            if key not in got or (key not in (lang, "notes", "status") and got[key] != value):
                raise ValueError(f"{row['id']}: missing or changed {key}")
        p = row["offset"]
        if table.encode(got["jp"]) != buf[p:p + row["bytes"]]:
            raise ValueError(f"{row['id']}: source bytes differ")


def check_scene(n, buf, fields, stats):
    """Account for each glyph separately from grouping them into translatable rows."""
    labels = targets(buf)
    stats["labels"] += len(labels)
    covered = bytearray(len(buf))
    for a, b, _ in fields:
        if any(covered[a:b]):
            raise ValueError(f"s{n:02} overlapping spans at {a:#x}")
        covered[a:b] = b"\1" * (b - a)
    required = bytearray(len(buf))
    for p, end, op, options in instructions(buf, labels[0], len(buf), len(labels), last=True):
        if op == GLYPH:
            required[p:end] = b"\1\1"
        elif op == 4:
            stats["lists"] += 1
            for a, b, _ in options:
                required[a:b] = b"\1" * (b - a)
        elif op in CONTROLS:
            if covered[p]:
                required[p:end] = b"\1" * (end - p)
        elif op == 14:
            stats["messages"] += 1
    if required != covered:
        p = next(i for i in range(len(buf)) if required[i] != covered[i])
        raise ValueError(f"s{n:02} missing text or non-text included at {p:#x}")
    # Also scan both alignments without consulting opcode lengths.
    for m in DOUBLE.finditer(buf, labels[0]):
        p = m.start()
        if not any(covered[p:p + 4]):
            if (n, p) not in COORDS or buf[p - 4:p + 4] != bytes.fromhex("1f010000e0c0e4a8"):
                raise ValueError(f"s{n:02} uncovered SJIS-like run at {p:#x}")


def sweep(raw, covered, name):
    """Independent whole-file scan, including non-script data and unaligned names."""
    names = ("サイコメトラー", "エイジ", "映児", "志摩", "恵美", "綾香", "石黒", "福島",
             "メモリー", "セーブ", "ロード", "キング", "いいえ")
    for word in names:
        for hit in re.finditer(re.escape(word.encode("cp932")), raw):
            if not all(covered[hit.start():hit.end()]):
                raise ValueError(f"{name} uncovered {word} at {hit.start():#x}")
    if name == "SLPS_018.69":
        # Include runs touching the icon and other binary data, even without an initial NUL.
        for hit in re.compile(rb"(?=(?:" + PAIR + rb"){3})").finditer(raw, 0x5D5A0):
            p = hit.start()
            if not any(covered[p:p + 6]):
                raise ValueError(f"EXE uncovered SJIS-like run at {p:#x}")
    for hit in re.finditer(rb"(?:" + PAIR + rb"){4,}", raw):
        if any(covered[hit.start():hit.end()]):
            continue
        try:
            text = hit[0].decode("cp932")
        except UnicodeDecodeError:
            continue
        if len({c for c in text if "ぁ" <= c <= "ん"}) >= 3:
            raise ValueError(f"{name} uncovered kana at {hit.start():#x}: {text[:30]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("dump", "check", "table"))
    parser.add_argument("--lang", default="en")
    args = parser.parse_args()
    if not re.fullmatch("[a-z]{2}", args.lang) or args.lang == "jp":
        parser.error("use a two-letter target language other than jp")
    check_rom.check()
    data, exe = read_file("DATA.DAT"), read_file("SLPS_018.69")
    groups = list(banks(data, exe))
    codes = source_codes(groups)
    if args.action == "table":
        print_table(codes)
        return
    table = japanese()
    if table.dec != {code: code.decode("cp932") for code in codes} or table.ctrl != {
        bytes([op]): (name, size - 1) for op, (name, size) in CONTROLS.items()
    }:
        raise ValueError("tbl/jp.tbl differs from the original glyph inventory")
    stats = collections.Counter()
    data_mask, exe_mask = bytearray(len(data)), bytearray(len(exe))
    if args.action == "dump":
        SCRIPT_DIR.mkdir(exist_ok=True)
    for name, buf, fields in groups:
        if name == "system":
            mask, base = exe_mask, 0
        else:
            n = int(name[1:])
            check_scene(n, buf, fields, stats)
            mask, base = data_mask, script_offset(exe, n) + SCRIPT
        expected = list(rows(table, name, buf, fields, args.lang))
        for a, b, info in fields:
            stats[info["box"]] += 1
            stats["bytes"] += b - a
            mask[base + a:base + b] = b"\1" * (b - a)
        path = SCRIPT_DIR / f"{name}.json"
        if args.action == "dump" and not path.exists():
            with path.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(expected, f, ensure_ascii=False, indent=1)
                f.write("\n")
        verify_file(path, expected, buf, table, args.lang)
    sweep(data, data_mask, "DATA.DAT")
    sweep(exe, exe_mask, "SLPS_018.69")
    if (sum(data_mask), sum(exe_mask)) != (169793, 2122):
        raise ValueError("extracted byte totals differ from the audited SLPS-01869 ranges")
    print(f"{COUNT} scenarios, {len(codes)} glyphs, {stats['labels']} labels, {stats['messages']} message ops")
    print(f"{stats['dialogue']} dialogue spans, {stats['choice']} choices in {stats['lists']} lists, "
          f"{len(groups[0][2])} EXE strings, {stats['bytes']} bytes round-tripped")


if __name__ == "__main__":
    main()
