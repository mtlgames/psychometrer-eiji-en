"""The subtitle and overlay rules catch what the phase 6 review found; the shipped files are checked by tools/verify.py."""
import unittest

import tests.test_extract  # noqa: F401  puts tools/ on the path
import subtitles
import verify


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
                     [cue("1.00", "3.00", "え")]):
            with self.subTest(rows=rows):
                self.assertEqual(len(subtitles.cue_problems(rows)), 1)

    def test_signs(self):
        self.assertEqual(subtitles.sign_problems([sign("0", "4"), sign("5", "9")]), [])
        for rows in ([sign("0", "4"), sign("4", "9")], [sign("0", "4", en="Far too long for it")],
                     [sign("0", "4", en="Oh|Oh|Oh")], [sign("0", "4", x1="330")]):
            with self.subTest(rows=rows):
                self.assertEqual(len(subtitles.sign_problems(rows)), 1)


class Verify(unittest.TestCase):
    def test_important_ids(self):
        report = ("### Important\n- **s01_00AA, s01_00BB** - x\n- `m17 14.76` - y\n- **249, 251** - z\n"
                  "### Minor\n- **s01_00CC** - no\n")
        self.assertEqual(verify.important(report), ["s01_00AA", "s01_00BB", "m17 14.76", "249", "251"])
        with self.assertRaises(ValueError):
            verify.important("### Important\n- no id here\n")

    def test_open_findings(self):
        now = {("script", "s01_00AA"): {"new"}, ("movies", "m17"): {"old", "new"}}
        rows = [["b001", "s01_00AA", "old", ""], ["movies2", "m17 1.00", "old", ""], ["b001", "s01_00AA", "new", "why"]]
        self.assertEqual(len(verify.open_findings(rows, now)), 1)
        self.assertEqual(len(verify.open_findings([["b001", "gone", "old", ""]], now)), 1)

    def test_survey(self):
        signs, cues = [sign("0", "4"), sign("5", "9")], [cue("7.20", "8.90", "Badge", movie="m04", speaker="Sign")]
        good = "| 0x10 | a | redrawn |\n| 0x20 | b | kept: unreadable |\n| m20 0-9 | c | overlay |\n| m04 108-112 | d | subtitle |\n"
        self.assertEqual(verify.check_survey(good, {0x10: 0}, signs, cues), [])
        for text, drawn in ((good, {0x10: 0, 0x30: 0}), (good, {}), (good.replace("0-9", "0-10"), {0x10: 0}),
                            (good.replace("kept: unreadable", "kept"), {0x10: 0}),
                            (good.replace("108-112", "1-2"), {0x10: 0})):
            with self.subTest(text=text):
                self.assertEqual(len(verify.check_survey(text, drawn, signs, cues)), 1)


if __name__ == "__main__":
    unittest.main()
