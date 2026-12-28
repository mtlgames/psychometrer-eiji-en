# Psychometrer Eiji English translation

Unofficial English fan translation of **Psychometrer Eiji** (PlayStation, Kodansha, 1999): the source text and tools
that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| <Dialogue / story> | <Translated> |
| <Menus, items, skills, system messages> | <Translated> |
| <Title screen, logos, graphics with text> | <Translated / Left in Japanese> |
| <Name entry> | <Translated / Japanese kana only> |
| <Songs, voiced lines, credits roll> | <Left in Japanese> |

Known issues: <none known / see [Issues](../../issues)>.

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

## Build your own patched ROM

Needs Python 3.12+, the Windows x64 mkpsxiso 2.30 tools and your own dump of the Japanese game.
The current build reproduces the Japanese disc. English insertion comes later.

```sh
git clone https://github.com/mtlgames/psychometrer-eiji-en
cd psychometrer-eiji-en
# copy your dump (SLPS-01869, .cue + two tracks) to rom/; the build refuses any other dump, see rom.sha1:
#   Psychometrer Eiji (Japan) (Track 1).bin  654514560 bytes, SHA-1 3d11b023145b3402d24966603fa8ffc7bde53deb
#   Psychometrer Eiji (Japan) (Track 2).bin  37996560 bytes, SHA-1 7ada919dd1de479890245e6a001062f9d37e0686
# Put dumpsxiso.exe and mkpsxiso.exe in tools/mkpsxiso/mkpsxiso-2.30-win64/
python -X utf8 tools/build.py --identity               # compare both rebuilt tracks with the dump
python -X utf8 tools/build.py                          # -> build/psychometrer_en.bin + .cue + Track 2
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Kodansha's and is included only so
the translation can be checked against it. Psychometrer Eiji is (c) Kodansha; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
