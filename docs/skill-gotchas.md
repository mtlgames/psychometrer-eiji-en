# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- setup.md: `setup_repo.py --rom` writes only the one file it is given; for a multi-track disc add the other tracks' lines to `rom.sha1` by hand.
- emulator-qa.md: `scene_states.py` can't pass `--mash`, and `emu.py` rejects `--var MASH=`; the warp script must press buttons itself with `L.press`.
- setup.md: `fetch_emu.py mkpsxiso` (v2.30) unpacks into a subfolder: the exes are in `tools/mkpsxiso/mkpsxiso-2.30-win64/`.
