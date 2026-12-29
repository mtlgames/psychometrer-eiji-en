# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- emulator-qa.md §Agent playtest: warping to s00 directly drops into a movie. For a playable recap use scene.lua with s03, CODE='2B 00 00' and RECAP=6, then start play.py from frame 3000.

- setup.md: `setup_repo.py --rom` writes only the one file it is given; for a multi-track disc add the other tracks' lines to `rom.sha1` by hand.
- emulator-qa.md: `scene_states.py` can't pass `--mash`, and `emu.py` rejects `--var MASH=`; the warp script must press buttons itself with `L.press`.
- setup.md: `fetch_emu.py mkpsxiso` (v2.30) unpacks into a subfolder: the exes are in `tools/mkpsxiso/mkpsxiso-2.30-win64/`.
- platform-ps1.md: mkpsxiso 2.30 combines data and CD audio in one BIN. Split at Track 2 INDEX 00 (here sector 278280), keeping the 150-sector pregap with Track 2, for byte-identical separate tracks.
- pipeline.md §Extract: the save title at EXE 0x5D808 touches icon bytes on the left. Scan for SJIS inside binary records and trace stores into the copied string for fixed-position fields.
- emulator-qa.md §Visual QA: emu.py leaves named Lua PNGs in an existing output directory. Clear old proof shots in dedicated job folders before each run.
- platform-ps1.md: on SLPS-01869 the choice box appears before its text. At 30 frames it was empty, at 120 frames all five options were visible.
- emulator-qa.md §Hooks: PCSX-Redux Lua io.open is relative to the run's out folder; pass absolute paths. warp.lua mashing is emu.py's --mash, not --var MASH.
- pipeline.md §Leftover Japanese: two-ASCII-letters-per-code encodings share Shift-JIS kanji lead bytes, so jp_left.py reads the English as kanji. Scan for kana only (leads 82/83) and compare text by readback.
- pipeline.md §Marker: the marker disc showed every box fine, but messages split by a pause or portrait command share one screen: lay out and check such spans together, not one string at a time.
- pipeline.md §Checks: armips `-temp list.txt` lists every address it writes (twice if written twice), which gives romdiff --writes the asm side; a `.fill` over space Python writes later shows as an overlap.
- pipeline.md §Release: clean.py keeps text records only under work/qa/, so a repo gate reading work/playtest/ (release.py playtests) loses its report.md, log.tsv and last shot. Set them aside before --yes, or keep playtest evidence under work/qa/.
