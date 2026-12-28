"""The same Japanese with different English: a list to judge by hand (context can justify a difference).

    python -X utf8 tools/dups.py work/review/dups.txt
"""
import sys
from collections import defaultdict
from pathlib import Path

import batches


def main(out):
    groups = defaultdict(lambda: defaultdict(list))
    for key, entry in batches.index().items():
        if entry.get("en"):
            groups[entry["jp"].replace("{br}", ""), entry["box"]][entry["en"]].append(
                f"{key}/{entry.get('speaker', '')}")
    rows = []
    for (jp, _), english in groups.items():
        if len(english) > 1:
            rows.append(f"JP {jp}")
            rows += [f"   {', '.join(ids)}: {en}" for en, ids in english.items()]
    out.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(sum(r.startswith("JP") for r in rows), "repeated lines differ")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
