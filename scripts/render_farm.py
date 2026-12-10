#!/usr/bin/env python3
"""
Render the last year of contributions as an ASCII farm in the portrait's style.

The landscape (mountains, sun, pines, barn, silo) comes from
data/farm_scene.json, painted and converted to ASCII by make_farm_scene.py.
The scenery prints in under a scanline, then the tractor starts doing laps of the
field. On its quick first pass each week's column turns from grass to seed beds in
GitHub's contribution greens, each with a crop that grows with the day's level. After that it keeps
circling, wheels spinning, while the chickens peck in the yard.

Drawn at 2x and shown at half size in the README.

    python scripts/render_farm.py
"""
import datetime
import json
import os

from theme import CYAN, FRAME, GOLD, INK, MUTED, SOFT_INK, TITLEBAR_H, esc, window, write

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "data", "stats.json")
SCENE = os.path.join(ROOT, "data", "farm_scene.json")
OUT = os.path.join(ROOT, "assets", "farm.svg")

SCALE = 2
CW, CH = 8, 15
FONT_SIZE = CH * 0.9
X0 = 40
ART_TOP = TITLEBAR_H * SCALE + 18

SCENE_ROWS = 30
MONTHS = SCENE_ROWS + 1
FIELD_TOP = MONTHS + 2               # 14 text rows = 7 day rows of PITCH_Y; a row of air above
YARD_TOP = FIELD_TOP + 14 + 1
GRASS = YARD_TOP + 5
ROWS = GRASS + 1
# The field is laid out in pixels, not on the text grid, so the beds come out square
# like GitHub's: the horizontal pitch fits however many weeks the year spans.
PITCH_Y = 2 * CH
DAY_LABEL_W = 44
GAP = 4

UNTILLED = "#2b4a33"
# GitHub's own contribution greens, so the field reads like the graph every visitor
# already knows. Days with no contributions are bare soil.
BEDS = ["#3a2f23", "#0e4429", "#006d32", "#26a641", "#39d353"]
CROPS = ["", ",", "v", "Y", "\u00a5"]   # a crop on each bed that grows with the level
RED = "#ff7b72"

SCENE_COLORS = {
    "sun": GOLD, "far": "#8b949e", "snow": INK, "hill": "#6e7681", "meadow": "#3d5a45",
    "tree": "#2ea043", "barn": "#e5534b", "roof": "#f47067", "window": GOLD, "door": "#a0413b",
    "silo": "#adbac7", "trim": INK,
}

# The tractor faces right, the way it drives. Its wheels are drawn without spokes:
# the spokes are two overlay frames (+ and x) that alternate so the wheels turn.
def _tractor():
    """Lay the tractor out piece by piece on a grid, so its outlines line up exactly."""
    grid = [[" "] * 31 for _ in range(11)]
    pieces = [
        (0, 23, "_"), (1, 22, "|=|"), (2, 22, "| |"), (3, 22, "| |"),          # exhaust stack
        (4, 15, "\\______|_|____"), (5, 29, "\\"), (6, 30, "|"), (7, 29, "/"),  # hood
        (5, 15, "|"), (6, 15, "|"), (7, 15, "|"), (6, 17, "[][][][][]"),       # cowl and grille
        (7, 16, "_____________"),
        (4, 2, "___"), (5, 2, "|"), (6, 2, "|"), (7, 2, "|"),                  # rear fender
        (6, 4, ".-'''-."), (7, 3, "/"), (7, 11, "\\"), (8, 2, "|"), (8, 12, "|"),  # rear wheel
        (9, 3, "\\"), (9, 11, "/"), (10, 4, "'-...-'"),
        (8, 13, "______"),                                                   # chassis
        (8, 19, ".---."), (9, 18, "(     )"), (10, 19, "'---'"),             # front wheel
    ]
    for r, c, text in pieces:
        grid[r][c:c + len(text)] = text
    return ["".join(row) for row in grid]


TRACTOR = _tractor()
REAR_HUB = (8, 7)                     # (row, col) of each axle within TRACTOR
FRONT_HUB = (9, 21)
SPOKES = [                            # rear wheel rows around the axle, and the front hub; frame A then B
    (["   |   ", " --@-- ", "   |   "], "+"),
    ([" \\   / ", "   @   ", " /   \\ "], "x"),
]
# The farmer sits over the rear wheel with a hand on the steering wheel, and every
# so often lets go to wave.
FARMER = [
    "  .---.    ",
    " _|___|_   ",
    "  (o.o)    ",
    "  /|#|\\__o",
    "  _|#|____",
]
FARMER_WAVE = [
    "  .---.    ",
    "\\_|___|_   ",
    " \\(^.^)    ",
    "   |#|\\__o",
    "  _|#|____",
]
FARMER_COL = 5

# Hens face right; mirrored, they walk left. Two walking frames swap legs, and two
# feeding frames go from standing to beak-in-the-dirt.
HEN_WALK = [
    ["    ,~  ", "   (o>  ", "\\\\_/ )  ", " \\__/   ", "  / \\   "],
    ["    ,~  ", "   (o>  ", "\\\\_/ )  ", " \\__/   ", "   ||   "],
]
HEN_PECK = [
    ["    ,~  ", "   (o>  ", "\\\\_/ )  ", " \\__/   ", "  _|_   "],
    ["        ", "        ", "\\\\___   ", " \\__ \\,~", "  _|(o> "],
]
CHICK = [["(.>", "/ \\"], ["(.>", " | "]]
HAY = ["    ____", "   (____)", " ____(____)", "(____)(____)"]
# Clouds drifting across the sky: (art, row, start column, seconds per crossing, delay).
CLOUDS = [
    ([" .--.  ", "(    ).", "(__.__)"], 1, -12, 90, -20),
    (["  .-.   ", " (   ).-.", "(___(___))"], 4, -12, 120, -75),
]

PRINT_TIME = 1.2
DRIVE_START = PRINT_TIME + 0.1
FIRST_LAP = 5.0                      # a brisk first pass tills the field, so the graph appears quickly
LAP = 9.0                            # then it cruises
TRACTOR_PARK_C = 150                 # where it sits if the viewer prefers reduced motion

CSS = (
    "@keyframes print{from{opacity:0}to{opacity:1}}"
    ".r{opacity:0;animation:print .3s ease-out both}"
    "@keyframes scan{0%{opacity:.9;transform:translateY(0)}92%{opacity:.9}"
    f"100%{{opacity:0;transform:translateY({SCENE_ROWS * CH}px)}}}}"
    f".sc{{opacity:0;animation:scan {PRINT_TIME}s linear both}}"
    "@keyframes till{to{opacity:0}}"
    ".u{animation:till .3s ease-out both}"
    "@keyframes sprout{0%{opacity:0;transform:translateY(8px)}100%{opacity:1;transform:none}}"
    ".g{opacity:0;animation:sprout .5s ease-out both}"
    "@keyframes puff{0%{opacity:0;transform:translate(0,0)}20%{opacity:.8}"
    "100%{opacity:0;transform:translate(16px,-50px)}}"
    ".pf{opacity:0;animation:puff 2.2s ease-out infinite}"
    "@keyframes spin{0%,49%{opacity:1}50%,100%{opacity:0}}"
    ".ha{animation:spin .36s step-end infinite}"
    ".hb{animation:spin .36s step-end -.18s infinite}"
    # The tractor chugs up and down; the farmer bounces half a beat later.
    "@keyframes chug{0%,49%{transform:none}50%,100%{transform:translateY(-2px)}}"
    ".ch{animation:chug .36s linear infinite}"
    ".bo{animation:chug .36s linear -.18s infinite}"
    # Every 9 seconds he waves for a couple of seconds, arm going back and forth.
    "@keyframes hold{0%,74%{opacity:1}75%,97%{opacity:0}98%,100%{opacity:1}}"
    "@keyframes wave{0%,74%{opacity:0}75%,97%{opacity:1}98%,100%{opacity:0}}"
    ".fa{animation:hold 9s linear infinite}"
    ".fb{opacity:0;animation:wave 9s linear infinite}"
    # Generic two-frame flip-book used by the hens' legs and beaks.
    "@keyframes f0{0%,49.9%{opacity:1}50%,100%{opacity:0}}"
    "@keyframes f1{0%,49.9%{opacity:0}50%,100%{opacity:1}}"
    ".k0{animation:f0 1s linear infinite}"
    ".k1{opacity:0;animation:f1 1s linear infinite}"
)


def noise(r, c):
    return ((c * 73856093) ^ (r * 19349663)) % 1000 / 1000


def cx(col):
    return X0 + col * CW


def cy(row):
    """Baseline of a character row."""
    return ART_TOP + row * CH + CH * 0.78


def runs(chars, colors):
    """Group a row into (color, text) runs; spaces inherit the current color."""
    out, current, buf = [], None, ""
    for char, color in zip(chars, colors):
        color = color if char != " " else current
        if color != current and buf:
            out.append((current, buf))
            buf = ""
        current = color
        buf += char
    if buf:
        out.append((current, buf))
    return out


def line_svg(chars, colors, col, row, cls="", style=""):
    if not "".join(chars).strip():
        return ""
    body = "".join(f'<tspan fill="{c}">{esc(s)}</tspan>' if c else esc(s) for c, s in runs(chars, colors))
    attrs = (f' class="{cls}"' if cls else "") + (f' style="{style}"' if style else "")
    return (f'<text{attrs} x="{cx(col):.1f}" y="{cy(row):.1f}" font-size="{FONT_SIZE:.1f}" xml:space="preserve" '
            f'textLength="{len(chars) * CW}" lengthAdjust="spacingAndGlyphs">{body}</text>')


def sprite_svg(lines, row, col, color_of, cls="", style="", backing=False):
    """A movable sprite: one <text> per line. With backing, nothing behind shows through its spaces."""
    attrs = (f' class="{cls}"' if cls else "") + (f' style="{style}"' if style else "")
    out = [f"<g{attrs}>"]
    for i, line in enumerate(lines):
        filled = [j for j, char in enumerate(line) if char != " "]
        if backing and filled:
            out.append(f'<rect x="{cx(col + filled[0]):.1f}" y="{ART_TOP + (row + i) * CH:.1f}" '
                       f'width="{(filled[-1] - filled[0] + 1) * CW}" height="{CH}" fill="url(#bg)"/>')
        out.append(line_svg(list(line), [color_of(i, j, ch) for j, ch in enumerate(line)], col, row + i))
    out.append("</g>")
    return out


STEEL = "#8b949e"
TRACTOR_GREEN = "#3fb950"
TRACTOR_ROW = SCENE_ROWS - len(TRACTOR)


def tractor_color(i, j, ch):
    rear = (6 <= i <= 10 and 3 <= j <= 12) or (i == 8 and j == 2)
    front = 8 <= i <= 10 and 18 <= j <= 24
    if rear or front:
        return GOLD if ch in "@+x" else SOFT_INK
    if ch in "[]=" or (i <= 3 and j >= 19):
        return STEEL                               # grille and exhaust stack
    if i == 4 and ch in "|\\" and 15 <= j <= 17:
        return STEEL                               # steering column
    return TRACTOR_GREEN


def farmer_color(i, j, ch):
    if i <= 1 and ch in ".-_|'":
        return GOLD                                # straw hat
    if i == 2 and ch in "o^.()":
        return "#f0c8a0"                           # face
    if ch == "#":
        return "#58a6ff"                           # overalls
    if i >= 3 and (ch in "o" or (ch == "_" and j >= 7)):
        return STEEL                               # steering wheel and seat
    return RED                                     # shirt sleeves


def tractor(cols):
    """The tractor with the farmer aboard, drawn parked; the .tr animation drives it."""
    row = TRACTOR_ROW
    park = TRACTOR_PARK_C
    out = [f'<clipPath id="lane"><rect x="{cx(0)}" y="{ART_TOP}" width="{cols * CW}" '
           f'height="{SCENE_ROWS * CH}"/></clipPath>',
           '<g clip-path="url(#lane)"><g class="tr">']
    out.append('<g class="ch">')
    out += sprite_svg(TRACTOR, row, park, tractor_color, backing=True)
    # Paintwork over the body, so the hood and fender read as solid.
    for c0, c1, r0, r1 in [(16, 30, 5, 7), (3, 15, 5, 5)]:
        out.append(f'<rect x="{cx(park + c0):.1f}" y="{ART_TOP + (row + r0) * CH + CH * .45:.1f}" '
                   f'width="{(c1 - c0) * CW}" height="{(r1 - r0 + .55) * CH:.1f}" fill="{TRACTOR_GREEN}" fill-opacity=".28"/>')
    out.append("</g>")
    # The farmer bounces half a beat behind the tractor, and now and then waves.
    out.append('<g class="bo">')
    out += sprite_svg(FARMER, row + 1, park + FARMER_COL, farmer_color, cls="fa", backing=True)
    out += sprite_svg(FARMER_WAVE, row + 1, park + FARMER_COL, farmer_color, cls="fb cf", backing=True)
    out.append("</g>")
    out.append('<g class="ch">')
    # Spokes: frame A is the one left showing under reduced motion.
    for k, (rear, front) in enumerate(SPOKES):
        out.append(f'<g class="{"ha" if k == 0 else "hb cf"}">')
        r, c = REAR_HUB
        for d, spoke in enumerate(rear):
            out += sprite_svg([spoke], row + r - 1 + d, park + c - len(spoke) // 2,
                              lambda i, j, ch: GOLD if ch == "@" else SOFT_INK)
        fr, fc = FRONT_HUB
        out += sprite_svg([front], row + fr, park + fc, lambda i, j, ch: GOLD)
        out.append("</g>")
    out.append("</g>")
    stack = TRACTOR[0].index("_")
    for k, delay in enumerate([0, 0.7, 1.4]):
        out.append(f'<text class="pf tw" x="{cx(park + stack):.1f}" y="{cy(row - 1):.1f}" '
                   f'fill="{STEEL}" font-size="{FONT_SIZE + k * 2:.1f}" style="animation-delay:{delay}s">'
                   f'{"oO°"[k]}</text>')
    out.append("</g></g>")
    return out


def hen_color(i, j, ch):
    if ch == "~" or (ch == "," and j >= 4):
        return RED                                 # comb
    if ch == ">":
        return GOLD                                # beak
    if i == 4 and ch in "_|/\\":
        return GOLD                                # legs
    return SOFT_INK


def flipbook(frames, row, col, color, period):
    """Alternate two sprite frames every period/2 seconds; the first is the reduced-motion pose."""
    out = []
    for k, frame in enumerate(frames):
        out += sprite_svg(frame, row, col, color, cls="k0" if k == 0 else "k1 cf",
                          style=f"animation-duration:{period}s")
    return out


def hen(uid, col, dist, period, delay, chick=False):
    """
    A hen that walks `dist` px right, feeds, turns round, walks back and feeds again,
    every `period` seconds. Returns (css, svg). The walk and feed poses are separate
    flip-books, shown in turn; the flip mirrors the whole hen about her own middle.
    """
    walk, feed = 34, 16                            # percent of the cycle per walk and per feed
    a, b, c = walk, walk + feed, 2 * walk + feed
    t = f"{period}s"
    css = (
        f"@keyframes m{uid}{{0%{{transform:translateX(0)}}{a}%,{b}%{{transform:translateX({dist}px)}}"
        f"{c}%,100%{{transform:translateX(0)}}}}"
        f"@keyframes t{uid}{{0%,{b - .1:.1f}%{{transform:scaleX(1)}}{b}%,99.9%{{transform:scaleX(-1)}}}}"
        f"@keyframes w{uid}{{0%,{a - .1:.1f}%{{opacity:1}}{a}%,{b - .1:.1f}%{{opacity:0}}"
        f"{b}%,{c - .1:.1f}%{{opacity:1}}{c}%,100%{{opacity:0}}}}"
        f"@keyframes e{uid}{{0%,{a - .1:.1f}%{{opacity:0}}{a}%,{b - .1:.1f}%{{opacity:1}}"
        f"{b}%,{c - .1:.1f}%{{opacity:0}}{c}%,100%{{opacity:1}}}}"
        f".m{uid}{{animation:m{uid} {t} linear {delay}s infinite}}"
        f".t{uid}{{transform-box:fill-box;transform-origin:center;animation:t{uid} {t} linear {delay}s infinite}}"
        f".w{uid}{{animation:w{uid} {t} linear {delay}s infinite}}"
        f".e{uid}{{opacity:0;animation:e{uid} {t} linear {delay}s infinite}}"
    )
    width = len(HEN_WALK[0][0])
    # An invisible bar, symmetric about the hen, pins the mirror's center to her middle
    # even with the chick trailing on one side.
    reach = 5 if chick else 0
    left, right = cx(col - reach), cx(col + width + reach)
    out = [f'<g class="m{uid}"><g class="t{uid}">',
           f'<rect x="{left:.1f}" y="{ART_TOP + YARD_TOP * CH:.1f}" width="{right - left:.1f}" height="1" fill="none"/>',
           f'<g class="w{uid}">']
    out += flipbook(HEN_WALK, YARD_TOP, col, hen_color, 0.4)
    out.append(f'</g><g class="e{uid} cf">')
    out += flipbook(HEN_PECK, YARD_TOP, col, hen_color, 0.9)
    out.append("</g>")
    if chick:
        out += flipbook(CHICK, YARD_TOP + 3, col - reach, lambda i, j, ch: GOLD, 0.3)
    out.append("</g></g>")
    return css, out


def yard(cols):
    """The yard: scattered corn, a hay stack, and three hens out feeding. Returns (css, svg)."""
    out = []
    grass_line = ["\"',."[int(noise(GRASS, c) * 4)] if noise(c, GRASS) < 0.6 else " " for c in range(cols)]
    out.append(line_svg(grass_line, ["#2ea043"] * cols, 0, GRASS))
    for corn, col in [(": . : .", 40), (". : .", 100), (": .", 146)]:
        out += sprite_svg([corn], YARD_TOP + 4, col, lambda i, j, ch: "#bb8009")
    out += sprite_svg(HAY, YARD_TOP + 1, 160, lambda i, j, ch: "#d29922")
    css = ""
    for args in [("a", 28, 120, 11, 0), ("b", 70, 200, 15, -5, True), ("c", 122, 140, 12, -8)]:
        hen_css, hen_svg = hen(*args)
        css += hen_css
        out += hen_svg
    return css, out


def clouds(cols):
    """A couple of faint clouds drifting across the sky, behind everything else. Returns (css, svg)."""
    css, out = "", []
    for k, (art, row, col, secs, delay) in enumerate(CLOUDS):
        travel = (cols - col + 2) * CW
        css += (f"@keyframes cl{k}{{from{{transform:translateX(0)}}to{{transform:translateX({travel}px)}}}}"
                f".cl{k}{{opacity:.45;animation:cl{k} {secs}s linear {delay}s infinite}}")
        out += sprite_svg(art, row, col, lambda i, j, ch: SOFT_INK, cls=f"cl{k} tw")
    return css, ['<g clip-path="url(#lane)">'] + out + ["</g>"]


def weeks(days):
    first = datetime.date.fromisoformat(days[0]["date"])
    column = [None] * ((first.weekday() + 1) % 7)
    grid = []
    for day in days:
        column.append(day)
        if len(column) == 7:
            grid.append(column)
            column = []
    if column:
        grid.append(column + [None] * (7 - len(column)))
    return grid


def main():
    data = json.load(open(SRC))
    scene = json.load(open(SCENE))
    grid = weeks(data["days"])
    cols = scene["cols"]
    width = X0 * 2 + cols * CW

    # Field geometry: square beds on a pixel pitch that fits the year's week count.
    art_w = cols * CW
    pitch_x = min(PITCH_Y, int((art_w - DAY_LABEL_W) / len(grid)))
    bed = pitch_x - GAP
    field_w = len(grid) * pitch_x - GAP
    field_x0 = cx(0) + (art_w - DAY_LABEL_W - field_w) / 2 + DAY_LABEL_W
    field_y0 = ART_TOP + FIELD_TOP * CH

    # The tractor laps from just off the left edge of the scene to just off the right.
    # It's drawn at its parked spot and animated relative to it, so with reduced motion
    # (which strips transforms) it simply stays parked.
    tractor_w = len(TRACTOR[0]) * CW
    park_x = cx(TRACTOR_PARK_C)
    enter_x, exit_x = cx(0) - tractor_w, cx(cols)

    def till_time(x):
        """When the middle of the tractor first passes x, on the quick first lap."""
        progress = (x - enter_x - tractor_w / 2) / (exit_x - enter_x)
        return DRIVE_START + FIRST_LAP * progress

    footer_top = ART_TOP + ROWS * CH + 18
    height = footer_top + 108
    drive = (f"from{{transform:translateX({enter_x - park_x:.1f}px)}}"
             f"to{{transform:translateX({exit_x - park_x:.1f}px)}}")
    css = CSS + (f"@keyframes drive{{{drive}}}"
                 f".tr{{animation:drive {FIRST_LAP}s linear {DRIVE_START}s 1 both,"
                 f"drive {LAP}s linear {DRIVE_START + FIRST_LAP}s infinite}}")
    yard_css, yard_parts = yard(cols)
    cloud_css, cloud_parts = clouds(cols)
    css += yard_css + cloud_css
    parts = window(width, height, f"~$ ./farm.sh --season {data['range']['end'][:4]}", scale=SCALE, css=css)

    # Scenery prints top to bottom under a scanline, like the portrait.
    for r, (line, colors) in enumerate(zip(scene["scene"], scene["scene_colors"])):
        parts.append(line_svg(list(line), [SCENE_COLORS.get(c) for c in colors], 0, r, cls="r",
                              style=f"animation-delay:{PRINT_TIME * r / SCENE_ROWS:.3f}s"))
    parts.append(f'<rect class="sc tw" x="0" y="{ART_TOP}" width="{width}" height="3" fill="{CYAN}"/>')
    parts += cloud_parts

    labels = [(ci, datetime.date.fromisoformat(col[0]["date"]).strftime("%b"))
              for ci, col in enumerate(grid) if col[0] and int(col[0]["date"][8:]) <= 7 and ci < len(grid) - 2]
    for i, (ci, label) in enumerate(labels):
        if i + 1 < len(labels) and labels[i + 1][0] - ci < 3:
            continue
        parts.append(f'<text x="{field_x0 + ci * pitch_x:.1f}" y="{field_y0 - 12:.1f}" fill="{MUTED}" '
                     f'font-size="22">{label}</text>')
    for d, name in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        parts.append(f'<text x="{field_x0 - 10:.1f}" y="{field_y0 + d * PITCH_Y + PITCH_Y / 2 + 7:.1f}" '
                     f'fill="{MUTED}" font-size="20" text-anchor="end">{name}</text>')

    # Field: untilled grass until the tractor's first pass, then each day's seed bed in its
    # contribution color with a crop that grows with the level. The best day gets a gold ring.
    best = data["best_day"]
    planted = 0
    crop_size = round(bed * 0.72)
    for ci, column in enumerate(grid):
        x = field_x0 + ci * pitch_x
        when = till_time(x + bed / 2)
        grass, beds = [], []
        for d, day in enumerate(column):
            if not day:
                continue
            y = field_y0 + d * PITCH_Y + (PITCH_Y - bed) / 2
            tuft = "'" if noise(d, ci) < 0.5 else '"'
            grass.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bed}" height="{bed}" rx="4" fill="{UNTILLED}" '
                         f'opacity=".45"/><text x="{x + bed / 2:.1f}" y="{y + bed * 0.8:.1f}" fill="#3d6b47" '
                         f'font-size="{crop_size}" text-anchor="middle">{tuft}</text>')
            level = min(day["level"], 4)
            planted += bool(level)
            ring = f' stroke="{GOLD}" stroke-width="3"' if day["date"] == best["date"] else ""
            beds.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bed}" height="{bed}" rx="4" fill="{BEDS[level]}"{ring}>'
                        f'<title>{day["count"]} contributions on {day["date"]}</title></rect>')
            if level:
                beds.append(f'<text x="{x + bed / 2:.1f}" y="{y + bed * 0.74:.1f}" fill="#e6ffec" opacity=".85" '
                            f'font-size="{crop_size}" font-weight="700" text-anchor="middle">{CROPS[level]}</text>')
        parts.append(f'<g class="u tw" style="animation-delay:{when:.2f}s">{"".join(grass)}</g>')
        parts.append(f'<g class="g" style="animation-delay:{when + 0.12:.2f}s">{"".join(beds)}</g>')

    parts += tractor(cols)
    parts += yard_parts

    # Footer: the headline numbers and a legend in the same colors as the beds.
    parts.append(f'<line x1="{X0}" y1="{footer_top}" x2="{width - X0}" y2="{footer_top}" stroke="{FRAME}"/>')
    best_date = datetime.date.fromisoformat(best["date"]).strftime("%b %-d, %Y")
    size, line1, line2 = 26, footer_top + 44, footer_top + 88
    parts.append(
        f'<text x="{X0}" y="{line1}" font-size="{size}" fill="{MUTED}"><tspan fill="{CYAN}">$</tspan> '
        f'<tspan fill="#39d353" font-weight="700">{data["total_contributions"]:,}</tspan> contributions in the last year'
        f'  &#183;  <tspan fill="{INK}" font-weight="700">{planted}</tspan> days planted</text>')
    parts.append(f'<text x="{width - X0}" y="{line1}" font-size="{size - 2}" fill="{MUTED}" text-anchor="end">'
                 f'<tspan fill="{GOLD}">&#9675;</tspan> best day <tspan fill="{GOLD}" font-weight="700">{best["count"]}</tspan>'
                 f' on {esc(best_date)}</text>')
    char = (size - 2) * 0.6
    # textLength pins the label's width so the legend swatches land right after it in any font.
    parts.append(f'<text x="{X0}" y="{line2}" font-size="{size - 2}" fill="{MUTED}" xml:space="preserve" '
                 f'textLength="{6 * char:.1f}" lengthAdjust="spacingAndGlyphs"><tspan fill="{CYAN}">$</tspan> less</text>')
    lx = X0 + char * 7
    for level, color in enumerate(BEDS):
        parts.append(f'<rect x="{lx:.1f}" y="{line2 - bed + 4:.1f}" width="{bed}" height="{bed}" rx="4" fill="{color}"/>')
        if level:
            parts.append(f'<text x="{lx + bed / 2:.1f}" y="{line2 - bed + 4 + bed * 0.74:.1f}" fill="#e6ffec" '
                         f'opacity=".85" font-size="{crop_size}" font-weight="700" text-anchor="middle">{CROPS[level]}</text>')
        lx += bed + 6
    parts.append(f'<text x="{lx + 6:.1f}" y="{line2}" font-size="{size - 2}" fill="{MUTED}">more  &#183;  one bed per day</text>')
    parts.append(f'<text x="{width - X0}" y="{line2}" font-size="{size - 2}" fill="{MUTED}" text-anchor="end">'
                 f'<tspan fill="{INK}" font-weight="700">1</tspan> farmer &#183; <tspan fill="{INK}" font-weight="700">3</tspan> hens + 1 chick</text>')
    parts.append("</svg>")
    write(OUT, parts)


if __name__ == "__main__":
    main()
