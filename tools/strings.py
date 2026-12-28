"""Original group 4 scripts. See docs/re/text.md for the two indexes and opcode dispatch.

    python -X utf8 tools/strings.py [SCENARIO...]   scenario<TAB>0E offset for VIEW<TAB>first text
"""
import struct
import sys
from dataclasses import dataclass

from disc import ROOT, read_file
from tbl import Table

GROUP4_TABLE, GROUP4_LBA = 0x40334, 0x361C
GROUP4_BASE = GROUP4_LBA - 214  # DATA.DAT starts at sector 214
SCRIPT, SCRIPT_SIZE, COUNT = 0x10220, 0xB3B0, 36
GLYPH = -1
# Total bytes consumed, including the opcode. 04 and 15 have counted operands.
SIZES = {
    int(op, 16): size
    for size, ops in {
        1: "0b 0c 0d 28 3c 3d fc fd",
        2: "01 02",
        3: "03 05 06 09 0a 0e 0f 14 16 1e 23 29 2a 2b 2d 37 39 3a 3b 3e 3f fb fe ff",
        4: "32 33 34 40",
        6: "21",
        7: "36",
        8: "1f",
        9: "38",
        10: "20",
        13: "35",
    }.items()
    for op in ops.split()
}


def script_offset(exe, n):
    if not 0 <= n < COUNT:
        raise ValueError(f"unknown scenario {n}")
    return (struct.unpack_from("<I", exe, GROUP4_TABLE + 4 * n)[0] + GROUP4_BASE) * 2048


def script(data, exe, n):
    start = script_offset(exe, n)
    sectors = struct.unpack_from("<I", exe, GROUP4_TABLE + 4 * (n + 1))[0]
    stop = (GROUP4_BASE + sectors) * 2048
    if not SCRIPT < stop - start <= SCRIPT + SCRIPT_SIZE:
        raise ValueError(f"s{n:02}: invalid chunk size")
    return data[start + SCRIPT:stop]


def targets(buf):
    """Return script-relative label addresses. The sparse event table aliases these."""
    count = struct.unpack_from("<I", buf, 0x404)[0]
    base = 0x408 + 4 * count
    labels = struct.unpack_from(f"<{count}I", buf, 0x408)
    if not labels or labels[0] or any(a >= b for a, b in zip(labels, labels[1:])) or base + labels[-1] >= len(buf):
        raise ValueError("bad label table")
    events = struct.unpack_from("<256I", buf, 4)
    if not set(events).issubset(labels):
        raise ValueError("event offset outside label table")
    return [base + offset for offset in labels]


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    box: str
    label: int
    message: int | None
    choice: int | None = None
    target: int | None = None


def instructions(buf, start, stop, count, last=False):
    """Walk even unreachable code. No implicit resync on bad operands or labels."""
    p = start
    while p < stop:
        op = buf[p]
        options = []
        if op == 4:
            width, rows = buf[p + 1:p + 3]
            end = p + 3
            for _ in range(rows):
                q = buf.index(13, end, stop)
                if not 0 < q - end <= 2 * width or (q - end) % 2:
                    raise ValueError(f"bad choice at {end:#x}")
                options.append((end, q))
                end = q + 1
            jumps = struct.unpack_from(f">{rows}H", buf, end)
            if not rows or max(jumps) >= count:
                raise ValueError(f"bad choice targets at {p:#x}")
            options = [(a, b, dest) for (a, b), dest in zip(options, jumps)]
            end += 2 * rows
        elif op == 0x15:
            end = p + 2 + 3 * buf[p + 1]
        elif op in SIZES:
            end = p + SIZES[op]
            if op == 3 and int.from_bytes(buf[p + 1:end], "big") >= count:
                raise ValueError(f"bad jump at {p:#x}")
        elif 0x81 <= op <= 0x9F or 0xE0 <= op <= 0xEA:
            op, end = GLYPH, p + 2
            buf[p:end].decode("cp932")
        else:
            raise ValueError(f"unexpected opcode {op:02X} at {p:#x}")
        if end > stop:
            raise ValueError(f"instruction at {p:#x} crosses {stop:#x}")
        yield p, end, op, options
        p = end
        if last and op in (0x2B, 0xFF) and not any(buf[p:stop]):
            return
    if last:
        raise ValueError("missing final command")


def spans(buf):
    labels = targets(buf)
    for label, start in enumerate(labels):
        last = label + 1 == len(labels)
        stop = len(buf) if last else labels[label + 1]
        message = run = None
        has_text = False
        for p, end, op, options in instructions(buf, start, stop, len(labels), last):
            if op in (GLYPH, 1, 2, 13):
                if run is None:
                    run = p
                has_text |= op == GLYPH
                continue
            if has_text:
                yield Span(run, p, "dialogue", label, message)
            run, has_text = None, False
            if op == 14:
                message = p
            elif op in (0xFD, 0xFF):
                message = None
            for a, b, dest in options:
                yield Span(a, b, "choice", label, message, p, dest)
        if has_text:
            yield Span(run, stop, "dialogue", label, message)


def continued(buf, rows):
    """{id: id} of dialogue rows drawn on the same screen: no page wait, new message or box end between them."""
    labels = targets(buf)
    code = {p: (end, op) for p, end, op, _ in instructions(buf, labels[0], len(buf), len(labels), last=True)}
    by = {r["offset"]: r["id"] for r in rows if r["box"] == "dialogue"}
    follows = {}
    for row in rows:
        if row["box"] != "dialogue":
            continue
        todo, seen = [row["offset"] + row["bytes"]], set()
        while todo:
            p = todo.pop()
            if p in seen or p not in code:
                continue
            seen.add(p)
            if p in by:
                if follows.setdefault(row["id"], by[p]) != by[p]:
                    raise ValueError(f'{row["id"]}: two continuations')
                continue
            end, op = code[p]
            if op in (0x04, 0x0C, 0x0E, 0x2B, 0xFD, 0xFF):
                continue
            if op == 0x03:
                todo.append(labels[int.from_bytes(buf[p + 1:end], "big")])
                continue
            if op == 0x15:
                todo.append(end + 3)
            todo.append(end)
    return follows


def japanese():
    return Table.load(ROOT / "tbl/jp.tbl")


if __name__ == "__main__":
    data, exe = read_file("DATA.DAT"), read_file("SLPS_018.69")
    table = japanese()
    for n in map(int, sys.argv[1:] or range(COUNT)):
        buf = script(data, exe, n)
        shown = set()
        for span in spans(buf):
            if span.message is not None and span.message not in shown:
                shown.add(span.message)
                text, _ = table.decode(buf, span.start, span.end - span.start)
                print(f"{n}\t0x{span.message:X}\t{text}")
