# Graphics text survey

All art found is plain TIM (no compression): `python -X utf8 tools/timdump.py work/recon/tree/DATA.DAT
work/recon/tim` gives 350 distinct images, labelled with DATA.DAT offsets. No TIMs in the EXE. All 15 sheets were
looked at. timdump.py skips the 36 portrait sheets that open the group 4 chunks (their image length field is wrong);
`tools/portraits.py` draws those: only portrait 3D has lettering (G35-G38, found in phase 8). Movies (XA.DAT): every shot of all 21 was looked at twice in phase 6, small signs as the enlarged average
of many frames (that is how the garage board and the graffiti became readable).

`tools/verify.py` checks the two tables here. One row per label, each with its own ID. Last column:
- `redrawn`: the image is in tools/gfx.py.
- `overlay` / `subtitle`: rows of script/movie_signs.tsv, or `Sign` rows of script/movies.tsv, whose `jp` has exactly
  this label. Overlays must cover all the frames listed; a subtitle must start within them.
- `kept: D<n>`: legible Japanese that ruling of docs/decisions.md allows. Its asset and row ID must be in `KEPT` in `tools/verify.py`.
- `unreadable: why` / `Latin: why`: no legible Japanese, so the label describes it in English.

## Images (DATA.DAT)
| ID | Where | Label | English |
|---|---|---|---|
| G01 | 0x1FC8370 | Location names: エイジ自宅, 志摩自宅, 警視庁, 渋谷センター街, 海林寺高校, D-TOWN入口, D-TOWNマンホール | redrawn |
| G02 | 0x1F551C0 | Title screen: two copyright lines | redrawn |
| G03 | 0x1F551C0 | Logo サイコメトラーEIJI on the title screen, no official English one | kept: D5 |
| G04 | 0x1846000 | Magazine page: 市民を救うため壮絶な殉職 / エリート婦人警官の悲劇 | redrawn |
| G05 | 0x1A29800 | Handwritten note: 大大秘密をゲット！このテープをPALで見るべし！ | redrawn |
| G06 | 0x1A74000 | Elevator notice: 故障中 / このエレベーターは使用できません / 管理者 | redrawn |
| G07 | 0x19E4800 | Door plate: 証拠品保管室 | redrawn |
| G08 | 0x19F4000 | Police posters (traffic safety week) | redrawn |
| G09 | 0x3C6BC4 | Restaurant 広東海鮮酒家 龍苑 沙弥月 | redrawn |
| G10 | 0x4331F0 | Restaurant, as above | redrawn |
| G11 | 0x442970 | Restaurant, as above | redrawn |
| G12 | 0x481C54 | Restaurant, as above | redrawn |
| G13 | 0x2CB1AC | Alley shop signs (肉店 ...), police cars 警視庁 | redrawn |
| G14 | 0x55AE14 | TV station board (新宿テレビ?) | redrawn |
| G15 | 0x579B30 | TV station board, as above | redrawn |
| G16 | 0x588DCC | TV station board, as above | redrawn |
| G17 | 0xA4F6C8 | ホース格納箱 | redrawn |
| G18 | 0xA5E9AC | ホース格納箱 | redrawn |
| G19 | 0x18BE000 | School gate plate | redrawn |
| G20 | 0x1949800 | School gate plate at night | redrawn |
| G21 | 0x16C1800 | Phone keypad labels | redrawn |
| G22 | 0x1D5D7E8 | Second copy of the phone | redrawn |
| G23 | 0x18EC800 | Street, light blue sign: ホットラーメン (first letter smudged) | redrawn |
| G24 | 0x1A5A000 | The same sign at night | redrawn |
| G25 | 0x18EC800 | The street's other shop signs | unreadable: brush strokes, no letter certain at 8-10x |
| G26 | 0x1A5A000 | The street's other shop signs at night | unreadable: brush strokes, no letter certain at 8x |
| G27 | 0x369CEC | Heading of the CD shop's stand: 新着CD情報 | redrawn |
| G28 | 0x369CEC | Small print under that heading | unreadable: lines 2 px high |
| G29 | 0x35A934 | The same stand from afar | unreadable: heading 2 px high |
| G30 | 0x822A34 | Whiteboard | unreadable: characters 4 px high |
| G31 | 0x832604 | Whiteboard and chart | unreadable: characters 4 px high |
| G32 | 0x1A38800 | Medicine box label | unreadable: only 21 and Latin-looking strokes at 12x |
| G34 | 0x16C1800 | The phone's other button labels | unreadable: characters 4-5 px high, blurred, none certain at 20x |
| G35 | 0x1AC5800 | Portrait 3D, the forensic officer's cap: 警視庁 (portrait sheet of s02, cell 14) | redrawn |
| G36 | 0x1AE9800 | The same cap (s04, cell 18) | redrawn |
| G37 | 0x1B95000 | The same cap (s13, cell 17) | redrawn |
| G38 | 0x1C08000 | The same cap (s19, cell 16) | redrawn |
| G33 | 0x1968800 | Shopfront sign | Latin: cut off, no Japanese on it |

## Movies (XA.DAT)
320 x 176, 15 frames a second. `mNN` numbers are `tools/movies.py`'s; frames count from 0. Speech is subtitled in
`script/movies.tsv`. `python -X utf8 tools/subtitles.py preview` draws the overlays over their frames.

| ID | Where | Label | English |
|---|---|---|---|
| M01 | m03 0-10 | 渋谷警備隊 | subtitle |
| M02 | m03 150-165 | The same shutter from close by | unreadable: only the feet of two letters in the picture, then TOK in Latin |
| M03 | m04 28-82 | Shutter behind Eiji and Ishiguro | unreadable: heads hide all but parts of letters |
| M04 | m04 90-95 | 極悪 | overlay |
| M05 | m04 108-112 | 警視庁 | subtitle |
| M06 | m04 133-287 | Tag sprayed across the drinks machines, then GET in Latin | unreadable: the start is hidden, only the last letter is clear |
| M07 | m05 11-25 | ハチロー | overlay |
| M08 | m05 26-74 | 大福 | overlay |
| M09 | m05 26-74 | Lower half of that sign, small signs under it, green sign on the right | unreadable: brush strokes that match no letters |
| M10 | m05 152-261 | ハチロー | overlay |
| M11 | m05 262-314 | Sign on the right: GAME, KARAOKE | Latin: the last panel is behind Emi's hair |
| M12 | m06 637-673 | 頭上高2M | subtitle |
| M13 | m11 1575-1596 | 立入禁止 | overlay |
| M14 | m16 0-14 | 石黒 綾香 | overlay |
| M15 | m16 0-14 | 明日真 恵美 | overlay |
| M16 | m18 759-860 | 東京TAXI | overlay |
| M17 | m19 347-467 | 中央通り | subtitle |
| M18 | m19 347-467 | 生命 | subtitle |
| M19 | m20 240-256 | 警視庁 | overlay |
| M20 | m20 240-256 | 在籍者一覧 | overlay |
| M21 | m20 240-256 | この名簿は国家公安委員会によって管理されています。 | overlay |
| M22 | m20 257-271 | 刑事部 | overlay |
| M23 | m20 257-271 | 刑事総務課 | overlay |
| M24 | m20 257-271 | 捜査第一課 | overlay |
| M25 | m20 257-271 | 捜査第二課 | overlay |
| M26 | m20 257-271 | 捜査第三課 | overlay |
| M27 | m20 257-271 | 捜査第四課 | overlay |
| M28 | m20 257-271 | 捜査共助課 | overlay |
| M29 | m20 272-316 | 経歴データ | overlay |
| M30 | m20 272-316 | 現状データ | overlay |
| M31 | m20 272-279 | 荒木 和也 | overlay |
| M32 | m20 280-283 | 石井 聡 | overlay |
| M33 | m20 284-287 | 熊井 啓一 | overlay |
| M34 | m20 288-291 | 鈴木 正閏 | overlay |
| M35 | m20 292-295 | 塚本 晋 | overlay |
| M36 | m20 296-299 | 遠藤 道郎 | overlay |
| M37 | m20 300-303 | 町田 康司 | overlay |
| M38 | m20 304-307 | 市川 実和 | overlay |
| M39 | m20 308-311 | 佐伯 日向 | overlay |
| M40 | m20 312-316 | 志摩 亮子 | overlay |
| M41 | m21 211-221 | Logo サイコメトラーEIJI | kept: D5 |
| M42 | m21 247-262 | Logo サイコメトラーEIJI | kept: D5 |
| M43 | m21 291-307 | Logo サイコメトラーEIJI | kept: D5 |
| M44 | m21 939-975 | パブ | subtitle |
| M45 | m21 939-975 | 乱パ | subtitle |
| M46 | m21 939-975 | Small signs down the street, neon behind the ear on the left | unreadable: under 10 px, blurred by the glare |
| M47 | m21 976-1023 | Signs cut off by the top edge, stand with JEAL | unreadable: feet of letters only |
| M48 | m21 1024-1057 | スナック | subtitle |
| M49 | m21 1024-1057 | チャイナパ | subtitle |
| M50 | m21 1024-1057 | 大サービス | subtitle |
| M51 | m21 1169-1178 | The drinks machines of m04 again | unreadable: same tag, start hidden |
| M52 | m21 1197-1213 | ハチロー | overlay |
| M53 | m01 90-612 | Torn posters in the tunnel | Latin: GORO, EPN and scraps, no Japanese letter |

Details: 渋谷警備隊 and 極悪 are spray paint. ハチロー has the foot of one more letter above it. 生命 is the end of an
insurer's name on a roof, the rest is behind Shima. 乱パ (after a heart) and チャイナパ go on behind people; both read as
pubs. M04 is on the pillar for half a second while Eiji speaks, so it can't be a subtitle.

The names in m20 have no furigana; seven nod to film directors and other real people, so the readings are guesses
(正閏 Seijun after Seijun Suzuki).

## Staff roll (not a TIM, missed by the first survey)
DATA.DAT 0x2000800, 0x60000 bytes (group 6 chunk 5): one picture 256 x 12288, 1 bit per pixel, low bit first, no
header. 272 printed lines, one every 54 rows or closer. `tools/credits.py` draws `script/credits.tsv` over it
(`patch(data)`; sheets `work/gfx/en/credits_N.png`). Readings of staff names without a published romanization are guesses.

## Already English (no work)
Menu labels 0x1FE78D8 (keeps the original typos "Vibrasion", "Illustrastons", "Massages"), GAME OVER 0x1ED3058,
LOADING 0x1ED40C0, VIBRATION ON/OFF 0x1EF8A78, START/LOAD 0x1F54DC0, item icons 0x1FEFED8, mall signs.
