"""The English staff roll fits, and only its own bytes change."""
import unittest

import tests.test_extract  # noqa: F401  puts tools/ on the path
import credits
from disc import read_file


class Credits(unittest.TestCase):
    def test_roll(self):
        original = read_file("DATA.DAT")
        data = bytearray(original)
        before, after = credits.patch(data)  # raises on a line count or width mismatch
        self.assertEqual(before.shape, after.shape)
        end = credits.OFFSET + credits.SIZE
        self.assertNotEqual(data[credits.OFFSET:end], original[credits.OFFSET:end])
        self.assertEqual(len(data), len(original))
        self.assertTrue(data[:credits.OFFSET] == original[:credits.OFFSET] and data[end:] == original[end:])


if __name__ == "__main__":
    unittest.main()
