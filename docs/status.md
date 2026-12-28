# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (not started). Last build: none.
- **Done:** phase 0 (2026-12-29); phase 1 recon (2026-12-29): `docs/re/text.md`, `docs/re/graphics.md`,
  `tools/disc.py` (disc reader, script blocks), `tools/timdump.py`.
- **Next:** debug tool (`tools/debug/warp.lua` + `scenes.tsv`). Leads: script interpreter 0x80011918 (dispatch
  0x80011E14), group loader 0x80037E98 (s3 = group, s0 = index), script blocks in `tools/disc.py`. Probes:
  `tools/debug/probe_*.lua` (need `emu.py --debugger`). From a cold boot, `--mash 90 --mash-key circle` passes the
  vibration prompt and movie and reaches the first dialogue by frame ~6000.
- **Open questions (phase 4-5):** how chunks locate their script blocks and TIMs; the block's 1 KB header area;
  opcode operand formats; script buffer size limit; movie (XA.DAT) burnt-in text and voice subtitles.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window. An unattended run can't give the window focus (same limit
  as in the sibling PS1 repos); headless pad input, which all the tools use, works.
- **Waiting on the user:** nothing.
