"""Marker encoding, event aliases, changed choice sizes and capacity checks."""
import json
import struct
import unittest

from tests.test_extract import scenario, strings
import insert
import layout
import letters
from disc import ROOT, read_file


class Insertion(unittest.TestCase):
    def test_all_pairs_are_unambiguous(self):
        data = letters.font()
        self.assertEqual(len(data), 95 * 64)
        self.assertEqual(len({data[i:i+64] for i in range(0, len(data), 64)}), 95)
        for a in range(32, 127):
            for b in range(32, 127):
                high, low = insert.pairs(chr(a) + chr(b))
                self.assertNotIn(high, strings.SIZES)
                self.assertEqual((high - 0x9c, low - 32), (a - 32, b - 32))
        for bad in ["\0", "\t", "あ", "\x7f"]:
            with self.assertRaises(ValueError):
                insert.pairs(bad)

    def test_spans_sharing_a_screen(self):
        # 0E message, a span, a pause (1E), a second span: no page wait between them.
        rows = json.loads((ROOT / "script/s06.json").read_text(encoding="utf8"))
        buf = strings.script(read_file("DATA.DAT"), read_file("SLPS_018.69"), 6)
        text = insert.screen(rows, buf)
        self.assertIn(["s06_1076", "s06_10B0"], insert.chains(rows, buf))
        self.assertTrue(text["s06_1076"].endswith("\f"))  # three lines: the next span needs a new page
        self.assertTrue(text["s06_10D4"].endswith("\n"))  # two lines: the next span starts on the third
        for chain in insert.chains(rows, buf):
            self.assertEqual(layout.overflows("".join(text[i] for i in chain)), [])
        self.assertTrue(layout.overflows("one\ntwo\nthree" + "four"  * 7))
        self.assertTrue(layout.overflows("one\ntwo\nthree\nfour"))

    def test_command_padding_and_page_breaks(self):
        self.assertEqual(insert.encode("A{color:02}xy{speed:0A}\nZ"),
                         insert.pairs("A ") + b"\x02\x02" + insert.pairs("xy") +
                         b"\x01\x0a\r" + insert.pairs("Z "))

    def test_relocate_both_indexes_and_choices(self):
        buf = scenario(bytes.fromhex("040102 8142 0d 8142 0d 0001 0000"), bytes.fromhex("8142 0c ff0000"))
        start, second = strings.targets(buf)
        struct.pack_into("<I", buf, 0x400, second - start)
        rows = [({"offset": span.start, "bytes": 2, "choice": start}, insert.pairs(text))
                for span, text in zip(strings.spans(buf), ["Answer", "No"])]
        out, mapping = insert.relocate(buf, rows)
        self.assertEqual(len(out), len(buf))
        self.assertEqual(strings.targets(out), [start, second + 4])
        self.assertEqual(struct.unpack_from("<I", out, 0x400)[0], second + 4 - start)
        self.assertEqual(out[start:start+3], bytes([4, 3, 2]))
        self.assertEqual(out[mapping[second]-4:mapping[second]], bytes.fromhex("0001 0000"))
        with self.assertRaisesRegex(ValueError, "capacity"):
            insert.relocate(buf, [(rows[0][0], insert.pairs("W" * 40)), rows[1]])
