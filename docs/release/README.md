# Psychometrer Eiji English patch v{VERSION}

Unofficial fan translation for the Japanese PlayStation game (SLPS-01869).
Use your own disc dump. Please share only the patch. Do not distribute game images or pre-patched copies.

## Check your disc

Use the two-track BIN/CUE edition of [Psychometrer Eiji (Japan)](http://redump.org/discs/quicksearch/slps-01869/).
Keep the original files in a safe place.

| File | Size and checksums |
|---|---|
| Psychometrer Eiji (Japan) (Track 1).bin | {BASE}, MD5 c783fd0e577402ae96f4c1539ce92df8 |
| Psychometrer Eiji (Japan) (Track 2).bin | 37,996,560 bytes, CRC32 AC994DB8, SHA-1 7ada919dd1de479890245e6a001062f9d37e0686, MD5 33e2a0ce9944523d0ecd7eac893a5683 |
| English Track 1 | {PATCHED} |

## Apply the patch

1. Make a new folder. Copy both original BINs and the original CUE into it. Extract this zip there.
2. In an xdelta3 patcher, choose the original Track 1 BIN as the source and
   `Psychometrer_Eiji_EN_v{VERSION}.xdelta` as the patch. Save the result as `psychometrer_en.bin`.
   If using [xdelta3](https://github.com/jmacd/xdelta-gpl/releases) on the command line, run

   ```sh
   xdelta3 -d -B 654514560 -s "Psychometrer Eiji (Japan) (Track 1).bin" "Psychometrer_Eiji_EN_v{VERSION}.xdelta" psychometrer_en.bin
   ```

3. Rename the **copy** of the cue sheet to `psychometrer_en.cue`. Open it in a plain text editor.
   Change only the first FILE line to `FILE "psychometrer_en.bin" BINARY`. Leave the Track 2 audio
   file and both of its index times unchanged. The finished cue sheet should read

   ```text
   FILE "psychometrer_en.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   FILE "Psychometrer Eiji (Japan) (Track 2).bin" BINARY
     TRACK 02 AUDIO
       INDEX 00 00:00:00
       INDEX 01 00:02:00
   ```

4. Cold boot **psychometrer_en.cue** in your emulator. Opening the BIN alone can leave the ending without
   music. Disable automatic savestate loading. Old states can bring back Japanese text or cause crashes.
   Circle confirms and advances dialogue. Triangle opens the item menu in the field.

## Translation status

| Part | Status |
|---|---|
| Story, choices and recaps | English, with Japanese honorifics and given names first |
| Items, map, menus and save messages | English |
| Clues, signs and title screen | English. The original Japanese game logo remains on the title screen and in the movie. |
| Name entry | No player naming screen |
| Movies | Japanese voices with English subtitles and sign translations |
| Credits and ending song | English staff roll, original audio without lyric subtitles |

## Testing and known limitations

Tested in PCSX-Redux (QA fork qa-3) with the Japanese SCPH-5500 BIOS. Testing covered the script,
menus, movies and selected routes in each chapter. Other routes and real hardware may behave differently.
The BIOS save title was checked on a written card. A few movie lines were hard to hear and some staff
name readings are tentative. [Report issues](https://github.com/mtlgames/psychometrer-eiji-en/issues)
with the scene, emulator, a screenshot and a save if possible.

## Credits

Original game © Kodansha. Unofficial English patch by mtlgames, with extensive AI assistance including
OpenAI Codex for translation, engineering, review and testing. The dialogue font was drawn for this project.
Sign and credit art uses Liberation, Patrick Hand, Kaushan Script and Tiny5.
[Font credits and licences](https://github.com/mtlgames/psychometrer-eiji-en/blob/main/docs/fonts.md).
