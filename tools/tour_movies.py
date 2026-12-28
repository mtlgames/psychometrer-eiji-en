"""Play every movie on the built disc and shoot the middle of each subtitle and overlay.

    python -X utf8 tools/tour_movies.py [movie numbers]   # shots in work/qa/movies/mNN/, sheets work/qa/movies/mNN.png
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image

import build
import moviesub
import subtitles
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool

OUT = build.ROOT / "work/qa/movies"


def pictures(block):
    """The middle picture of each record of a movie's block."""
    count = int.from_bytes(block[:4], "little")
    records = [moviesub.RECORD.unpack_from(block, 4 + moviesub.RECORD.size * n) for n in range(count)]
    return sorted({(r[0] + r[1]) // 2 for r in records})


def main(numbers):
    blocks = moviesub.build()
    jobs = {f"m{n:02}": n for n in numbers or blocks}

    def run(name):
        n = jobs[name]
        wanted = pictures(blocks[n])
        for old in (OUT / name).glob("*.png"):
            old.unlink()
        cmd = [sys.executable, "-X", "utf8", Path(SCRIPTS) / "emu.py", build.ROOT / "build" / build.SHEET,
               "--out", OUT / name, "--frames", str(2000 + wanted[-1] * 4 + 200), "--debugger",
               "--script", "tools/debug/movie.lua", "--var", f"MOVIE={n}",
               "--var", "PICTURES={" + ",".join(f"[{p}]=true" for p in wanted) + "}"]
        status = run_cmd(cmd, OUT / f"{name}.log", 1800)
        shots = sorted((OUT / name).glob(f"{name}_*.png"))
        if status or len(shots) != len(wanted):
            raise RuntimeError(f"exit {status}, {len(shots)} of {len(wanted)} shots")
        sheet = Image.new("RGB", (4 * 320, -(-len(shots) // 4) * 240), "red")
        for i, shot in enumerate(shots):
            sheet.paste(Image.open(shot).convert("RGB"), (i % 4 * 320, i // 4 * 240))
        sheet.save(OUT / f"{name}.png")
        return 0

    OUT.mkdir(parents=True, exist_ok=True)
    results = run_pool(jobs, run)
    print(results, f"{sum(len(pictures(blocks[n])) for n in jobs.values())} shots,",
          f"{len(subtitles.table('movies.tsv'))} cues", flush=True)
    return 0 if set(results.values()) == {"ok"} else 1


if __name__ == "__main__":
    sys.exit(main([int(a) for a in sys.argv[1:]]))
