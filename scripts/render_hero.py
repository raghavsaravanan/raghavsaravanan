#!/usr/bin/env python3
"""
Render the header card from data/profile.json into assets/hero.svg: the name types
itself in, the headline and a few key/value lines fade up after it, and a small
voice waveform pulses beside the name (most of the projects talk back).

Drawn at 2x and shown at half size in the README.

    python scripts/render_hero.py
"""
import json
import math
import os

from theme import CYAN, FRAME, GOLD, GREEN, INK, MUTED, SOFT_INK, TITLEBAR_H, esc, type_in, window, write

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "data", "profile.json")
OUT = os.path.join(ROOT, "assets", "hero.svg")

SCALE = 2
W = 1680
PAD = 56
CHAR = 0.6                    # monospace advance, in em
NAME_SIZE = 76
HEAD_SIZE = 32
FACT_SIZE = 28
FACT_LINE = 50
KEY_W = 13                    # characters reserved for each fact's key

BARS = 24
BAR_W, BAR_GAP, BAR_MAX = 12, 9, 150

CSS = (
    "@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}"
    ".f{opacity:0;animation:rise .5s ease-out both}"
    "@keyframes talk{0%,100%{transform:scaleY(.25)}50%{transform:scaleY(1)}}"
    ".v{transform-box:fill-box;transform-origin:center;animation:talk ease-in-out infinite}"
)


def lerp_color(a, b, t):
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


def main():
    profile = json.load(open(SRC))
    facts = profile["facts"]

    prompt_y = TITLEBAR_H * SCALE + 62
    name_y = prompt_y + 96
    head_y = name_y + 64
    rule_y = head_y + 38
    facts_y = rule_y + 58
    height = facts_y + (len(facts) - 1) * FACT_LINE + 52

    name = profile["name"]
    char_w = NAME_SIZE * CHAR
    type_css, cover, done = type_in("n", PAD, name_y, NAME_SIZE, len(name), char_w, 0.3,
                                    per_char=0.05, cursor=CYAN, keep_cursor=True)
    parts = window(W, height, "~$ cat about.md", scale=SCALE, css=CSS + type_css)

    parts.append(f'<text x="{PAD}" y="{prompt_y}" fill="{MUTED}" font-size="26">'
                 f'<tspan fill="{CYAN}">$</tspan> cat about.md</text>')
    parts.append(f'<text x="{PAD}" y="{name_y}" fill="{INK}" font-size="{NAME_SIZE}" font-weight="700" '
                 f'textLength="{len(name) * char_w:.1f}" lengthAdjust="spacingAndGlyphs">{esc(name)}</text>')
    parts.append(cover)

    # The waveform: bars of different resting heights, each pulsing on its own period,
    # so it never quite repeats. Under reduced motion they hold their resting heights.
    wave_w = BARS * (BAR_W + BAR_GAP) - BAR_GAP
    wave_x = W - PAD - wave_w
    mid = (name_y - NAME_SIZE * 0.36 + head_y - HEAD_SIZE * 0.36) / 2
    parts.append(f'<g class="f" style="animation-delay:{done:.2f}s">')
    for i in range(BARS):
        envelope = math.sin(math.pi * (i + 0.5) / BARS)
        h = BAR_MAX * (0.35 + 0.65 * envelope) * (0.6 + 0.4 * abs(math.sin(i * 1.7)))
        period = 0.7 + (i * 37 % 11) / 14
        color = lerp_color(CYAN, GREEN, i / (BARS - 1))
        parts.append(f'<rect class="v" x="{wave_x + i * (BAR_W + BAR_GAP)}" y="{mid - h / 2:.1f}" width="{BAR_W}" '
                     f'height="{h:.1f}" rx="{BAR_W / 2}" fill="{color}" '
                     f'style="animation-duration:{period:.2f}s;animation-delay:{-i * 0.13:.2f}s"/>')
    parts.append("</g>")

    head = (f'<tspan fill="{INK}">{esc(profile["role"])}</tspan> @ <tspan fill="{CYAN}" font-weight="700">'
            f'{esc(profile["org"])}</tspan>  <tspan fill="{FRAME}">|</tspan>  {esc(profile["location"])}')
    parts.append(f'<text class="f" x="{PAD}" y="{head_y}" fill="{MUTED}" font-size="{HEAD_SIZE}" '
                 f'xml:space="preserve" style="animation-delay:{done:.2f}s">{head}</text>')
    parts.append(f'<line class="f" x1="{PAD}" y1="{rule_y}" x2="{W - PAD}" y2="{rule_y}" stroke="{FRAME}" '
                 f'stroke-dasharray="6 8" style="animation-delay:{done + 0.1:.2f}s"/>')

    for i, (key, value) in enumerate(facts):
        y = facts_y + i * FACT_LINE
        parts.append(
            f'<text class="f" x="{PAD}" y="{y}" font-size="{FACT_SIZE}" xml:space="preserve" '
            f'style="animation-delay:{done + 0.25 + i * 0.15:.2f}s"><tspan fill="{GOLD}">{esc(key.ljust(KEY_W))}</tspan>'
            f'<tspan fill="{SOFT_INK}">{esc(value)}</tspan></text>')
    parts.append("</svg>")
    write(OUT, parts)


if __name__ == "__main__":
    main()
