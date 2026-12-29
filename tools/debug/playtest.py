"""Open release playtest sessions. Use empty work/rc and work/playtest directories for a new candidate.

python -X utf8 tools/skill.py scene_states.py regen tools/debug/playtest.tsv --rom build/psychometrer_en.cue --warp tools/debug/warp.lua --out work/rc --jobs 4 --debugger --frames 3600
python -X utf8 tools/skill.py emu.py build/psychometrer_en.cue --out work/rc/recap --debugger --script tools/debug/warp.lua --script tools/debug/scene.lua --var "SCENE='s03'" --var "CODE='2B 00 00'" --var RECAP=6 --frames 3000 --state-out work/rc/s00.sstate
python -X utf8 tools/debug/playtest.py

Pass scene names to start a subset. Verify each opening shot before dispatch.
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool


def start(scene):
    path = Path("work/rc") / (scene + ".sstate")
    session = Path("work/playtest") / scene
    if not path.exists() or (session / "log.tsv").exists():
        print(f"{scene}: missing state or session already started")
        return 1
    return run_cmd([sys.executable, "-X", "utf8", Path(SCRIPTS) / "play.py", session,
                    "--rom", "build/psychometrer_en.cue", "--state", path, "--wait", "100"],
                   session.with_suffix(".log"), 180)


if __name__ == "__main__":
    Path("work/playtest").mkdir(exist_ok=True)
    rows = Path(__file__).with_suffix(".tsv").read_text().splitlines()
    scenes = sys.argv[1:] or ["s00", *(r.split()[0] for r in rows if r and not r.startswith("#"))]
    results = run_pool(scenes, start, workers=4, retries=0)
    print(results)
    sys.exit(any(v != "ok" for v in results.values()))
