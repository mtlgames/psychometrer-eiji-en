"""Independent codex reviews (D8), several at once. Everything the reviewer needs goes in the prompt.

    python -X utf8 tools/review.py batch work/review/b001.txt ...           # -> work/review/b001.report.md
    python -X utf8 tools/review.py story work/qa/story/chapters/ch01.txt ...  # -> work/qa/story/reports/ch01.md
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARALLEL = 4


def text(name):
    return (ROOT / name).read_text(encoding="utf-8")


def review(kind, source, skill):
    source = Path(source)
    if kind == "batch":
        out = source.with_suffix(".report.md")
        docs = ["docs/reviewer-brief.md"]
    else:
        out = source.parent.parent / "reports" / f"{source.stem}.md"
        docs = ["docs/story-reviewer-brief.md"]
    out.parent.mkdir(parents=True, exist_ok=True)
    docs += ["glossary.md", "docs/style-reference.md", "docs/synopsis.md"]
    parts = ["Do the review below. Every input is in this message: open no files, run no commands. "
             "The build wraps the English itself, so ignore line lengths."]
    parts += [f"<file name=\"{d}\">\n{text(d)}\n</file>" for d in docs]
    parts.append(f"<review-this name=\"{source.name}\">\n{source.read_text(encoding='utf-8')}\n</review-this>\n"
                 "Report every Critical and Important issue you find, with the full replacement English "
                 "(control codes kept) for each.")
    run = subprocess.run([sys.executable, "-X", "utf8", skill / "scripts/review_agent.py", "codex", "--out", out],
                         input="\n\n".join(parts), encoding="utf-8", capture_output=True)
    print(f"{source.name}: exit {run.returncode} {run.stderr[-300:].strip() if run.returncode else out}", flush=True)
    return run.returncode


def main(kind, sources):
    skill = Path(subprocess.run([sys.executable, ROOT / "tools/skill.py"], capture_output=True, text=True,
                                check=True).stdout.strip())
    with ThreadPoolExecutor(PARALLEL) as pool:
        return max(pool.map(lambda s: review(kind, s, skill), sources))


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("batch", "story"):
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2:]))
