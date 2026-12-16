#!/usr/bin/env python3
"""
Render one terminal-window card per entry in data/projects.json into
assets/projects/<repo>.svg: a small pixel icon and the project name in the pixel face (its
letters come in one by one), a badge, the description, and the stack as tags.

The entry marked "flagship" gets a full-width banner card instead (its workshop scene is in
garage.py), and two half-width buttons beneath it: <repo>-repo.svg for the repository and
<repo>-site.svg for its site.

Cards are drawn at 2x and shown at half size in the README.

    python scripts/render_projects.py
"""
import json
import os

from garage import GARAGE_CSS, scene
from motion import MOTION_CSS, frames, sweep
from lettering import BODY_LINE, BODY_PX, PIXEL_CAP, TEXT_PX, label, label_width, pixel, pixel_width, wrap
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
# its type matches theirs. Top band: the wordmark, headline and pitch on the left, the four steps
# of a request across a divider, the workshop scene from SCENE_X to the edge. Bottom band: the
# product's modules. Its two links sit beneath it as their own half-width buttons, because an
# image in a README can carry only one link.
FLAG_W = 1708
FLAG_PAD = 64
LEFT_W = 540                           # the left column; the wordmark is a little narrower
WORDMARK_W, WORDMARK_BASE = 490, 262
HEADLINE_PX = 4
DIVIDER_X = 640
STEP_X, STEP_TEXT_X, STEP_TEXT_W = 684, 756, 470
STEP_PX = 3.5
MODULE_PX = 3
SCENE_X = 1000
CARVIS_BLUE = "#3b7bff"
ICON_BLUE = "#5aa9ff"                  # the sign's neon, for the step and module icons
STATUS = {"in development": GOLD, "future vision": CYAN}
BUTTON_W, BUTTON_H = 840, 96           # a project card's width: two of them span the flagship
BUTTON_TOP = 16                        # clear space above, between the card and the buttons
# The car's roofline over the wordmark, in art pixels: body, then the side window.
CAR_OUTLINE = [[(0, 10), (2, 8), (16, 6), (26, 5), (34, 0), (50, 0), (66, 3), (77, 6), (80, 9)],
               [(31, 6), (36, 2), (49, 2), (60, 5)]]


def _wave(heights):
    """A waveform as sprite rows: one centered bar per entry, 0 for a gap."""
    tall = max(heights)
    return ["".join("#" if abs(r - tall // 2) <= h // 2 and h else "." for h in heights) for r in range(tall)]


# Icons for the steps, modules and buttons, 12 pixels wide.
FLAG_ICONS = {
    "bubble": [".##########.", "#..........#", "#..........#", "#.##.##.##.#", "#..........#",
               "#..........#", ".###.######.", "...#.#......", "...##......."],
    "database": ["..########..", "##........##", "#..........#", "##........##", "#.########.#",
                 "#..........#", "##........##", "#.########.#", "#..........#", "##........##",
                 "..########.."],
    "shield": [".##########.", "#..........#", "#.......#..#", "#......#...#", "#.#...#....#",
               "#..#.#.....#", ".#..#.....#.", ".#........#.", "..#......#..", "...##..##...",
               ".....##....."],
    "wave": _wave([3, 0, 7, 0, 11, 0, 5, 0, 9, 0, 5, 0]),
    "brain": ["..###..###..", ".#...##...#.", "#..#.##.#..#", "#.#..##..#.#", "#....##....#",
              "#.#..##..#.#", "#..#.##.#..#", ".#...##...#.", "..###..###.."],
    "mic": ["....####....", "...#....#...", "...#....#...", "...#....#...", ".#.#....#.#.",
            ".#..####..#.", "..#......#..", "...######...", ".....##.....", "...######..."],
    "glasses": [".###....###.", "#...#..#...#", "#...####...#", "#...#..#...#", ".###....###."],
    "grid": ["#####..#####", "#...#..#...#", "#...#..#...#", "#...#..#...#", "#####..#####",
             "............", "............", "#####..#####", "#...#..#...#", "#...#..#...#",
             "#...#..#...#", "#####..#####"],
    "github": ["...######...", ".##########.", ".#.######.#.", "##........##", "#..........#",
               "#..........#", "#..........#", "##........##", "#.##....####", "##.##...####",
               ".##.....###.", "...##..##..."],
    "globe": ["...######...", ".##..##..##.", ".#..#..#..#.", "#...#..#...#", "############",
              "#...#..#...#", "#...#..#...#", "############", "#...#..#...#", ".#..#..#..#.",
              ".##..##..##.", "...######..."],
}


def icon(x, cy, name, color, px=3.0):
    """A FLAG_ICONS icon, left edge at x, centered on cy."""
    rows = FLAG_ICONS[name]
    return sprite(x, round(cy - len(rows) * px / 2), rows, {"#": color}, px)


def pill(x, mid, text, color):
    """A status pill whose left edge is at x."""
    w = badge_w(text)
    return (f'<rect x="{x:.0f}" y="{mid - 20:.0f}" width="{w:.0f}" height="40" rx="20" fill="{color}" '
            f'fill-opacity="0.1" stroke="{color}" stroke-opacity="0.6" stroke-width="{STROKE}"/>'
            + label(x + w / 2, mid + 8, text, color, anchor="middle"))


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


# Each project's signature animation: its icon acts out what the project does, and one quiet
# accent elsewhere on the card keeps time with it. All of it sits over the still card.
SIG_START = 2.0                        # after the card's entrance
SCAN = "#7ee0ff"
WHITE = "#ffffff"


def _swap(rows, cells, key):
    """Rows with the given (row, col) cells set to `key`."""
    out = [list(r) for r in rows]
    for r, c in cells:
        out[r][c] = key
    return ["".join(r) for r in out]


def _mirror(rows):
    return [r[::-1] for r in rows]


# Groovely's dancer: poses, and where pose tracking puts its keypoints (head, hands, feet).
POSES = [
    (ICONS["dancer"][1], [(0, 4), (0, 9), (4, 0), (9, 0), (9, 8)]),
    ([".v..vv..v.", "..v.vv.v..", "...vvvv...", "...vvvv...", "...vvvv...", "...vvvv...", "...v..v...",
      "...v..v...", "..v....v..", ".vv....vv."], [(0, 4), (0, 1), (0, 8), (9, 1), (9, 8)]),
    (_mirror(ICONS["dancer"][1]), [(0, 5), (0, 0), (4, 9), (9, 9), (9, 1)]),
    (["....vv....", "....vv....", "vvvvvvvvvv", "...vvvv...", "...vvvv...", "...vvvv...", "...v..v...",
      "..v....vv.", ".v.......v", "vv........"], [(0, 4), (2, 0), (2, 9), (9, 0), (8, 9)]),
]


def signature(project, icon_x, icon_y, name_y, badge, desc_top):
    """(css, svg) for a project's signature animation; badge is the pill's (x, y, w)."""
    kind = project["icon"]
    colors, rows = ICONS[kind]

    def art(r, c=None):
        return sprite(icon_x, icon_y, r, c or colors, ICON_PX)

    if kind == "star":
        # Lumi reads the scene: a scan line passes over the star, then it lights up to confirm;
        # the same line sweeps down the card, the way the camera checks each step.
        scans = [art(["#" * 10 if r == row else "." * 10 for r in range(10)], {"#": SCAN}) for row in range(10)]
        confirm = art(rows, {"g": "#fff3c4", "w": WHITE})
        period, scan_s = 8.0, 10 * 8.0 / 24
        top, bottom = desc_top - 34, H - PAD + 6
        css = sweep("ls", bottom - top, period, scan_s / period, steps=20)
        line = (f'<g class="ov"><g class="ls" style="animation-delay:{SIG_START:.2f}s">'
                f'<rect x="{PAD - 12}" y="{top - 14}" width="{W - 2 * PAD + 24}" height="14" fill="{SCAN}" fill-opacity="0.05"/>'
                f'<rect x="{PAD - 12}" y="{top}" width="{W - 2 * PAD + 24}" height="2" fill="{SCAN}" fill-opacity="0.35"/></g></g>')
        return css, frames(scans + [confirm, confirm] + [""] * 12, period, SIG_START) + line
    if kind == "sword":
        # GitVenture levels up: XP fills the bar under the title, then the sword flashes.
        bar_y = TITLEBAR_H * SCALE - 2
        fills = [f'<rect x="2" y="{bar_y}" width="{(W - 4) * k / 10:.0f}" height="4" fill="{GOLD}" fill-opacity="0.75"/>'
                 for k in range(1, 11)]
        level = f'<rect x="2" y="{bar_y}" width="{W - 4}" height="4" fill="#fff3c4"/>'
        blade = [(4, 5), (3, 6), (2, 7), (1, 8), (0, 8)]
        glints = [art(_swap(rows, [cell], "x"), {**colors, "x": WHITE}) for cell in blade]
        return "", frames(fills + [level, level] + glints + [""] * 7, 10.0, SIG_START)
    if kind == "branch":
        # Issue-to-PR: a commit leaves the base, runs up its branch, and merges back into main;
        # on the merge, the line under the title flashes green.
        hot = {"g": GREEN, "x": WHITE}
        path = [[(8, 1), (8, 2)], [(6, 5)], [(5, 6)], [(4, 7)], [(2, 7), (2, 8)], [(5, 2)], [(4, 2)], [(3, 2)],
                [(1, 1), (1, 2)]]
        steps = [art(_swap(rows, cells, "x"), hot) for cells in path]
        merged = art(rows, {"g": "#7ee787"})
        flash = (f'<rect x="2" y="{TITLEBAR_H * SCALE - 1}" width="{W - 4}" height="2" fill="{GREEN}"/>' + merged)
        return "", frames(steps + [flash, merged] + [""] * 9, 9.0, SIG_START)
    if kind == "dancer":
        # Groovely tracks a dancer: the pose changes on the beat, keypoints marked in cyan,
        # and the badge pulses with it.
        cover = (f'<rect x="{icon_x - 2}" y="{icon_y - 2}" width="{ICON_PX * 10 + 4}" height="{ICON_PX * 10 + 4}" '
                 f'fill="url(#bg)"/>')
        poses = [cover + art(pose) + art(_swap(["." * 10] * 10, points, "k"), {"k": CYAN}) for pose, points in POSES]
        bx, by, bw = badge
        beat = (f'<rect x="{bx:.0f}" y="{by:.0f}" width="{bw:.0f}" height="40" rx="20" fill="none" '
                f'stroke="{CYAN}" stroke-width="{STROKE}"/>')
        dance = [poses[0] + beat, poses[1], poses[2] + beat, poses[3], poses[0] + beat, poses[1], poses[2] + beat, poses[3]]
        return "", frames(dance + [""] * 8, 8.0, SIG_START)
    return "", ""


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
    icon_y = name_y - cap + (cap - ICON_PX * 10) // 2
    parts.append(f'<g class="f" style="animation-delay:.1s">' + sprite(PAD, icon_y, rows, colors, ICON_PX) + "</g>")
    style = next(p for p in parts if p.startswith("<style>"))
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
                 + tags(PAD, H - PAD - TAG_H, project["tags"]) + "</g>")

    bw = badge_w(title_case(project["badge"]))
    css, motion = signature(project, PAD, icon_y, name_y, (W - PAD - bw, name_y - cap / 2 - 20, bw), desc_y)
    parts[parts.index(style)] = style.replace("</style>", css + MOTION_CSS + "</style>")
    parts.append(motion + "</svg>")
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


LIT_BLUE = "#a9d2ff"
SPARK = "#e8f3ff"
CYCLE = 8.0                            # one pass of the pipeline, each step lit for a quarter of it
CYCLE_START = 1.4                      # after the card's own entrance
LIT_CSS = ("@keyframes lit{0%{opacity:0}3%{opacity:1}22%{opacity:1}25%{opacity:0}100%{opacity:0}}"
           f".lit{{opacity:0;animation:lit {CYCLE}s steps(3,end) infinite}}")


def _only(rows, keep):
    """Rows with just the pixels at (row, col) in `keep`."""
    return ["".join("#" if (r, c) in keep else "." for c in range(len(row))) for r, row in enumerate(rows)]


def _pixels(rows):
    return {(r, c) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == "#"}


def _art(x, cy, rows, color, px):
    return sprite(x, round(cy - len(rows) * px / 2), rows, {"#": color}, px)


def lit_icon(name, x, cy, px=4):
    """A step's icon while it is lit: brighter, and moving in its own way."""
    rows = FLAG_ICONS[name]
    every = _pixels(rows)
    if name == "bubble":                                   # the dots type out
        dots = {(3, c) for c in range(12) if rows[3][c] == "#" and 0 < c < 11}
        outline = _only(rows, every - dots)
        groups = [sorted(dots)[:2], sorted(dots)[:4], sorted(dots), []]
        return (_art(x, cy, outline, LIT_BLUE, px)
                + frames([_art(x, cy, _only(rows, set(g)), LIT_BLUE, px) if g else "" for g in groups], 1.6))
    if name == "database":                                 # a read sweeps down the records
        bands = [range(0, 4), range(4, 7), range(7, 11)]
        return (_art(x, cy, rows, LIT_BLUE, px)
                + frames([_art(x, cy, _only(rows, {p for p in every if p[0] in b}), SPARK, px) for b in bands]
                         + [""], 1.2))
    if name == "shield":                                   # the check is drawn in green
        stroke = [(4, 2), (5, 3), (6, 4), (5, 5), (4, 6), (3, 7), (2, 8)]
        outline = _only(rows, every - set(stroke))
        return (_art(x, cy, outline, LIT_BLUE, px)
                + frames([_art(x, cy, _only(rows, set(stroke[:n])), GREEN, px) for n in (2, 4, 7, 7)], 1.6))
    if name == "wave":                                     # the bars speak
        takes = [[3, 0, 7, 0, 11, 0, 5, 0, 9, 0, 5, 0], [5, 0, 11, 0, 7, 0, 9, 0, 5, 0, 3, 0],
                 [7, 0, 5, 0, 9, 0, 11, 0, 3, 0, 7, 0]]
        return frames([_art(x, cy, _wave(t), LIT_BLUE, px) for t in takes], 0.75)
    return _art(x, cy, rows, LIT_BLUE, px)


def module_motion(name, x, cy, phase, px=3.5):
    """A slow, mostly idle animation over a module's icon."""
    rows = FLAG_ICONS[name]
    if name == "brain":                                    # a spark runs down the middle fold
        layers = [_art(x, cy, _only(rows, {(r, 5), (r, 6)}), SPARK, px) for r in range(1, 8)]
        return frames(layers + [""] * 9, 4.8, phase)
    if name == "mic":                                      # a level meter in the capsule
        def level(n):
            return _art(x, cy, _only(rows, {(r, c) for r in range(5 - n, 5) for c in range(4, 8)}), "#3d78c2", px) if n else ""
        return frames([level(n) for n in (1, 2, 3, 4, 3, 2, 1, 0, 0, 0)], 3.0, phase)
    if name == "glasses":                                  # a glint crosses the lenses
        spots = [(1, 1), (2, 2), (3, 3), (1, 8), (2, 9), (3, 10)]
        return frames([_art(x, cy, _only(rows, {p}), SPARK, px) for p in spots] + [""] * 8, 5.6, phase)
    if name == "grid":                                     # the shop's panels come on in turn
        cells = [(1, 1), (1, 8), (8, 8), (8, 1)]
        return frames([_art(x, cy, _only(rows, {(r + i, c + j) for i in range(3) for j in range(3)}), "#2f5f99", px)
                       for r, c in cells] + [""] * 4, 6.4, phase)
    return ""


def lines(text, width, px, most, what):
    out = wrap(text, width, px)
    if len(out) > most:
        raise SystemExit(f"CARVIS {what} runs to {len(out)} lines; keep it to {most}: {text!r}")
    return out


def flagship(project):
    """
    Full-width card laid out like a product banner: the wordmark under a car's silhouette, the
    full name, a headline and the pitch on the left; the steps CARVIS takes with a question
    across a divider; the workshop scene on the right; the product's modules along the bottom.
    """
    slug = project.get("slug", project["repo"].lower())
    bar = TITLEBAR_H * SCALE

    # Left column, top down: car outline, wordmark, full name, headline, pitch.
    name = project["name"]
    px = next(p for p in range(24, 4, -1) if pixel_width(name, p, bold=True) <= WORDMARK_W)
    name_w = pixel_width(name, px, bold=True)
    letter_top = WORDMARK_BASE - PIXEL_CAP * px
    car_top = letter_top - 16 - 10 * U
    acronym = wrap(project["subtitle"].upper(), LEFT_W)[:2]
    acronym_y = [WORDMARK_BASE + 46 + i * 32 for i in range(len(acronym))]
    head_y = [acronym_y[-1] + 76 + i * (PIXEL_CAP * HEADLINE_PX + 22) for i in range(len(project["headline"]))]
    for line in project["headline"]:
        if pixel_width(line, HEADLINE_PX, bold=True) > LEFT_W:
            raise SystemExit(f"CARVIS headline line {line!r} is wider than the left column")
    pitch = lines(project["description"], LEFT_W, BODY_PX, 4, "description")
    pitch_y = [head_y[-1] + 58 + i * BODY_LINE for i in range(len(pitch))]
    band_bottom = pitch_y[-1]

    # The steps share that height: each a title and two lines, the last ending with the pitch.
    steps = project["pipeline"]
    step_lines = [lines(step["text"], STEP_TEXT_W, BODY_PX, 2, "step") for step in steps]
    first = car_top + PIXEL_CAP * STEP_PX
    pitch_step = (band_bottom - 2 * 40 - first) / (len(steps) - 1)

    divider_y = band_bottom + 44
    module_mid = divider_y + 70                      # the module titles' centerline
    # Module notes run to three lines at most; every pill sits under the longest note.
    modules = project["modules"]
    col_w = (FLAG_W - 2 * FLAG_PAD) / len(modules)
    text_w = col_w - 24 - 56 - 20                   # clear of the separators on both sides
    notes = [lines(m["text"], text_w, TEXT_PX, 3, "module note") for m in modules]
    note_rows = max(len(n) for n in notes)
    height = divider_y + 192 + 32 * note_rows
    parts = window(FLAG_W, height, "", scale=SCALE, css=CSS + GLOW_CSS + MOTION_CSS + GARAGE_CSS + LIT_CSS, caption=project["window_title"])
    cols, rows = (FLAG_W - SCENE_X) // U, (divider_y - bar - 1) // U
    parts.append(f'<g class="f">{scene(SCENE_X, bar + 1, cols, rows, FLAG_W, height, RADIUS, lot=12)}</g>')
    parts.append(f'<g class="f" style="animation-delay:.2s">'
                 + badge_pill(FLAG_W - 24, bar / 2, title_case(project["badge"]), GOLD) + "</g>")

    car_w = max(x for stroke in CAR_OUTLINE for x, _ in stroke)
    car_x = FLAG_PAD + round((name_w - car_w * U) / 2)
    parts.append(f'<g class="f" style="animation-delay:.1s">'
                 + outline(car_x, car_top, CAR_OUTLINE, CARVIS_BLUE) + "</g>")
    per_letter = TYPE_TIME / len(name)
    shadow = max(2, px // 3)
    for dx, color in [(shadow, "#34405c"), (0, INK)]:
        parts.append(pixel(FLAG_PAD + dx, WORDMARK_BASE + dx, name, px, color, bold=True,
                           letter=lambda i: f'class="l" style="animation-delay:{0.2 + i * per_letter:.2f}s"'))

    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME:.2f}s">')
    for y, line in zip(acronym_y, acronym):
        parts.append(label(FLAG_PAD, y, line, MUTED))
    for y, line in zip(head_y, project["headline"]):
        parts.append(pixel(FLAG_PAD, y, line, HEADLINE_PX, INK, bold=True))
    for y, line in zip(pitch_y, pitch):
        parts.append(label(FLAG_PAD, y, line, SOFT_INK, px=BODY_PX))
    parts.append("</g>")

    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME + 0.15:.2f}s">'
                 f'<line x1="{DIVIDER_X}" y1="{car_top}" x2="{DIVIDER_X}" y2="{band_bottom + 8}" '
                 f'stroke="{FRAME}" stroke-width="{STROKE}"/>')
    step_cap = PIXEL_CAP * STEP_PX
    # Each step is lit in turn: a faint panel and an edge behind it, its icon brightened and
    # moving. The lit layers sit over the still card, so nothing shifts, and reduced motion
    # hides them.
    for i, (step, text) in enumerate(zip(steps, step_lines)):
        y = round(first + i * pitch_step)
        lit = f'class="ov lit" style="animation-delay:{CYCLE_START + i * CYCLE / len(steps):.2f}s"'
        top, bottom = y - step_cap - 16, y + 80 + 18
        panel = (f'x="{STEP_X - 20}" y="{top}" width="{1250 - (STEP_X - 20)}" height="{bottom - top}"')
        parts.append(f'<g {lit}><rect {panel} rx="12" fill="{ICON_BLUE}" fill-opacity="0.07"/>'
                     f'<rect x="{STEP_X - 20}" y="{top + 12}" width="4" height="{bottom - top - 24}" fill="{ICON_BLUE}"/></g>')
        rows = FLAG_ICONS[step["icon"]]
        icon_top = round(y + 30 - len(rows) * 2)
        cover = f'x="{STEP_X - 4}" y="{icon_top - 4}" width="56" height="{len(rows) * 4 + 8}"'
        parts.append(icon(STEP_X, y + 30, step["icon"], ICON_BLUE, px=4)
                     + f'<g {lit}><rect {cover} fill="url(#bg)"/><rect {cover} fill="{ICON_BLUE}" fill-opacity="0.07"/>'
                     + lit_icon(step["icon"], STEP_X, y + 30) + "</g>"
                     + pixel(STEP_TEXT_X, y, step["title"], STEP_PX, INK, bold=True))
        for j, line in enumerate(text):
            parts.append(label(STEP_TEXT_X, y + 40 * (j + 1), line, SOFT_INK, px=BODY_PX))
    parts.append("</g>")
    if step_cap + 2 * 40 + 24 > pitch_step:
        raise SystemExit("CARVIS steps are crowded; shorten the pitch or the steps")

    # Modules along the bottom, each with its icon, a two-line note and its status.
    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME + 0.3:.2f}s">'
                 f'<line x1="{FLAG_PAD}" y1="{divider_y}" x2="{FLAG_W - FLAG_PAD}" y2="{divider_y}" '
                 f'stroke="{FRAME}" stroke-width="{STROKE}"/>')
    for i, (module, note) in enumerate(zip(modules, notes)):
        mx = round(FLAG_PAD + i * col_w) + (0 if i == 0 else 24)
        if i:
            parts.append(f'<line x1="{round(FLAG_PAD + i * col_w)}" y1="{divider_y + 36}" '
                         f'x2="{round(FLAG_PAD + i * col_w)}" y2="{height - 52}" stroke="{FRAME}" '
                         f'stroke-width="{STROKE}"/>')
        title_y = module_mid + PIXEL_CAP * MODULE_PX / 2
        parts.append(icon(mx, module_mid, module["icon"], ICON_BLUE, px=3.5)
                     + module_motion(module["icon"], mx, module_mid, phase=i * 1.15)
                     + pixel(mx + 56, title_y, module["name"], MODULE_PX, INK, bold=True))
        for j, line in enumerate(note):
            parts.append(label(mx + 56, title_y + 40 + j * 32, line, SOFT_INK))
        status = module["status"].lower()
        parts.append(pill(mx + 56, title_y + 44 + 32 * note_rows, title_case(status), STATUS[status]))
    parts.append("</g></svg>")
    write(os.path.join(OUT_DIR, f"{slug}.svg"), parts)


def button(path, text, glyph, primary, delay):
    """One of the two link buttons under the flagship: icon, label and arrow, centered."""
    cap = 4 * PIXEL_CAP
    text_w = pixel_width(text, 4, bold=True)
    total = 36 + 20 + text_w + 18 + 13
    x = round((BUTTON_W - total) / 2)
    bottom = (BUTTON_H + cap) // 2
    color = CARVIS_BLUE if primary else FRAME
    fill = (f'fill="{CARVIS_BLUE}" fill-opacity="0.14"' if primary else 'fill="url(#bg)"')
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{BUTTON_W}" height="{BUTTON_TOP + BUTTON_H}" '
        f'viewBox="0 {-BUTTON_TOP} {BUTTON_W} {BUTTON_TOP + BUTTON_H}">',
        "<style>@keyframes rise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
        f".f{{opacity:0;animation:rise .45s ease-out both}}{REDUCED_MOTION}</style>",
        gradient(BUTTON_H),
        f'<g class="f" style="animation-delay:{delay:.2f}s">',
        f'<rect x="1" y="1" width="{BUTTON_W - 2}" height="{BUTTON_H - 2}" rx="{RADIUS - 1}" {fill} '
        f'stroke="{color}" stroke-width="{STROKE}"/>',
        icon(x, BUTTON_H / 2, glyph, INK),
        pixel(x + 56, bottom, text, 4, INK, bold=True),
        arrow(x + 56 + text_w + 18, (BUTTON_H - 13) / 2, INK if primary else MUTED),
        "</g></svg>",
    ]
    write(os.path.join(OUT_DIR, path), parts)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    projects = json.load(open(SRC))
    name_px = title_px([p for p in projects if not p.get("flagship")])
    for project in projects:
        if project.get("flagship"):
            slug = project.get("slug", project["repo"].lower())
            flagship(project)
            button(f"{slug}-repo.svg", project["buttons"]["repo"], "github", True, TYPE_TIME + 0.6)
            button(f"{slug}-site.svg", project["buttons"]["site"], "globe", False, TYPE_TIME + 0.7)
        else:
            card(project, name_px)


if __name__ == "__main__":
    main()
