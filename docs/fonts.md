# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/letters.py` | Drawn for this project, phase 5 | MIT, same as repo | yes | Dialogue, choices, menus | Five ink columns, nine rows to baseline and two descenders. Packed as one 64-byte mask per printable ASCII character. |
| `fonts/LiberationSans-Bold.ttf`, `fonts/LiberationSerif-Bold.ttf` | Project page https://github.com/liberationfonts/liberation-fonts, 2.1.5 | SIL OFL 1.1 (`fonts/LICENSE-Liberation.txt`) | yes | Redrawn signs (`tools/gfx.py`) | None; drawn into the pictures |
| `fonts/LiberationSansNarrow-Bold.ttf` | Project page https://github.com/liberationfonts/liberation-sans-narrow, 1.07.5 | Liberation Fonts licence, GPLv2 with font exception (`fonts/LICENSE-LiberationNarrow.txt`) | yes, as pixels in pictures | Map labels, signs, staff roll | None |
| `fonts/PatrickHand-Regular.ttf` | Project page https://fonts.google.com/specimen/Patrick+Hand, 1.003 | SIL OFL 1.1 (`fonts/PatrickHand-OFL.txt`) | yes | Handwritten note | None |
| `fonts/KaushanScript-Regular.ttf` | Project page https://fonts.google.com/specimen/Kaushan+Script, 1.002 | SIL OFL 1.1 (`fonts/OFL-KaushanScript.txt`) | yes | Restaurant sign | None |
| `fonts/Tiny5.ttf` | Project page https://fonts.google.com/specimen/Tiny5, 2.007 | SIL OFL 1.1 (`fonts/Tiny5-OFL.txt`) | yes | Magazine body text | None |
