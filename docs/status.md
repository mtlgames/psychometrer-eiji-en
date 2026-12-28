# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (not started). Last build: none.
- **Done:** phase 0 (2026-12-29): repo wired, emulator and tools fetched, original disc boots, `emu.py --selfcheck` ok
  (boot, pad input, Lua), guard hook blocks the `sed -i` canary.
- **Next:** recon. The disc is already unpacked in `work/recon/tree/` with `work/recon/layout.xml` (from `work/recon/`:
  `../../tools/mkpsxiso/mkpsxiso-2.30-win64/dumpsxiso.exe -x tree -s layout.xml "../../rom/Psychometrer Eiji (Japan).cue"`).
  It holds `SLPS_018.69` (EXE, 389,120 bytes), `DATA.DAT` (33,953,792, not looked into yet), `XA.DAT` (610,483,232,
  type "mixed") and the CD-audio track `ENDING.DA`. The game opens on an anime movie (seen at the self-check's frames).
  README still needs the release year.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window. An unattended run can't give the window focus (same limit
  as in the sibling PS1 repos); headless pad input, which all the tools use, works.
- **Waiting on the user:** nothing.
