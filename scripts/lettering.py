"""
The lettering on the cards: two pixel typefaces, drawn as whole square pixels on
the same grid as the farm's pixel art, from the bitmaps in data/pixelfont.json.

pixel(): Silkscreen, upper case. For names, buttons and big numbers.
label(): Departure Mono, a terminal face. For everything else.

Sizes are given as `px`, the side of one font pixel in SVG units, in steps of half a unit.
The cards are drawn at 2x and shown at about half size, so the type scale is:

  display    pixel(), Silkscreen Bold: names, titles, big numbers
  BODY_PX    label() at 2.5: descriptions, the statement, features, tags, about 13.5px on screen
  META_PX    label() at 2, Departure Mono's native 11px: commands, dates, captions, chart labels
"""
import functools
import json
import os

FACES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "pixelfont.json")))
PIXEL_CAP = 5                          # Silkscreen cap height, in pixels
TEXT_PX = META_PX = 2
BODY_PX = 2.5
BODY_LINE = 42                         # line pitch for BODY_PX paragraphs


@functools.lru_cache(maxsize=None)
def _bitmap(face, char, bold):
    """(advance, rows) for one character. A face without a bold weight is emboldened by
    smearing each pixel one to the right, as bitmap terminals do."""
    if face == "display":
        char = char.upper()
    weights = FACES[face]
    glyphs = weights["bold" if bold and "bold" in weights else "regular"]
    advance, rows = glyphs.get(char) or glyphs["?"]
    if bold and "bold" not in weights:
        rows = ["".join("#" if "#" in (row[i:i + 1], row[i - 1:i]) else "." for i in range(len(row) + 1))
                for row in rows]
        advance += 1
    return advance, rows


def _ink(face, runs):
    """(first, last) inked column of a line of runs, in pixels from the pen start."""
    first = last = None
    pen = 0
    for text, _, bold in runs:
        for char in text:
            advance, rows = _bitmap(face, char, bold)
            cols = [x for row in rows for x, bit in enumerate(row) if bit == "#"]
            if cols:
                first = pen + min(cols) if first is None else first
                last = pen + max(cols)
            pen += advance
    return first or 0, last if last is not None else -1


def snap(px):
    """Font pixels come in half-unit steps; whole ones stay integers, keeping the paths short."""
    px = round(px * 2) / 2
    return int(px) if px.is_integer() else px


def _set(face, x, baseline, runs, px, anchor, attrs, letter=None):
    """
    Draw `runs` of (text, color, bold) on one line. Ink starts exactly at `x` (or centers
    or ends on it), snapped to whole units so every pixel lands on the grid. `letter(i)`
    may return extra attributes for each letter, e.g. a class to bring them in one by one.
    """
    px = snap(px)
    first, last = _ink(face, runs)
    x = round(x - {"start": 0, "middle": .5, "end": 1}[anchor] * (last - first + 1) * px - first * px)
    top = round(baseline) - FACES[face]["top"] * px
    out, pen, i = [], 0, 0
    for text, color, bold in runs:
        letters = []
        for char in text:
            advance, rows = _bitmap(face, char, bold)
            d = ""
            for j, row in enumerate(rows):
                k = 0
                while k < len(row):
                    if row[k] == "#":
                        n = len(row[k:]) - len(row[k:].lstrip("#"))
                        d += f"M{x + (pen + k) * px} {top + j * px}h{n * px}v{px}h{-n * px}z"
                        k += n
                    else:
                        k += 1
            letters.append(d)
            pen += advance
        if letter:
            out.append(f'<g fill="{color}">' + "".join(
                f'<path d="{d}" {letter(i + n)}/>' for n, d in enumerate(letters) if d) + "</g>")
            i += len(letters)
        elif "".join(letters):
            out.append(f'<path fill="{color}" d="{"".join(letters)}"/>')
    return f'<g{" " + attrs if attrs else ""} shape-rendering="crispEdges">{"".join(out)}</g>'


def _runs(text, color, bold):
    return [(text, color, bold)] if isinstance(text, str) else text


def pixel_width(text, px, bold=False):
    """Inked width of display text set with pixels `px` units square."""
    first, last = _ink("display", _runs(text, None, bold))
    return (last - first + 1) * snap(px)


def pixel(x, baseline, text, px, color, bold=False, anchor="start", attrs="", letter=None):
    """Text in Silkscreen, upper case, standing on `baseline`; caps are 5 pixels of `px` units."""
    return _set("display", x, baseline, _runs(text, color, bold), px, anchor, attrs, letter)


def label_width(text, px=TEXT_PX, bold=False):
    """Inked width of `text` (a string, or (string, color, bold) runs) in Departure Mono."""
    first, last = _ink("mono", _runs(text, None, bold))
    return (last - first + 1) * snap(px)


def label(x, baseline, text, color, px=TEXT_PX, bold=False, anchor="start", attrs=""):
    """
    Small text in Departure Mono, standing on `baseline`; caps are 8 pixels of `px` units.
    `text` is a string, or a list of (string, color, bold) runs set on one line.
    """
    return _set("mono", x, baseline, _runs(text, color, bold), px, anchor, attrs)


def wrap(text, width, px=TEXT_PX):
    """Break text into lines no wider than `width`."""
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if lines[-1] and label_width(longer, px) > width:
            lines.append(word)
        else:
            lines[-1] = longer
    return lines
