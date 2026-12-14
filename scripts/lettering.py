"""
The two kinds of lettering on the cards, both drawn as vector shapes.

wordmark(): a single-stroke capital alphabet built on the CARVIS wordmark (its C, A,
R, V, I and S are the originals): 16 units tall, round bowls, open forms, one line
weight. For names and big numbers.

label(): small text in Jura, from the outlines in data/glyphs.json.
"""
import json
import os
import re

GLYPHS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "glyphs.json")))

CAP = 16
STROKES = {                            # character: (width, path)
    "A": (18, "M0 16L9 0L18 16"),
    "B": (15, "M11 8A4 4 0 0 0 11 0H0V16H11A4 4 0 0 0 11 8H0"),
    "C": (17, "M17 0H8A8 8 0 0 0 8 16H17"),
    "D": (16, "M0 0H8A8 8 0 0 1 8 16H0Z"),
    "E": (16, "M16 0H8A8 8 0 0 0 8 16H16M0 8H14"),
    "F": (14, "M14 0H4A4 4 0 0 0 0 4V16M0 8H12"),
    "G": (17, "M17 0H8A8 8 0 0 0 8 16H17V8H10"),
    "H": (15, "M0 0V16M15 0V16M0 8H15"),
    "I": (0, "M0 0V16"),
    "J": (12, "M12 0V10A6 6 0 0 1 6 16H0"),
    "K": (14, "M0 0V16M14 0L2 8L14 16"),
    "L": (13, "M0 0V12A4 4 0 0 0 4 16H13"),
    "M": (18, "M0 16V0L9 11L18 0V16"),
    "N": (15, "M0 16V0L15 16V0"),
    "O": (18, "M8 0H10A8 8 0 0 1 10 16H8A8 8 0 0 1 8 0Z"),
    "P": (15, "M0 0H11A4 4 0 0 1 11 8H0V16"),
    "Q": (18, "M8 0H10A8 8 0 0 1 10 16H8A8 8 0 0 1 8 0ZM12 11L18 17"),
    "R": (16, "M0 0H11A4 4 0 0 1 11 8H0V16M11 8Q16 8 16 12V16"),
    "S": (17, "M17 0H4A4 4 0 0 0 4 8H13A4 4 0 0 1 13 16H0"),
    "T": (16, "M0 0H16M8 0V16"),
    "U": (16, "M0 0V8A8 8 0 0 0 16 8V0"),
    "V": (18, "M0 0L9 16L18 0"),
    "W": (24, "M0 0L6 16L12 1L18 16L24 0"),
    "X": (16, "M0 0L16 16M16 0L0 16"),
    "Y": (16, "M0 0L8 8.5L16 0M8 8.5V16"),
    "Z": (16, "M0 0H16L0 16H16"),
    "0": (14, "M7 0A7 7 0 0 1 14 7V9A7 7 0 0 1 0 9V7A7 7 0 0 1 7 0Z"),
    "1": (4, "M0 3L4 0V16"),
    "2": (14, "M0 0H10A4 4 0 0 1 10 8H4A4 4 0 0 0 0 12V16H14"),
    "3": (14, "M0 0H10A4 4 0 0 1 10 8H3M10 8A4 4 0 0 1 10 16H0"),
    "4": (15, "M11 16V0L0 11H15"),
    "5": (14, "M14 0H0V7H9.5A4.5 4.5 0 0 1 9.5 16H0"),
    "6": (14, "M12 0H7A7 7 0 0 0 0 7V11.5A4.5 4.5 0 0 0 4.5 16H9.5A4.5 4.5 0 0 0 9.5 7H0"),
    "7": (14, "M0 0H14L5 16"),
    "8": (14, "M4 8A4 4 0 0 1 4 0H10A4 4 0 0 1 10 8H4A4 4 0 0 0 4 16H10A4 4 0 0 0 10 8"),
    "9": (14, "M2 16H7A7 7 0 0 0 14 9V4.5A4.5 4.5 0 0 0 9.5 0H4.5A4.5 4.5 0 0 0 4.5 9H14"),
    ".": (0, "M0 14.4V16"),
    ",": (1, "M1 14.4V16L0 18"),
    "-": (8, "M0 8H8"),
    "+": (12, "M6 2V14M0 8H12"),
    "&": (16, "M16 16L4 4A2.5 2.5 0 0 1 8 1.5M16 8A8 8 0 0 1 8 16H4A4 4 0 0 1 4 8H8"),
    " ": (7, ""),
}


def wordmark_width(text, cap, track=7):
    widths = []
    for char in text.upper():
        if char not in STROKES:
            raise ValueError(f"no wordmark glyph for {char!r} in {text!r}; add one to STROKES in lettering.py")
        widths.append(STROKES[char][0])
    return (sum(widths) + track * (len(widths) - 1)) * cap / CAP


def wordmark(x, baseline, text, cap, color, weight=2.0, track=7, anchor="start", attrs="", letter=None):
    """
    Text in the stroke alphabet, `cap` tall, standing on `baseline`. `weight` is the line
    width and `track` the letter spacing, in 16ths of the cap height. `letter(i)` may
    return extra attributes for each letter, e.g. a class to bring them in one by one.
    """
    k = cap / CAP
    x -= {"start": 0, "middle": .5, "end": 1}[anchor] * wordmark_width(text, cap, track)
    out, pen = [], 0
    for i, char in enumerate(text.upper()):
        width, path = STROKES[char]
        if path:
            out.append(f'<g transform="translate({pen})"><path d="{path}"{" " + letter(i) if letter else ""}/></g>')
        pen += width + track
    return (f'<g{" " + attrs if attrs else ""}><g transform="translate({x:.1f} {baseline - cap:.1f}) scale({k:.4g})" '
            f'fill="none" stroke="{color}" stroke-width="{weight}" stroke-linejoin="miter">{"".join(out)}</g></g>')


def _glyph(char, bold):
    face = GLYPHS["bold" if bold else "regular"]
    return face.get(char) or face["?"]


def label_width(text, size, bold=False, track=0.02):
    return sum(_glyph(c, bold)[0] / 1000 + track for c in text) * size


def label(x, baseline, text, size, color, bold=False, anchor="start", track=0.02, attrs=""):
    """
    Small text. `text` is a string, or a list of (string, color, bold) runs set on one line.
    Glyphs are referenced by id; theme.write() adds the definitions each card needs.
    """
    runs = [(text, color, bold)] if isinstance(text, str) else text
    total = sum(label_width(t, size, b, track) for t, _, b in runs)
    x -= {"start": 0, "middle": .5, "end": 1}[anchor] * total
    out, pen, k = [], 0, size / 1000
    for chunk, fill, heavy in runs:
        uses = []
        for char in chunk:
            width, path = _glyph(char, heavy)
            if path:
                known = char if char in GLYPHS["bold" if heavy else "regular"] else "?"
                uses.append(f'<use href="#{"b" if heavy else "r"}{ord(known):x}" x="{pen:.0f}"/>')
            pen += width + track * 1000
        out.append(f'<g fill="{fill}">{"".join(uses)}</g>')
    return (f'<g{" " + attrs if attrs else ""}><g transform="translate({x:.1f} {baseline:.1f}) scale({k:.4g})">'
            f'{"".join(out)}</g></g>')


def wrap(text, size, width):
    """Break text into lines no wider than `width`."""
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if lines[-1] and label_width(longer, size) > width:
            lines.append(word)
        else:
            lines[-1] = longer
    return lines


def definitions(svg):
    """<defs> holding every glyph that label() referenced in this svg."""
    refs = sorted(set(re.findall(r'href="#([br])([0-9a-f]+)"', svg)))
    return "<defs>" + "".join(
        f'<path id="{w}{code}" d="{GLYPHS["bold" if w == "b" else "regular"][chr(int(code, 16))][1]}"/>'
        for w, code in refs) + "</defs>" if refs else ""
