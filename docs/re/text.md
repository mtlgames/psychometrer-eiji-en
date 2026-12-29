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
- Original glyphs have 12 pixels of ink. The advance is 14 px on all three paths. See the phase 5 notes below.

## Scenes (verified: warp and viewer, phase 2; `tools/debug/warp.lua`)
- Story scripts are **DATA.DAT group 4**, chunk = scenario number 0-35. Script at chunk + **0x10220**,
  copied to RAM **0x8007C954**, fixed copy size **0xB3B0 (46000 B)**. On disc the script region ends
  at the next sector-table entry, leaving only 1,504 to 42,464 bytes depending on scenario. The final
  group 4 sentinel precedes the group 5 base by one whitespace sector. Do not read into the next chunk.
- `0x8002259C(record, n)` loads scenario n (record 0x801D9EE8, n stored at +0xE and +0x20). Cold boot passes 1.
- Loader `0x80037E20(dest, group, index)` reads any DATA.DAT entry. Script op goes to a room through
  `0x800162CC(record)` (group 0 chunk, sub-entry).
- Group 0-3 offset tables are sector offsets from base LBA; DATA.DAT starts at LBA 214.
- Chunk 0 is the city map's script, with a recap per chapter (story variable 100 at 0x801DF97C). Script op `2B 00 00`
  opens the map from any scenario; a plain warp into chunk 0 stays black without a chapter that has a recap.
- Boot loads group 6 chunk 2 (title pictures) at frame ~785, before the opening movie. The title accepts input about
  700 frames later when circle skips the movie; with a save on the card the cursor starts on LOAD (left/right moves it).
- Script ops used by `tools/tour_screens.py`: `29 room 00` enters a room (group 0 chunk), `29 FE v` turns to its view v
  (the TIMs of the chunk in order), `05 00 n` shows still n (group 3 chunk). Interpreter result FF: the staff roll.
- Skip flag: byte +0x46 of the record in s4 at 0x80011E18 set to 1 prints a message at once (`tools/debug/tour.lua`).
- `tools/strings.py` lists the 2,818 original 0E offsets and first text for the debug viewer. The Lua
  viewer scans for 0C without decoding operands by default. For markers use explicit STOPS as described below.

## Dialogue box (seen at frame 6000-7500 of a cross-mash run)
256x240 screen, portrait left. English starts at x46 with 196 px usable on each of three lines.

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
copy at 0x80022770 is 46,000 bytes. The current build also enforces each smaller on-disc limit.

## English marker build (phase 5, verified by tools/check_marker.py)

- `tools/english.asm` hooks the common glyph renderer (entry 0x80039D78) at 0x80039E5C.
  0x8001434C draws dialogue, 0x8001768C options and 0x80011710 menus. All use two bytes per 14px sprite.
  Byte one is ASCII + 0x7C (9C-FA), byte two is ASCII (20-7E). No command, newline or NUL can be mistaken
  for a lead byte. The two masks are combined seven pixels apart in the game's existing upload buffer.
  The English routine and masks occupy the start of the kanji font, 0x800584F8 through 0x80059DBF.
  Only the separate SJIS kana/number path remains usable. Never mix original kanji with English.
  At 0x80011748 the menu loop now stops at NUL, including for callers with fixed Japanese counts.
- Encode each run between colour, speed and newline commands separately. A run of N letters consumes
  14 × ceil(N/2) pixels and 2 × ceil(N/2) bytes. Odd runs get a trailing blank. Move changes to word
  boundaries or absorb a space into that blank when translating. Use `docs/boxes.tsv` and the original
  slot byte cap rounded down to even. The 0x5D8CC overwrite question reserves 18 letters before Yes,
  then 4 for Yes, 2 for a separator and 6 for No (highlight x166 and x208 at 0x80049D14).
- `tools/insert.py` keeps each chunk in its original sectors, updates both offset arrays and resizes
  the 04 operand to the longest encoded option in pairs. Its stress build spends remaining space on
  full-width dialogue lines (5,376), keeping shorter ID samples on the rest. S10 uses 42,445 of 42,464
  bytes and s01 uses 5,598 of 5,600. For English, budget the whole script including control bytes,
  tables, commands and pair padding. Additional pages need explicit 0C. Keep 04 immediately after
  the prompt, and account for the 100 live sprites shared by text and choices.
- The marker is the last four hex digits of the source offset in its bank. `work/marker/text.tsv`
  contains every drawn field, including the three dead fragments for conservative coverage.
  `work/marker/view.json` maps script IDs to [relocated 0E or null, start, exclusive end] in decimal.
  Pass comma-separated 0E offsets in VIEW and corresponding 0C or 04 offsets in STOPS to warp.lua.
  An exclusive end is a stop only when the next byte is the desired opcode. Put choices last.
  The two-page example in check_marker.py also passes FIRST_PAGE to marker.lua to advance once.
- Calibration against Japanese gives 358 spans with a 15-character longest line plus s04_2808
  (22) and s25_0C7F (16). The interpreter increments the cell counter without wrapping
  (0x800143A0). These original lines exceed the safe 14-pair budget. Store explicit English breaks.
  All 22 spans with three breaks end on a break. There is no fourth line of ink.
  All 2,818 message commands have the same second parameter 00. The draw path uses the same
  x offset even without visible portrait art. The page arrow starts below the last line.
- The spans s19_21AB, s25_0616 and s31_0510 lie entirely between an unconditional jump (03)
  or return (FF, 0x800140E8) and the next label. No event, label, choice or conditional skip
  enters them. Treat these as unreachable text, retain IDs for round trip and translate conservatively.
- The title screen vibration question is EXE 0x3EB14. The vibration item labels use the item path.
  The save test warps s01 and replaces its first 0E with 39 02 00 (native save command). It creates
  an isolated emulator card, tests the list and overwrite dialog and verifies the BIOS title and save ID
  in block 1. The title is system metadata with no in-game box. No BIOS browser measurement was made.
  Only the progress table at 0x5DFD0 has a confirmed save-list reference (0x800464AC). The chapter
  table immediately follows with the same stride. A separate cold boot forces index 35 at 0x800464A0
  for a conservative fit test. Its normal use is still unknown. The invalid save label and two
  Japanese chapter labels exceed the conservative 18-letter limit at Japanese pitch.
  The draw at 0x800464CC centres a title in 130 px from x75 (+8 for index 0). english.asm (0x800464FC) stops a
  wider one going left of x75, so chapter titles take 20 letters (seen: record 34 in the save list).
- Messages: rows with no page wait or new message between them share one screen (`strings.continued`, 18 pairs,
  split by pause and portrait commands). `layout.compose` ends each with a new line, or a page wait if the next
  won't fit.
- The width gate compares selected live pixels against the font, including the entire printable ASCII
  range, a double space, an odd-length line, a colour change, two pages and a five-row choice.
  This samples each layout. It does not prove reachability or correct fit in every story context.

## Movies (verified: `tools/tour_movies.py`, mid-scene movies m01-m03 from the s01 warp)
- Player `0x8003B114(movie 1-21, XA sector + 0x4198, frames - 5)`, PsyQ strplayer; movie = our mNN. Frame counts
  at `0x8004FC78`, sectors at `0x8004FE58` (both indexed by movie - 1). It stops 5 frames early (m15: 9).
- 320x240, 16-bit, double buffered. The picture is lines 32-208; the 32-line bar under it holds subtitles.
  `PutDispEnv` call at `0x8003B6D0`; the frame on screen is the sector header's frame number (`*(gp-0x7EC8)+8`) - 2.
- English: `tools/moviesub.py` pre-renders 1-bit pictures, one block per movie after the script in SCRIPT.DAT;
  `english.asm` loads it at movie start (`0x8005B000`) and draws it each frame. No movie data in the patch.
  The block and its staging buffer (`0x8005F000`) sit in the unused kanji bitmaps (`0x800584F8`-`0x8006B21A`);
  RAM above 1 MB is used by scenes, don't move them there.
- Track 2 (`ENDING.DA`) starts later by SCRIPT.DAT's length; the game plays it by `CdGetToc` (`0x80022EF0`).

## Disc
XA.DAT (610 MB, XA/STR movies and voice): 22 real movies among 96 runs (`tools/xascan.py`,
`tools/movies.py`; m21 is the opening). 320 x 176 at 15 fps, shown with black bars above and below. All speech is transcribed, timed
and translated in `script/movies.tsv` (seconds from the movie's start; `?` in `sure` = the words were not certain by
machine transcript). The runtime loader and drawing hook put them on screen (§Movies above).
