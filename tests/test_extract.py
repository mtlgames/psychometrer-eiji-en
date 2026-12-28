"""Exercise script boundaries without a ROM and run the phase check when the disc is present."""
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import extract
import strings


def scenario(*labels):
    header = bytearray(0x408)
    struct.pack_into("<I", header, 0x404, len(labels))
    pos = 0
    for code in labels:
        header += struct.pack("<I", pos)
        pos += len(code)
    return header + b"".join(labels) + bytes(24)


class Extraction(unittest.TestCase):
    def test_controls_choices_and_jump_without_message(self):
        buf = scenario(
            bytes.fromhex("0e0100 0201 8163 0d 0200 040302 82cd82a2 0d 82a282a282a6 0d 0001 0000"),
            bytes.fromhex("8142 0c ff0000"),
        )
        table = strings.japanese()
        spans = list(strings.spans(buf))
        self.assertEqual([table.decode(buf, s.start, s.end - s.start)[0] for s in spans],
                         ["{color:01}…{br}{color:00}", "はい", "いいえ", "。"])
        self.assertEqual([s.target for s in spans], [None, 1, 0, None])
        self.assertIsNone(spans[-1].message)

    def test_counted_operands_are_not_text(self):
        buf = scenario(bytes.fromhex("1502 81 63 00 82 a2 00 030000 ff0000"))
        self.assertEqual(list(strings.spans(buf)), [])

    def test_bad_boundaries(self):
        cases = [
            scenario(b"\x82", bytes.fromhex("a2ff0000")),
            scenario(bytes.fromhex("030001 ff0000")),
            scenario(bytes.fromhex("040101 8142 0d 0001 ff0000")),
            scenario(bytes.fromhex("040101 8142 ff0000")),
            scenario(bytes.fromhex("ff0000 00 8142")),
        ]
        event = scenario(bytes.fromhex("82a2ff0000"))
        struct.pack_into("<I", event, 4 + 255 * 4, 1)
        for buf in [*cases, event]:
            with self.subTest(code=buf[0x40C:]), self.assertRaises(ValueError):
                list(strings.spans(buf))

    def test_check_allows_translation_but_rejects_source_edits_and_omissions(self):
        table = strings.japanese()
        buf = bytes.fromhex("8142")
        expected = list(extract.rows(table, "test", buf, [(0, 2, {"box": "item"})], "en"))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "test.json")
            translated = dict(expected[0], en=".", status="done")
            path.write_text(json.dumps([translated]), encoding="utf-8")
            extract.verify_file(path, expected, buf, table, "en")
            for bad in ([], [dict(translated, jp="…")], [dict(translated, offset=1)]):
                path.write_text(json.dumps(bad), encoding="utf-8")
                with self.assertRaises(ValueError):
                    extract.verify_file(path, expected, buf, table, "en")

    @unittest.skipUnless((ROOT / "rom/Psychometrer Eiji (Japan).cue").is_file(), "requires original disc")
    def test_original_disc(self):
        subprocess.run([sys.executable, "-X", "utf8", "tools/extract.py", "check"], cwd=ROOT, check=True)
