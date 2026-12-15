#!/usr/bin/env python3
"""
Render one terminal-window card per entry in data/projects.json into
assets/projects/<repo>.svg. The project name, in the pixel face, comes in letter by letter, then the description and tags fade up.

Cards are drawn at 2x and shown at half size in the README.

    python scripts/render_projects.py
"""
import json
import os

from lettering import PIXEL_CAP, label, label_width, pixel, pixel_width, wrap
from theme import CYAN, FRAME, GOLD, INK, PANEL, SOFT_INK, TITLEBAR_H, window, write

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "data", "projects.json")
OUT_DIR = os.path.join(ROOT, "assets", "projects")

W, H = 840, 384
SCALE = 2
PAD = 36
NAME_PX = 6                            # one pixel of the project name; caps are 5 pixels tall
NAME_PX_MIN = 4
BADGE_GAP = 44                         # clear space between the name and its badge
DESC_LINE = 37

TYPE_TIME = 0.6

CSS = (
    "@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}"
    ".f{opacity:0;animation:rise .5s ease-out both}"
    "@keyframes on{from{opacity:0}to{opacity:1}}.l{opacity:0;animation:on .25s ease-out both}"
)


def title_case(text):
    """Capitalize each word (and each part of a hyphenated one), leaving the rest alone: 'AI agent' -> 'AI Agent', 'HackUTD' stays."""
    return " ".join("-".join(part[:1].upper() + part[1:] for part in word.split("-")) for word in text.split(" "))


def card(project):
    slug = project.get("slug", project["repo"].lower())
    parts = window(W, H, f"~/projects/{slug}", scale=SCALE, css=CSS)

    name_y = TITLEBAR_H * SCALE + 72
    badge = title_case(project["badge"])
    color = GOLD if project.get("highlight") else CYAN
    badge_w = label_width(badge, bold=True) + 36
    badge_x = W - PAD - badge_w

    # Letters come in one by one. A long name steps down whole pixel sizes, keeping the bold
    # weight the other cards use if it can, to stay clear of its badge.
    room = badge_x - PAD - BADGE_GAP
    px, bold = next(((px, bold) for bold in (True, False) for px in range(NAME_PX, NAME_PX_MIN - 1, -1)
                     if pixel_width(project["name"], px, bold) <= room), (NAME_PX_MIN, False))
    per_letter = TYPE_TIME / len(project["name"])
    parts.append(pixel(PAD, name_y, project["name"], px, INK, bold=bold,
                       letter=lambda i: f'class="l" style="animation-delay:{0.2 + i * per_letter:.2f}s"'))

    mid = name_y - NAME_PX * PIXEL_CAP / 2
    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME:.2f}s">'
                 f'<rect x="{badge_x:.0f}" y="{mid - 20:.0f}" width="{badge_w:.0f}" height="40" rx="20" '
                 f'fill="{color}" fill-opacity="0.1" stroke="{color}" stroke-opacity="0.6"/>'
                 + label(badge_x + badge_w / 2, mid + 8, badge, color, bold=True, anchor="middle") + "</g>")

    desc_y = name_y + 58
    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME + 0.15:.2f}s">')
    for i, line in enumerate(wrap(project["description"], W - PAD * 2)[:3]):
        parts.append(label(PAD, desc_y + i * DESC_LINE, line, SOFT_INK))
    parts.append("</g>")

    tag_y = H - PAD - 38
    x = PAD
    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME + 0.35:.2f}s">')
    for tag in project["tags"]:
        tag_w = label_width(tag) + 30
        parts.append(f'<rect x="{x:.0f}" y="{tag_y}" width="{tag_w:.0f}" height="38" rx="8" fill="{PANEL}" '
                     f'stroke="{FRAME}"/>' + label(x + tag_w / 2, tag_y + 27, tag, INK, anchor="middle"))
        x += tag_w + 12
    parts.append("</g></svg>")
    write(os.path.join(OUT_DIR, f"{slug}.svg"), parts)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for project in json.load(open(SRC)):
        card(project)


if __name__ == "__main__":
    main()
