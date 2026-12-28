# Graphics text survey

All art found is plain TIM (no compression): `python -X utf8 tools/timdump.py work/recon/tree/DATA.DAT
work/recon/tim` gives 350 distinct images, labelled with DATA.DAT offsets. No TIMs in the EXE. All 15 sheets were
looked at. Movies (XA.DAT) were not.

## Japanese: redraw (D5)
| DATA.DAT offset | What |
|---|---|
| 0x1FC8370 | Location names: エイジ自宅, 志摩自宅, 警視庁, 渋谷センター街, 海林寺高校, D-TOWN入口, D-TOWNマンホール |
| 0x1F551C0 | Title screen: Japanese logo (keep, no official English logo, D5) and two copyright lines |
| 0x1846000 | Magazine page: 市民を救うため壮絶な殉職 / エリート婦人警官の悲劇 |
| 0x1A29800 | Handwritten note: 大大秘密をゲット！このテープをPALで見るべし！ |
| 0x1A74000 | Elevator notice: 故障中 / このエレベーターは使用できません / 管理者 |
| 0x19E4800 | Door plate: 証拠品保管室 |
| 0x19F4000 | Police posters (traffic safety week) |

## Japanese: scenery signs (small; redraw where legible on screen)
| DATA.DAT offset | What |
|---|---|
| 0x3C6BC4, 0x4331F0, 0x442970, 0x481C54 | Restaurant 広東海鮮酒家 龍苑 沙弥月 |
| 0x2CB1AC | Alley shop signs (肉店 ...), police cars 警視庁 |
| 0x55AE14, 0x579B30, 0x588DCC | TV station board (新宿テレビ?) |
| 0xA4F6C8, 0xA5E9AC | ホース格納箱 |
| 0x18EC800, 0x1A5A000 | Street shop signs |
| 0x18BE000, 0x1949800 | School gate plate |
| 0x1968800 | Shopfront sign |
| 0x16C1800 | Phone keypad labels |
| 0x822A34, 0x832604 | Whiteboard and chart |
| 0x1A38800, 0x35A934, 0x369CEC | Box label, shop boards |

Redrawn by `tools/gfx.py` (21 images, pairs in `work/gfx/en/`; 0x1D5D7E8 is a second copy of the phone).
Kept, zoomed to 5-7x and unreadable in the original (brush strokes, characters 4 px high): street signs 0x18EC800,
0x1A5A000; whiteboards 0x822A34, 0x832604; box label 0x1A38800; notices on the shop stand 0x35A934, 0x369CEC.
Kept, already Latin letters: shopfront 0x1968800.

## Staff roll (not a TIM, missed by the first survey)
DATA.DAT 0x2000800, 0x60000 bytes (group 6 chunk 5): one picture 256 x 12288, 1 bit per pixel, low bit first, no
header. 272 printed lines, one every 54 rows or closer. `tools/credits.py` draws `script/credits.tsv` over it
(`patch(data)`; sheets `work/gfx/en/credits_N.png`). Readings of staff names without a published romanization are guesses.

## Movies (XA.DAT)
Japanese inside the pictures, all scenery: door name plates (m16), "no entry" sign (m11), police HQ floor list (m20),
the title logo (m21, kept per D5). Speech is subtitled: `script/movies.tsv`.

## Already English (no work)
Menu labels 0x1FE78D8 (keeps the original typos "Vibrasion", "Illustrastons", "Massages"), GAME OVER 0x1ED3058,
LOADING 0x1ED40C0, VIBRATION ON/OFF 0x1EF8A78, START/LOAD 0x1F54DC0, item icons 0x1FEFED8, mall signs.
