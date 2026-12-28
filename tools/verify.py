"""Phase 6 gate beyond the text lint: nothing a reviewer or the graphics survey raised is left open.

    python -X utf8 tools/verify.py           # every check (tools/check.py runs it)
    python -X utf8 tools/verify.py findings  # add new Important findings to docs/review-findings.tsv

docs/review-findings.tsv has one row per Important finding of the batch, credits and movie reviews (work/review/):
report, id, sha1 of the English the reviewer saw, note. A row is closed when that English is gone, or by a note
that says why it stays.
"""
import hashlib
import re
import sys
import tempfile
from pathlib import Path

import batches
import credits
import gfx
import subtitles
from disc import ROOT, read_file

REVIEW = ROOT / "work/review"
LEDGER = ROOT / "docs/review-findings.tsv"
CHAPTERS = ROOT / "work/qa/story/chapters"


def digest(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def important(report):
    """Ids at the head of each bullet under the report's Important heading."""
    section = re.search(r"^#+ Important\s*$(.*?)(?=^#+ (?:Minor|Assessment)|\Z)", report, re.M | re.S)
    if not section:
        raise ValueError("no Important heading")
    ids = []
    for bullet in re.findall(r"^[-*] (.+)", section[1], re.M):
        head = re.match(r"\*\*(.+?)\*\*|`(.+?)`", bullet)
        found = re.findall(r"s\d\d_[0-9A-F]{4,}|system_[0-9A-F]+|m\d\d \d+\.\d\d|\b\d+\b(?!\.)", head[0]) if head else []
        if not found:
            raise ValueError(f"no id in finding: {bullet[:80]}")
        ids += found
    return ids


def current():
    """{(kind, id): sha1s of the English now there}; a movie line's time can change, so any line of its movie counts."""
    now = {("script", k): {digest(e.get("en") or "")} for k, e in batches.index().items()}
    for n, text in enumerate(credits.rows(), 1):
        now["credits", str(n)] = {digest(text)}
    for r in subtitles.table("movies.tsv") + subtitles.table("movie_signs.tsv"):
        now.setdefault(("movies", r["movie"]), set()).add(digest(r["en"]))
    return now


def key(report, finding):
    kind = report.rstrip("0123456789")  # movies2 is a second review of the movies
    return (kind, finding.split()[0]) if kind in ("credits", "movies") else ("script", finding)


def ledger():
    return [line.split("\t") for line in LEDGER.read_text(encoding="utf-8").splitlines()[1:]]


def open_findings(rows, now):
    return [f"{report} {finding}: still the English the reviewer rejected" for report, finding, seen, note in rows
            if not note and seen in now.get(key(report, finding), {seen})]


def reported():
    return [(p.name.removesuffix(".report.md"), i) for p in sorted(REVIEW.glob("*.report.md"))
            for i in important(p.read_text(encoding="utf-8"))]


def add_findings():
    """The English each review saw: batch hashes, or the text of the reviewed table."""
    rows = ledger() if LEDGER.exists() else []
    known = {tuple(r[:2]) for r in rows}
    for report, finding in reported():
        if (report, finding) in known:
            continue
        seen = [line.split("\t") for line in (REVIEW / f"{report}.txt").read_text(encoding="utf-8").splitlines()]
        if report.startswith("credits"):
            sha = digest(seen[int(finding)][1])
        elif report.startswith("movies"):
            sha = next(digest(r[6]) for r in seen if finding.split() == r[:2])
        else:
            hashes = (REVIEW / f"{report}.txt.hashes").read_text(encoding="utf-8").splitlines()
            sha = dict(line.split("\t") for line in hashes)[finding]
        rows.append([report, finding, sha, ""])
        known.add((report, finding))
    LEDGER.write_text("report\tid\tseen\tnote\n" + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8",
                      newline="\n")
    return rows


def check_findings():
    rows = ledger()
    known = {tuple(r[:2]) for r in rows}
    return open_findings(rows, current()) + [f"{r} {i}: not in {LEDGER.name} (run verify.py findings)"
                                             for r, i in reported() if (r, i) not in known]


def check_chapters():
    """The reviewed chapter files are what the script says now."""
    if not CHAPTERS.exists():
        print(f"no {CHAPTERS.relative_to(ROOT)} in this clone: chapter copies not compared")
        return []
    with tempfile.TemporaryDirectory() as folder:
        fresh = Path(folder)
        if batches.chapters(ROOT / "docs/synopsis.md", fresh):
            return ["chapters: entries in no chapter"]
        names = {p.name for d in (fresh, CHAPTERS) for p in d.glob("*.txt")}
        return [f"{n}: differs from the reviewed copy (batches.py chapters, then a story review)" for n in sorted(names)
                if not ((fresh / n).exists() and (CHAPTERS / n).exists()
                        and (fresh / n).read_bytes() == (CHAPTERS / n).read_bytes())]


def check_credits():
    credits.patch(bytearray(read_file("DATA.DAT")))  # raises on a line count or width mismatch
    return [f"credits.tsv line {n}: Japanese left" for n, r in enumerate(subtitles.table("credits.tsv"), 2)
            if batches.JAPANESE.search(r["jp"].replace("・", "") if r["en"] == "=" else r["en"]) or not r["en"]]


def check_survey(text, drawn, signs, cues):
    """Every surveyed item is redrawn, overlaid, subtitled or kept for a reason, and nothing is drawn unsurveyed."""
    bad, images, overlaid = [], set(), set()
    for where, _, how in re.findall(r"^\| ((?:0x|m\d\d).*?) \| (.*?) \| (.*?) \|$", text, re.M):
        if where.startswith("0x"):
            images.add(int(where, 16))
        name, _, frames = where.partition(" ")
        if how.startswith("kept: ") and len(how) > 10:
            done = not where.startswith("0x") or int(where, 16) not in drawn
        elif how == "redrawn":
            done = int(where, 16) in drawn
        elif how in ("overlay", "subtitle"):
            first, last = map(int, frames.split("-"))
            if how == "overlay":
                hits = [(int(r["first"]), int(r["last"])) for r in signs if r["movie"] == name]
                hits = [h for h in hits if first <= h[0] and h[1] <= last]
                overlaid |= {(name, *h) for h in hits}
                done = set(range(first, last + 1)) <= {f for a, b in hits for f in range(a, b + 1)}
            else:
                done = any(r["movie"] == name and r["speaker"] == "Sign"
                           and first <= round(float(r["start"]) * subtitles.FPS) <= last for r in cues)
        else:
            done = False
        if not done:
            bad.append(f"survey: {where}: {how!r} is not so")
    bad += [f"survey: image {o:#x} is redrawn but not listed" for o in sorted(set(drawn) - images)]
    bad += [f"survey: overlay {r['movie']} frame {r['first']} is not listed" for r in signs
            if (r["movie"], int(r["first"]), int(r["last"])) not in overlaid]
    return bad


def main():
    cues, signs = subtitles.table("movies.tsv"), subtitles.table("movie_signs.tsv")
    gfx.patch(bytearray(read_file("DATA.DAT")))  # raises when a picture can't be redrawn
    bad = check_findings() + check_chapters() + check_credits() + subtitles.cue_problems(cues)
    bad += subtitles.sign_problems(signs)
    bad += check_survey((ROOT / "docs/re/graphics.md").read_text(encoding="utf-8"), gfx.IMAGES, signs, cues)
    print(f"verify: {len(ledger())} findings, {len(cues)} subtitles, {len(signs)} overlays, {len(bad)} problems")
    print("\n".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["findings"]:
        print(*open_findings(add_findings(), current()), sep="\n")
    elif sys.argv[1:]:
        sys.exit(__doc__)
    else:
        sys.exit(main())
