"""List the streams in XA.DAT: movies (STR video sectors) and XA audio channels.

    python -X utf8 tools/xascan.py work/recon/xa.tsv

One row per run of sectors with the same kind of content: first sector, count, kind (movie/audio/other), channels,
movie size and frame count. Reads the raw track, so the XA subheaders are there.
"""
import struct
import sys
from pathlib import Path

from disc import TRACK1, find_file

SECTOR = 2352


def main(out):
    lba, size = find_file("XA.DAT")
    count = size // 2048
    rows = []
    with TRACK1.open("rb") as f:
        f.seek(lba * SECTOR)
        run = None
        for i in range(count):
            raw = f.read(SECTOR)
            if len(raw) < SECTOR:
                break
            file, channel, submode = raw[16], raw[17], raw[18]
            head = raw[24:44]
            video = head[:4] == b"\x60\x01\x01\x80"
            audio = bool(submode & 4)
            if video:
                frame, _, w, h = struct.unpack_from("<IIHH", head, 8)
            # A movie interleaves its audio: a new one starts when the frame number drops.
            kind = "movie" if video or (audio and run and run["kind"] == "movie" and i - run["video"] < 32) else \
                "audio" if audio else "other"
            if not run or run["kind"] != kind or (video and frame < run["frame"]) or file != run["file"]:
                run = dict(start=i, kind=kind, n=0, ch=set(), frame=0, size="", file=file, video=i, eof=0)
                rows.append(run)
            run["n"] += 1
            run["ch"].add(channel)
            run["eof"] += submode >> 7
            if video:
                run.update(frame=frame, size=f"{w}x{h}", video=i)
    out.write_text("start\tsectors\tkind\tfile\tchannels\tsize\tframes\teof\n" + "".join(
        f"{r['start']}\t{r['n']}\t{r['kind']}\t{r['file']}\t{len(r['ch'])}\t{r['size']}\t{r['frame']}\t{r['eof']}\n"
        for r in rows), encoding="utf-8", newline="\n")
    print(f"LBA {lba}, {count} sectors, {len(rows)} runs")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
