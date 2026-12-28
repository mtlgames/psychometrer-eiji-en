"""script/movies.tsv: the subtitle script stays in order, drawable and short enough to show."""
import csv
import unittest

import tests.test_extract  # noqa: F401  puts tools/ on the path
from disc import ROOT


class Movies(unittest.TestCase):
    def test_subtitles(self):
        with (ROOT / "script/movies.tsv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
        self.assertGreater(len(rows), 100)
        last = ("", 0.0)
        for row in rows:
            start, end = float(row["start"]), float(row["end"])
            with self.subTest(movie=row["movie"], start=start):
                self.assertTrue(row["en"] and row["speaker"] and row["sure"] in ("", "?"))
                self.assertTrue(row["en"].isascii())
                self.assertLessEqual(len(row["en"]), 90)  # two lines of about 45
                self.assertLess(start, end)
                self.assertGreaterEqual((row["movie"], start), last)
                last = (row["movie"], end)


if __name__ == "__main__":
    unittest.main()
