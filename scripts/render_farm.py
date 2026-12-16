#!/usr/bin/env python3
"""
Render the last year of contributions as a pixel-art farm.

The contribution graph is the field: one plot of plowed soil per day, with a crop
that grows taller the more was contributed that day (sprout, leafy plant, budding
stalk, ripe golden crop), colored for the season its week falls in. Above it sits a dusk landscape (hills, barn, silo, pines, windpump) with a
tractor driving along the top of the field and two hens feeding by the barn.

The landscape is painted on a coarse grid of U-pixel blocks and written out as one
path per color. Nothing here needs more than the standard library.

Drawn at 2x and shown at half size in the README.

    python scripts/render_farm.py
"""
import datetime
import json
import math
import os

from lettering import label
from motion import MOTION_CSS, frames
from theme import FRAME_INSET, GOLD, INK, MUTED, window, write

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "data", "stats.json")
OUT = os.path.join(ROOT, "assets", "farm.svg")

SCALE = 2
W = 1680
U = 6                                  # one art pixel, in SVG units
COLS, ROWS = W // U, 54                # landscape size in art pixels
TOP = FRAME_INSET                      # the scene starts right under the frame
HORIZON = 45                           # row where the grass starts
STAND = 50                             # row everything on the grass stands on

PAD = 40
DAY_LABEL_W = 58
PITCH, BED = 28, 24                    # plot spacing and size; a plot is 8 x 8 sprite pixels
SP = BED // 8                          # one sprite pixel, in SVG units
MONTHS_Y = TOP + ROWS * U + 40
FIELD_Y = MONTHS_Y + 18
FOOTER_Y = FIELD_Y + 7 * PITCH + 46
H = FOOTER_Y + 36

SOIL, FURROW = "#161b22", "#21262d"

# Contributions in a day -> growth stage: 0, 1-3, 4-9, 10-19, 20+.
STAGE_AT = [1, 4, 10, 20]

# Crop sprites, 8 x 8 with the furrow as the bottom row. Keys: d stalk, m leaf, l lit leaf,
# t tip (bud or grain), h grain highlight.
CROPS = [
    [],
    ["........", "........", "........", ".ll..ll.",
     "..lmml..", "...dd...", "...dd..."],
    ["........", "........", "...ll...", "..lmml..",
     "ll.mm.ll", ".lmddml.", "...dd..."],
    ["...tt...", "...tt...", ".l.dd...", ".lldd.l.",
     "...ddll.", ".llmd...", "...dd..."],
    [".t.hh.t.", ".thtth.t", "..tttt..", "l..dd..l",
     "ll.dd.ll", ".lmddml.", "...dd..."],
]

# Season -> (stalk, leaf, lit leaf, bud tip, ripe grain, grain highlight).
SEASONS = {
    "winter": ("#4c6b66", "#62877f", "#7ba39c", "#a9cbc4", "#f6c96b", "#ffe3a3"),
    "spring": ("#2ea043", "#3fb950", "#56d364", "#a6f0b4", "#f6c96b", "#ffe3a3"),
    "summer": ("#238636", "#2ea043", "#3fb950", "#f6c96b", "#f6c96b", "#ffe3a3"),
    "autumn": ("#d97742", "#e8964f", "#f0b25c", "#f6c96b", "#f6c96b", "#ffe3a3"),
}
MONTH_SEASON = {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring",
                6: "summer", 7: "summer", 8: "summer", 9: "autumn", 10: "autumn", 11: "autumn"}

SKY = [(0, "#111722"), (10, "#1a2238"), (19, "#2f2f52"), (26, "#5a4168"), (32, "#a05d63"), (38, "#d98a5c")]
SKY_BAND = 3                           # rows per flat band of sky
SUN, SUN_X, SUN_Y, SUN_R = "#ffd08a", 190, 27, 8.4
FAR, MID, NEAR = "#37375c", "#26304c", "#1b3138"
GROUND = ["#3f9d55", "#2c7a44", "#256a3c", "#256a3c", "#256a3c", "#1d5532", "#173f2a", "#13291f", "#101b19"]

CSS = (
    "@keyframes grow{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
    ".g{animation:grow .45s ease-out both}"
    "@keyframes f0{0%,49.9%{opacity:1}50%,100%{opacity:0}}"
    "@keyframes f1{0%,49.9%{opacity:0}50%,100%{opacity:1}}"
    ".k0{animation:f0 .5s linear infinite}.k1{opacity:0;animation:f1 .5s linear infinite}"
    f"@keyframes bob{{0%,49.9%{{transform:none}}50%,100%{{transform:translateY(-{U / 3:.0f}px)}}}}"
    ".bob{animation:bob .5s linear infinite}"
    f"@keyframes puff{{0%{{opacity:0;transform:none}}15%{{opacity:.55}}100%{{opacity:0;transform:translate(-{6 * U}px,-{9 * U}px)}}}}"
    ".pf{opacity:0;animation:puff 2.4s linear infinite}"
    "@keyframes tw{0%,100%{opacity:.75}50%{opacity:.2}}.st{animation:tw 4s ease-in-out infinite}"
)


class Art:
    """A sparse grid of colored art pixels, whose (0, 0) sits at SVG point (x0, y0)."""

    def __init__(self, x0=0, y0=TOP):
        self.px = {}
        self.x0, self.y0 = x0, y0

    def rect(self, x, y, w, h, color):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.px[i, j] = color

    def disc(self, cx, cy, r, color):
        for j in range(math.floor(cy - r), math.ceil(cy + r) + 1):
            for i in range(math.floor(cx - r), math.ceil(cx + r) + 1):
                if math.hypot(i - cx, j - cy) <= r:
                    self.px[i, j] = color

    def sprite(self, x, y, lines, palette):
        for j, line in enumerate(lines):
            for i, key in enumerate(line):
                if key in palette:
                    self.px[x + i, y + j] = palette[key]

    def svg(self):
        """One path per color, each horizontal run of pixels a single rectangle."""
        paths = {}
        for (x, y), color in sorted(self.px.items(), key=lambda p: (p[0][1], p[0][0])):
            runs = paths.setdefault(color, [])
            if runs and runs[-1][1] == y and runs[-1][0] + runs[-1][2] == x:
                runs[-1][2] += 1
            else:
                runs.append([x, y, 1])
        return "".join(
            f'<path fill="{color}" d="' + "".join(
                f"M{self.x0 + x * U} {self.y0 + y * U}h{n * U}v{U}h{-n * U}z" for x, y, n in runs) + '"/>'
            for color, runs in paths.items())


def blend(stops, at):
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if at <= b:
            t = (at - a) / (b - a)
            mix = [round(int(ca[i:i + 2], 16) * (1 - t) + int(cb[i:i + 2], 16) * t) for i in (1, 3, 5)]
            return "#" + "".join(f"{v:02x}" for v in mix)
    return stops[-1][1]


def sky():
    art = Art()
    for y in range(0, HORIZON, SKY_BAND):
        art.rect(0, y, COLS, SKY_BAND, blend(SKY, y))
    for r, strength in [(SUN_R + 7, .10), (SUN_R + 3, .22)]:
        reach = math.ceil(r)
        for j in range(SUN_Y - reach, SUN_Y + reach + 1):
            for i in range(SUN_X - reach, SUN_X + reach + 1):
                if math.hypot(i - SUN_X, j - SUN_Y) <= r:
                    band = blend(SKY, j // SKY_BAND * SKY_BAND)
                    art.px[i, j] = blend([(0, band), (1, SUN)], strength)
    art.disc(SUN_X, SUN_Y, SUN_R, SUN)
    return art.svg()


def stars():
    spots = [(18, 5), (47, 11), (71, 4), (96, 9), (124, 5), (149, 12), (171, 4), (226, 6), (251, 12), (268, 4)]
    return "".join(f'<rect class="st" x="{x * U + 1}" y="{TOP + y * U + 1}" width="{U - 2}" height="{U - 2}" '
                   f'fill="{INK}" opacity=".6" style="animation-delay:{-i * 1.3:.1f}s"/>'
                   for i, (x, y) in enumerate(spots))


def clouds():
    """Two flat clouds drifting right, wrapping round off-canvas. Returns (css, svg)."""
    css, out = "", []
    shapes = [([(5, 0, 8), (2, 1, 15), (0, 2, 21)], 92, 15, 150, "#3b3b61"),
              ([(4, 0, 6), (1, 1, 13), (0, 2, 16)], 232, 19, 190, "#4b416a")]
    for k, (rows, x, y, secs, color) in enumerate(shapes):
        art = Art()
        for dx, dy, n in rows:
            art.rect(x + dx, y + dy, n, 1, color)
        start, end = (-24 - x) * U, (COLS + 2 - x) * U
        css += (f"@keyframes c{k}{{from{{transform:translateX({start}px)}}to{{transform:translateX({end}px)}}}}"
                f".c{k}{{animation:c{k} {secs}s linear {secs * start / (end - start):.1f}s infinite}}")
        out.append(f'<g class="c{k}">{art.svg()}</g>')
    return css, "".join(out)


def pine(art, x, height, base=STAND - 2, colors=("#2f7d4c", "#1f5c3c", "#5a4034")):
    """A stepped pine whose sunlit side faces right. colors: (lit side, shaded side, trunk)."""
    lit, shade, trunk = colors
    for i in range(height):
        half = i % 4 // 2 + i // 4 + (i > 0)
        for dx in range(-half, half + 1):
            art.px[x + dx, base - height - 1 + i] = lit if dx > 0 else shade
    art.rect(x, base - 1, 1, 2, trunk)


def barn(art, x, base=STAND - 1):
    red, lit, roof, roof_lit, trim = "#a33f3f", "#c4504b", "#8a90a6", "#b3b8c9", "#f0e3d3"
    top = base - 11
    art.rect(x, top, 11, 11, red)
    art.rect(x + 11, top, 11, 11, lit)
    for i, half in enumerate([3, 5, 7, 9, 10, 11, 12]):           # gambrel roof over a gable
        y = top - 7 + i
        art.rect(x + 11 - half, y, half, 1, red)
        art.rect(x + 11, y, half, 1, lit)
        edge = 3 if i < 4 else 2
        art.rect(x + 11 - half, y, edge, 1, roof)
        art.rect(x + 11 + half - edge, y, edge, 1, roof_lit)
    art.rect(x + 8, top - 8, 6, 1, roof)
    art.rect(x + 9, top - 4, 4, 3, GOLD)                          # lamp on in the loft
    art.rect(x + 6, top + 3, 10, 8, trim)                         # door, with a cross brace
    art.rect(x + 7, top + 4, 8, 7, "#7c3036")
    for i in range(7):
        art.px[x + 7 + i, top + 4 + i] = art.px[x + 14 - i, top + 4 + i] = trim


def silo(art, x, base=STAND - 1):
    shades = ["#69738a", "#7c879d", "#919cb0", "#a6b0c1", "#b9c2d0", "#a6b0c1", "#919cb0"]
    for i, shade in enumerate(shades):
        art.rect(x + i, base - 21, 1, 21, shade)
    for y in range(base - 17, base, 5):
        art.rect(x, y, 7, 1, "#5f697e")
    art.rect(x, base - 22, 7, 1, "#8b4a50")
    art.rect(x + 1, base - 23, 5, 1, "#a3575a")
    art.rect(x + 2, base - 24, 3, 1, "#b8686a")


def windpump(art, x, base=STAND - 1):
    """The tower; its turning wheel is a separate flip-book."""
    for i in range(18):
        spread = i // 5
        art.px[x - spread, base - 1 - 17 + i] = art.px[x + spread, base - 1 - 17 + i] = "#7c879d"
        if i in (6, 12):
            art.rect(x - spread, base - 18 + i, 2 * spread + 1, 1, "#69738a")
    art.rect(x + 1, base - 20, 5, 1, "#7c879d")
    art.rect(x + 5, base - 21, 2, 3, "#c4504b")


def flipbook(frames, seconds):
    """Alternate two frames; the first is the pose kept under reduced motion."""
    return "".join(f'<g class="{"k0" if i == 0 else "k1 cf"}" style="animation-duration:{seconds}s">{art.svg()}</g>'
                   for i, art in enumerate(frames))


def wheel(x, y):
    frames = []
    for arms in [[(0, -1), (0, 1), (1, 0), (-1, 0)], [(1, 1), (1, -1), (-1, 1), (-1, -1)]]:
        art = Art()
        for dx, dy in arms:
            for r in range(1, 5 if 0 in (dx, dy) else 4):
                art.px[x + dx * r, y + dy * r] = "#d5dbe5"
        art.px[x, y] = "#c4504b"
        frames.append(art)
    return flipbook(frames, 1.2)


def ridge(x, base, waves):
    return round(base - sum(amp * math.sin(x / period + phase) for amp, period, phase in waves))


def land():
    art = Art()
    for x in range(COLS):
        layers = [(FAR, ridge(x, 35, [(2.6, 23, .6), (1.6, 11, 2.1)])),
                  (MID, ridge(x, 39, [(2, 31, 3.4), (1, 13, .5)])),
                  (NEAR, ridge(x, 42, [(1.4, 40, 1.2), (.7, 17, 2.6)]))]
        for color, y in layers:
            art.rect(x, y, 1, HORIZON - y, color)
    for i, color in enumerate(GROUND):
        art.rect(0, HORIZON + i, COLS, 1, color)
    for x, h in [(13, 15), (20, 20), (62, 17), (70, 12), (222, 13), (229, 18), (266, 20), (273, 14)]:
        pine(art, x, h)
    barn(art, 29)
    silo(art, 53)
    windpump(art, 248)
    return art.svg()


HEN = [["....rr..", "....www.", "w...wkoo", "ww.wwwr.", "wwwwww..", ".wwww...", "..o.o..."],
       ["........", "........", "w.......", "ww.ww...", "wwwwwwr.", ".wwwwwwk", "..o.o.oo"]]


def hens():
    out = ""
    for x, secs in [(84, 1.8), (97, 2.6)]:
        frames = []
        for lines in HEN:
            art = Art()
            art.sprite(x, STAND - 6, lines, {"w": "#eef1f5", "k": "#12161d", "r": "#ff7b72", "o": GOLD})
            frames.append(art)
        out += flipbook(frames, secs)
    return out


TRACTOR_X = 124                        # where it starts, and where it parks under reduced motion
TRACTOR_W = 27
LAP = 48


def tractor():
    """Returns (css, svg). Its loop starts partway through, so it's on screen from the first frame."""
    x, y = TRACTOR_X, STAND - 18
    paint, shade, light = "#3fb950", "#2a8a3e", "#6fdd7f"
    tire, steel = "#12161d", "#9aa5b5"
    body = Art()
    body.rect(x + 3, y, 12, 1, light)                             # canopy on two posts
    body.rect(x + 3, y + 1, 12, 1, shade)
    body.rect(x + 4, y + 2, 1, 6, steel)
    body.rect(x + 13, y + 2, 1, 6, steel)
    body.rect(x + 7, y + 2, 4, 1, GOLD)                           # farmer: hat, face, shirt, arm
    body.rect(x + 6, y + 3, 6, 1, GOLD)
    body.rect(x + 7, y + 4, 4, 2, "#f0c8a0")
    body.rect(x + 7, y + 6, 4, 3, "#58a6ff")
    body.rect(x + 11, y + 7, 2, 1, "#58a6ff")
    body.rect(x + 2, y + 8, 12, 5, paint)                         # fender, hood, grille, exhaust
    body.rect(x + 2, y + 8, 5, 1, light)
    body.rect(x + 14, y + 7, 11, 6, paint)
    body.rect(x + 14, y + 7, 11, 1, light)
    body.rect(x + 8, y + 13, 16, 1, shade)
    body.rect(x + 17, y + 9, 6, 1, shade)
    body.rect(x + 17, y + 11, 6, 1, shade)
    body.rect(x + 25, y + 8, 1, 5, steel)
    body.rect(x + 20, y + 3, 1, 4, steel)

    wheels = []
    for spokes in [[(0, 1), (0, -1), (1, 0), (-1, 0)], [(1, 1), (-1, -1), (1, -1), (-1, 1)]]:
        art = Art()
        for cx, cy, r, hub, reach in [(x + 6, y + 13, 5.4, 2.3, 4), (x + 22, y + 15, 3.3, 1.2, 2)]:
            art.disc(cx, cy, r, tire)
            for dx, dy in spokes:
                step = reach if 0 in (dx, dy) else max(reach - 1, 2)
                art.px[cx + dx * step, cy + dy * step] = "#566172"
            art.disc(cx, cy, hub, GOLD)
            art.px[cx, cy] = "#8a6d1f"
        wheels.append(art)

    puffs = "".join(
        f'<rect class="pf tw" x="{(x + 20 - k % 2) * U}" y="{TOP + (y + 1) * U}" width="{(1 + k % 2) * U}" '
        f'height="{(1 + k % 2) * U}" fill="{steel}" style="animation-delay:{-k * .8:.1f}s"/>' for k in range(3))
    start, end = (-TRACTOR_W - 2 - x) * U, (COLS + 2 - x) * U
    css = (f"@keyframes drive{{from{{transform:translateX({start}px)}}to{{transform:translateX({end}px)}}}}"
           f".tr{{animation:drive {LAP}s linear {LAP * start / (end - start):.2f}s infinite}}")
    return css, f'<g class="tr">{puffs}<g class="bob">{body.svg()}</g>{flipbook(wheels, .5)}</g>'


def weeks(days):
    """Columns of seven days, Sunday first, padded with None at either end."""
    first = datetime.date.fromisoformat(days[0]["date"])
    cells = [None] * ((first.weekday() + 1) % 7) + days
    cells += [None] * (-len(cells) % 7)
    return [cells[i:i + 7] for i in range(0, len(cells), 7)]


def month_labels(grid):
    """(column, label) where a new month starts, skipping any too close to the next one or the edge."""
    starts, seen = [], None
    for ci, column in enumerate(grid):
        month = next(day for day in column if day)["date"][:7]
        if month != seen:
            starts.append((ci, month))
            seen = month
    ends = [ci for ci, _ in starts[1:]] + [len(grid) + 1]
    return [(ci, datetime.date.fromisoformat(month + "-01").strftime("%b"))
            for (ci, month), end in zip(starts, ends) if end - ci >= 3]


def stage(count):
    return sum(count >= at for at in STAGE_AT)


def crop_defs():
    """One <symbol> per season and stage, a path per color, placed with <use>."""
    out = []
    for season, (stalk, leaf, lit, bud, grain, glint) in SEASONS.items():
        for level, rows in enumerate(CROPS[1:], 1):
            tip = bud if level == 3 else grain
            colors = {"d": stalk, "m": leaf, "l": lit, "t": tip, "h": glint}
            paths = {}
            for j, row in enumerate(rows):
                for i, key in enumerate(row):
                    if key in colors:
                        paths.setdefault(colors[key], []).append(f"M{i * SP} {j * SP}h{SP}v{SP}h{-SP}z")
            out.append(f'<symbol id="{season[0]}{level}" overflow="visible">' + "".join(
                f'<path fill="{c}" d="{"".join(d)}"/>' for c, d in paths.items()) + "</symbol>")
    return "<defs>" + "".join(out) + "</defs>"


def plot(x, y):
    """Plowed soil with a furrow along the bottom row, as path segments."""
    return f"M{x} {y}h{BED}v{BED - SP}h{-BED}z", f"M{x} {y + BED - SP}h{BED}v{SP}h{-BED}z"


def season_of(column):
    return MONTH_SEASON[int(next(day for day in column if day)["date"][5:7])]


def field(data):
    grid = weeks(data["days"])
    # Right-aligned to the margin; a 54-week year tightens the columns slightly.
    pitch = min(PITCH, (W - 2 * PAD - DAY_LABEL_W + PITCH - BED) / len(grid))
    x0 = round(W - PAD - (len(grid) - 1) * pitch - BED)
    out = [label(x0 + ci * pitch, MONTHS_Y, month, MUTED) for ci, month in month_labels(grid)]
    out += [label(PAD, FIELD_Y + d * PITCH + BED / 2 + 8, name, MUTED) for d, name in [(1, "Mon"), (3, "Wed"), (5, "Fri")]]
    best = data["best_day"]["date"]
    soil, furrows, crops, ring = [], [], [], ""
    for ci, column in enumerate(grid):
        x = round(x0 + ci * pitch)
        season = season_of(column)
        planted = []
        for d, day in enumerate(column):
            if not day:
                continue
            y = FIELD_Y + d * PITCH
            ground, furrow = plot(x, y)
            soil.append(ground)
            furrows.append(furrow)
            level = stage(day["count"])
            if level:
                planted.append(f'<use href="#{season[0]}{level}" x="{x}" y="{y}"/>')
            if day["date"] == best:
                ring = (f'<rect x="{x - 2}" y="{y - 2}" width="{BED + 4}" height="{BED + 4}" fill="none" '
                        f'stroke="{GOLD}" stroke-width="2"/>')
        if planted:
            crops.append(f'<g class="g" style="animation-delay:{.2 + ci * .025:.2f}s">{"".join(planted)}</g>')
    out.append(f'<g shape-rendering="crispEdges"><path fill="{SOIL}" d="{"".join(soil)}"/>'
               f'<path fill="{FURROW}" d="{"".join(furrows)}"/>{"".join(crops)}{ring}</g>')
    return out


def footer(data):
    best = data["best_day"]
    when = datetime.date.fromisoformat(best["date"]).strftime("%b %-d")
    out = [label(PAD, FOOTER_Y, [
        (f'{data["total_contributions"]:,}', SEASONS["spring"][2], True), (" contributions in the last year  ·  ", MUTED, False),
        (str(data["active_days"]), INK, True), (" days planted  ·  best harvest ", MUTED, False),
        (str(best["count"]), GOLD, True), (f" on {when}", MUTED, False)], MUTED)]
    # The key shows this week's season, so it matches the right edge of the field.
    season = MONTH_SEASON[int(data["days"][-1]["date"][5:7])]
    x = W - PAD - 60
    out.append(label(W - PAD, FOOTER_Y, "More", MUTED, anchor="end"))
    keys = []
    for level in reversed(range(len(CROPS))):
        x -= PITCH
        y = FOOTER_Y - 19
        ground, furrow = plot(x, y)
        keys.append(f'<path fill="{SOIL}" d="{ground}"/><path fill="{FURROW}" d="{furrow}"/>')
        if level:
            keys.append(f'<use href="#{season[0]}{level}" x="{x}" y="{y}"/>')
    out.append(f'<g shape-rendering="crispEdges">{"".join(keys)}</g>')
    out.append(label(x - 12, FOOTER_Y, "Less", MUTED, anchor="end"))
    return out


FIREFLIES = [(8, 41, 6.4, 0.0), (84, 43, 7.9, 2.2), (104, 40, 5.6, 4.1), (163, 42, 8.6, 1.3),
             (199, 44, 6.9, 5.0), (239, 41, 7.4, 3.3), (262, 43, 9.1, 6.2)]   # col, row, period, phase


def ambient():
    """Dusk life over the still scene: fireflies, the loft lamp guttering, a rare shooting star."""
    out = []
    for x, y, period, phase in FIREFLIES:
        dim, lit = Art(), Art()
        dim.px[x, y] = "#9c8f3e"
        lit.px[x, y] = "#f6e58d"
        out.append(frames([dim.svg(), lit.svg(), lit.svg(), dim.svg()] + [""] * 8, period, phase))
    lamp = Art()
    lamp.rect(38, 34, 4, 3, "#b8913a")                             # the barn's loft window, dimmed
    out.append(frames([""] * 20 + [lamp.svg(), "", lamp.svg(), ""], 13.0, 5.0))
    streak = []
    for k in range(4):
        art = Art()
        hx, hy = 190 - 3 * k, 3 + 2 * k
        art.px[hx, hy] = INK
        for t in range(1, 4):                                      # the tail, fading up and back
            art.px[hx + t, hy - t] = "#9aa6c2" if t == 1 else "#5d6c8f"
        streak.append(art.svg())
    out.append(frames(streak + [""] * 20, 28.0, 9.0))
    return "".join(out)


def main():
    data = json.load(open(SRC))
    cloud_css, cloud_svg = clouds()
    tractor_css, tractor_svg = tractor()
    parts = window(W, H, scale=SCALE, css=CSS + cloud_css + tractor_css + MOTION_CSS,
                   deco=("vine-l", "vine-r", "grass"))
    parts.append(f'<clipPath id="scene"><rect x="{FRAME_INSET}" y="{TOP + 1}" width="{W - 2 * FRAME_INSET}" height="{ROWS * U}"/></clipPath>')
    parts.append('<g clip-path="url(#scene)" shape-rendering="crispEdges">')
    parts += [sky(), stars(), cloud_svg, land(), wheel(248, STAND - 20), ambient(), hens(), tractor_svg, "</g>"]
    parts.append(crop_defs())
    parts += field(data)
    parts += footer(data)
    parts.append("</svg>")
    write(OUT, parts)


if __name__ == "__main__":
    main()
