# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build (not started). Last build: none.
- **Done:** phase 0 and phase 1 recon (2026-12-29): `docs/re/text.md`, `docs/re/graphics.md`, `tools/disc.py`,
  `tools/timdump.py`. Phase 2 debug tool (2026-12-29): `tools/debug/warp.lua` (scenarios s01-s35, item menu, string
  viewer `VIEW=`), `tools/debug/scenes.tsv`, `tools/strings.py`, `tools/asm.py`; `python -X utf8 tools/check_debug.py`
  regenerates the 36 states (about 5 min).
- **Next:** phase 3, identity build with mkpsxiso (`tools/mkpsxiso/mkpsxiso-2.30-win64/`, `dumpsxiso` layout then
  rebuild, both tracks, byte-identical to the originals as a test). `tools/build.py` comes with it and must call
  `tools/check_rom.py` first. A first `dumpsxiso` layout may be in `work/recon/layout.xml`.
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
