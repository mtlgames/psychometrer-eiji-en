# Text engine, script, pointers, fonts

Offsets are file offsets; EXE `SLPS_018.69` loads file 0x800 at 0x80010000. gp = 0x80076118.

## Encoding (verified: dialogue strings read in the RAM dump and drawn on screen)
- Shift-JIS, plain (no compression seen on text). `0x0D` newline, `0x0C` end of page / wait (guess: from
  placement in script bytes; verify with the marker build).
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
- How script blocks, TIMs and SEQ/VAB sit inside a chunk (fixed offsets or sub-index): **open**, phase 4.

## Script block (verified: live bases read at dispatch, gp-0x7F90..-0x7F88)
`u32 X | 1024 bytes (256 x u32?, purpose unknown) | u32 N | N x u32 offsets | code`
- Offsets are relative to the start of code. Opcode `0x03 hi lo` jumps to `code + offsets[hi<<8|lo]`
  (0x80012748). So text can grow if the offset table is rewritten.
- 219 blocks in DATA.DAT, 175 distinct (`tools/disc.py script_blocks`; the X < 64 filter is a guess). Blocks are
  not sector aligned.
- Volume: about 37k unique kana-heavy Japanese characters in runs, 40-50k counting all (estimate).

## Script interpreter (function 0x80011918; dispatch chain 0x80011E14, opcode = `*s4->ptr`)
Opcodes compared: 01-06, 09-0F, 14-16, 1E-21, 23, 28-2B, 2D, 32-40, FB-FF. Handlers not yet decoded except 03.
`0x0E` precedes dialogue lines.

## Fonts (verified: rendered to sheets)
- **12x13, 2bpp, 39 B/glyph**, DATA.DAT 0x1ECDB7C, loaded to 0x80077B54. Order: 0-9, A-Z, a-z, hiragana,
  katakana, punctuation. Used for kana and Latin (dialogue draws every non-kanji with it). Text draw: 0x80039D70,
  a2 = SJIS string.
- **Kanji 16x13, 1bpp big-endian, 26 B/glyph**, in the EXE at 0x800584F8 (file 0x48CF8), from 0x889F (level 1,
  to 0x9872). SJIS to glyph index: 0x8003A480 (tables 0x800583B0 non-kanji, 0x80058448 kanji).
- English: glyphs exist, but the pitch is a fixed 12 px. Needs a VWF or a narrow font (phase 5).

## Scenes (verified: warp and viewer, phase 2; `tools/debug/warp.lua`)
- Story scripts are **DATA.DAT group 4**, chunk = scenario number 0-35 (36 entries have text; ~42k kana chars of the
  total; group 3 chunk 28 has ~1.9k more, not identified). The script block is at chunk + **0x10220**, copied to RAM
  **0x8007C954**, fixed copy size **0xB3B0 (46000 B)**: the limit for a longer English script.
- `0x8002259C(record, n)` loads scenario n (record 0x801D9EE8, n stored at +0xE and +0x20). Cold boot passes 1.
- Loader `0x80037E20(dest, group, index)` reads any DATA.DAT entry. Script op goes to a room through
  `0x800162CC(record)` (group 0 chunk, sub-entry).
- Group 0-3 offset tables are sector offsets from base LBA; DATA.DAT starts at LBA 214.
- Chunk 0 is a script too (vibration prompt, intro text) but warping into it from the boot stays black: not reached.
- Message op: `0E nn 00 [32.., 1E.., 3A..] text 0C`. `0D` newline, `02 0n` colour, `03 nn` jump, `04 03 02` choice
  list (guess). About 2680 messages (`tools/strings.py`, pattern match; choices not listed).

## Dialogue box (seen at frame 6000-7500 of a cross-mash run)
256x240 screen; portrait left, text from x≈45, about 200 px wide, 3 lines. Measure properly in phase 5.

## EXE strings
- 0x3EB14 vibration prompt.
- 0x5D5A0-0x5E930: memory card messages, item names and descriptions (about 135 runs, 1k chars).
- Other SJIS-looking hits below 0x3B000 and in 0x58000-0x5C000 are code or font bytes.

## Free space (candidates, unverified)
EXE zero runs: 0x421DC (4216 B), 0x5E945 (1723 B), 0x48298 (1061 B). Script blocks load at 0x8007C954; the size
limit of that buffer is **unknown** (phase 5). The EXE font tables make DATA.DAT relayout possible.

## Disc
XA.DAT (610 MB, XA/STR movies and voice): movies not surveyed for burnt-in text, voice not subtitled yet.
