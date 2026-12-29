# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 come from the owner's standing answers for harness runs.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-29 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-29 | Romanization source for names | official art, earlier patch, Hepburn | Official English where it exists, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-29 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-29 | Abbreviations | engine work first (default), abbreviate | Skill default: engine work first, abbreviate only as a flagged last resort |
| D5 | 2026-12-29 | Graphics text left in Japanese | none (default), list | Translate all (titles, menus, banners, cards). Keep the original Japanese logo only if it has no official English version |
| D6 | 2026-12-29 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking |
| D7 | 2026-12-29 | Existing saves or savestates | - | None provided: build the debug tool |
| D8 | 2026-12-29 | Review agent | claude, codex, opencode, antigravity | `codex` |
| D9 | 2026-12-29 | Publishing | - | Never `gh release create`, never change the repo's visibility. The run ends at a built and verified release zip (replaced by D10) |
| D10 | 2026-12-29 | Publish 1.0 | - | The user asked to publish: repo public under `mtlgames`, GitHub release v1.0, then `clean.py` |
