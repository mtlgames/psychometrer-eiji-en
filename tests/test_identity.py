"""Exercise the same unpack and repack as a normal build, without touching build/."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DiscIdentity(unittest.TestCase):
    @unittest.skipUnless((ROOT / "rom/Psychometrer Eiji (Japan).cue").is_file(), "requires original disc")
    def test_both_tracks(self):
        subprocess.run([sys.executable, "-X", "utf8", "tools/build.py", "--identity"], cwd=ROOT, check=True)
