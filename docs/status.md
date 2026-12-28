# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract (not started). Last build: Japanese identity, 2026-12-29 02:51 AEDT.
- **Done:** phase 0 and phase 1 recon (2026-12-29): `docs/re/text.md`, `docs/re/graphics.md`, `tools/disc.py`,
  `tools/timdump.py`. Phase 2 debug tool (2026-12-29): `tools/debug/warp.lua` (scenarios s01-s35, item menu, string
  viewer `VIEW=`), `tools/debug/scenes.tsv`, `tools/strings.py`, `tools/asm.py`; `python -X utf8 tools/check_debug.py`
  regenerates the 36 states (about 5 min).
  Phase 3 (2026-12-29): `python -X utf8 tools/build.py --identity` passed. Both tracks match byte for byte
  after a fresh dumpsxiso/mkpsxiso round trip. The test leaves build/ alone. The normal build produced
  `build/psychometrer_en.cue`, Track 1 `psychometrer_en.bin` and the unchanged Track 2. PCSX-Redux smoke
  passed at frame 2600 (intro visible in `work/qa/smoke/final.png`).
- **Next:** phase 4, extract the Japanese text into script/, prove byte-exact decode/encode and full range
  coverage. Start from `docs/re/text.md`, `tools/disc.py` and `tools/strings.py`.
- **Open questions (phase 4-5):** opcode operand formats (a real opcode walk must replace `strings.py`'s pattern;
  choice lists are not listed yet); group 3 chunk 28 (~1.9k chars) unidentified; English script must fit 46000 B per
  chunk or the copy size at 0x80022770 must grow; movie (XA.DAT) burnt-in text and voice subtitles.
- **Not covered by the warp:** chunk 0 (chapter recaps, screen not found yet), save/load screens, title menu,
  endings not checked to be among s01-s35; no save editor yet (`--sav-cases` unused). Add scenes in phase 5 as box
  measurements need them.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window. An unattended run can't give the window focus (same limit
  as in the sibling PS1 repos); headless pad input, which all the tools use, works.
- **Waiting on the user:** nothing.
