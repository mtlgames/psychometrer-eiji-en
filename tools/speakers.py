"""Write each row's speaker into script/sNN.json: the portrait of the last 0E, named by docs/speakers.tsv.

    python -X utf8 tools/speakers.py
"""
import json

from disc import ROOT, read_file
from strings import COUNT, instructions, script, targets


def main():
    names = dict(line.split("\t")[:2] for line in
                 (ROOT / "docs/speakers.tsv").read_text(encoding="utf-8").splitlines()[1:])
    data, exe = read_file("DATA.DAT"), read_file("SLPS_018.69")
    for n in range(COUNT):
        path = ROOT / f"script/s{n:02}.json"
        rows = json.loads(path.read_text(encoding="utf-8"))
        buf = script(data, exe, n)
        labels = targets(buf)
        who, by = "", {}
        for p, _, op, options in instructions(buf, labels[0], len(buf), len(labels), last=True):
            if op == 14:
                who = names[f"{buf[p + 1]:02X}"]
            by[p] = who
            for a, _, _ in options:
                by[a] = "(choice)"
        for row in rows:
            row["speaker"] = by[row["offset"]]
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
