# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release complete 2026-12-29. `python -X utf8 tools/release.py --version 1.0` exited 0.
  Published 2026-12-29 (D10): https://github.com/mtlgames/psychometrer-eiji-en/releases/tag/v1.0. `release/Psychometrer_Eiji_EN_v1.0.zip` (363,417 bytes, SHA-256
  `02cb5f9889a28d255c9ef56486d1e14d2faac786c0eb7ffece090172eec59b0e`) holds the Track 1 xdelta and README.
  Clean re-application matched the tested build byte for byte. Audit found no original game data in the patch.
  Cold boot `build/psychometrer_en.cue` with both BINs. Track 2 unchanged. Smoke passed at frame 2600.
  All 36 tests, 15 story chapters and 335 visual sheets passed, no scenes to re-tour. Four full frames committed.
  Three Codex agents sampled all 15 chapter groups on this build. No findings. See `docs/bugs.md` for routes and
  limits. Repeating the same release command checks the existing archive against a fresh build without replacing it.
- **Cleaned 2026-12-29** with `clean.py` after publishing: `build/`, armips, PCSX-Redux, xdelta3 and rebuildable `work/`
  folders are gone. Get the tools back before building or committing (the pre-commit check builds):
  `python -X utf8 tools/skill.py fetch_emu.py armips --version v0.11.0`, `pcsx --version qa-3`, `xdelta3 --version v3.1.0`.
  Kept in `work/playtest/`: each session's `report.md`, `log.tsv` and last shot, which `release.py` reads. `clean.py`
  deletes that folder, so set those files aside before running it again.
- **Phase 8:** done 2026-12-29: `python -X utf8 tools/check_qa.py` exit 0, smoke 0,
  Track 1 SHA-1 `659ced7b85caa32e588313c3cd0477a8648c7824`.
- **Phase 8 (2026-12-29), all on that build:** `tools/tour.py` 3,756 screens of 36 scenarios and `tools/tour_screens.py` 142
  menu texts, compared pixel by pixel, 0 wrong; `tools/tour_movies.py` 205 shots of 20 movies. Every text was seen but one
  (`docs/text_unshown.tsv`: the save title, which only the BIOS card manager shows). Codex passed all 335 sheets
  (`work/qa/verdicts/`). Found and fixed: 警視庁 on the cap of portrait 3D (G35-G38), memory card messages that read wrong
  together or sat left of the original's middle (leading spaces in `script/system.json`), `!!` against the glossary, one-word last lines, a missing space before coloured words (now a lint rule).
  Chapters 6, 8, 10, 11, 12 and 15 were reviewed again: `ok`. The ending song starts at the right place on the shifted
  Track 2 (asked for 62:12:00, song at 62:12:55; the console's track list has no frames). Nobody listened to it.
- **Phase 7:** done 2026-12-29: `python -X utf8 tools/check_build.py` exit 0 (builds are repeatable).
- **Phase 7 second review fixes (2026-12-29):** both Important findings of r2 fixed. `check_build.py` checks the
  build's write log with the skill's `romdiff.py` (asm writes from armips' `-temp` listing, so doubled writes show),
  checks the four hook jumps reach their routines, and renders required pictures from the survey in
  `docs/re/graphics.md`. Both mutations are tests. Disc unchanged (sha1 35506cbf). r2's three Minors are open.
- **Phase 7 review fixes (2026-12-29):** 18 messages that share a screen are composed together (`layout.compose`;
  the three s06 pairs seen on a cold boot, the other 15 checked by the layout rule only). `tools/check.py` (pre-commit)
  now builds and checks the disc: files equal a fresh remake from the original, readback through the EXE tables, box
  gate, kana scan. Its box gate reads shots in `work/qa/marker/`: in a fresh clone run `tools/check_marker.py` once
  first. Marker save title proves slot C, episode 12. Save list takes 20 letters: chapters 18 and 34 are full.
  s27 stays `27 Sibling Bond` (21 letters).
- **Phase 7:** text, 24 redrawn pictures, staff roll and memory card title are in the build; movie subtitles and sign
  overlays are drawn at run time (`tools/moviesub.py`, docs/re/text.md §Movies). `tools/tour_movies.py`: 205 shots over
  the 20 movies with text, all taken; m16, m20, m21 sheets looked at. Mid-scene movie loading seen on m01-m03.
  Story pass re-run for the polish edits: 15 chapters `ok`; polish.md ticked (second-pass wording notes waived).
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
  All 12 tests passed.
  Phase 6 (2026-12-29): all 3,694 text entries in English (`batches.py lint`: 0 problems). Codex reviewed every batch and,
  in up to four rounds, all 15 chapters: every one is `ok` (`work/qa/story/verdicts/`). Declined on purpose: suggestions
  that made jokes about the teenagers' bodies more explicit (s15_0FBB, movies m16 and m17). 21 pictures (`tools/gfx.py`)
  and the staff roll (`tools/credits.py`, `script/credits.tsv`) are drawn in English; pairs in `work/gfx/en/`. Movie
  speech: `script/movies.tsv`. `tools/build.py` makes the English text build; `check_marker.py` builds its markers in
  `build/marker/`. On screen only two s08 dialogue lines and the s04 field were looked at; s02 exits 0 but its last
  frame is black (not looked into, may be a movie or fade).
  Phase 6 review fixes (2026-12-29): the police report says the killer cut his own throat (s04_0D73, s06_0B1E); all 21
  movies surveyed shot by shot for Japanese in the picture (`docs/re/graphics.md`, overlays in `script/movie_signs.tsv`);
  subtitles retimed to at most 15 letters a second, two lines of 40 (`tools/subtitles.py check|preview`). `tools/verify.py`
  fails while any Important review finding is open (`docs/review-findings.tsv`). Codex re-reviewed the movies and
  chapters 3 and 5 (both `ok`); its three movie findings are fixed, those three new lines were not reviewed again.
  Phase 6 second review fixes (2026-12-29): all 21 movies surveyed again on enlarged averaged frames. Every legible sign
  now has an overlay or a `Sign` subtitle (shop signs, 東京TAXI, 中央通り, 生命, garage board, neon, two graffiti);
  three more stills are redrawn (HOT RAMEN by day and night, NEW CDs), 24 pictures in all. `tools/verify.py` matches
  each label (own ID in `docs/re/graphics.md`) to its own English, accepts legible Japanese only under a ruling of
  `docs/decisions.md`, and also reads Critical findings (133 in the ledger). The magazine says "Sergeant". Subtitles
  must end within their movie (m14 fixed). Codex checked the new signs against the enlarged frames: no wrong reading,
  three wordings changed (`work/review/signs/report.md`). status.json has phase 6's original check again; run `tools/check.py` as well,
  the pre-commit hook does: both exited 0 on 2026-12-29.
- **Next:** no outstanding phase. No publishing or visibility changes. For a future revision:
  1. After any rebuild: `qa_gate.py scope work/qa/manifest.tsv` names what to tour again; then `tools/check_qa.py init`,
     `todo`, `vqa.py codex work/qa/chunks/*.txt --verdicts work/qa/verdicts --jp work/qa/tour_jp`, `tools/check_qa.py`.
     Don't run `tools/check.py` with an emulator open on `build/`: it rebuilds the disc.
  2. A text edit re-opens its chapter's story verdict: `batches.py chapters`, `qa_gate.py init`, `tools/review.py
     story`, `qa_gate.py verdict`. Chapter files don't show where a choice leads (phase 6 review, Minor 3).
- **Open questions:** normal use of EXE chapter labels unknown (measured by a forced save-list index). s19_21AB, s25_0616
  and s31_0510 appear unreachable by control flow. Movie lines marked `?` in `script/movies.tsv` need a listener.
  Staff names without a published romanization are guesses.
- **Not covered by the tours:** the BIOS card manager, and natural play from scene to scene (the tours warp and force
  texts). No save editor.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window. An unattended run can't give the window focus (same limit
  as in the sibling PS1 repos); headless pad input, which all the tools use, works.
- **Waiting on the user:** nothing.
