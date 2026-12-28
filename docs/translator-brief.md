# Translator brief - Psychometrer Eiji (PlayStation, 1999)

You translate part of the Japanese script of Psychometrer Eiji into English for a fan patch: a detective adventure from
the 1990s manga. Eiji, a rough high-school student who reads memories from objects, and criminal profiler Ryoko Shima
hunt a killer through Tokyo. Street comedy, police banter, then real grief and menace.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; no subagents. Read files over ~4 KB in parts (Read with offset/limit): a whole read
may come back cut.

## Read first
1. `docs/style-reference.md` - character voices and approved pairs. Match them.
2. `glossary.md` - rulings and binding names and terms, all of it.
3. `docs/synopsis.md` - "Who is who", "Places, organisations, terms", the chapters your batches come from, "Puzzles and
   wordplay" and "Hard lines" (search both for your scenario number: they hold agreed solutions for many ids).
   Don't give a reveal away early (Arikawa and Araki are above suspicion before s19).
4. `work/recon/story/sNN*.txt` for your scenario when you need the flow: it shows labels, jumps and which choice leads
   where. Batch lines are in file order, which is mostly story order, but branches sit one after another.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. The speaker comes from the portrait shown (sometimes it is an object
comment or an "item found" line under that portrait). `{br}` is a Japanese line break: ignore its position.
`(choice)` rows are menu options that answer the line before them.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`.
- Write flowing text. The build wraps it to 28 letters x 3 lines and opens a second page when it must: never break
  lines to make them fit. Use `{br}` only for real list layout and `{page}` only for a dramatic pause.
- Length: one box is about 75 letters. Aim to stay inside one box; go to a second only when the Japanese box is
  packed and cutting would lose content. Never pad.
- Copy every `{color:NN}` and `{speed:NN}` in order, around the same words: `the {color:02}Mobius Ring{color:00}.`
  Colour marks the keyword a player needs, so keep it on that keyword.
- Choices: at most 32 letters, short and parallel ("Ask about KOK", "Show the photo", "That's all").

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK.
Preview one line: `python -X utf8 tools/layout.py "text"`; one line against its rules:
`python -X utf8 tools/batches.py fit "text" --id s02_0F90`.
A glossary complaint can be wrong when the English says the thing another way: then reword so the term appears once.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands.
- Keep the speaker audible, per the voice table. A line any speaker could have said is a mistake.
- Japanese drops subjects: work out who does what from the scene, not from the single line.
- Honorifics stay on names (Eiji-kun, Shima-san). Given name first.
- 「」 -> "...", 『』 -> '...', …… -> ..., ！？ -> !?, （） -> (thought).
- The same Japanese line gets the same English everywhere (object comments, clerks' answers, menus). Search
  `script/*.json` and earlier `work/tl/*.out.tsv` with grep for the Japanese before you translate a repeated comment.
- Clues must survive exactly: colours, numbers, left and right, times, who said what.

## Consistency
Never edit `glossary.md` or `tools/`. For a recurring name or term not listed, pick a form, use it consistently, report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
