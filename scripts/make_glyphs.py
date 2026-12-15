#!/usr/bin/env python3
"""
Turn the two pixel typefaces the cards are set in into bitmaps, in
data/pixelfont.json, so the cards can draw text as whole square pixels: the same
on every device, with no font to load (GitHub serves README images through a
proxy that blocks external font files).

  display  Silkscreen, regular and bold (SIL Open Font License): names, buttons, big numbers
  mono     Departure Mono (SIL Open Font License): everything else

Each character is stored as [advance, rows]: rows run top to bottom, starting
`top` pixels above the baseline, '#' for ink. Only needs rerunning to change a
typeface or the character set, so the daily workflow stays stdlib-only.

    uv run --with fonttools scripts/make_glyphs.py
"""
import json
import os

from fontTools.pens.pointInsidePen import PointInsidePen
from fontTools.ttLib import TTFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FONTS = os.path.join(ROOT, "source", "fonts")
OUT = os.path.join(ROOT, "data", "pixelfont.json")

# face: (font pixel in font units, rows kept above / below the baseline, {weight: file})
FACES = {
    "display": (125, 7, 2, {"regular": "Silkscreen-Regular.ttf", "bold": "Silkscreen-Bold.ttf"}),
    "mono": (50, 11, 3, {"regular": "DepartureMono-Regular.otf"}),
}
CHARS = [chr(c) for c in range(0x20, 0x7F)] + list("·–—‘’“”…•×→↗éáíóúñüö")


def bitmaps(path, unit, top, bottom):
    font = TTFont(path)
    cmap, glyphs = font.getBestCmap(), font.getGlyphSet()
    out = {}
    for char in CHARS:
        if ord(char) not in cmap:
            continue
        glyph = glyphs[cmap[ord(char)]]
        assert glyph.width % unit == 0, (path, char)
        rows = []
        for y in range(top - 1, -bottom - 1, -1):
            row = ""
            for x in range(glyph.width // unit):
                pen = PointInsidePen(glyphs, ((x + .5) * unit, (y + .5) * unit))
                glyph.draw(pen)
                row += "#" if pen.getResult() else "."
            rows.append(row)
        out[char] = [glyph.width // unit, rows]
    return out


def main():
    out = {}
    for face, (unit, top, bottom, files) in FACES.items():
        out[face] = {"top": top, **{weight: bitmaps(os.path.join(FONTS, name), unit, top, bottom)
                                    for weight, name in files.items()}}
    with open(OUT, "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"wrote {OUT} ({os.path.getsize(OUT) // 1024} KB)")


if __name__ == "__main__":
    main()
