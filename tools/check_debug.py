"""Phase 2 done-when: every scene regenerates from a cold boot and the string viewer draws the strings asked for."""
import os
import subprocess
import sys

from skill import SCRIPTS

ROOT_CUE = "rom/Psychometrer Eiji (Japan).cue"
WARP = "tools/debug/warp.lua"
VIEW = ["0x2726", "0x31C9", "0x4DDC"]  # three messages of scenario 10


def run(*args):
    return subprocess.run([sys.executable, "-X", "utf8", *map(str, args)]).returncode


if run(os.path.join(SCRIPTS, "scene_states.py"), "regen", "tools/debug/scenes.tsv", "--rom", ROOT_CUE, "--warp", WARP,
       "--out", "work/states", "--frames", "3600", "--debugger", "--jobs", "4"):
    sys.exit("check_debug: scene regen failed")
if run(os.path.join(SCRIPTS, "emu.py"), ROOT_CUE, "--out", "work/qa/viewer", "--debugger", "--script", WARP,
       "--var", "SCENE='s10'", "--var", f"VIEW='{','.join(VIEW)}'", "--frames", "4500"):
    sys.exit("check_debug: viewer run failed")
log = open("work/qa/viewer/log.txt", encoding="utf-8").read()
shown = [o for o in VIEW if f"VIEW {int(o, 16):X} " in log]
if shown != VIEW or f"VIEW_DONE {len(VIEW)}" not in log:
    sys.exit(f"check_debug: viewer drew {shown} of {VIEW}")
print("check_debug: ok")
