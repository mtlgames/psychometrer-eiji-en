"""Readable script with portrait ids, labels, jumps and choices, for synopsis and speaker work.

    python -X utf8 tools/dump_story.py work/recon/story [en]   # sNN[a-z].txt, one Read each, plus system.txt
"""
import json
import sys
from pathlib import Path

from disc import ROOT, read_file
from strings import COUNT, instructions, script, targets

LIMIT = 9000  # characters per file


def main(out, lang="jp"):
    out.mkdir(parents=True, exist_ok=True)
    data, exe = read_file("DATA.DAT"), read_file("SLPS_018.69")
    names = {}
    path = ROOT / "docs/speakers.tsv"
    if path.exists():
        names = dict(line.split("\t")[:2] for line in path.read_text(encoding="utf-8").splitlines()[1:])
    for n in range(-1, COUNT):
        name = "system" if n < 0 else f"s{n:02}"
        rows = json.loads((ROOT / f"script/{name}.json").read_text(encoding="utf-8"))
        text = []
        if n < 0:
            text = [f"{r['id']} [{r['box']}] {r[lang]}" for r in rows]
        else:
            by = {r["offset"]: r for r in rows}
            buf = script(data, exe, n)
            labels = targets(buf)
            index = {p: i for i, p in enumerate(labels)}
            who = "??"
            for p, end, op, options in instructions(buf, labels[0], len(buf), len(labels), last=True):
                if p in index:
                    text.append(f"== L{index[p]}")
                if op == 14:
                    who = f"{buf[p + 1]:02X}"
                    who += " " + names[who] if who in names else ""
                elif op == 3:
                    text.append(f"   -> L{int.from_bytes(buf[p + 1:end], 'big')}")
                elif op == 0xFF:
                    text.append("   (end)")
                if p in by:
                    text.append(f"{by[p]['id'][4:]} <{who}> {by[p][lang].replace(chr(10), '{br}')}")
                text += [f"   ? {by[a][lang]} -> L{dest}" for a, _, dest in options]
        parts, size = [[]], 0
        for line in text:
            if size + len(line) > LIMIT:
                parts.append([])
                size = 0
            parts[-1].append(line)
            size += len(line) + 1
        for i, part in enumerate(parts):
            tail = "" if len(parts) == 1 else chr(97 + i)
            (out / f"{name}{tail}.txt").write_text("\n".join(part) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), *sys.argv[2:])
