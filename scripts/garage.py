"""
The pixel-art scene on the flagship project card: an automotive repair shop at night.

A ribbed-metal and block-wall shop stands under a deep navy sky, its right side wall
receding for depth. The CARVIS sign on the fascia throws blue light across the wall and the
wet lot; two service bays glow amber, one stocked with a pegboard, a tool chest, tires and a
storage cabinet, the other with a car raised on a two-post lift. Pines and a hazy skyline sit
behind it.

Painted on the farm's grid (render_farm.Art), one path per color, at one pixel scale
throughout. The sign's halo breathes slowly, the lot's reflections ripple, a few stars glint
and one strip light stutters now and then; reduced motion leaves the still scene. The scene
fades into the card from the left, so the text beside it stays clear.
"""
import math

from lettering import pixel, pixel_width
from render_farm import U, Art, blend, pine, ridge

SKY = [(0, "#10162a"), (36, "#121c36"), (66, "#18284a"), (86, "#22375f"), (100, "#2d4470")]
SKYLINE, SKYLINE_LIT, TREELINE = "#151f38", "#8c7650", "#0d1626"
PINE = ("#27426a", "#13223a", "#151520")

RIB, RIB_LIT = "#27324c", "#2e3a57"
BLOCK, MORTAR = "#252f45", "#1d2638"
SIDE, SIDE_RIB = "#181f33", "#1d2539"
CAP, PARAPET, OVERHANG = "#4a5878", "#36415c", "#121827"
FRAME_DARK, KERB, APRON = "#141a28", "#2e3850", "#1a2131"
SIGN_BLUE, SIGN_INK, SIGN_PANEL, SIGN_HOUSING = "#5aa9ff", "#e8f2ff", "#0a1428", "#1e2a44"
SPILL_BLUE = "#3a64b0"
WARM = ["#f6cd8a", "#efbb73", "#e3a861", "#d69553", "#c88447"]
FLOOR = ["#b47d48", "#a06c3e", "#8c5d36", "#784f2f", "#644128"]
LOT_TOP, LOT_BOTTOM = "#121826", "#0b0f16"
REFLECT = "#a9733f"

CAR = [
    "......hRRRRRRRh.....",
    ".....RwwwwRwwwwR....",
    "....RwgwwwRwgwwwR...",
    ".hRRRRRRRRRRRRRRRRR.",
    "RRRRRRRRRRRRRRRRRRRR",
    "LRRRRRRRRRRRRRRRRRRT",
    "dddddddddddddddddddd",
    ".ddkkkddddddddkkkdd.",
    "..kkukk......kkukk..",
    "...kkk........kkk...",
]
CAR_COLORS = {"R": "#b83a35", "h": "#d9544a", "d": "#7e2421", "w": "#3b5f86", "g": "#8fb4d8",
              "L": "#ffe2a0", "T": "#ff6b5b", "k": "#111317", "u": "#9aa3b5"}

STARS = [(52, 4), (66, 13), (79, 3), (88, 17), (97, 6), (108, 11), (116, 3), (72, 24), (101, 26), (58, 20)]


def frames(layers, period, phase=0.0):
    """
    Flip-book animation: each layer is an SVG string (or "" for a pause) shown for an equal
    slice of `period` seconds, one at a time, looping. Hard cuts, no tweening, like sprite frames.
    Wrapped in .ov so reduced motion hides it and only the still art beneath remains.
    """
    n = len(layers)
    out = []
    for k, layer in enumerate(layers):
        if layer:
            delay = (phase + k * period / n) % period - period          # negative: already running
            out.append(f'<g class="fx" style="animation:f{n} {period}s steps(1,end) {delay:.2f}s infinite">'
                       f"{layer}</g>")
    return f'<g class="ov">{"".join(out)}</g>'


# Keyframes for frames(): fN shows its layer for the first Nth of the period.
FRAME_CSS = (".fx{opacity:0}"
             + "".join(f"@keyframes f{n}{{0%{{opacity:1}}{100 / n:.3f}%{{opacity:0}}100%{{opacity:0}}}}"
                       for n in range(2, 17))
             + "@keyframes flick{0%,88%{opacity:0}88.5%{opacity:1}89.5%{opacity:0}91%{opacity:1}92%,100%{opacity:0}}"
             + ".fk{opacity:0;animation:flick 11s steps(1,end) 3s infinite}"
             + "@media (prefers-reduced-motion: reduce){.ov{display:none!important}}")
TWINKLE = [(66, 13, 5.2, 0.4), (88, 17, 7.4, 2.9), (116, 3, 6.1, 4.6), (52, 4, 8.3, 1.7)]   # x, y, period, phase


def _shade(base, toward, amount):
    return blend([(0, base), (1, toward)], max(0.0, min(1.0, amount)))


def scene(x0, y0, cols, rows, card_w, card_h, radius, lot=17):
    """
    SVG for the scene, its grid's top-left at (x0, y0), clipped to the card's rounded corners.
    The shop stands `lot` rows above the bottom; it keeps its size and sits on that ground line,
    so a shorter scene only trims sky (and the pines shrink with it).
    """
    ground = rows - lot                        # row the shop stands on; the lot is below it
    d = ground - 100                           # the shop was drawn standing on row 100
    art = Art(x0, y0)
    left, right, top = 44, 112, 36 + d         # front facade columns and parapet row
    sx, sy, sw, sh = 56, 40 + d, 44, 12        # the sign
    sign_cx, sign_cy = sx + sw / 2, sy + sh / 2
    bays = [(47, 29), (80, 29)]
    bay_top = 61 + d

    # Sky, stars and a thin moon.
    for y in range(0, ground, 2):
        art.rect(0, y, cols, 2, blend(SKY, y))
    for x, y in STARS:
        art.px[x, y] = "#8f9cbd"
    art.disc(84, 9, 2.6, "#d9e1ee")
    art.disc(85.2, 8.2, 2.4, blend(SKY, 8))

    # A hazy skyline far off, lit windows here and there, then a dark treeline.
    for x in range(cols):
        h = 6 + (x * 7 % 11) + (4 if x % 9 < 3 else 0)
        art.rect(x, ground - h - 4, 1, h + 4, SKYLINE)
    for x, y in [(8, ground - 9), (19, ground - 12), (31, ground - 8), (40, ground - 11), (113, ground - 9)]:
        art.px[x, y] = SKYLINE_LIT
    for x in range(cols):
        y = ridge(x, ground - 3, [(1.5, 5, .7), (.8, 2.3, 1.9)])
        art.rect(x, y, 1, ground - y, TREELINE)
    for x, height in [(40, 48), (106, 78), (114, 86), (121, 70)]:
        pine(art, x, round(height * ground / 100), base=ground + 1, colors=PINE)

    def wall_light(x, y, color):
        """Blue from the sign and amber from the bays, falling off with distance."""
        blue = max(0.0, 0.5 - math.hypot((x - sign_cx) / 1.6, y - sign_cy) / 30)
        color = _shade(color, SPILL_BLUE, blue)
        for bx, bw in bays:
            dx = max(bx - x, 0, x - (bx + bw - 1))
            if y >= bay_top - 2 and dx <= 3:
                color = _shade(color, WARM[-1], 0.22 * (1 - dx / 4))
        return color

    # Right side wall, receding: ribbed, in shadow.
    for c in range(right, cols):
        t = c - right
        col_top = top + 1 + t
        for y in range(col_top, ground + 1 - t // 3):
            art.px[c, y] = SIDE_RIB if c % 2 else SIDE
        art.px[c, col_top - 1] = PARAPET

    # Front facade: ribbed metal above, block wall below, parapet and its shadow on top.
    for y in range(top + 1, bay_top - 2):
        for x in range(left, right):
            art.px[x, y] = wall_light(x, y, RIB_LIT if x % 2 else RIB)
    for y in range(bay_top - 2, ground):
        for x in range(left, right):
            joint = (y - bay_top) % 3 == 0 or (x + (6 if (y - bay_top) // 3 % 2 else 0)) % 12 == 0
            art.px[x, y] = wall_light(x, y, MORTAR if joint else BLOCK)
    art.rect(left - 1, top - 2, right - left + 2, 1, CAP)
    art.rect(left - 1, top - 1, right - left + 2, 2, PARAPET)
    art.rect(left, top + 1, right - left, 1, OVERHANG)
    art.rect(left, bay_top - 3, right - left, 1, "#3a4766")             # beam over the bays
    art.rect(left, bay_top - 2, right - left, 1, FRAME_DARK)
    art.rect(left - 1, ground, right - left + 2, 1, KERB)

    # The sign: housing, a dark panel, a neon border; the lettering is drawn over it below.
    art.rect(sx - 1, sy - 1, sw + 2, sh + 2, SIGN_HOUSING)
    art.rect(sx, sy, sw, sh, SIGN_BLUE)
    art.rect(sx + 1, sy + 1, sw - 2, sh - 2, SIGN_PANEL)
    for x in (sx + 3, sx + sw - 4):                                     # brackets to the roof
        art.rect(x, top + 2, 1, sy - top - 3, "#46526e")

    for bx, bw in bays:
        art.rect(bx - 1, bay_top - 1, bw + 2, ground - bay_top + 1, FRAME_DARK)
        for y in range(bay_top, ground):
            if y < bay_top + 3:                                         # roll-up door, raised
                color = "#4b5672" if (y - bay_top) % 2 == 0 else "#3e4862"
            elif y < bay_top + 26:                                      # lit back wall
                color = WARM[min((y - bay_top - 3) * len(WARM) // 23, len(WARM) - 1)]
            else:                                                       # floor, darker to the front
                color = FLOOR[min((y - bay_top - 26) * len(FLOOR) // (ground - bay_top - 26), len(FLOOR) - 1)]
            art.rect(bx, y, bw, 1, color)
            art.px[bx, y] = _shade(color, FRAME_DARK, 0.45)            # jamb shadow
        art.rect(bx, bay_top + 3, bw, 1, "#3a2e26")                     # the door's shadow
        art.rect(bx + 3, bay_top + 4, bw - 6, 1, "#fff4d6")             # strip light
        art.rect(bx + bw // 2 - 2, bay_top - 2, 4, 1, "#8a94aa")        # lamp over the bay
        art.rect(bx + bw // 2 - 1, bay_top - 1, 2, 1, "#ffe2a8")

    # Left bay: pegboard of tools, a tall cabinet, a red tool chest and a stack of tires.
    bx, bw = bays[0]
    art.rect(bx + 2, bay_top + 7, 12, 9, "#b9824a")
    for i, (h, c) in enumerate([(5, "#4a3a2c"), (6, "#4a3a2c"), (4, "#5d6780"), (6, "#4a3a2c"), (3, "#5d6780"),
                                (5, "#4a3a2c")]):
        art.rect(bx + 3 + i * 2, bay_top + 8, 1, h, c)
    art.rect(bx + 15, bay_top + 6, 6, ground - bay_top - 7, "#5c6680")
    art.rect(bx + 15, bay_top + 6, 1, ground - bay_top - 7, "#7a84a0")
    art.rect(bx + 18, bay_top + 6, 1, ground - bay_top - 7, "#46506a")
    art.rect(bx + 15, bay_top + 18, 6, 1, "#46506a")
    chest_top = ground - 12
    art.rect(bx + 1, chest_top, 8, 11, "#b8403a")
    art.rect(bx + 1, chest_top, 8, 1, "#d65a4f")
    for y in range(chest_top + 2, ground - 2, 2):
        art.rect(bx + 1, y, 8, 1, "#7e2724")
        art.rect(bx + 4, y - 1, 2, 1, "#e6d3b0")
    art.rect(bx + 2, ground - 1, 1, 1, "#1a1a1f")
    art.rect(bx + 7, ground - 1, 1, 1, "#1a1a1f")
    for y in range(ground - 8, ground, 2):
        art.rect(bx + 10, y, 4, 1, "#1b1b22")
        art.rect(bx + 10, y + 1, 4, 1, "#34353e")

    # Right bay: a two-post lift with the car raised on its arms, a work light beneath.
    bx, bw = bays[1]
    for x in (bx + 1, bx + bw - 3):
        art.rect(x, bay_top + 6, 2, ground - bay_top - 6, "#8b95aa")
        art.rect(x + 1, bay_top + 6, 1, ground - bay_top - 6, "#5f6a80")
        art.rect(x - 1, ground - 1, 4, 1, "#3d4558")
    lift_y = bay_top + 22
    art.rect(bx + 1, lift_y, bw - 2, 1, "#6b7487")
    art.sprite(bx + 2, lift_y - len(CAR), CAR, CAR_COLORS)
    art.rect(bx + 4, ground - 2, bw - 8, 2, _shade(FLOOR[-1], "#000000", 0.35))   # shadow under the car
    art.rect(bx + bw // 2, ground - 5, 1, 3, "#3d4558")
    art.px[bx + bw // 2, ground - 6] = "#fff1c9"

    # Out front: amber bollards by the pillars and a cone.
    for x in (left + 1, 77, right - 2):
        art.rect(x, ground - 5, 1, 5, "#d9a441")
        art.px[x, ground - 3] = "#2a2a2a"
    art.rect(right - 5, ground - 3, 3, 3, "#e0703a")
    art.px[right - 4, ground - 4] = "#e0703a"
    art.rect(right - 5, ground - 2, 3, 1, "#f2e8dc")


    # The lot: wet asphalt. Each bay is mirrored in broken horizontal streaks that fade with
    # distance; the sign leaves a faint blue sheen.
    # A second set of streaks, the ripples shifted, alternates with the first so the water moves.
    art.rect(0, ground + 1, cols, 1, APRON)
    ripple = Art(x0, y0)
    for y in range(ground + 2, rows):
        depth = (y - ground - 2) / max(rows - ground - 3, 1)
        base = blend([(0, LOT_TOP), (1, LOT_BOTTOM)], depth)
        art.rect(0, y, cols, 1, base)
        for bx, bw in bays:
            strength = 0.4 * (1 - depth) ** 1.6 * (0.55 if y % 2 else 1)
            for x in range(bx + 1, bx + bw - 1):
                for layer, shift in ((art, 0), (ripple, 3)):
                    gap = ((x // 3) * 5 + y * 7 + shift) % 6 == 0          # ripples break the streaks
                    layer.px[x, y] = base if gap else _shade(base, REFLECT, strength)
        for x in range(sx, sx + sw):
            if (x + y) % 2 == 0 and depth < 0.5:
                for layer in (art, ripple):
                    if (x, y) in layer.px or layer is art:
                        layer.px[x, y] = _shade(layer.px[x, y], SPILL_BLUE, 0.12 * (1 - depth / 0.5))

    # The left bay's strip light stutters now and then; a few stars glint.
    lbx, lbw = bays[0]
    flicker = Art(x0, y0)
    flicker.rect(lbx + 3, bay_top + 4, lbw - 6, 1, "#a8916a")
    glints = []
    for x, y, period, phase in TWINKLE:
        cross, dot = Art(x0, y0), Art(x0, y0)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            cross.px[x + dx, y + dy] = "#5d6c8f"
        cross.px[x, y] = "#ffffff"
        dot.px[x, y] = "#dfe6f5"
        glints.append(frames([dot.svg(), cross.svg(), dot.svg()] + [""] * 9, period, phase))

    # The halo around the sign, a separate layer so it can breathe.
    halo = Art(x0, y0)
    for y in range(sy - 4, sy + sh + 4):
        for x in range(sx - 4, sx + sw + 4):
            if sx - 1 <= x < sx + sw + 1 and sy - 1 <= y < sy + sh + 1:
                continue
            d = max(sx - 1 - x, x - (sx + sw), sy - 1 - y, y - (sy + sh), 0)
            if (x + y) % 2 == 0 or d <= 1:
                base = art.px.get((x, y), blend(SKY, y))
                halo.px[x, y] = _shade(base, SIGN_BLUE, 0.42 / (1 + d))

    # Lettering on the art grid if it fits, else the next size down.
    inner_w = (sw - 6) * U
    px = next(p for p in (U, 5, 4, 3) if pixel_width("CARVIS", p, bold=True) <= inner_w)
    lettering = pixel(x0 + (sx + sw / 2) * U, y0 + (sy + sh / 2) * U + px * 5 / 2, "CARVIS", px, SIGN_INK,
                      bold=True, anchor="middle")

    fade_to = x0 + 30 * U
    return (
        "<defs>"
        f'<linearGradient id="fade" gradientUnits="userSpaceOnUse" x1="{x0}" y1="0" x2="{fade_to}" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>'
        f'<mask id="m"><rect width="{card_w}" height="{card_h}" fill="url(#fade)"/></mask>'
        f'<clipPath id="c"><rect x="2" y="2" width="{card_w - 4}" height="{card_h - 4}" rx="{radius - 2}"/></clipPath>'
        "</defs>"
        f'<g clip-path="url(#c)"><g mask="url(#m)" shape-rendering="crispEdges">{art.svg()}'
        f'{"".join(glints)}{frames([ripple.svg(), ""], 3.2)}<g class="ov"><g class="fk">{flicker.svg()}</g></g>'
        f'<g class="gl">{halo.svg()}</g>{lettering}</g></g>'
    )
