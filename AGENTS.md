# Psychometrer Eiji (PlayStation, SLPS-01869) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: its SKILL.md); `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)
- Setup:    `python -X utf8 tools/check_setup.py` (doctor + smoke on the original disc)
- Build:    `python -X utf8 tools/build.py` -> build/psychometrer_en.bin + .cue + Track 2. Checks rom.sha1 first. Add `--identity` to compare both tracks without touching build/.
- Check:    `python -X utf8 tools/check.py` (tests + lint + `tools/verify.py`: open review findings, subtitles, picture survey; the pre-commit hook runs this)
- Gate:     `python -X utf8 tools/check_build.py` (check, polish ticked, build, no write outside allowed ranges).
- Tours (QA, on the built disc; sheets in `work/qa/tour/`): `python -X utf8 tools/tour.py [s01 ..]` every script page, compared pixel by pixel (about 10 min for all); `tools/tour_screens.py [job ..]` menus, map, redrawn pictures, credits (`--jp`: the original, for the reviewers' pairs); `tools/tour_movies.py [1 2 ..]` every subtitle and overlay.
- QA gate:  `python -X utf8 tools/check_qa.py` (every text seen, every sheet passed on this build; `init` after a tour, `todo` for the reviewers' chunks).
- Smoke:    `python -X utf8 tools/skill.py emu.py build/psychometrer_en.cue --out work/qa/smoke --frames 2600 --smoke` (until a build exists, use the original: `"rom/Psychometrer Eiji (Japan).cue"`)
- Warp:     `tools/debug/warp.lua` (needs `emu.py --debugger --var "SCENE='s10'"`; `VIEW='0x2726'` = string viewer, ids from `tools/strings.py`) + `scenes.tsv`; `python -X utf8 tools/check_debug.py` regenerates all states (never ask the user to play to a scene)
- Release:  `python -X utf8 tools/release.py --version 1.0` (xdelta vs Track 1, local zip only). Playtest starts in `tools/debug/playtest.py`.
- Text:     `tools/batches.py` (check, fix, lint, chapters), `tools/dups.py`, `tools/review.py batch|story FILES` (codex, 4 at a time). Art: `tools/gfx.py` (signs), `tools/credits.py` (staff roll).
- Clean:    `python -X utf8 tools/skill.py clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original disc: `rom/Psychometrer Eiji (Japan).cue` + `(Track 1).bin` (MODE2/2352 data) + `(Track 2).bin` (CD audio, the ending song); gitignored. SHA-1 of both tracks in `rom.sha1`, checked by `tools/check_rom.py`. Spaces and parentheses: double-quote the names in shells.
- Tools (gitignored, this repo's own copies from the skill's `fetch_emu.py <name>`; version and URL in each `SOURCE.txt`): `tools/pcsx/` PCSX-Redux QA fork qa-3 (https://github.com/mtlgames/pcsx-redux/releases/tag/qa-3), BIOS `tools/bios/scph5500.bin` (`psx-bios`), `tools/mkpsxiso/` v2.30, `tools/armips/` v0.11.0, `tools/xdelta3/` v3.1.0.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`. Skill quirks met here: `docs/skill-gotchas.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens. Independent reviews: `review_agent.py` with the agent in D8.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Emulator slots are shared with other projects on this machine (`emu.py` queues for one): don't raise `EMU_SLOTS`; run independent jobs in parallel through `pool.py`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
