#!/usr/bin/env python3
"""
Extract outlines of the small-text typeface (Jura, SIL Open Font License) into
data/glyphs.json, so the cards can draw text as vector shapes: the same on every
device, with no font to load. Only needs rerunning to change the typeface, the
weights or the character set, so the daily workflow stays stdlib-only.

    uv run --with fonttools scripts/make_glyphs.py
"""
import json
import os

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FONT = os.path.join(ROOT, "source", "fonts", "Jura.ttf")
OUT = os.path.join(ROOT, "data", "glyphs.json")

WEIGHTS = {"regular": 560, "bold": 700}
CHARS = [chr(c) for c in range(0x20, 0x7F)] + list("·–—‘’“”…•×éáíóúñüö")


def main():
    out = {}
    for name, weight in WEIGHTS.items():
        font = instantiateVariableFont(TTFont(FONT), {"wght": weight})
        cmap, glyphs, scale = font.getBestCmap(), font.getGlyphSet(), 1000 / font["head"].unitsPerEm
        out[name] = {}
        for char in CHARS:
            if ord(char) not in cmap:
                continue
            glyph = glyphs[cmap[ord(char)]]
            pen = SVGPathPen(glyphs, ntos=lambda v: str(round(v)))
            glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, 0, 0)))    # 1000 units per em, y down
            out[name][char] = [round(glyph.width * scale), pen.getCommands()]
    with open(OUT, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=0)
    print(f"wrote {OUT} ({os.path.getsize(OUT) // 1024} KB)")


if __name__ == "__main__":
    main()
