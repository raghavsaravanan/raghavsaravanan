#!/usr/bin/env python3
"""
Render one compact link chip per entry in data/links.json into
assets/links/<id>.svg. The README sets them in a single row under the header,
each wrapped in its own link; they fade up one after another.

Chips are drawn at 2x and shown at half size in the README.

    python scripts/render_links.py
"""
import json
import os

from theme import CYAN, FONT, FRAME, INK, MUTED, REDUCED_MOTION, esc, gradient, write

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "data", "links.json")
OUT_DIR = os.path.join(ROOT, "assets", "links")

W, H = 412, 84
SIZE = 28
CHAR = SIZE * 0.6
STAGGER = 0.12

CSS = ("@keyframes rise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
       ".f{opacity:0;animation:rise .45s ease-out both}")


def chip(link, delay):
    # "❯ label ↗", centered; textLength keeps it centered in any monospace font.
    text_len = (len(link["label"]) + 4) * CHAR
    x = (W - text_len) / 2
    y = H / 2 + SIZE * 0.36
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">',
        f"<style>{CSS}{REDUCED_MOTION}</style>",
        gradient(H),
        f'<g class="f" style="animation-delay:{delay:.2f}s">',
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="url(#bg)" stroke="{FRAME}" stroke-width="2"/>',
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{SIZE}" xml:space="preserve" textLength="{text_len:.1f}" '
        f'lengthAdjust="spacingAndGlyphs"><tspan fill="{CYAN}">&#10095;</tspan> '
        f'<tspan fill="{INK}" font-weight="700">{esc(link["label"])}</tspan> <tspan fill="{MUTED}">&#8599;</tspan></text>',
        "</g></svg>",
    ]
    write(os.path.join(OUT_DIR, f'{link["id"]}.svg'), parts)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for i, link in enumerate(json.load(open(SRC))):
        chip(link, 0.2 + i * STAGGER)


if __name__ == "__main__":
    main()
