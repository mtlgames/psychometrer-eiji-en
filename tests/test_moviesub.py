"""The movie text blocks fit the addresses english.asm loads and draws them at."""
import re
import unittest

import tests.test_extract  # noqa: F401  puts tools/ on the path
import moviesub
import subtitles
from disc import ROOT


class MovieText(unittest.TestCase):
    def test_blocks(self):
        asm = (ROOT / "tools/english.asm").read_text(encoding="utf-8")
        for name, value in (("movieData", moviesub.DATA_AT), ("movieStage", moviesub.STAGE_AT)):
            self.assertEqual(int(re.search(rf"definelabel {name}, (\w+)", asm)[1], 16), value)
        blocks = moviesub.build()  # raises on a picture or block that doesn't fit
        records = sum(int.from_bytes(b[:4], "little") for b in blocks.values())
        self.assertEqual(records, len(subtitles.table("movies.tsv")) + len(subtitles.table("movie_signs.tsv")))
        self.assertTrue(all(1 <= n <= 21 and len(b) % 2048 == 0 for n, b in blocks.items()))


if __name__ == "__main__":
    unittest.main()
