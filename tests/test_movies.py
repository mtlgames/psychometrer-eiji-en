"""The subtitle and overlay rules catch what the phase 6 review found; the shipped files are checked by tools/verify.py."""
import unittest

import tests.test_extract  # noqa: F401  puts tools/ on the path
import subtitles
import verify
from disc import ROOT


def cue(start, end, en, **more):
    return {"movie": "m01", "start": start, "end": end, "speaker": "Eiji", "sure": "", "jp": "え", "en": en} | more


def sign(first, last, **more):
    return {"movie": "m20", "first": first, "last": last, "x0": "10", "y0": "10", "x1": "90", "y1": "40", "size": "12",
            "align": "left", "paper": "ffffff", "ink": "000000", "jp": "え", "en": "Oh"} | more


class Movies(unittest.TestCase):
    def test_cues(self):
        self.assertEqual(subtitles.cue_problems([cue("1.00", "2.00", "Hey!"), cue("2.00", "3.00", "What?")]), [])
        for rows in ([cue("1.00", "1.90", "Hey!")],  # under a second
                     [cue("1.00", "2.00", "Sixteen letters.")],  # 16 a second
                     [cue("1.00", "20.00", "word " * 20)],  # three lines
                     [cue("1.00", "3.00", "Hey!"), cue("2.90", "4.00", "What?")],
                     [cue("60.50", "61.50", "Hey!")],  # m01 has 921 frames: 61.4 s
                     [cue("1.00", "3.00", "え")]):
            with self.subTest(rows=rows):
                self.assertEqual(len(subtitles.cue_problems(rows)), 1)

    def test_wrap(self):
        self.assertEqual(subtitles.wrap("But there are too many people around here."),
                         ["But there are too many people", "around here."])
        self.assertEqual(subtitles.wrap("Her side? I'd take her front, too! ...Kiddin'!"),
                         ["Her side? I'd take her front, too!", "...Kiddin'!"])  # a sentence may stand alone
        self.assertEqual(subtitles.wrap("Sorry to disappoint you. I'm not Maki-san."),
                         ["Sorry to disappoint you. I'm", "not Maki-san."])  # no break inside a name

    def test_signs(self):
        self.assertEqual(subtitles.sign_problems([sign("0", "4"), sign("5", "9", align="down", x1="24", en="Far too long",
                                                                       y1="100")]), [])
        for rows in ([sign("0", "522")], [sign("0", "4", align="down", x1="20")],[sign("0", "4"), sign("4", "9")], [sign("0", "4", en="Far too long for it")],
                     [sign("0", "4", en="Oh|Oh|Oh")], [sign("0", "4", x1="330")]):
            with self.subTest(rows=rows):
                self.assertEqual(len(subtitles.sign_problems(rows)), 1)


    def test_every_label_has_english(self):
        """Phase 6 review r3: a shared row lost one translation, Japanese and timings unchanged."""
        for name, check, jp, gone, joiner in (
                ("movie_signs.tsv", subtitles.sign_problems, "警視庁／在籍者一覧", "／Personnel Directory", "|"),
                ("movies.tsv", subtitles.cue_problems, "スナック／チャイナパ／大サービス", "／Great Deals", ", ")):
            rows = subtitles.table(name)
            n, row = next((n, r) for n, r in enumerate(rows) if r["jp"] == jp)
            raw = "／".join(row["parts"])
            self.assertIn(gone, raw)
            for en in (raw.replace(gone, ""), raw.replace(gone, "／ ")):
                with self.subTest(en=en):
                    rows[n] = subtitles.compose(row | {"en": en}, joiner)
                    self.assertTrue(any("without its English" in p for p in check(rows)))


class Verify(unittest.TestCase):
    def test_serious_ids(self):
        report = ("### Critical\n- **s01_00DD** - w\n### Important\n- **s01_00AA, s01_00BB** - x\n- `m17 14.76` - y\n"
                  "- **249, 251** - z\n### Minor\n- **s01_00CC** - no\n")
        self.assertEqual(verify.serious(report), ["s01_00DD", "s01_00AA", "s01_00BB", "m17 14.76", "249", "251"])
        for broken in ("### Critical\nNone.\n### Important\n- no id here\n", "### Important\n- **s01_00AA** - x\n"):
            with self.subTest(report=broken), self.assertRaises(ValueError):
                verify.serious(broken)

    def test_open_findings(self):
        now = {("script", "s01_00AA"): {"new"}, ("movies", "m17"): {"old", "new"}}
        rows = [["b001", "s01_00AA", "old", ""], ["movies2", "m17 1.00", "old", ""], ["b001", "s01_00AA", "new", "why"]]
        self.assertEqual(len(verify.open_findings(rows, now)), 1)
        self.assertEqual(len(verify.open_findings([["b001", "gone", "old", ""]], now)), 1)

    def test_survey(self):
        signs = [sign("0", "4"), sign("5", "9"), sign("0", "9", jp="お", en="Ooh")]
        cues = [cue("7.20", "8.90", "Badge, Plate", movie="m04", speaker="Sign", jp="か／き")]
        rulings = (ROOT / "docs/decisions.md").read_text(encoding="utf-8")
        good = ("| ID | Where | Label | English |\n|---|---|---|---|\n| G01 | 0x10 | あ | redrawn |\n"
                "| G02 | 0x20 | Scribble | unreadable: letters 2 px high |\n| M01 | m20 0-9 | え | overlay |\n"
                "| M02 | m20 0-9 | お | overlay |\n| M03 | m04 108-112 | か | subtitle |\n"
                "| M04 | m04 108-112 | き | subtitle |\n| M41 | m21 1-2 | Logo サイコメトラーEIJI | kept: D5 |\n")
        self.assertEqual(verify.check_survey(good, {0x10: 0}, signs, cues, rulings), [])
        for old, new, problems in (
                ("0x10", "0x11", 2),  # not drawn, and a drawn image not listed
                ("m20 0-9 | え", "m20 0-10 | え", 1), ("m04 108-112 | か", "m04 1-2 | か", 2), ("M02", "M01", 2),
                ("| M04 | m04 108-112 | き | subtitle |\n", "", 1),
                ("unreadable: letters 2 px high", "unreadable", 1), ("Scribble", "大福", 1), ("| M41 | m21", "| m21", 1),
                ("Logo サイコメトラーEIJI", "Japanese 大福", 1),  # shares a word with D5, is not the logo
                ("| M41 |", "| M08 |", 1), ("kept: D5", "kept: D6", 1), ("kept: D5", "kept: scenery, no story", 1)):
            with self.subTest(new=new):
                self.assertIn(old, good)
                self.assertEqual(len(verify.check_survey(good.replace(old, new), {0x10: 0}, signs, cues, rulings)),
                                 problems)
        # One label of several in the same frames loses its English.
        self.assertEqual(verify.check_survey(good, {0x10: 0}, signs[:2], cues, rulings),
                         ["survey: M02 お: 'overlay' is not so"])
        self.assertEqual(verify.check_survey(good, {0x10: 0}, signs, [cues[0] | {"jp": "か"}], rulings),
                         ["survey: M04 き: 'subtitle' is not so"])


if __name__ == "__main__":
    unittest.main()
