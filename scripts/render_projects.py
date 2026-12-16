#!/usr/bin/env python3
"""
Render one terminal-window card per entry in data/projects.json into
assets/projects/<repo>.svg: a small pixel icon and the project name in the pixel face (its
letters come in one by one), a badge, the description, and the stack as tags.

The entry marked "flagship" gets a full-width banner card instead (its workshop scene is in
garage.py), and a slim strip beneath it linking to its site (<repo>-site.svg).

Cards are drawn at 2x and shown at half size in the README.

    python scripts/render_projects.py
"""
import json
import os

from garage import scene
from lettering import BODY_LINE, BODY_PX, PIXEL_CAP, label, label_width, pixel, pixel_width, wrap
from render_farm import U, Art
from render_links import arrow, sprite
from theme import (CYAN, FRAME, GOLD, GREEN, INK, MUTED, PANEL, RADIUS, REDUCED_MOTION, SOFT_INK, STROKE,
                   TITLEBAR_H, VIOLET, gradient, window, write)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "data", "projects.json")
OUT_DIR = os.path.join(ROOT, "assets", "projects")

W, H = 840, 406
SCALE = 2
PAD = 36
NAME_PX = 6                            # one pixel of a project name; caps are 5 pixels tall
NAME_PX_MIN = 4
BADGE_GAP = 40                         # clear space between the name and its badge
ICON_PX = 3                            # icons are 10 pixels square, as tall as a name's caps
ICON_GAP = 20
DESC_LINES = 3
TAG_H = 42

TYPE_TIME = 0.6

# Small pixel icons beside the project names; keys map to colors per icon.
ICONS = {
    "star": ({"g": GOLD, "w": "#fff3c4"}, [
        "....gg....", "....gg....", "....gg....", "...gwwg...", "gggwwwwggg",
        "gggwwwwggg", "...gwwg...", "....gg....", "....gg....", "....gg...."]),
    "sword": ({"b": "#8b949e", "w": INK, "g": GOLD, "h": "#a0703f", "p": GOLD}, [
        "........bb", ".......bwb", "......bwb.", ".....bwb..", "..g.bwb...",
        "...gwb....", "...hgg....", "..hh..g...", ".hh.......", "pp........"]),
    "branch": ({"g": GREEN}, [
        ".gg.......", "g..g...gg.", ".gg...g..g", "..g....gg.", "..g....g..",
        "..g...g...", "..g..g....", ".gg.g.....", "g..g......", ".gg......."]),
    "dancer": ({"v": VIOLET}, [
        "....vv...v", "....vv..v.", "..vvvvvv..", ".v.vvvv...", "v..vvvv...",
        "...vvvv...", "...v..v...", "..v....v..", ".v.....v..", "vv.....vv."]),
}

# The flagship spans the whole row: two cards and the gutter between them, at the same scale, so
# its type matches theirs. Its right side is the workshop scene, from SCENE_X to the edge.
FLAG_W, FLAG_H = 1708, 772
FLAG_PAD = 64
WORDMARK_W, WORDMARK_BASE = 490, 292
DIVIDER_X = 612
PITCH_X, PITCH_W = 656, 570
FEATURES_Y = 512
SCENE_X = 1000
CARVIS_BLUE = "#3b7bff"
MARKER = "#6b7a99"                     # neutral: these are design principles, not validated results
STRIP_H = 84
STRIP_PX = 4
# The car's roofline over the wordmark, in art pixels: body, then the side window.
CAR_OUTLINE = [[(0, 10), (2, 8), (16, 6), (26, 5), (34, 0), (50, 0), (66, 3), (77, 6), (80, 9)],
               [(31, 6), (36, 2), (49, 2), (60, 5)]]
LINK_ICON = ["#####.####", "#.......##", "#......#.#", "#.....#..#", "#....#....",
             "#...#....#", "#........#", "#........#", "#........#", "##########"]
DIAMOND = [".#.", "###", ".#."]

CSS = (
    "@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}"
    ".f{opacity:0;animation:rise .5s ease-out both}"
    "@keyframes on{from{opacity:0}to{opacity:1}}.l{opacity:0;animation:on .25s ease-out both}"
)
GLOW_CSS = "@keyframes glow{0%,100%{opacity:.55}50%{opacity:1}}.gl{animation:glow 6s ease-in-out infinite}"


def title_case(text):
    """Capitalize each word (and each part of a hyphenated one), leaving the rest alone: 'AI agent' -> 'AI Agent', 'HackUTD' stays."""
    return " ".join("-".join(part[:1].upper() + part[1:] for part in word.split("-")) for word in text.split(" "))


def badge_w(text):
    return label_width(text) + 36


def badge_pill(right, mid, text, color):
    w = badge_w(text)
    x = right - w
    return (f'<rect x="{x:.0f}" y="{mid - 20:.0f}" width="{w:.0f}" height="40" rx="20" fill="{color}" '
            f'fill-opacity="0.1" stroke="{color}" stroke-opacity="0.6" stroke-width="{STROKE}"/>'
            + label(x + w / 2, mid + 8, text, color, anchor="middle"))


def tags(x, y, names):
    out = []
    for tag in names:
        w = label_width(tag, BODY_PX) + 32
        out.append(f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="{TAG_H}" rx="10" fill="{PANEL}" '
                   f'stroke="{FRAME}" stroke-width="{STROKE}"/>'
                   + label(x + w / 2, y + TAG_H / 2 + 10, tag, INK, px=BODY_PX, anchor="middle"))
        x += w + 12
    return "".join(out)


def title_px(projects):
    """One name size for every card: the largest at which each name clears its icon and badge."""
    def fits(project, px):
        room = W - PAD * 2 - ICON_PX * 10 - ICON_GAP - BADGE_GAP - badge_w(title_case(project["badge"]))
        return pixel_width(project["name"], px, bold=True) <= room
    return next((px for px in range(NAME_PX, NAME_PX_MIN - 1, -1) if all(fits(p, px) for p in projects)),
                NAME_PX_MIN)


def card(project, name_px):
    slug = project.get("slug", project["repo"].lower())
    parts = window(W, H, f"~/projects/{slug}", scale=SCALE, css=CSS)

    name_y = TITLEBAR_H * SCALE + 72
    cap = name_px * PIXEL_CAP
    colors, rows = ICONS[project["icon"]]
    parts.append(f'<g class="f" style="animation-delay:.1s">'
                 + sprite(PAD, name_y - cap + (cap - ICON_PX * 10) // 2, rows, colors, ICON_PX) + "</g>")
    name_x = PAD + ICON_PX * 10 + ICON_GAP
    per_letter = TYPE_TIME / len(project["name"])
    parts.append(pixel(name_x, name_y, project["name"], name_px, INK, bold=True,
                       letter=lambda i: f'class="l" style="animation-delay:{0.2 + i * per_letter:.2f}s"'))

    color = GOLD if project.get("highlight") else CYAN
    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME:.2f}s">'
                 + badge_pill(W - PAD, name_y - cap / 2, title_case(project["badge"]), color) + "</g>")

    lines = wrap(project["description"], W - PAD * 2, BODY_PX)
    if len(lines) > DESC_LINES:
        raise SystemExit(f"{project['name']}: description runs to {len(lines)} lines; keep it to {DESC_LINES}")
    desc_y = name_y + 64
    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME + 0.15:.2f}s">')
    for i, line in enumerate(lines):
        parts.append(label(PAD, desc_y + i * BODY_LINE, line, SOFT_INK, px=BODY_PX))
    parts.append("</g>")

    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME + 0.35:.2f}s">'
                 + tags(PAD, H - PAD - TAG_H, project["tags"]) + "</g></svg>")
    write(os.path.join(OUT_DIR, f"{slug}.svg"), parts)


def outline(x0, y0, strokes, color):
    """Pixel polylines on the farm's art grid: the car silhouette over the flagship's wordmark."""
    art = Art(x0, y0)
    for points in strokes:
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            steps = max(abs(bx - ax), abs(by - ay))
            for k in range(steps + 1):
                art.px[round(ax + (bx - ax) * k / steps), round(ay + (by - ay) * k / steps)] = color
    return art.svg()


def flagship(project):
    """
    Full-width card laid out like a product banner: the wordmark under a car's silhouette and
    the full name on the left, the pitch across a divider, the design principles in two columns,
    a button, and the workshop scene filling the right side.
    """
    slug = project.get("slug", project["repo"].lower())
    parts = window(FLAG_W, FLAG_H, "", scale=SCALE, css=CSS + GLOW_CSS, caption=project["window_title"])
    bar = TITLEBAR_H * SCALE
    cols, rows = (FLAG_W - SCENE_X) // U, (FLAG_H - bar - 1) // U
    parts.append(f'<g class="f">{scene(SCENE_X, bar + 1, cols, rows, FLAG_W, FLAG_H, RADIUS)}</g>')

    parts.append(f'<g class="f" style="animation-delay:.2s">'
                 + badge_pill(FLAG_W - 24, bar / 2, title_case(project["badge"]), GOLD) + "</g>")

    # Wordmark, as large as the left column allows, under the car's roofline.
    name = project["name"]
    px = next(p for p in range(24, 4, -1) if pixel_width(name, p, bold=True) <= WORDMARK_W)
    name_w = pixel_width(name, px, bold=True)
    letter_top = WORDMARK_BASE - PIXEL_CAP * px
    car_w = max(x for stroke in CAR_OUTLINE for x, _ in stroke)
    car_x = FLAG_PAD + round((name_w - car_w * U) / 2)
    parts.append(f'<g class="f" style="animation-delay:.1s">'
                 + outline(car_x, letter_top - 16 - 10 * U, CAR_OUTLINE, CARVIS_BLUE) + "</g>")
    per_letter = TYPE_TIME / len(name)
    shadow = max(2, px // 3)
    for dx, color in [(shadow, "#34405c"), (0, INK)]:
        parts.append(pixel(FLAG_PAD + dx, WORDMARK_BASE + dx, name, px, color, bold=True,
                           letter=lambda i: f'class="l" style="animation-delay:{0.2 + i * per_letter:.2f}s"'))

    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME:.2f}s">')
    for i, line in enumerate(wrap(project["subtitle"].upper(), WORDMARK_W)[:2]):
        parts.append(label(FLAG_PAD, WORDMARK_BASE + 46 + i * 32, line, SOFT_INK))
    parts.append("</g>")

    # The pitch, across a divider that runs the height of the taller side.
    pitch = wrap(project["description"], PITCH_W, BODY_PX)
    pitch_top = letter_top - 16 - 10 * U + 22
    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME + 0.15:.2f}s">'
                 f'<line x1="{DIVIDER_X}" y1="{pitch_top - 24}" x2="{DIVIDER_X}" '
                 f'y2="{max(WORDMARK_BASE + 86, pitch_top + (len(pitch) - 1) * BODY_LINE + 14)}" '
                 f'stroke="{FRAME}" stroke-width="{STROKE}"/>')
    for i, line in enumerate(pitch):
        parts.append(label(PITCH_X, pitch_top + i * BODY_LINE, line, SOFT_INK, px=BODY_PX))
    parts.append("</g>")
    if pitch_top + (len(pitch) - 1) * BODY_LINE > FEATURES_Y - 80:
        raise SystemExit("CARVIS description runs into the design principles; shorten it")

    # Design principles in two columns, the second lined up with the pitch. Neutral markers: the
    # product is in development, so none of these is a validated result yet.
    features = project["features"]
    per_col = (len(features) + 1) // 2
    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME + 0.3:.2f}s">'
                 + label(FLAG_PAD, FEATURES_Y - 50, project["features_title"], MUTED))
    for i, text in enumerate(features):
        x = (FLAG_PAD, PITCH_X)[i // per_col]
        y = FEATURES_Y + (i % per_col) * BODY_LINE
        parts.append(sprite(x, y - 15, DIAMOND, {"#": MARKER}, 4) + label(x + 30, y, text, SOFT_INK, px=BODY_PX))
    parts.append("</g>")

    # The button. The whole card links to the repository, so this is what a click does.
    text = f'{project["button"]} →'
    icon = 10 * 2
    btn_h = 58
    btn_w = 28 + icon + 18 + label_width(text, BODY_PX) + 30
    by = FLAG_H - 48 - btn_h
    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME + 0.45:.2f}s">'
                 f'<rect x="{FLAG_PAD}" y="{by}" width="{btn_w}" height="{btn_h}" rx="12" fill="{CARVIS_BLUE}" '
                 f'fill-opacity="0.12" stroke="{CARVIS_BLUE}" stroke-width="{STROKE}"/>'
                 + sprite(FLAG_PAD + 28, by + (btn_h - icon) // 2, LINK_ICON, {"#": INK}, 2)
                 + label(FLAG_PAD + 28 + icon + 18, by + btn_h / 2 + 10, text, INK, px=BODY_PX) + "</g></svg>")
    write(os.path.join(OUT_DIR, f"{slug}.svg"), parts)


def site_strip(project):
    """A slim strip under the flagship card, typed as a command, that links to the project's site."""
    slug = project.get("slug", project["repo"].lower())
    host = project["site"].split("//", 1)[-1].rstrip("/")
    cap = STRIP_PX * PIXEL_CAP
    prompt = "~$ open"
    prompt_w = label_width(prompt)
    host_w = pixel_width(host, STRIP_PX, bold=True)
    gap, arrow_gap, arrow_w = 22, 20, 13
    x = round((FLAG_W - prompt_w - gap - host_w - arrow_gap - arrow_w) / 2)
    bottom = (STRIP_H + cap) // 2
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{FLAG_W}" height="{STRIP_H}" viewBox="0 0 {FLAG_W} {STRIP_H}">',
        "<style>@keyframes rise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
        f".f{{opacity:0;animation:rise .45s ease-out both}}{REDUCED_MOTION}</style>",
        gradient(STRIP_H),
        f'<g class="f" style="animation-delay:{TYPE_TIME + 0.6:.2f}s">',
        f'<rect x="1" y="1" width="{FLAG_W - 2}" height="{STRIP_H - 2}" rx="{RADIUS - 1}" fill="url(#bg)" '
        f'stroke="{FRAME}" stroke-width="{STROKE}"/>',
        label(x, bottom, prompt, MUTED),
        pixel(x + prompt_w + gap, bottom, host, STRIP_PX, INK, bold=True),
        arrow(x + prompt_w + gap + host_w + arrow_gap, (STRIP_H - cap) / 2 + (cap - arrow_w) / 2),
        "</g></svg>",
    ]
    write(os.path.join(OUT_DIR, f"{slug}-site.svg"), parts)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    projects = json.load(open(SRC))
    name_px = title_px([p for p in projects if not p.get("flagship")])
    for project in projects:
        if project.get("flagship"):
            flagship(project)
            if project.get("site"):
                site_strip(project)
        else:
            card(project, name_px)


if __name__ == "__main__":
    main()
