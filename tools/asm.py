"""Compact disassembly of the game EXE (loads file 0x800 at 0x80010000).

    python -X utf8 tools/asm.py ADDR [COUNT]      disassemble
    python -X utf8 tools/asm.py calls ADDR        every jal to ADDR
    python -X utf8 tools/asm.py gp OFFSET         every load/store at gp+OFFSET
"""
import struct
import sys

import capstone

from disc import read_file

EXE = read_file("SLPS_018.69")
md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 + capstone.CS_MODE_LITTLE_ENDIAN)


def line(a):
    o = a - 0x80010000 + 0x800
    i = next(md.disasm(EXE[o : o + 4], a), None)
    return f"{a:08X} {i.mnemonic} {i.op_str}".replace("$", "") if i else f"{a:08X} .word {EXE[o:o+4].hex()}"


def main(argv):
    words = struct.unpack(f"<{(len(EXE) - 0x800) // 4}I", EXE[0x800 : 0x800 + (len(EXE) - 0x800) // 4 * 4])
    if argv[0] == "calls":
        want = 0x0C000000 | (int(argv[1], 16) >> 2 & 0x3FFFFFF)
        print(" ".join(f"{0x80010000 + 4 * i:08X}" for i, w in enumerate(words) if w == want))
    elif argv[0] == "gp":
        off = int(argv[1], 16) & 0xFFFF
        for i, w in enumerate(words):
            if w >> 21 & 31 == 28 and w & 0xFFFF == off and w >> 26 in (9, 32, 33, 35, 36, 37, 40, 41, 43):
                print(line(0x80010000 + 4 * i))
    else:
        a = int(argv[0], 16)
        for n in range(int(argv[1]) if len(argv) > 1 else 100):
            print(line(a + 4 * n))


if __name__ == "__main__":
    main(sys.argv[1:])
