# Visual-QA reviewer brief - Psychometrer Eiji (PlayStation)

You review contact sheets from the English build's QA tour and give each one a verdict. Read-only on everything except
your verdicts: no edits to the repo, no git, no subagents.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it;
- garbage tiles, wrong or missing letters, a strike or stray pixels across letters;
- a word split in the middle, or a last line of one short word that would have fitted on the line above;
- an empty box where text belongs;
- a cursor or icon covering a letter; two choices joined on one line or under one cursor; text left over from the
  screen before; a credits or list line cut at a page edge; Japanese pixels left beside English;
- a spelling mistake, or a name that differs from the glossary;
- a picture whose English is unreadable, badly placed or clearly pasted over other artwork.

A defect that repeats across tiles or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or
"nit" is never a reason for `ok`.

The kinds of sheet (the id says which):
- `sNN/text_NN`: dialogue boxes at 2x, one page per tile, in script order, label = page number and text id. A viewer
  draws them one after another over whatever room was loaded. So the background and the order of speakers mean
  nothing, and a tile may be one page of a message that goes on in the next tile.
- `sNN/choice_NN`: whole screens with a choice list. The first option is always the highlighted one.
- `menus/*`: title, save, load and item screens. The viewer forces every card message, chapter title and item into them
  (labels, messages, items: only that part of the screen), always with the same portrait and time. "?" items and the
  chapter title that is only "14" are the original's.
- `movies/*`: movie frames with subtitles. Small overlays put English on signs in the picture.
- `pictures/*`: redrawn artwork on its real screen; the city map (its photo opens a moment after the name). `credits_*`:
  the staff roll while it scrolls, so lines fade in and out at the top and bottom edge.

Standing non-bugs, `ok`:
- the page arrow in the corner of the box at any phase of its spin;
- a page that ends in the middle of a sentence and goes on in the next tile (long sentences need two boxes);
- options left-aligned in their list, two of the game's letters making up one cell: a blank up to half a cell wide;
- colloquial spelling: gonna, wanna, gotta, 'em, goin', somethin', ya, kinda, lemme, and stretched words;
- green or red words: the game marks clues that way;
- the logo サイコメトラーEIJI on the title screen and in the opening movie stays Japanese (owner's ruling), and brush
  strokes on far-off signs that no one can read stay as they are;
- the original's own English and its typos in artwork (Vibrasion, Illustrastons, Massages);
- movies: a sign whose English is in the subtitle ("Sign: Chuo Avenue") keeps its Japanese letters in the picture; the
  narrow sign "Dai / fuku" takes two lines; the flat plates behind the text of the m20 file cards (a quarter second
  each);
- s19_21AB, s25_0616 and s31_0510: leftovers of the developers the game never shows;
- "On Dimand": the company spelled itself that way;
- Ayaka says "big brother", Emi "big bro";
- card messages: the original starts each at its own hand-picked place, only roughly centred; ours keep its middle to
  within a letter. Messages of two or three lines are left-aligned in both;
- movies: the second sentence of a subtitle takes its own line when both together pass 40 letters ("...Kiddin'!"); the
  green sign and the lower signs in m05 are brush strokes that match no letters, checked on enlarged frames;
- lettering in artwork that is just as small and unreadable in the original;
- anything the same in the original's half of a pair.

## Verdicts
One line per id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
