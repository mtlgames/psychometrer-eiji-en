# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/letters.py` | Drawn for this project, phase 5 | MIT, same as repo | yes | Dialogue, choices, menus | Five ink columns, nine rows to baseline and two descenders. Packed as one 64-byte mask per printable ASCII character. |
