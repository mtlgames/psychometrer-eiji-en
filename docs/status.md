# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build (not started). Last build: Japanese identity, 2026-12-29 02:51 AEDT.
- **Done:** phase 0 and phase 1 recon (2026-12-29): `docs/re/text.md`, `docs/re/graphics.md`, `tools/disc.py`,
  `tools/timdump.py`. Phase 2 debug tool (2026-12-29): `tools/debug/warp.lua` (scenarios s01-s35, item menu, string
  viewer `VIEW=`), `tools/debug/scenes.tsv`, `tools/strings.py`, `tools/asm.py`; `python -X utf8 tools/check_debug.py`
  regenerates the 36 states (about 5 min).
  Phase 3 (2026-12-29): `python -X utf8 tools/build.py --identity` passed. Both tracks match byte for byte
  after a fresh dumpsxiso/mkpsxiso round trip. The test leaves build/ alone. The normal build produced
  `build/psychometrer_en.cue`, Track 1 `psychometrer_en.bin` and the unchanged Track 2. PCSX-Redux smoke
  passed at frame 2600 (intro visible in `work/qa/smoke/final.png`).
  Phase 4 (2026-12-29): `python -X utf8 tools/extract.py check` passed against the original disc. 3,329
  dialogue spans, 222 options and 143 EXE strings in `script/` round-trip to 171,915 bytes. Both script
  indexes checked. `tools/check.py` passed all 9 tests. Group 3 chunk 28 is a TIM.
- **Next:** phase 5, implement English glyphs and spacing, insert ID markers and measure each group in-game
  for the width gate. See `docs/re/text.md` for the script format, both tables to relocate, choice widths,
  the dynamic memory card title and viewer limits. `tools/strings.py` lists original 0E offsets only.
- **Open questions:** script storage on disc versus 46,000-byte copy at 0x80022770, movie (XA.DAT) burnt-in
  text and voice subtitles. Confirm three apparent unreachable fragments (s19, s25, s31) before translating.
- **Not covered by the warp:** chunk 0 (chapter recaps, screen not found yet), save/load screens, title menu,
  endings not checked to be among s01-s35; no save editor yet (`--sav-cases` unused). Add scenes in phase 5 as box
  measurements need them.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window. An unattended run can't give the window focus (same limit
  as in the sibling PS1 repos); headless pad input, which all the tools use, works.
- **Waiting on the user:** nothing.
