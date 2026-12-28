"""Phase 1 check: the facts docs/re/ records still hold on the original disc."""
import struct
import sys

import check_rom
from disc import ROOT, read_file, script_blocks


def main():
    check_rom.check()
    exe = read_file("SLPS_018.69")
    data = read_file("DATA.DAT")
    assert exe[0x5D5A0:].startswith("メモリーカード".encode("cp932")), "EXE message strings"
    # kana and kanji index tables of the SJIS converter at 0x8003A480
    assert struct.unpack_from("<2H", exe, 0x800583B0 - 0x8000F800) == (0x8140, 0), "kana table"
    assert struct.unpack_from("<2H", exe, 0x80058448 - 0x8000F800) == (0x889F, 0), "kanji table"
    assert any(data[0x1ECDB7C : 0x1ECDB7C + 39]), "12x13 font, glyph '0'"
    n = len(script_blocks(data))
    assert n == 219, f"script blocks: {n}"
    for doc in ("text.md", "graphics.md"):
        assert (ROOT / "docs" / "re" / doc).is_file(), doc
    print("recon ok")


if __name__ == "__main__":
    sys.exit(main())
