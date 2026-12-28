"""Decode every movie in XA.DAT for the subtitle survey (needs ffmpeg).

    python -X utf8 tools/movies.py work/recon/xa.tsv work/movies   # mNN.wav, mNN/ frames every 2 s, movies.tsv

Movie runs less than 200 sectors apart from the last one's end are its interleaved tail (tools/xascan.py).
"""
import subprocess
import sys
from pathlib import Path

from disc import TRACK1, find_file

SECTOR = 2352
RATE = 150  # sectors per second at double speed


def movies(table):
    found = []
    for line in table.read_text(encoding="utf-8").splitlines()[1:]:
        start, count, kind = line.split("\t")[:3]
        start, count = int(start), int(count)
        if kind != "movie":
            continue
        if found and count < 50 and start - found[-1][1] < 50:
            found[-1][1] = start + count
        else:
            found.append([start, start + count])
    return found


def main(table, out):
    lba, _ = find_file("XA.DAT")
    out.mkdir(parents=True, exist_ok=True)
    rows = ["movie\tstart\tsectors\tseconds"]
    with TRACK1.open("rb") as f:
        for n, (a, b) in enumerate(movies(table), 1):
            name = f"m{n:02}"
            f.seek((lba + a) * SECTOR)
            clip = out / f"{name}.str"
            clip.write_bytes(f.read((b - a) * SECTOR))
            (out / name).mkdir(exist_ok=True)
            base = ["ffmpeg", "-v", "error", "-y", "-i", clip]
            subprocess.run([*base, "-vn", "-ac", "1", "-ar", "16000", out / f"{name}.wav"], check=True)
            subprocess.run([*base, "-an", "-vf", "fps=1/2", out / name / "f%04d.png"], check=True)
            rows.append(f"{name}\t{a}\t{b - a}\t{(b - a) / RATE:.1f}")
    (out / "movies.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(rows))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
