"""Phase 6 gate beyond the text lint: nothing a reviewer or the graphics survey raised is left open.

    python -X utf8 tools/verify.py           # every check (tools/check.py runs it)
    python -X utf8 tools/verify.py findings  # add new Critical and Important findings to docs/review-findings.tsv

docs/review-findings.tsv has one row per Critical or Important finding of the batch, credits and movie reviews
(work/review/): report, id, sha1 of the English the reviewer saw, note. A row is closed when that English is gone, or
by a note that says why it stays.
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
# What a ruling of docs/decisions.md leaves in Japanese: the asset and each survey row that shows it.
KEPT = {"D5": ("サイコメトラーEIJI", ("G03", "M41", "M42", "M43"))}  # the logo has no official English version


def digest(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def serious(report):
    """Ids at the head of each bullet under the report's Critical and Important headings."""
    sections = dict(re.findall(r"^#+ (Critical|Important)\s*$(.*?)(?=^#+ (?:Critical|Important|Minor|Assessment)|\Z)",
                               report, re.M | re.S))
    if len(sections) < 2:
        raise ValueError("no Critical or no Important heading")
    ids = []
    for bullet in re.findall(r"^[-*] (.+)", "\n".join(sections.values()), re.M):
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
            for i in serious(p.read_text(encoding="utf-8"))]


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


def check_survey(text, drawn, signs, cues, decisions):
    """Every surveyed label has its own English for all its frames, or an exception that holds, and nothing is drawn
    unsurveyed. The rules for the table are in docs/re/graphics.md."""
    bad, images, seen = [], set(), set()
    shown = [("overlay", r["movie"], int(r["first"]), int(r["last"]), label) for r in signs
             for label in subtitles.labels(r)]
    shown += [("subtitle", r["movie"], at, at, label) for r in cues if r["speaker"] == "Sign"
              for at in [round(float(r["start"]) * subtitles.FPS)] for label in subtitles.labels(r)]
    used = set()
    for line in re.findall(r"^\| (?!ID \|).*", text, re.M):
        row = re.fullmatch(r"\| ([GM]\d\d) \| (?:(0x[0-9A-F]+)|(m\d\d) (\d+)-(\d+)) \| (.+?) \| (.+?) \|", line)
        if not row or row[1] in seen:
            bad.append(f"survey: malformed row or repeated ID: {line}")
            continue
        seen.add(row[1])
        label, how = row[6], row[7]
        offset = int(row[2], 16) if row[2] else None
        images.add(offset)
        if how == "redrawn":
            done = offset in drawn
        elif how in ("overlay", "subtitle") and row[3]:
            first, last = int(row[4]), int(row[5])
            hits = {s for s in shown if s[:2] == (how, row[3]) and s[4] == label and first <= s[2] and s[3] <= last}
            used |= hits
            frames = {f for s in hits for f in range(s[2], s[3] + 1)}
            done = bool(hits) and (how == "subtitle" or frames == set(range(first, last + 1)))
        elif re.fullmatch(r"kept: D\d+", how):  # legible Japanese: only the asset and rows KEPT gives that ruling
            asset, ids = KEPT.get(how[6:], ("", ()))
            done = row[1] in ids and asset in label and bool(re.search(rf"^\| {how[6:]} \|", decisions, re.M))
        elif re.fullmatch(r"(unreadable|Latin): .{10,}", how):  # no ruling needed, so no Japanese may be quoted
            done = not batches.JAPANESE.search(label)
        else:
            done = False
        if not done:
            bad.append(f"survey: {row[1]} {label}: {how!r} is not so")
    bad += [f"survey: image {o:#x} is redrawn but not listed" for o in sorted(set(drawn) - images)]
    bad += [f"survey: {s[0]} {s[1]} frame {s[2]} {s[4]} is not listed" for s in sorted(set(shown) - used)]
    return bad


def main():
    cues, signs = subtitles.table("movies.tsv"), subtitles.table("movie_signs.tsv")
    gfx.patch(bytearray(read_file("DATA.DAT")))  # raises when a picture can't be redrawn
    bad = check_findings() + check_chapters() + check_credits() + subtitles.cue_problems(cues)
    bad += subtitles.sign_problems(signs)
    survey, decisions = ((ROOT / "docs" / p).read_text(encoding="utf-8") for p in ("re/graphics.md", "decisions.md"))
    bad += check_survey(survey, gfx.IMAGES, signs, cues, decisions)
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
