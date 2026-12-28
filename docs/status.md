# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate (not started). Last build: ID markers, 2026-12-29 03:23 AEDT.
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
  Phase 5 (2026-12-29): `python -X utf8 tools/check_marker.py` passed. Five cold boots including plain smoke
  at 2600 frames, 9 layouts, 3,693 marked fields and one BIOS save title, ASCII pixel checks, 0 box errors.
  Track 1 SHA-1 `d75816dca8cf4f2de5cbbd0d54757fd4e4fdd9a5`. Shots in `work/qa/marker/`.
  All 12 tests passed. Normal build currently generates markers, ignoring en. Keep the marker build available
  to check_marker.py when adding English output.
- **Next:** phase 6. Wire batches and reviews, translate text and redraw graphics. Read the phase 5 section
  of `docs/re/text.md`, `docs/boxes.tsv`, `docs/re/graphics.md` and `docs/decisions.md`. Reuse `tools/insert.py`
  for pair encoding and relocation. Dialogue is 28 letters × 3 lines. Commands can cost an extra half cell.
  Enforce per-scenario space on disc as well as 46,000 bytes in RAM. See `work/marker/view.json` for viewer offsets.
- **Open questions:** XA.DAT burnt-in text and voice subtitles. Normal use of EXE chapter labels unknown
  (measured by a forced save-list index). s19_21AB, s25_0616 and s31_0510 appear unreachable by control flow.
- **Not covered by the warp:** chunk 0 recaps, load route, BIOS browser and endings not verified among s01-s35.
  The marker tour reaches the title vibration prompt, native save/overwrite and item list. No save editor.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window. An unattended run can't give the window focus (same limit
  as in the sibling PS1 repos); headless pad input, which all the tools use, works.
- **Waiting on the user:** nothing.
