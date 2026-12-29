"""Phase 8 gate: every text was seen on the built disc, and every reviewers' sheet passed on that disc.

    python -X utf8 tools/check_qa.py         # exit 0 = passed
    python -X utf8 tools/check_qa.py init    # after a tour (tools/tour*.py): register its sheets for review
    python -X utf8 tools/check_qa.py todo    # chunks of unreviewed sheets in work/qa/chunks/, for the skill's vqa.py

Works on work/qa/, which only the machine that ran the tours has.
"""
import subprocess
import sys

from disc import ROOT
from skill import SCRIPTS

COVER, MANIFEST, VERDICTS = "work/qa/cover", "work/qa/manifest.tsv", "work/qa/verdicts"
NOT_BUILT = ["docs/**", "work/**", "tests/**", "*.md", ".*/**", "tools/debug/**", "tools/tour*.py", "tools/check*.py"]


def skill(script, *args):
    return subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/{script}", *args], cwd=ROOT).returncode


def main(args):
    if args == ["init"]:
        return skill("qa_gate.py", "init", MANIFEST, "work/qa/tour", "--glob", "*.png", "--build",
                     "build/psychometrer_en.bin", "--text-src", "script/*", "--export", f"{COVER}/texts.tsv",
                     "--cover", COVER, "--strings", f"{COVER}/strings.tsv", "--ignore", *NOT_BUILT)
    if args == ["todo"]:
        return skill("qa_gate.py", "todo", MANIFEST, VERDICTS, "--size", "48", "--out-dir", "work/qa/chunks")
    return (skill("textcover.py", COVER, f"{COVER}/strings.tsv", "--waive", "docs/text_unshown.tsv")
            or skill("qa_gate.py", "check", MANIFEST, VERDICTS, "--polish", "docs/polish.md"))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
