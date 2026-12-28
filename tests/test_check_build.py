"""The build gate sees a byte written outside its ranges."""
import unittest

import tests.test_extract  # noqa: F401  puts tools/ on the path
import check_build


class Outside(unittest.TestCase):
    def test_outside(self):
        self.assertEqual(check_build.outside(b"abcdef", b"aXcdeY", [(1, 2)]), [5])
        with self.assertRaises(SystemExit):
            check_build.outside(b"ab", b"abc", [])


if __name__ == "__main__":
    unittest.main()
