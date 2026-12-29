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


def greedy(part, columns):
    out = []
    line = re.match(" *", part)[0]  # leading spaces of a paragraph are kept as an indent
    for word in part.split():
        gap = "" if not visible(line).strip() else " "
        if gap and len(visible(line)) + 1 + len(visible(word)) > columns:
            out.append(line)
            line, gap = "", ""
        line += gap + word
    return out + [line]


def wrap(text):
    """Lines of at most COLUMNS visible letters, each as full as possible, but no last line of a single word when
    slightly shorter lines before it avoid that."""
    out = []
    for part in text.split("{br}"):
        # A code sticks to the word it touches.
        part = re.sub(r" (\{[^}]*\}) ", r" \1", part)  # "the {color:02} knife": one space, not two
        lines = greedy(part, COLUMNS)
        for columns in range(COLUMNS - 1, COLUMNS // 2, -1):
            if len(lines) == 1 or len(lines[-1].split()) > 1:
                break
            shorter = greedy(part, columns)
            if len(shorter) > len(lines):
                break
            if len(shorter[-1].split()) > 1:
                lines = shorter
        out += lines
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
                out += chunks(page)
                joined = sentence.lstrip()
            page = joined
        out += chunks(page)
    return out


JOINING = {"and", "but", "or", "so", "because", "when", "if", "that", "who", "which", "where", "while", "after",
           "before", "until", "since", "than", "as", "for", "with", "in", "on", "at", "from", "to", "by", "of"}


def clause_break(text):
    """A sentence of two pages: the two halves cut after a comma or the like, else before a joining word, as evenly
    as possible and never inside a coloured term. None if no such cut fits."""
    for joining in (False, True):
        cuts = []
        for m in re.finditer(" ", text):
            left, right = text[:m.start()], text[m.end():]
            codes = re.findall(r"\{color:(..)\}", left)
            lone = min(len(visible(left)), len(visible(right))) < 12
            if lone or codes and codes[-1] != "00" or right.startswith("{color:00}"):
                continue
            word = visible(right).split()[0].strip(",.\"'").lower()
            if word not in JOINING if joining else not re.search(r"([,;:]|\.\.\.|--)[\"')]*$", visible(left)):
                continue
            pair = [wrap(left), wrap(right)]
            if max(map(len, pair)) <= LINES:
                cuts.append((abs(len(visible(left)) - len(visible(right))), pair))
        if cuts:
            return min(cuts)[1]
    return None


def chunks(text):
    """A sentence longer than a page: cut it at a clause, or balance it, so no page holds one stray word."""
    lines = wrap(text)
    count = -(-len(lines) // LINES)
    if count == 1:
        return [lines]
    if count == 2 and clause_break(text):
        return clause_break(text)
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
    out = [f"no space before the coloured words: {m[0]!r}" for m in re.finditer(r"\w[.!?,;:]\{color:\d+\}\w", text)]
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
    assert wrap("Sounded like it came from in here.") == ["Sounded like it came from", "in here."]
    assert wrap("Somebody fired a shot nearby, extraordinarily") == ["Somebody fired a shot", "nearby, extraordinarily"]
    assert wrap("Won't move. Incomprehensibilities.") == ["Won't move.", "Incomprehensibilities."]
    term = "Tests have shown: When exposed to a {color:02}sound signal of a specific frequency{color:00}, they"
    assert [len(p) for p in pages(term + " will attack.")] == [1, 3]  # the term stays on one page
    assert pages("A person with an iron will leaves shallow marks when he cuts his own throat with a long blade.")[1][
        0].startswith("when")
    assert problems("I have.{color:02}Kyoto{color:00}!")
    assert problems("x" * 29) and problems("a{br}b{br}c{br}d") == []


if __name__ == "__main__":
    demo()
    for page in pages(" ".join(sys.argv[1:])):
        print("+" + "-" * COLUMNS + "+")
        for line in page:
            print("|" + visible(even(line)).ljust(COLUMNS) + "|")
