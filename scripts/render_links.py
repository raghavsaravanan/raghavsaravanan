#!/usr/bin/env python3
"""
Render one compact link chip per entry in data/links.json into
assets/links/<id>.svg: a pixel-art version of the destination's own mark, its name in the
pixel face, and a small arrow for links that leave GitHub. The README sets them in a single
row at the bottom, each wrapped in its own link; they fade up one after another, and now and
then a glint crosses each mark in turn along the row.

The marks are redrawn from each brand's own logo at 12 pixels: bondingAI's interlocking hooks
(traced from its site icon), LinkedIn's "in" tile, Devpost's hexagon around a D, and a plain
envelope for email.

Chips are drawn at 2x and shown at half size in the README.

    python scripts/render_links.py
"""
import json
import os

from lettering import PIXEL_CAP, pixel, pixel_width
from motion import MOTION_CSS, frames
from theme import FRAME, INK, MUTED, RADIUS, REDUCED_MOTION, STROKE, gradient, write

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "data", "links.json")
OUT_DIR = os.path.join(ROOT, "assets", "links")

W, H = 412, 84
PX = 4                                 # one pixel of the label; caps are 5 pixels tall
ICON_PX = 3                            # one pixel of a mark; marks fit 12 x 12
ICON_BOX = 12 * ICON_PX
ICON_GAP, ARROW, ARROW_GAP = 18, 13, 16
STAGGER = 0.12

MARKS = {
    "bondingai": ({"o": "#8b949e", "s": INK}, [
        "...oooo...", ".oooooooo.", ".oooo.ooo.", "...oo..ooo", "ss..oo..oo", "ss...o..oo",
        "ss..s...oo", "ss..ss..oo", "sss..ss...", ".sss.ssss.", ".ssssssss.", "...ssss..."]),
    "linkedin": ({"b": "#0a66c2", "w": INK}, [
        ".bbbbbbbbbb.", "bbbbbbbbbbbb", "bbwwbbbbbbbb", "bbwwbbbbbbbb", "bbbbbbbbbbbb", "bbwwbwwwwwbb",
        "bbwwbwwbwwbb", "bbwwbwwbwwbb", "bbwwbwwbwwbb", "bbwwbwwbwwbb", "bbbbbbbbbbbb", ".bbbbbbbbbb."]),
    "devpost": ({"h": "#3fb6cf", "d": INK}, [
        "...hhhhhh...", "..h......h..", ".h........h.", "h..dddd....h", "h..d...d...h", "h..d....d..h",
        "h..d....d..h", "h..d...d...h", "h..dddd....h", ".h........h.", "..h......h..", "...hhhhhh..."]),
    "email": ({"e": "#f2cc60"}, [
        "eeeeeeeeeeee", "ee........ee", "e.e......e.e", "e..e....e..e", "e...e..e...e", "e....ee....e",
        "e..........e", "e..........e", "eeeeeeeeeeee"]),
}

CSS = ("@keyframes rise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
       ".f{opacity:0;animation:rise .45s ease-out both}")


def sprite(x, y, rows, colors, px):
    """Pixel art from rows of keys, top-left at (x, y); `colors` maps each key to a color."""
    paths = {}
    for j, row in enumerate(rows):
        for i, key in enumerate(row):
            if key in colors:
                paths.setdefault(colors[key], []).append(f"M{x + i * px} {y + j * px}h{px}v{px}h{-px}z")
    return "".join(f'<path fill="{color}" d="{"".join(d)}" shape-rendering="crispEdges"/>'
                   for color, d in paths.items())


def arrow(x, y, color=MUTED):
    """A north-east arrow drawn in the label's pixels."""
    rows = ["..####", "....##", "...#.#", "..#..#", ".#....", "#....."]
    return sprite(x, y, rows, {"#": color}, ARROW / len(rows))


def glint(icon_x, icon_y, rows, index):
    """A diagonal glint across the mark's own pixels; each chip a beat after the one before."""
    layers = []
    for d in range(0, len(rows) + len(rows[0]), 3):
        cells = [f"M{icon_x + c * ICON_PX} {icon_y + r * ICON_PX}h{ICON_PX}v{ICON_PX}h{-ICON_PX}z"
                 for r, row in enumerate(rows) for c, key in enumerate(row) if key != "." and r + c in (d, d + 1)]
        layers.append(f'<path fill="#ffffff" fill-opacity="0.55" d="{"".join(cells)}" shape-rendering="crispEdges"/>'
                      if cells else "")
    return frames(layers + [""] * (24 - len(layers)), 12.0, 3.0 + index * 0.45)


def chip(link, delay, index=0):
    # Mark, label and arrow are centered together.
    cap = PX * PIXEL_CAP
    colors, rows = MARKS[link["id"]]
    external = not link["url"].startswith("mailto:")
    name_w = pixel_width(link["label"], PX, bold=True)
    total = ICON_BOX + ICON_GAP + name_w + (ARROW_GAP + ARROW if external else 0)
    x = round((W - total) / 2)
    bottom = (H + cap) // 2
    icon_x = x + (ICON_BOX - len(rows[0]) * ICON_PX) // 2
    icon_y = (H - len(rows) * ICON_PX) // 2
    name_x = x + ICON_BOX + ICON_GAP
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f"<style>{CSS}{MOTION_CSS}{REDUCED_MOTION}</style>",
        gradient(H),
        f'<g class="f" style="animation-delay:{delay:.2f}s">',
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{RADIUS - 1}" fill="url(#bg)" stroke="{FRAME}" '
        f'stroke-width="{STROKE}"/>',
        sprite(icon_x, icon_y, rows, colors, ICON_PX),
        pixel(name_x, bottom, link["label"], PX, INK, bold=True),
    ]
    if external:
        parts.append(arrow(name_x + name_w + ARROW_GAP, (H - cap) / 2 + (cap - ARROW) / 2))
    parts.append("</g>" + glint(icon_x, icon_y, rows, index) + "</svg>")
    write(os.path.join(OUT_DIR, f'{link["id"]}.svg'), parts)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for i, link in enumerate(json.load(open(SRC))):
        chip(link, 0.2 + i * STAGGER, i)


if __name__ == "__main__":
    main()
