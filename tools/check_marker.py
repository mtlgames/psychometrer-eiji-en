"""Rebuild and cold-boot the marker disc, then check the measured groups."""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

import build
from disc import ROOT, read_file
from insert import MARKERS, pairs
from letters import ROWS
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool

OUT = ROOT / "work/qa/marker"
PY = [sys.executable, "-X", "utf8"]
CUE = build.MARKER / build.SHEET
VIEW = ["s10_272A", "s10_0FCF", "s10_31CF", "s10_5413"]


def tour(view):
    targets = ",".join(str(view[k][0]) for k in VIEW)
    stops = ",".join(str(view[k][2]) for k in ("s10_272A", "s10_0FCF", "s10_3213", "s10_5413"))
    jobs = {
        "save": ["--frames", "7000", "--var", "SCENE='s01'", "--var", "SAVE=1", "--var", "TITLE=1"],
        "chapter": ["--frames", "7000", "--var", "SCENE='s01'", "--var", "SAVE=1", "--var", "CHAPTER=1"],
        "viewer": ["--frames", "3500", "--var", "SCENE='s10'", "--var", f"VIEW='{targets}'",
                   "--var", f"STOPS='{stops}'", "--var", f"FIRST_PAGE={view['s10_31CF'][2]}"],
        "item": ["--frames", "7700", "--var", "SCENE='s10_menu'"],
        "smoke": ["--frames", "2600"],
    }
    OUT.mkdir(parents=True, exist_ok=True)

    def run(name):
        # emu.py clears numbered frames but leaves named Lua shots from prior runs.
        for old in (OUT / name).glob("*.png"):
            old.unlink()
        hooks = [] if name == "smoke" else ["--debugger", "--script", "tools/debug/warp.lua",
                                            "--script", "tools/debug/marker.lua"]
        cmd = [*PY, Path(SCRIPTS) / "emu.py", CUE, "--out", OUT / name, "--smoke", *hooks, *jobs[name]]
        return run_cmd(cmd, OUT / f"{name}.log", 360)

    results = run_pool(jobs, run)
    print(results, flush=True)
    if set(results.values()) != {"ok"}:
        raise SystemExit(f"marker tour failed, see {OUT}")
    for key, shot in zip(VIEW, ("ascii1", "odd", "second", "choice")):
        (OUT / "viewer" / f"v{view[key][0]:05X}.png").replace(OUT / "viewer" / f"{shot}.png")


def check_widths():
    limits = {}
    for line in (ROOT / "docs/boxes.tsv").read_text(encoding="utf8").splitlines():
        if line and not line.startswith("#"):
            group, mode, limit, _, _ = line.split("\t")
            limits[group] = int(limit) if mode == "px" else int(limit) * 7
    widths = {}
    rows = {}
    for line in (MARKERS / "text.tsv").read_text(encoding="utf8").splitlines():
        key, group, jp, en = line.split("\t")
        if key in rows or "[" + key[-4:] + "]" not in en:
            raise ValueError(f"{key}: duplicate ID or missing marker")
        rows[key] = en.split(r"\n")
        if group == "dialogue":
            if len(en.replace(r"\n", "\n").rstrip("\n").splitlines()) > 3:
                raise ValueError(f"{key}: too many lines")
        width = max(len(pairs(s)) * 7 for s in rows[key])
        widths[group] = max(widths.get(group, 0), width)
        if width > limits[group]:
            raise ValueError(f"{key}: {width}px exceeds {limits[group]}")
    if widths != limits or len(rows) != 3693:
        raise ValueError(f"incomplete stress markers: {len(rows)} rows, {widths}")
    return rows


def verify_shots(rows):
    """Check actual glyph masks including spaces, punctuation, last columns and colour."""
    white = (246, 246, 246)

    def check(shot, key, x, y, step=16):
        with Image.open(OUT / (shot + ".png")) as image:
            for j, line in enumerate(rows[key]):
                for i, char in enumerate(line):
                    colour = white
                    if key == "s10_3213" and j == 1 and 8 <= i < 18:
                        colour = (65, 255, 65)
                    if key == "system_5D8B0":
                        colour = (255, 65, 65)
                    bitmap = bytes.fromhex(ROWS[ord(char)-32]).ljust(11, b"\0")
                    for dy, bits in enumerate(bitmap):
                        for dx in range(7):
                            point = x + 7*i + dx, y + step*j + dy + 1
                            pixel = image.getpixel(point)
                            # The pulsing blue selection overlay blends into the white lettering.
                            selected = key in ("system_5E920", "system_5E930") or (
                                key == "system_5D8CC" and 166 <= point[0] < 192)
                            ink = min(pixel) >= 110 if selected else pixel == colour
                            if ink != bool(bits & (16 >> dx)):
                                raise ValueError(f"{shot} {key}: wrong {char!r} at {point}")

    for shot, key in zip(("ascii1", "odd", "first", "second", "choice"),
                         ("s10_272A", "s10_0FCF", "s10_31CF", "s10_3213", "s10_5413")):
        check("viewer/" + shot, key, 46, 166)
    for j, key in enumerate(("542D", "543A", "544D", "5462", "5475")):
        check("viewer/choice", "s10_" + key, 16, 46 + j*15)
    for shot, key, x, y in (
        ("save/prompt", "3EB14", 20, 166), ("save/confirm", "5D838", 20, 166),
        ("save/confirm", "5D84C", 20, 181), ("save/card", "5D878", 52, 200),
        ("save/prompt", "5E930", 108, 62), ("save/prompt", "5E938", 108, 78),
        ("save/confirm", "5E920", 108, 62), ("save/confirm", "5E928", 108, 78),
        ("save/overwrite", "5D8B0", 61, 193), ("save/overwrite", "5D8CC", 40, 208),
        ("save/progress", "5DFD0", 85, 59), ("chapter/chapter", "5E453", 75, 59),
        ("item/item", "5DB83", 48, 202),
    ):
        check(shot, "system_" + key, x, y)
    card = (OUT / "save/memcard1.mcd").read_bytes()
    title = card[0x2004:0x2034].split(b"\0")[0].decode("cp932")
    if title != "［Ｄ８０８］ＥＩＪＩ　ＭＡＲＫＥＲ（Ｃ）　１２" or card[138:154] != b"BISLPS-01869EIJI":
        raise ValueError(f"wrong save header or title {title!r}")
    print("Marker pixels and memory card header OK")


def main():
    subprocess.run([*PY, "tools/extract.py", "check"], check=True)
    build.build(marker=True)
    track = CUE.parent / build.IMAGE
    if pairs("[EB14]") not in read_file("SLPS_018.69", track) or pairs("[272A]") not in read_file("DATA.DAT", track):
        raise SystemExit("marker bytes missing from rebuilt disc")
    view = json.loads((MARKERS / "view.json").read_text())
    rows = check_widths()
    tour(view)
    verify_shots(rows)
    subprocess.run([*PY, Path(SCRIPTS) / "boxes.py", MARKERS / "text.tsv", "docs/boxes.tsv"], check=True)


if __name__ == "__main__":
    main()
