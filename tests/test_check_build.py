"""The build gate sees stray writes, broken scripts and missing redraws."""
import unittest

import tests.test_extract  # noqa: F401  puts tools/ on the path
import check_build
from disc import read_file


class Outside(unittest.TestCase):
    def test_outside(self):
        self.assertEqual(check_build.outside(b"abcdef", b"aXcdeY", [(1, 2)]), [5])
        with self.assertRaises(SystemExit):
            check_build.outside(b"ab", b"abc", [])

    def test_overlaps(self):
        self.assertEqual(check_build.overlaps([(4, 8), (0, 4)]), [])
        self.assertTrue(check_build.overlaps([(0, 5), (4, 8)]))


class Readback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = check_build.expected()
        cls.exe, cls.data, cls.script = (files[n] for n in ("SLPS_018.69", "DATA.DAT", "SCRIPT.DAT"))

    def test_build_is_clean(self):
        self.assertEqual(check_build.readback(self.exe, self.data, self.script), [])

    def test_zeroed_label_count(self):
        broken = bytearray(self.script)
        broken[0x10624:0x10628] = bytes(4)
        self.assertEqual(check_build.readback(self.exe, self.data, bytes(broken)), ["s00: bad label table"])

    def test_original_picture(self):
        original, broken = read_file("DATA.DAT"), bytearray(self.data)
        start, end = check_build.picture_ranges(original)[1]  # [0] is the staff roll
        self.assertEqual(start, 0x18ECA20)
        broken[start:end] = original[start:end]
        self.assertEqual(check_build.readback(self.exe, bytes(broken), self.script),
                         ["picture 0x18ec800: not the redraw"])


if __name__ == "__main__":
    unittest.main()
