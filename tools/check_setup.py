"""Phase 0 check: the skill's doctor.py with the guard canary and a smoke boot of the original disc.
A script because the smoke command needs the skill path."""
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
CUE = "rom/Psychometrer Eiji (Japan).cue"
smoke = subprocess.list2cmdline([sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", CUE,
                                 "--out", "work/qa/smoke", "--frames", "2600", "--smoke"])
smoke = smoke.replace("\\", "/")  # doctor.py may run it through sh, which eats backslashes
sys.exit(subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/doctor.py", ".", "--guard", "--smoke", smoke],
                        cwd=ROOT).returncode)
