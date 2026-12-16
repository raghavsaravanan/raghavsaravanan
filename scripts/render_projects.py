#!/usr/bin/env python3
"""
Render one framed card per entry in data/projects.json into assets/projects/<repo>.svg: an
animated pixel-art illustration of the project (vignettes.py), its badge in a pill over its
name in the pixel face (its letters come in one by one), the description, and the stack as tags.

The entry marked "flagship" gets a full-width banner card instead (its workshop scene is in
garage.py), and two half-width buttons beneath it: <repo>-repo.svg for the repository and
<repo>-site.svg for its site.

Cards are drawn at 2x and shown at half size in the README.

    python scripts/render_projects.py
"""
import json
import os

from decor import BLUE, BLUE_OUTLINE, button_frame, pixel_pill, stepped
from garage import GARAGE_CSS, scene
from vignettes import vignette
from motion import MOTION_CSS, frames
from lettering import BODY_LINE, BODY_PX, PIXEL_CAP, TEXT_PX, label, label_width, pixel, pixel_width, wrap
from render_farm import U, Art
from render_links import arrow, sprite
from theme import (CYAN, FRAME, GOLD, GREEN, INK, MUTED, PLATE_X, PLATE_Y, RADIUS, REDUCED_MOTION, SOFT_INK,
                   STROKE, TITLEBAR_H, VIOLET, gradient, window, write)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "data", "projects.json")
OUT_DIR = os.path.join(ROOT, "assets", "projects")

W, H = 840, 460
SCALE = 2
PAD = 36
NAME_PX = 5                            # one pixel of a project name; caps are 5 pixels tall
NAME_PX_MIN = 3
DESC_LINES = 5
TAG_H = 34
ART_X = 30                             # the illustration column, left of the text
ART_SCALE = 4 / 3                      # 8 units a pixel, so it stays on whole pixels
TEXT_X = ART_X + round(22 * U * ART_SCALE) + 26
BADGE_TOP = 36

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
    """A badge or status in a pixel pill whose left edge is at x."""
    w = badge_w(text)
    return pixel_pill(x, mid, w, 40, color) + label(x + w / 2, mid + 7, text, color, anchor="middle")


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
    return round((label_width(text) + 36) / 2) * 2


def badge_pill(right, mid, text, color):
    """A pill whose right edge is at `right`."""
    return pill(right - badge_w(text), mid, text, color)


def tags(x, y, names):
    out = []
    for tag in names:
        w = label_width(tag) + 24
        out.append(pixel_pill(x, y + TAG_H / 2, w, TAG_H, "#8b949e", face=0.06, line=0.35)
                   + label(x + w / 2, y + TAG_H / 2 + 7, tag, SOFT_INK, anchor="middle"))
        x += w + 10
    return "".join(out)


def title_px(projects):
    """One name size for every card: the largest at which each name clears its icon and badge."""
    def fits(project, px):
        room = W - TEXT_X - PAD
        return pixel_width(project["name"], px, bold=True) <= room
    sizes = [NAME_PX - k / 2 for k in range(int((NAME_PX - NAME_PX_MIN) * 2) + 1)]
    return next((px for px in sizes if all(fits(p, px) for p in projects)), NAME_PX_MIN)


def card(project, name_px):
    """
    A project card: its animated illustration on the left (vignettes.py); its badge in a pill
    over its name, the description and the stack as tags on the right.
    """
    slug = project.get("slug", project["repo"].lower())
    parts = window(W, H, scale=SCALE, css=CSS + MOTION_CSS, deco=("grass",),
                   seed=sum(map(ord, slug)))
    k = ART_SCALE
    art_y = (H - 30 * U * k) / 2 - 4
    parts.append(f'<g class="f"><g transform="translate({ART_X} {art_y:.0f}) scale({k})">'
                 f'{vignette(project["icon"], 0, 0)}</g></g>')

    color = GOLD if project.get("highlight") else CYAN
    badge_mid = BADGE_TOP + 20
    parts.append(f'<g class="f">' + pill(TEXT_X, badge_mid, title_case(project["badge"]), color) + "</g>")

    name_y = badge_mid + 20 + 26 + name_px * PIXEL_CAP
    per_letter = TYPE_TIME / len(project["name"])
    parts.append(pixel(TEXT_X, name_y, project["name"], name_px, INK, bold=True,
                       letter=lambda i: f'class="l" style="animation-delay:{0.2 + i * per_letter:.2f}s"'))

    lines = wrap(project["description"], W - TEXT_X - PAD, BODY_PX)
    if len(lines) > DESC_LINES:
        raise SystemExit(f"{project['name']}: description runs to {len(lines)} lines; keep it to {DESC_LINES}")
    desc_y = name_y + 46
    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME + 0.15:.2f}s">')
    for i, line in enumerate(lines):
        parts.append(label(TEXT_X, desc_y + i * BODY_LINE, line, SOFT_INK, px=BODY_PX))
    parts.append("</g>")

    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME + 0.35:.2f}s">'
                 + tags(TEXT_X, H - 40 - TAG_H, project["tags"]) + "</g></svg>")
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


def headline_runs(line, project):
    """A headline line as pixel() runs, its "headline_highlight" phrase in the CARVIS blue."""
    phrase = project.get("headline_highlight", "")
    at = line.lower().find(phrase.lower()) if phrase else -1
    if at < 0:
        return line
    end = at + len(phrase)
    return [(part, color, True) for part, color in
            ((line[:at], INK), (line[at:end], CARVIS_BLUE), (line[end:], INK)) if part]


def lit_panel(lit, x, y, w, h):
    """The faint panel behind a lit step, with a bright edge on its left."""
    return (f'<g {lit}>' + stepped(x, y, w, h, ICON_BLUE, attrs='fill-opacity="0.07" ')
            + f'<rect x="{x}" y="{y + 12}" width="4" height="{h - 24}" fill="{ICON_BLUE}"/></g>')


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
    parts = window(FLAG_W, height, scale=SCALE, css=CSS + GLOW_CSS + MOTION_CSS + GARAGE_CSS + LIT_CSS,
                   caption=project["window_title"], icon=PLATE_STAR, deco=("vine-l-plain", "grass"))
    cols, rows = (FLAG_W - SCENE_X) // U, (divider_y - bar - 1) // U
    parts.append(f'<g class="f">{scene(SCENE_X, bar + 1, cols, rows, FLAG_W, height, RADIUS, lot=12)}</g>')
    parts.append(f'<g class="f" style="animation-delay:.2s">'
                 + badge_pill(FLAG_W - PLATE_X, PLATE_MID, title_case(project["badge"]), GOLD) + "</g>")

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
        parts.append(pixel(FLAG_PAD, y, headline_runs(line, project), HEADLINE_PX, INK, bold=True))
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
        parts.append(lit_panel(lit, STEP_X - 20, top, 1250 - (STEP_X - 20), bottom - top))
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


PLATE_MID = PLATE_Y + 24               # the centerline of the Featured Project plate
PLATE_STAR = (lambda x, mid: sprite(x, mid - 15, ICONS["star"][1], ICONS["star"][0], 3), 30)

MOBILE_W = 840                         # the phone card: as wide as a project card
MOBILE_PAD = 48
MOBILE_SCENE_ROWS = 92
MOBILE_TEXT_X = MOBILE_PAD + 72        # step and module text, right of their icons


def flagship_mobile(project):
    """
    The flagship laid out for phones, where the README is about 310px wide and the banner's
    small text would be a few pixels tall: the same content in one column at the project
    cards' width, so it shows at their scale. The workshop scene is a banner across the top,
    then the wordmark and pitch, the steps (lit in turn, as on the banner) and the modules,
    each with its note on two full-width lines and its status on its title row.
    """
    slug = project.get("slug", project["repo"].lower())
    top = PLATE_Y + 48 + 16                       # the scene banner starts under the plate
    width = MOBILE_W - 2 * MOBILE_PAD
    text_w = MOBILE_W - MOBILE_PAD - MOBILE_TEXT_X

    scene_bottom = top + MOBILE_SCENE_ROWS * U
    name = project["name"]
    px = next(p for p in range(24, 4, -1) if pixel_width(name, p, bold=True) <= WORDMARK_W)
    name_w = pixel_width(name, px, bold=True)
    car_top = scene_bottom + 48
    base = car_top + 10 * U + 16 + PIXEL_CAP * px
    acronym = wrap(project["subtitle"].upper(), width)[:2]
    acronym_y = [base + 46 + i * 32 for i in range(len(acronym))]
    head_y = [acronym_y[-1] + 76 + i * (PIXEL_CAP * HEADLINE_PX + 22) for i in range(len(project["headline"]))]
    pitch = lines(project["description"], width, BODY_PX, 4, "description")
    pitch_y = [head_y[-1] + 58 + i * BODY_LINE for i in range(len(pitch))]

    steps = project["pipeline"]
    step_lines = [lines(step["text"], text_w, BODY_PX, 2, "step") for step in steps]
    step_cap = PIXEL_CAP * STEP_PX
    steps_top = pitch_y[-1] + 60
    step_y, y = [], steps_top + 44 + step_cap
    for text in step_lines:
        step_y.append(y)
        y += 40 * len(text) + step_cap + 64

    modules = project["modules"]
    notes = [lines(m["text"], text_w, BODY_PX, 2, "module note") for m in modules]
    modules_top = y - step_cap - 20
    module_y, y = [], modules_top + 44 + PIXEL_CAP * MODULE_PX
    for note in notes:
        module_y.append(y)
        y += BODY_LINE * len(note) + PIXEL_CAP * MODULE_PX + 62
    height = int(-(-(y - PIXEL_CAP * MODULE_PX + 12) // 4)) * 4      # whole frame pixels

    parts = window(MOBILE_W, height, scale=SCALE, css=CSS + GLOW_CSS + MOTION_CSS + GARAGE_CSS + LIT_CSS,
                   caption=project["window_title"], icon=PLATE_STAR, deco=("vine-l-plain", "grass"))
    # The shop is drawn at columns 44-112; shift the grid so it stands in the middle.
    x0 = MOBILE_W // 2 - 78 * U
    parts.append(f'<g class="f">{scene(x0, top, (MOBILE_W - x0) // U, MOBILE_SCENE_ROWS, MOBILE_W, height, RADIUS, lot=12)}</g>')
    parts.append(f'<g class="f" style="animation-delay:.2s">'
                 + badge_pill(MOBILE_W - PLATE_X, PLATE_MID, title_case(project["badge"]), GOLD) + "</g>")

    car_w = max(x for stroke in CAR_OUTLINE for x, _ in stroke)
    parts.append(f'<g class="f" style="animation-delay:.1s">'
                 + outline(MOBILE_PAD + round((name_w - car_w * U) / 2), car_top, CAR_OUTLINE, CARVIS_BLUE) + "</g>")
    per_letter = TYPE_TIME / len(name)
    shadow = max(2, px // 3)
    for dx, color in [(shadow, "#34405c"), (0, INK)]:
        parts.append(pixel(MOBILE_PAD + dx, base + dx, name, px, color, bold=True,
                           letter=lambda i: f'class="l" style="animation-delay:{0.2 + i * per_letter:.2f}s"'))
    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME:.2f}s">')
    for y, line in zip(acronym_y, acronym):
        parts.append(label(MOBILE_PAD, y, line, MUTED))
    for y, line in zip(head_y, project["headline"]):
        parts.append(pixel(MOBILE_PAD, y, headline_runs(line, project), HEADLINE_PX, INK, bold=True))
    for y, line in zip(pitch_y, pitch):
        parts.append(label(MOBILE_PAD, y, line, SOFT_INK, px=BODY_PX))
    parts.append("</g>")

    def rule(y):
        return (f'<line x1="{MOBILE_PAD}" y1="{y}" x2="{MOBILE_W - MOBILE_PAD}" y2="{y}" '
                f'stroke="{FRAME}" stroke-width="{STROKE}"/>')

    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME + 0.15:.2f}s">' + rule(steps_top))
    for i, (step, text, y) in enumerate(zip(steps, step_lines, step_y)):
        lit = f'class="ov lit" style="animation-delay:{CYCLE_START + i * CYCLE / len(steps):.2f}s"'
        top, bottom = y - step_cap - 18, y + 40 * len(text) + 22
        parts.append(lit_panel(lit, MOBILE_PAD - 20, top, width + 40, bottom - top))
        rows = FLAG_ICONS[step["icon"]]
        mid = y + 30
        icon_top = round(mid - len(rows) * 2)
        cover = f'x="{MOBILE_PAD - 4}" y="{icon_top - 4}" width="56" height="{len(rows) * 4 + 8}"'
        parts.append(icon(MOBILE_PAD, mid, step["icon"], ICON_BLUE, px=4)
                     + f'<g {lit}><rect {cover} fill="url(#bg)"/><rect {cover} fill="{ICON_BLUE}" fill-opacity="0.07"/>'
                     + lit_icon(step["icon"], MOBILE_PAD, mid) + "</g>"
                     + pixel(MOBILE_TEXT_X, y, step["title"], STEP_PX, INK, bold=True))
        for j, line in enumerate(text):
            parts.append(label(MOBILE_TEXT_X, y + 40 * (j + 1), line, SOFT_INK, px=BODY_PX))
    parts.append("</g>")

    parts.append(f'<g class="f" style="animation-delay:{TYPE_TIME + 0.3:.2f}s">' + rule(modules_top))
    for i, (module, note, y) in enumerate(zip(modules, notes, module_y)):
        mid = y - PIXEL_CAP * MODULE_PX / 2
        status = module["status"].lower()
        text = title_case(status)
        parts.append(icon(MOBILE_PAD, mid, module["icon"], ICON_BLUE, px=3.5)
                     + module_motion(module["icon"], MOBILE_PAD, mid, phase=i * 1.15)
                     + pixel(MOBILE_TEXT_X, y, module["name"], MODULE_PX, INK, bold=True)
                     + pill(MOBILE_W - MOBILE_PAD - badge_w(text), mid, text, STATUS[status]))
        for j, line in enumerate(note):
            parts.append(label(MOBILE_TEXT_X, y + 30 + 12 + j * BODY_LINE, line, SOFT_INK, px=BODY_PX))
    parts.append("</g></svg>")
    write(os.path.join(OUT_DIR, f"{slug}-mobile.svg"), parts)


def button(path, text, glyph, primary, delay):
    """One of the two link buttons under the flagship, RPG style: icon, label and arrow, centered."""
    cap = 4 * PIXEL_CAP
    text_w = pixel_width(text, 4, bold=True)
    total = 36 + 20 + text_w + 18 + 13
    x = round((BUTTON_W - total) / 2)
    bottom = (BUTTON_H + cap) // 2
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{BUTTON_W}" height="{BUTTON_TOP + BUTTON_H}" '
        f'viewBox="0 {-BUTTON_TOP} {BUTTON_W} {BUTTON_TOP + BUTTON_H}">',
        "<style>@keyframes rise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
        f".f{{opacity:0;animation:rise .45s ease-out both}}{REDUCED_MOTION}</style>",
        gradient(BUTTON_H),
        f'<g class="f" style="animation-delay:{delay:.2f}s">',
        button_frame(0, 0, BUTTON_W, BUTTON_H, BLUE if primary else BLUE_OUTLINE),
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
            flagship_mobile(project)
            button(f"{slug}-repo.svg", project["buttons"]["repo"], "github", True, TYPE_TIME + 0.6)
            button(f"{slug}-site.svg", project["buttons"]["site"], "globe", False, TYPE_TIME + 0.7)
        else:
            card(project, name_px)


if __name__ == "__main__":
    main()
