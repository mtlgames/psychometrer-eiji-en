# Psychometrer Eiji English translation

Unofficial English fan translation of **Psychometrer Eiji** (PlayStation, Kodansha, 1999): the source text and tools
that build the patch.

Eiji can read the memories people leave on objects. When a narcotics inspector is murdered, Detective Shima
needs Eiji's help to follow the clues into the underground streets of D-TOWN.

![Title](docs/screenshots/01-title.png) ![Eiji and Yusuke](docs/screenshots/02-dialogue.png)
![City map](docs/screenshots/03-map.png) ![Item menu](docs/screenshots/04-items.png)

**Playing the game** requires your own two-track dump of the Japanese disc. The patch zip contains an
xdelta patch and a README. Follow the [patch instructions](docs/release/README.md) in that zip.
Apply the patch to Track 1, keep Track 2 unchanged and cold boot the new cue sheet.
Loading an old emulator state can restore Japanese text or stale pointers.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue, recaps and choices | English, with Japanese honorifics and given names first |
| Menus, items, map and memory card messages | English |
| Signs, clues and title screen | English. The original Japanese game logo remains on the title screen and in the movie. |
| Name entry | No player naming screen |
| Movies | Japanese voices with English subtitles and translations of signs |
| Credits and ending song | English staff roll, original audio without lyric subtitles |

Tested in PCSX-Redux (QA fork qa-3) with the Japanese SCPH-5500 BIOS. The [playtest log](docs/bugs.md)
describes the routes tested. A few movie lines were difficult to hear and some staff name readings are
tentative. The BIOS save title was checked on a card, outside the in-game screen tour.
The tours and chapter samples do not cover every possible route or real hardware.

## Supported disc

[Redump search for SLPS-01869](http://redump.org/discs/quicksearch/slps-01869/). Both files are required.

| Psychometrer Eiji (Japan) | Bytes | CRC32 | MD5 | SHA-1 |
|---|---:|---|---|---|
| (Track 1).bin | 654,514,560 | ADEBFF71 | c783fd0e577402ae96f4c1539ce92df8 | 3d11b023145b3402d24966603fa8ffc7bde53deb |
| (Track 2).bin | 37,996,560 | AC994DB8 | 33e2a0ce9944523d0ecd7eac893a5683 | 7ada919dd1de479890245e6a001062f9d37e0686 |

Patched Track 1 for v1.0 is 657,748,560 bytes, CRC32 `62546796`.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | unittest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build from source

Use Windows x64 with Python 3.12+, Pillow, NumPy, mkpsxiso 2.30 and armips 0.11.0.
The developer QA and release checks also require the translate-retro-game skill and local QA evidence
described in [AGENTS.md](AGENTS.md).

```sh
git clone https://github.com/mtlgames/psychometrer-eiji-en
cd psychometrer-eiji-en
python -m pip install Pillow numpy
# copy your dump (SLPS-01869, .cue + two tracks) to rom/; the build refuses any other dump, see rom.sha1:
#   Psychometrer Eiji (Japan) (Track 1).bin  654514560 bytes, SHA-1 3d11b023145b3402d24966603fa8ffc7bde53deb
#   Psychometrer Eiji (Japan) (Track 2).bin  37996560 bytes, SHA-1 7ada919dd1de479890245e6a001062f9d37e0686
# Put dumpsxiso.exe and mkpsxiso.exe in tools/mkpsxiso/mkpsxiso-2.30-win64/
# Put armips.exe in tools/armips/
python -X utf8 tools/build.py --identity               # compare both rebuilt tracks with the dump
python -X utf8 tools/build.py                          # -> build/psychometrer_en.bin + .cue + Track 2
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Kodansha's and is included only so
the translation can be checked against it. Psychometrer Eiji is (c) Kodansha; this project is not affiliated with them.
Do not share patched ROMs.

English patch by mtlgames, with extensive AI assistance including OpenAI Codex for translation, review,
engineering and testing. See [font credits and licences](docs/fonts.md). Corrections are welcome.
