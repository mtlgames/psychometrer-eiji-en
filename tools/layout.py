"""Lay flowing English out for the dialogue box: 28 letters x 3 lines a page, two letters per 14 px sprite.

    python -X utf8 tools/layout.py "text with {color:02}codes{color:00}"   # show the pages

`en` holds paragraphs. {br} forces a line break, {page} a page. Everything else is wrapped here: extra pages open
at a sentence end when one is near. Each run between codes must have an even length, so an odd run hands a space or
punctuation mark over the code (the colour of a space can't be seen).
"""
import re
import sys

COLUMNS, LINES = 28, 3
CODE = re.compile(r"(\{(?:color|speed):[0-9A-F]{2}\})")


def visible(text):
    return CODE.sub("", text)


def wrap(text):
    """Greedy lines of at most COLUMNS visible letters."""
    out = []
    for part in text.split("{br}"):
        # A code sticks to the word it touches. Leading spaces of a paragraph are kept as an indent.
        part = re.sub(r" (\{[^}]*\}) ", r" \1", part)  # "the {color:02} knife": one space, not two
        indent = re.match(" *", part)[0]
        line = indent
        for word in part.split():
            gap = "" if not visible(line).strip() else " "
            if gap and len(visible(line)) + 1 + len(visible(word)) > COLUMNS:
                out.append(line)
                line, gap = "", ""
            line += gap + word
        out.append(line)
    return out


def sentence_end(line):
    return bool(re.search(r"[.!?][\"')]*$", visible(line)))


def split_sentences(text):
    return re.split(r"(?<=[.!?])(?=(?:\{color:00\})? )|(?<=[.!?][\"'])(?= )", text)


def pages(text):
    """[[line, ..], ..] for one text field."""
    out = []
    for block in text.split("{page}"):
        block = block.strip()
        lines = wrap(block)
        if len(lines) <= LINES:
            out.append(lines)
            continue
        # Too long for a page: fill pages with whole sentences, then split what is still too long line by line.
        page = ""
        for sentence in split_sentences(block):
            joined = page + sentence if page else sentence.lstrip()
            if page and len(wrap(joined)) > LINES:
                out += chunks(wrap(page))
                joined = sentence.lstrip()
            page = joined
        out += chunks(wrap(page))
    return out


def chunks(lines):
    """A sentence longer than a page: balance it, so no page holds one stray word."""
    count = -(-len(lines) // LINES)
    if count == 1:
        return [lines]
    size, extra = divmod(len(lines), count)
    result, at = [], 0
    for i in range(count):
        n = size + (i < extra)
        result.append(lines[at:at + n])
        at += n
    return result


def even(line):
    """Move one letter over a code wherever the run before it has an odd length."""
    runs = CODE.split(line)
    for i in range(0, len(runs) - 2, 2):
        if len(runs[i]) % 2 == 0:
            continue
        following = next((j for j in range(i + 2, len(runs), 2) if runs[j]), None)
        if runs[i][-1] == " " and following:
            runs[i], runs[i + 2] = runs[i][:-1], " " + runs[i + 2]
        elif following and not runs[following][0].isalnum():
            runs[i], runs[following] = runs[i] + runs[following][0], runs[following][1:]
        elif following and not runs[i][-1].isalnum():
            runs[i], runs[i + 2] = runs[i][:-1], runs[i][-1] + runs[i + 2]
        # else a blank pad follows: only at the end of a line, or between two letters (problems() reports it)
    return "".join(runs)


def compose(texts):
    """Lay out texts the game draws one after another without clearing the box. Pages are joined by form feeds,
    lines by newlines; each text but the last ends where the next starts: a new line, or a new page if it won't fit."""
    laid = [[[even(line) for line in page] for page in pages(t)] for t in texts]
    out, row = [], 0
    for i, span in enumerate(laid):
        row = (row if len(span) == 1 else 0) + len(span[-1])
        text = "\f".join("\n".join(page) for page in span)
        if i + 1 < len(laid):
            if row + len(laid[i + 1][0]) > LINES:
                text, row = text + "\f", 0
            else:
                text += "\n"
        out.append(text)
    return out


def lay_out(text):
    """One text on its own, ready for insert.encode."""
    return compose([text])[0]


def overflows(drawn):
    """What leaves the box when `drawn` (composed texts, concatenated) is printed from the top left."""
    out = []
    for page in drawn.split("\f"):
        lines = [visible(line) for line in page.split("\n")]
        if lines and not lines[-1]:
            lines.pop()
        if len(lines) > LINES or any(len(line) > COLUMNS for line in lines):
            out.append(f"page over {COLUMNS}x{LINES}: {lines}")
    return out


def problems(text):
    out = []
    for page in pages(text):
        if len(page) > LINES:
            out.append(f"page has {len(page)} lines, the box {LINES}")
        for line in map(even, page):
            if len(visible(line)) > COLUMNS:
                out.append(f"line over {COLUMNS} letters: {visible(line)!r}")
            runs = CODE.split(line)
            if any(len(run) % 2 and any(runs[i * 2 + 2::2]) for i, run in enumerate(runs[::2])):
                out.append(f"code inside a word leaves a gap: {line!r}")
    return out


def demo():
    assert pages("One two.") == [["One two."]]
    first, rest = "I asked, but nobody at the club would talk to me about it at all.", "Then we go home and try again tomorrow."
    assert [" ".join(p) for p in pages(f"{first} {rest}")] == [first, rest]
    assert [len(p) for p in pages("word " * 20)] == [2, 2]  # one long sentence: no stray last word
    for s in ("Find {color:02}knife{color:00}. Now.", "the {color:02}knife{color:00}", "Find the {color:02}Joker{color:00}, ok"):
        assert not problems(s), (s, even(s))
        assert visible(even(s)) == visible(s)
    assert problems("x" * 29) and problems("a{br}b{br}c{br}d") == []


if __name__ == "__main__":
    demo()
    for page in pages(" ".join(sys.argv[1:])):
        print("+" + "-" * COLUMNS + "+")
        for line in page:
            print("|" + visible(even(line)).ljust(COLUMNS) + "|")
