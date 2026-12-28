"""Line and page layout, and the box limits batches.py enforces with it."""
import unittest

import tests.test_extract  # noqa: F401  puts tools/ on the path
import batches
import insert
import layout


class Layout(unittest.TestCase):
    def test_pages_and_code_parity(self):
        layout.demo()

    def test_every_run_encodes_without_a_gap(self):
        text = "The {color:02}Moebius Ring{color:00}, a {color:02}knife{color:00}, \"{color:02}D-TOWN{color:00}\"!"
        for page in layout.lay_out(text).split("\f"):
            for line in page.split("\n"):
                drawn = len(insert.encode(line)) - 2 * len(insert.COMMAND.findall(line))
                self.assertLessEqual(drawn - len(layout.visible(line)), 1)  # one pad at most, at the end

    def test_box_limits(self):
        talk = {"id": "a", "offset": 0, "box": "dialogue", "jp": "", "max": None}
        self.assertEqual(batches.width_problems(talk, "Short."), [])
        self.assertTrue(batches.width_problems(talk, "word " * 60))
        toggle = {"id": "b", "offset": 0, "box": "toggle", "jp": "", "max": 7}
        self.assertEqual(batches.width_problems(toggle, "Yes"), [])
        self.assertTrue(batches.width_problems(toggle, "Yes, do"))


if __name__ == "__main__":
    unittest.main()
