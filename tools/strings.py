"""List the message ops of each scenario script: ids for the string viewer (tools/debug/warp.lua VIEW).

    python -X utf8 tools/strings.py [SCENARIO...]     scenario<TAB>offset<TAB>text

A message is `0E nn 00 [ops] text 0C`; the offset is that of the 0E in the script buffer (chunk + 0x10220).
Recon-grade: phase 4's extractor replaces the pattern with a real opcode walk.
"""
import re
import struct
import sys

from disc import read_file

GROUP4_TABLE, GROUP4_BASE = 0x40334, 0x361C - 214  # EXE file offset; sectors relative to DATA.DAT
SCRIPT, SCRIPT_SIZE, COUNT = 0x10220, 0xB3B0, 36
CHAR = rb"(?:[\x81-\x9f\xe0-\xea][\x40-\xfc])"
TEXT = re.compile(CHAR + rb"(?:" + CHAR + rb"|[\x0d]|\x02[\x00-\x09])*\x0c")


def script(data, exe, n):
    a = (struct.unpack_from("<I", exe, GROUP4_TABLE + 4 * n)[0] + GROUP4_BASE) * 2048
    return data[a + SCRIPT : a + SCRIPT + SCRIPT_SIZE]


def messages(buf):
    """[(offset of 0E, text)] in script order."""
    found, last = [], 0
    for m in TEXT.finditer(buf):
        o = buf.rfind(b"\x0e", max(last, m.start() - 24), m.start())
        while o > 0 and buf[o + 2] != 0:
            o = buf.rfind(b"\x0e", max(last, m.start() - 24), o)
        last = m.end()
        if o > 0:
            text = m.group()[:-1].replace(b"\x0d", b"\\n")
            found.append((o, re.sub(rb"\x02[\x00-\x09]", b"", text).decode("cp932", "replace")))
    return found


if __name__ == "__main__":
    data, exe = read_file("DATA.DAT"), read_file("SLPS_018.69")
    for n in map(int, sys.argv[1:] or range(COUNT)):
        for o, text in messages(script(data, exe, n)):
            print(f"{n}\t0x{o:X}\t{text}")
