"""One-command check (the pre-commit hook runs it). Exit code gates the commit; add each phase's checks to STEPS."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

STEPS = (  # independent of each other: they run at the same time
    *(["-m", "unittest", f"tests.{p.stem}"] for p in sorted((ROOT / "tests").glob("test_*.py"))),
    ["tools/batches.py", "lint"],
    ["tools/verify.py"],
    ["tools/check_build.py", "--disc"],  # rebuilds build/
)


def run(step):
    return subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, encoding="utf-8")


with ThreadPoolExecutor() as pool:
    results = list(pool.map(run, STEPS))
for r in results:
    print(r.stdout, end="", flush=True)
sys.exit(max(r.returncode != 0 for r in results))
