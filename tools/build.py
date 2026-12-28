"""Rebuild the two-track disc. --identity tests an unedited round trip outside build/."""
import argparse
import filecmp
import shutil
import subprocess
import tempfile
from pathlib import Path

import check_rom
import insert
from disc import ROOT, TRACK1, find_file

TRACK2 = ROOT / "rom/Psychometrer Eiji (Japan) (Track 2).bin"
CUE = ROOT / "rom/Psychometrer Eiji (Japan).cue"
TOOLS = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"
IMAGE = "psychometrer_en.bin"
SHEET = "psychometrer_en.cue"
MARKER = ROOT / "build/marker"


def split_tracks(folder):
    """Keep Track 1 suitable for xdelta and the 150-sector pregap on Track 2."""
    image = folder / IMAGE
    boundary = image.stat().st_size - TRACK2.stat().st_size
    with image.open("r+b") as disc, (folder / TRACK2.name).open("wb") as audio:
        disc.seek(boundary)
        shutil.copyfileobj(disc, audio)
        disc.truncate(boundary)
    (folder / SHEET).write_text(
        f'FILE "{IMAGE}" BINARY\n'
        '  TRACK 01 MODE2/2352\n'
        '    INDEX 01 00:00:00\n'
        f'FILE "{TRACK2.name}" BINARY\n'
        '  TRACK 02 AUDIO\n'
        '    INDEX 00 00:00:00\n'
        '    INDEX 01 00:02:00\n',
        encoding="ascii",
    )


def patch_english(folder):
    """SCRIPT.DAT follows XA.DAT, the last data file: no original file moves (the EXE uses fixed sectors)."""
    lba, size = find_file("XA.DAT")
    lba += size // 2048
    insert.patch_english(folder / "tree", lba)
    layout = folder / "layout.xml"
    xml = layout.read_text(encoding="utf-8")
    dummy = '<dummy sectors="150" type="0"/>'
    if xml.count(dummy) != 1:
        raise SystemExit("unexpected layout.xml: no single end dummy")
    # A fixed date, or each build stamps its own time into the directory sector.
    entry = '<file name="SCRIPT.DAT" type="data" date="19981214000000"/>'
    layout.write_text(xml.replace(dummy, entry + '\n            ' + dummy),
                      encoding="utf-8")
    return lba


def build(identity=False, marker=False):
    check_rom.check()
    work = ROOT / "work"
    work.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        folder = Path(tmp)
        # Relative tree paths keep the XML tied to this run's extracted files.
        subprocess.run([TOOLS / "dumpsxiso.exe", "-q", "-x", "tree", "-s", "layout.xml", CUE],
                       cwd=folder, check=True)
        if marker:
            insert.patch(folder / "tree")
        elif not identity:
            lba = patch_english(folder)
        subprocess.run([TOOLS / "mkpsxiso.exe", "-q", "-y", "-o", IMAGE, "-c", "combined.cue", "layout.xml"],
                       cwd=folder, check=True)
        split_tracks(folder)
        if not filecmp.cmp(TRACK2, folder / TRACK2.name, shallow=False):
            raise SystemExit("Track 2 differs from the original audio or pregap")
        if identity:
            if not filecmp.cmp(TRACK1, folder / IMAGE, shallow=False):
                raise SystemExit("Track 1 differs from the original data track")
            print("Identity OK: both rebuilt tracks are byte-identical to the originals.")
        else:
            if not marker and find_file("SCRIPT.DAT", folder / IMAGE)[0] != lba:
                raise SystemExit("mkpsxiso put SCRIPT.DAT at another sector than the EXE table expects")
            output = MARKER if marker else ROOT / "build"
            output.mkdir(exist_ok=True)
            for name in (IMAGE, TRACK2.name, SHEET):
                (folder / name).replace(output / name)
            print(f"Built {output / SHEET}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    kind = parser.add_mutually_exclusive_group()
    kind.add_argument("--identity", action="store_true", help="compare both tracks without writing build/")
    kind.add_argument("--marker", action="store_true", help="the phase 5 marker disc, in build/marker/")
    build(**vars(parser.parse_args()))
