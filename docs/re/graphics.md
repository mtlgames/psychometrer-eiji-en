# Graphics text survey

All art found is plain TIM (no compression): `python -X utf8 tools/timdump.py work/recon/tree/DATA.DAT
work/recon/tim` gives 350 distinct images, labelled with DATA.DAT offsets. No TIMs in the EXE. All 15 sheets were
looked at. Movies (XA.DAT): every shot of all 21 was looked at in phase 6.

`tools/verify.py` reads the tables here. Last column: `redrawn` (tools/gfx.py), `overlay` (script/movie_signs.tsv),
`subtitle` (a `Sign` row in script/movies.tsv) or `kept: reason`.

## Images (DATA.DAT)
| Where | Japanese | English |
|---|---|---|
| 0x1FC8370 | Location names: エイジ自宅, 志摩自宅, 警視庁, 渋谷センター街, 海林寺高校, D-TOWN入口, D-TOWNマンホール | redrawn |
| 0x1F551C0 | Title screen: two copyright lines, and the logo (kept, no official English logo, D5) | redrawn |
| 0x1846000 | Magazine page: 市民を救うため壮絶な殉職 / エリート婦人警官の悲劇 | redrawn |
| 0x1A29800 | Handwritten note: 大大秘密をゲット！このテープをPALで見るべし！ | redrawn |
| 0x1A74000 | Elevator notice: 故障中 / このエレベーターは使用できません / 管理者 | redrawn |
| 0x19E4800 | Door plate: 証拠品保管室 | redrawn |
| 0x19F4000 | Police posters (traffic safety week) | redrawn |
| 0x3C6BC4 | Restaurant 広東海鮮酒家 龍苑 沙弥月 | redrawn |
| 0x4331F0 | Restaurant, as above | redrawn |
| 0x442970 | Restaurant, as above | redrawn |
| 0x481C54 | Restaurant, as above | redrawn |
| 0x2CB1AC | Alley shop signs (肉店 ...), police cars 警視庁 | redrawn |
| 0x55AE14 | TV station board (新宿テレビ?) | redrawn |
| 0x579B30 | TV station board, as above | redrawn |
| 0x588DCC | TV station board, as above | redrawn |
| 0xA4F6C8 | ホース格納箱 | redrawn |
| 0xA5E9AC | ホース格納箱 | redrawn |
| 0x18BE000 | School gate plate | redrawn |
| 0x1949800 | School gate plate at night | redrawn |
| 0x16C1800 | Phone keypad labels | redrawn |
| 0x1D5D7E8 | Second copy of the phone | redrawn |
| 0x18EC800 | Street shop signs | kept: unreadable at 5-7x, brush strokes |
| 0x1A5A000 | Street shop signs | kept: unreadable at 5-7x, brush strokes |
| 0x822A34 | Whiteboard | kept: unreadable at 5-7x, characters 4 px high |
| 0x832604 | Whiteboard and chart | kept: unreadable at 5-7x, characters 4 px high |
| 0x1A38800 | Box label | kept: unreadable at 5-7x |
| 0x35A934 | Notice on the shop stand | kept: unreadable at 5-7x |
| 0x369CEC | Notice on the shop stand | kept: unreadable at 5-7x |
| 0x1968800 | Shopfront sign | kept: already Latin letters |

## Movies (XA.DAT)
320 x 176, 15 frames a second. `mNN` numbers are `tools/movies.py`'s; frames count from 0. Speech is subtitled in
`script/movies.tsv`. `python -X utf8 tools/subtitles.py preview` draws the overlays over their frames.

| Where | Japanese | English |
|---|---|---|
| m04 108-112 | Ishiguro's police badge, 警視庁, zooming for a third of a second | subtitle |
| m11 1575-1596 | Sign on the roped-off door: 立入禁止 | overlay |
| m16 0-14 | Hospital room plate: 明日真 恵美, 石黒 綾香 | overlay |
| m20 240-256 | Sawaki logs in to the police personnel directory: 警視庁 在籍者一覧, and a footer | overlay |
| m20 257-271 | 刑事部 and its six divisions | overlay |
| m20 272-316 | Ten officers' records, Araki first and Shima last: name, 経歴データ, 現状データ. "File Deleted" after them is English | overlay |
| m21 14.3 s, 16.7 s, 19.7 s | Title logo | kept: no official English logo (D5) |
| m03, m04, m21 vending machines | Spray-painted characters on shutters and machines | kept: graffiti, scenery |
| m05, m21 street | Shop signs (ハチロー, 大福, スナック ...) behind the characters | kept: scenery, no story content |
| m06 41-45 s | Board over the garage exit | kept: unreadable, characters 5 px high |
| m18 51 s | Taxi roof lamp, 東京 TAXI | kept: scenery, legible from TAXI |
| m19 23-31 s | Street sign 中央通り and an insurer's name on a roof | kept: scenery, no story content |

The names in m20 have no furigana; seven nod to film directors and other real people, so the readings are guesses
(正閏 Seijun after Seijun Suzuki).

## Staff roll (not a TIM, missed by the first survey)
DATA.DAT 0x2000800, 0x60000 bytes (group 6 chunk 5): one picture 256 x 12288, 1 bit per pixel, low bit first, no
header. 272 printed lines, one every 54 rows or closer. `tools/credits.py` draws `script/credits.tsv` over it
(`patch(data)`; sheets `work/gfx/en/credits_N.png`). Readings of staff names without a published romanization are guesses.

## Already English (no work)
Menu labels 0x1FE78D8 (keeps the original typos "Vibrasion", "Illustrastons", "Massages"), GAME OVER 0x1ED3058,
LOADING 0x1ED40C0, VIBRATION ON/OFF 0x1EF8A78, START/LOAD 0x1F54DC0, item icons 0x1FEFED8, mall signs.
