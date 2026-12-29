"""The build gate sees stray writes, broken scripts and missing redraws."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import tests.test_extract  # noqa: F401  puts tools/ on the path
import check_build
import gfx
import insert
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
        files = check_build.expected()[0]
        cls.exe, cls.data, cls.script = (files[n] for n in ("SLPS_018.69", "DATA.DAT", "SCRIPT.DAT"))

    def test_build_is_clean(self):
        self.assertEqual(check_build.readback(self.exe, self.data, self.script), [])

    def test_zeroed_label_count(self):
        broken = bytearray(self.script)
        broken[0x10624:0x10628] = bytes(4)
        self.assertEqual(check_build.readback(self.exe, self.data, bytes(broken)), ["s00: bad label table"])

    def test_original_picture(self):
        original, broken = read_file("DATA.DAT"), bytearray(self.data)
        start, end = check_build.picture_ranges(original)[1]  # [0] is the staff roll, [1] the first redraw
        self.assertEqual(start, 0x18ECA20)
        broken[start:end] = original[start:end]
        self.assertEqual(check_build.readback(self.exe, bytes(broken), self.script),
                         ["picture 0x18ec800: not the redraw"])

    def test_original_portrait(self):
        original = read_file("DATA.DAT")
        redrawn, ranges = check_build.required_pictures(original)
        start, end = ranges["picture 0x1ac5800"]
        broken = self.script.replace(redrawn[start:end], original[start:end])
        self.assertEqual(check_build.readback(self.exe, self.data, broken), ["s02: chunk head differs"])


class Written(unittest.TestCase):
    """The build itself goes wrong, so the files made again go wrong with it."""

    def problems(self):
        files, writes, labels = check_build.expected.__wrapped__()
        return files, check_build.written(files, writes, labels)

    def test_clean(self):
        self.assertEqual(self.problems()[1], [])

    def test_overwritten_movie_hook(self):
        with tempfile.NamedTemporaryFile("w", suffix=".asm", delete=False, encoding="utf-8") as f:
            source = insert.ASM.read_text(encoding="utf-8")
            f.write(source.replace(".close", ".org 0x8003B6D0\n    jal 0x80025C74\n.close"))
        self.addCleanup(os.unlink, f.name)
        with mock.patch.object(insert, "ASM", Path(f.name)):
            bad = self.problems()[1]
        self.assertTrue(any("overlaps" in p for p in bad), bad)
        self.assertIn("EXE 0x8003b6d0: does not jump to moviedraw", bad)

    def test_skipped_redraw(self):
        title = 0x1F551C0
        fewer = {o: d for o, d in gfx.IMAGES.items() if o != title}
        whole = gfx.patch

        def skip(data, log=None):
            with mock.patch.object(gfx, "IMAGES", fewer):
                whole(data, log)

        with mock.patch.object(gfx, "patch", skip):
            files, bad = self.problems()
        self.assertEqual(bad, [f"picture {title:#x}: in only one of the survey and the write log"])
        self.assertEqual(check_build.readback(files["SLPS_018.69"], files["DATA.DAT"], files["SCRIPT.DAT"]),
                         [f"picture {title:#x}: not the redraw"])


if __name__ == "__main__":
    unittest.main()
