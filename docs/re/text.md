# Text engine, script, pointers, fonts

Offsets are file offsets; EXE `SLPS_018.69` loads file 0x800 at 0x80010000. gp = 0x80076118.

## Encoding (verified: dialogue strings read in the RAM dump and drawn on screen)
- Shift-JIS, plain (no compression seen on text). CP932 mappings in `tbl/jp.tbl` round-trip every glyph.
  `0x0D` newline, `0x0C` page boundary (verify the wait behaviour with the marker build).
- Dialogue text is inline in the script bytecode, between opcodes.

## DATA.DAT layout (verified: loader code at 0x80037EB8..)
- No header index. The EXE holds 7 tables of u32 sector offsets, each relative to a base sector:

| group | table (EXE file off) | entries | base sector |
|---|---|---|---|
| 0 | 0x3FF2C | 85 | 0xD6 |
| 1 | 0x40080 | 56 | 0x1ADF |
| 2 | 0x40160 | 23 | 0x247B |
| 3 | 0x401BC | 94 | 0x2E58 |
| 4 | 0x40334 | 37 | 0x361C |
| 5 | 0x403C8 | 37 | 0x3B3F |
| 6 | 0x4045C | 8 | 0x3E55 |

- Entry i spans `table[i]..table[i+1]` sectors. A group may be moved or resized by rewriting its table (guess).
- Group 4 has a fixed script offset. Other groups have different layouts. Group 3 chunk 28 starts with
  an 8-bit TIM (0x10, flags 9, CLUT length 0x20C, image block at 0x214 of length 0xA00C). The suspected
  kana around +0x501C are repeated palette indices at 256-byte row intervals.

## Script block (verified: live bases read at dispatch, gp-0x7F90..-0x7F88)
`u32 X | 256 x u32 event offsets | u32 N | N x u32 label offsets | code`
- Offsets are relative to the start of code. Opcode `0x03 hi lo` jumps to `code + offsets[hi<<8|lo]`
  (0x80012748). Both tables store little-endian offsets from the same base. Every entry of the first
  table is also in the second (verified for all 36 scripts). Its event role is inferred. X is **not**
  a safe bound on populated indices. Rewrite all 256 plus all N when moving labels. Keep X unchanged.
- `disc.script_blocks` reports 219 heuristic candidates including binary data and misses four real scripts
  because X can exceed 63. Use the group 4 sector table instead. The verified inventory is 1,620 labels.

## Script interpreter (function 0x80011918; dispatch chain 0x80011E14, opcode = `*s4->ptr`)
Verified by instruction lengths in dispatch handlers and a linear walk to every label boundary.
`tools/strings.py` records the fixed sizes including the opcode. The default path at 0x800142F8 draws
one two-byte glyph and advances by two. The extractor rejects unknown bytes and truncated operands.

- 15 n consumes n triples, then conditionally skips three bytes (0x800129F8, 0x80012C4C).
  Both paths are retained in source order. 03 and 04 use big-endian label indices.
- 04 columns rows, then one 0D-terminated label per row, then one u16 target per row. The handler
  at 0x80014170 computes width = 14 * columns + 8 and height = 15 * rows + 8. There are 80 lists
  with 1-5 choices each. Recompute the column operand for English.
- 0E takes two operands. A message can continue across pages, contain commands or branch to text.
  Seven jump targets begin directly with a glyph. 01 and 02 each take one byte (fields +0x28/+0x2A
  and +0x2C in the interpreter record). The names speed and color are inferred.

## Fonts (verified: rendered to sheets)
- **12x13, 2bpp, 39 B/glyph**, DATA.DAT 0x1ECDB7C, loaded to 0x80077B54. Order: 0-9, A-Z, a-z, hiragana,
  katakana, punctuation. Used for kana and Latin (dialogue draws every non-kanji with it). Text draw: 0x80039D70,
  a2 = SJIS string.
- **Kanji 16x13, 1bpp big-endian, 26 B/glyph**, in the EXE at 0x800584F8 (file 0x48CF8), from 0x889F (level 1,
  to 0x9872). SJIS to glyph index: 0x8003A480 (tables 0x800583B0 non-kanji, 0x80058448 kanji).
- English: glyphs exist, but the pitch is a fixed 12 px. Needs a VWF or a narrow font (phase 5).

## Scenes (verified: warp and viewer, phase 2; `tools/debug/warp.lua`)
- Story scripts are **DATA.DAT group 4**, chunk = scenario number 0-35. Script at chunk + **0x10220**,
  copied to RAM **0x8007C954**, fixed copy size **0xB3B0 (46000 B)**. On disc the script region ends
  at the next sector-table entry, leaving only 1,504 to 42,464 bytes depending on scenario. The final
  group 4 sentinel precedes the group 5 base by one whitespace sector. Do not read into the next chunk.
- `0x8002259C(record, n)` loads scenario n (record 0x801D9EE8, n stored at +0xE and +0x20). Cold boot passes 1.
- Loader `0x80037E20(dest, group, index)` reads any DATA.DAT entry. Script op goes to a room through
  `0x800162CC(record)` (group 0 chunk, sub-entry).
- Group 0-3 offset tables are sector offsets from base LBA; DATA.DAT starts at LBA 214.
- Chunk 0 is a script too (vibration prompt, intro text) but warping into it from the boot stays black: not reached.
- `tools/strings.py` lists the 2,818 original 0E offsets and first text for the debug viewer. The Lua
  viewer scans for 0C without decoding operands. Extend it for choices, branches and relocated text.

## Dialogue box (seen at frame 6000-7500 of a cross-mash run)
256x240 screen; portrait left, text from x≈45, about 200 px wide, 3 lines. Measure properly in phase 5.

## EXE strings (verified by extraction and code references)
File offsets, exclusive ends. Every slot has a NUL and zero padding.

| Range | Contents |
|---|---|
| 3EB14-3EB2C | vibration prompt |
| 5D5A0-5D788, 5D838-5D8EC | 27 individually addressed, four-byte aligned card strings |
| 5D808-5D838 | save title template immediately following the 128-byte icon |
| 5DA8B-5DF82 | two vibration settings and 39 item records, stride 31 from empty slot 5DA6C |
| 5DFD0-5E453, 5E453-5E8B5 | 35 progress and 34 chapter records, stride 33 |
| 5E920-5E940 | yes/no and on/off, stride 8 |

The save code copies 5D808 at 0x80047FEC and edits the copy at fixed offsets. Preserve the slot
glyph at +24 (low byte +25), space at +28, tens at +30 and units at +32 (low byte +33), or patch
the stores through 0x800480C4. Keep the memory card title in the system character encoding.
The two BISLPS-01869EIJI save IDs at 5E8B8 and 5E8D0 must remain unchanged.

## Extraction and coverage (verified by `python -X utf8 tools/extract.py check`)
`dump` creates missing JSON only. `table` prints the source inventory. `check` compares the source fields
and encoded bytes to the hash-checked original while allowing translation, status and notes to change.
IDs are bank plus hexadecimal offset, relative to the script buffer for s00-s35 or the EXE file for system.
`bytes` includes inline controls. EXE `max` is byte capacity excluding NUL. Script `max` awaits box measurements.
`message` records the preceding 0E within the label when available, not a guarantee of viewer reachability.
24 spans lack this context. Keep the apparent leftovers after a jump/return at s19 +21AB, s25 +0616
and s31 +0510 for marker review.

- 3,329 dialogue spans (166,829 bytes including inline controls), 222 options (2,964 bytes), 143 EXE
  strings (2,122 bytes). Every glyph in a separate continuous walk must belong to a row. Label boundaries,
  page ends, choice separators, branch tables and non-text commands stay in the script.
- Both alignments are scanned for uncovered pairs of SJIS glyphs in the code. Two false positives in s16
  (+23EB and +25A0) are identical operands of 1F. The check also scans the entire EXE and DATA.DAT for
  names and kana runs. These heuristics cannot establish coverage of arbitrary binary formats, graphics,
  movies or dynamically constructed strings. No XA.DAT subtitle or graphics text is included here.

## Free space (candidates, unverified)
EXE zero runs: 0x421DC (4216 B), 0x5E945 (1723 B), 0x48298 (1061 B). Script blocks load at 0x8007C954; the size
limit of that buffer is **unknown** (phase 5). The EXE font tables make DATA.DAT relayout possible.

## Disc
XA.DAT (610 MB, XA/STR movies and voice): movies not surveyed for burnt-in text, voice not subtitled yet.
