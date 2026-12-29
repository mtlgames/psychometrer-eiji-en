"""Release checks on tiny local fixtures, without booting a game or touching release/."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import tests.test_extract  # adds tools to sys.path
import release


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.enterContext(patch.object(release, "ROOT", self.root))

    def test_archive_contents(self):
        self.enterContext(patch.multiple(release, ORIGINAL="base.bin", BUILT="english.bin", ZIP_README="README.md"))
        (self.root / "base.bin").write_bytes(b"original")
        (self.root / "english.bin").write_bytes(b"new")
        (self.root / "README.md").write_text("v{VERSION}\n{BASE}\n{PATCHED}")
        delta = self.root / "patch.xdelta"
        delta.write_bytes(b"delta")
        archive = self.root / "patch.zip"
        release.make_zip([delta], archive, "1.0")
        with ZipFile(archive) as z:
            self.assertEqual(z.namelist(), ["patch.xdelta", "README.md"])
            self.assertEqual(z.read("patch.xdelta"), b"delta")
            text = z.read("README.md").decode()
            self.assertIn("v1.0\n8 bytes", text)
            self.assertIn("3 bytes, CRC32 6BE34445", text)
            self.assertNotIn("{", text)

    def test_requires_played_chapter_and_closed_report(self):
        (self.root / "docs").mkdir()
        (self.root / "docs/synopsis.md").write_text("## 1. Witness\nscripts: s04.json\n")
        folder = self.root / "work/playtest/s04"
        folder.mkdir(parents=True)
        ledger = "Track 1 SHA-1 `abc`\n| 1 | s04 | 0002 | Office |\n"
        self.assertTrue(release.playtests(ledger, "xyz"))
        self.assertTrue(release.playtests(ledger, "abc"))
        (folder / "0002.png").touch()
        (folder / "log.tsv").write_text("0002\tcircle\n")
        (folder / "report.md").write_text("### Issues\n- [ ] step 0002 - typo\n")
        self.assertTrue(release.playtests(ledger, "abc"))
        ledger += "- [x] step 0002 - typo (fixed)\n"
        self.assertIsNone(release.playtests(ledger, "abc"))
        (folder / "log.tsv").write_text("0003\tcircle\n")
        self.assertTrue(release.playtests(ledger, "abc"))
