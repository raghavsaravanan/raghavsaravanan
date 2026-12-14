#!/usr/bin/env python3
"""
Render one compact link chip per entry in data/links.json into
assets/links/<id>.svg. The README sets them in a single row at the bottom,
each wrapped in its own link; they fade up one after another.

Chips are drawn at 2x and shown at half size in the README.

    python scripts/render_links.py
"""
import json
import os

from lettering import wordmark, wordmark_width
from theme import CYAN, FRAME, INK, REDUCED_MOTION, gradient, write

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "data", "links.json")
OUT_DIR = os.path.join(ROOT, "assets", "links")

W, H = 412, 84
CAP_H = 20                             # cap height of the label
TRACK = 9
ARROW, ARROW_GAP = 13, 20
STAGGER = 0.12

CSS = ("@keyframes rise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
       ".f{opacity:0;animation:rise .45s ease-out both}")


def chip(link, delay):
    # Label and arrow are centered together.
    name_w = wordmark_width(link["label"], CAP_H, TRACK)
    x = (W - name_w - ARROW_GAP - ARROW) / 2
    top, bottom = (H - CAP_H) / 2, (H + CAP_H) / 2
    ax, ay = x + name_w + ARROW_GAP, top + (CAP_H - ARROW) / 2
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f"<style>{CSS}{REDUCED_MOTION}</style>",
        gradient(H),
        f'<g class="f" style="animation-delay:{delay:.2f}s">',
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="url(#bg)" stroke="{FRAME}" stroke-width="2"/>',
        wordmark(x, bottom, link["label"], CAP_H, INK, weight=2.4, track=TRACK),
        f'<path d="M{ax:.1f} {ay + ARROW:.1f}l{ARROW} -{ARROW}m-{ARROW - 3} 0h{ARROW - 3}v{ARROW - 3}" '
        f'fill="none" stroke="{CYAN}" stroke-width="2.6"/>',
        "</g></svg>",
    ]
    write(os.path.join(OUT_DIR, f'{link["id"]}.svg'), parts)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for i, link in enumerate(json.load(open(SRC))):
        chip(link, 0.2 + i * STAGGER)


if __name__ == "__main__":
    main()
