"""
The pixel-art world every card sits in: iron frames with stepped corners and riveted corner
plates, vines over some corners, grass along some bottom edges, a hanging lantern, name plaques
and RPG-style buttons.

Everything is drawn on a grid of P units (2 screen pixels at the README's half scale), so the
frames share one pixel size. Decorations are placed by fixed positions, never at random, so a
card renders the same every day. The only motion here (the lantern) is a flip-book layer that
reduced motion hides.
"""
from lettering import PIXEL_CAP, label, label_width, pixel, pixel_width
from motion import frames

P = 4                                  # one decoration pixel, in SVG units

# Iron frame, outside in: dark edge, a lit band, a shadow line.
# The frame's three rings, outside in: a dark edge, a bevel lit from the top left, an inner shadow.
IRON_EDGE = "#0c0f14"
IRON_BEVEL = {"top": "#8d97ab", "left": "#7a8498", "bottom": "#454d5e", "right": "#525b6d"}
IRON_INNER = "#1a1e26"
PLATE, PLATE_LIT, PLATE_EDGE = "#6e788c", "#a3adbf", "#0c0f14"
RIVET, RIVET_LIT = "#c3cad7", "#f2f5fa"
# Bronze for plaques and buttons: lit top and left, shaded bottom and right.
BRONZE = {"edge": "#20170f", "top": "#b88a55", "left": "#a07746", "bottom": "#5e4128", "right": "#6e4c2e",
          "fill": "#161a21"}
BLUE = {"edge": "#0b1730", "top": "#6a9cff", "left": "#4f86ff", "bottom": "#1f4296", "right": "#2a52b0",
        "fill": "#0f1d3d"}
BLUE_OUTLINE = {**BLUE, "fill": "#111722"}   # blue trim on a dark face, for a secondary blue button
LEAF = ("#2f7d4c", "#46a05e", "#1f5c3c")
GRASS = ("#2c7a44", "#3f9d55", "#5bbd6e")
FLOWERS = ("#f0a3c4", "#f2cc60", "#c9d1d9")


class Pix:
    """A sparse grid of P-sized pixels with its (0, 0) at (x0, y0)."""

    def __init__(self, x0=0, y0=0, unit=P):
        self.x0, self.y0, self.unit, self.px = x0, y0, unit, {}

    def rect(self, x, y, w, h, color):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.px[i, j] = color

    def svg(self):
        paths, u = {}, self.unit
        for (x, y), color in sorted(self.px.items(), key=lambda p: (p[0][1], p[0][0])):
            runs = paths.setdefault(color, [])
            if runs and runs[-1][1] == y and runs[-1][0] + runs[-1][2] == x:
                runs[-1][2] += 1
            else:
                runs.append([x, y, 1])
        return "".join(f'<path fill="{c}" shape-rendering="crispEdges" d="'
                       + "".join(f"M{self.x0 + x * u} {self.y0 + y * u}h{n * u}v{u}h{-n * u}z" for x, y, n in runs)
                       + '"/>' for c, runs in paths.items())


def _ring(pix, cols, rows, inset, sides):
    """One stepped ring, `inset` pixels in, corners notched; `sides` colors top/bottom/left/right."""
    i, w, h = inset, cols - 2 * inset, rows - 2 * inset
    pix.rect(i + 2, i, w - 4, 1, sides["top"])
    pix.rect(i + 2, i + h - 1, w - 4, 1, sides["bottom"])
    pix.rect(i, i + 2, 1, h - 4, sides["left"])
    pix.rect(i + w - 1, i + 2, 1, h - 4, sides["right"])
    for cx, cy, side in ((i + 1, i + 1, "top"), (i + w - 2, i + 1, "right"),
                         (i + 1, i + h - 2, "left"), (i + w - 2, i + h - 2, "bottom")):
        pix.px[cx, cy] = sides[side]


def stepped(x, y, w, h, fill, notch=2, attrs=""):
    """A rectangle with pixel-stepped corners, as one path (so a see-through fill stays even)."""
    a, b = notch * P // 2, notch * P
    d = (f"M{x + b} {y}H{x + w - b}V{y + a}H{x + w - a}V{y + b}H{x + w}V{y + h - b}H{x + w - a}V{y + h - a}"
         f"H{x + w - b}V{y + h}H{x + b}V{y + h - a}H{x + a}V{y + h - b}H{x}V{y + b}H{x + a}V{y + a}H{x + b}Z")
    return f'<path fill="{fill}" {attrs}shape-rendering="crispEdges" d="{d}"/>'


def card_frame(width, height):
    """Background and iron frame for a card the size of the whole SVG, with riveted corner plates."""
    cols, rows = width // P, height // P
    ring = Pix()
    _ring(ring, cols, rows, 0, dict.fromkeys(("top", "bottom", "left", "right"), IRON_EDGE))
    _ring(ring, cols, rows, 1, IRON_BEVEL)
    _ring(ring, cols, rows, 2, dict.fromkeys(("top", "bottom", "left", "right"), IRON_INNER))
    plates = Pix()
    for cx, cy in ((0, 0), (cols - 6, 0), (0, rows - 6), (cols - 6, rows - 6)):
        plates.rect(cx + 1, cy, 4, 6, PLATE_EDGE)
        plates.rect(cx, cy + 1, 6, 4, PLATE_EDGE)
        plates.rect(cx + 1, cy + 1, 4, 4, PLATE)
        plates.rect(cx + 1, cy + 1, 4, 1, PLATE_LIT)
        plates.rect(cx + 1, cy + 1, 1, 4, PLATE_LIT)
        plates.rect(cx + 2, cy + 2, 2, 2, RIVET)
        plates.px[cx + 2, cy + 2] = RIVET_LIT
    return stepped(0, 0, cols * P, rows * P, "url(#bg)") + ring.svg() + plates.svg()


def vine(width, corner="left", reach=42, drop=26, unit=6, strands=((7, 4), (16, 7), (27, 3), (35, 5))):
    """A vine along the top edge from one corner, `reach` pixels long, with a few hanging strands."""
    pix = Pix(unit=unit)
    cols = width // unit
    def put(x, y, color):
        pix.px[x if corner == "left" else cols - 1 - x, y] = color
    for x in range(1, reach):
        y = 1 + (x // 5) % 2                                      # the stem wanders along the frame
        put(x, y, LEAF[2])
        if x % 4 == 1:
            put(x, y - 1 if y > 1 else y + 1, LEAF[1])
            put(x + 1, y + 1, LEAF[0])
    for x in range(1, drop // 2):                                 # and trails down the side
        put(1 + x % 2, 2 + x * 2, LEAF[2])
        put(2 + x % 2, 3 + x * 2, LEAF[0] if x % 2 else LEAF[1])
    for x, length in strands:                                      # strands hanging from the stem
        if x >= reach:
            continue
        for y in range(2, 2 + length):
            put(x, y, LEAF[2])
        put(x - 1, 2 + length, LEAF[1])
        put(x, 3 + length, LEAF[0])
        put(x + 1, 2 + length - 2, LEAF[1])
    return pix.svg()


# Tuft shapes, as blade heights from left to right.
TUFTS = [(2, 4, 3, 5, 2, 3), (1, 3, 2), (2, 5, 3, 1), (1, 2, 4, 2, 3, 1, 2), (3, 1, 2)]


def grass(width, height, seed=0):
    """
    Patches of grass along the bottom edge, clear of the corner plates: uneven gaps, one to three
    tufts a patch, tufts of different shapes (some mirrored), now and then a flower. Placed by a
    small fixed generator seeded by the card's size, so each card differs but never changes.
    """
    state = [(width * 31 + height * 17 + seed) % 2147483647 or 1]

    def rand(n):
        state[0] = state[0] * 48271 % 2147483647
        return state[0] % n

    pix = Pix()
    base, cols = height // P - 2, width // P
    x = 9 + rand(14)
    while x < cols - 16:
        for _ in range(1 + rand(3) if rand(4) else 1):
            blades = TUFTS[rand(len(TUFTS))]
            if rand(2):
                blades = blades[::-1]
            for dx, h in enumerate(blades):
                for y in range(h):
                    pix.px[x + dx, base - y] = GRASS[(dx + y + x) % 3]
            if rand(5) == 0:
                tall = max(range(len(blades)), key=lambda i: blades[i])
                pix.px[x + tall, base - blades[tall] - 1] = FLOWERS[rand(len(FLOWERS))]
            x += len(blades) + rand(3)
        x += 16 + rand(34)
    return pix.svg()


def lantern(x, y, chain=6, unit=8):
    """A lantern hanging from (x, y) on a chain; its flame flickers now and then."""
    still, low, high = Pix(x, y, unit), Pix(x, y, unit), Pix(x, y, unit)
    for k in range(chain):
        still.px[2, k] = "#6b7280" if k % 2 else "#4b5263"
    top = chain
    still.rect(1, top, 3, 1, "#2a2f3a")
    still.rect(0, top + 1, 5, 1, "#8a6a3a")
    still.rect(0, top + 2, 5, 5, "#8a6a3a")
    still.rect(1, top + 2, 3, 5, "#f2b84b")
    still.rect(2, top + 3, 1, 3, "#fff1c4")
    still.rect(0, top + 7, 5, 1, "#8a6a3a")
    still.rect(1, top + 8, 3, 1, "#2a2f3a")
    low.rect(1, top + 2, 3, 5, "#c98d34")
    low.rect(2, top + 4, 1, 2, "#f6d58e")
    high.rect(2, top + 2, 1, 4, "#ffffff")
    cx, cy = x + 2.5 * unit, y + (top + 4.5) * unit
    glow = (f'<circle cx="{cx}" cy="{cy}" r="{7 * unit}" fill="#f2b84b" fill-opacity="0.05"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{4.5 * unit}" fill="#f2b84b" fill-opacity="0.07"/>')
    # Mostly steady; now and then a quick dip and flare, a quarter second a frame.
    flicker = [""] * 24
    flicker[9], flicker[10], flicker[11], flicker[19] = low.svg(), high.svg(), low.svg(), low.svg()
    return glow + still.svg() + frames(flicker, 6.0, 1.5)


def plaque(x, y, text, h=44, bold=True, icon=None, icon_w=0, center=False, colors=BRONZE):
    """
    A bronze-trimmed name plate; returns (svg, width). Bold text is set in the pixel face,
    otherwise in the mono. `icon(x, mid_y)` draws an icon `icon_w` wide before the text.
    """
    px = 3.5
    text_w = pixel_width(text, px, bold=True) if bold else label_width(text)
    w = 28 + (icon_w + 14 if icon else 0) + text_w + 28
    w = int(-(-w // P)) * P
    x, y = round(x - (w // 2 if center else 0)), round(y)
    pix = Pix(x, y)
    cols, rows = w // P, h // P
    _ring(pix, cols, rows, 0, dict.fromkeys(("top", "bottom", "left", "right"), colors["edge"]))
    _ring(pix, cols, rows, 1, colors)
    tx = x + 28 + (icon_w + 14 if icon else 0)
    base = y + h / 2 + (PIXEL_CAP * px / 2 if bold else 7)
    text_svg = (pixel(tx, base, text, px, "#e6edf3", bold=True) if bold
                else label(tx, base, text, "#c9d1d9"))
    icon_svg = icon(x + 28, y + h / 2) if icon else ""
    return stepped(x, y, cols * P, rows * P, colors["fill"]) + pix.svg() + icon_svg + text_svg, w


def button_frame(x, y, w, h, colors=BRONZE):
    """An RPG button: dark edge, a bevel lit from the top left, a dark face."""
    pix = Pix(x, y)
    cols, rows = w // P, h // P
    _ring(pix, cols, rows, 0, dict.fromkeys(("top", "bottom", "left", "right"), colors["edge"]))
    _ring(pix, cols, rows, 1, colors)
    shade = dict.fromkeys(("top", "left"), "#00000000")
    _ring(pix, cols, rows, 2, {**shade, "bottom": colors["edge"], "right": colors["edge"]})
    pix.px = {k: v for k, v in pix.px.items() if v != "#00000000"}
    return stepped(x, y, cols * P, rows * P, colors["fill"]) + pix.svg()


def pixel_box(x, y, w, h, fill, edge, fill_opacity=1.0, edge_opacity=1.0):
    """
    A box in the frames' pixel style: a face and a 2-unit outline whose corners step in twice,
    like the frames' corners at half their pixel size.
    """
    x, y, w, h, u = round(x), round(y), int(-(-w // 2)) * 2, round(h), 2
    run = w - 4 * u
    edge_d = (f"M{x + 2 * u} {y}h{run}v{u}h{-run}z"
              f"M{x + 2 * u} {y + h - u}h{run}v{u}h{-run}z"
              f"M{x} {y + 2 * u}h{u}v{h - 4 * u}h{-u}z"
              f"M{x + w - u} {y + 2 * u}h{u}v{h - 4 * u}h{-u}z"
              + "".join(f"M{cx} {cy}h{u}v{u}h{-u}z" for cx in (x + u, x + w - 2 * u) for cy in (y + u, y + h - 2 * u)))
    face = stepped(x + u, y + u, w - 2 * u, h - 2 * u, fill, notch=1, attrs=f'fill-opacity="{fill_opacity}" ')
    return face + f'<path fill="{edge}" fill-opacity="{edge_opacity}" shape-rendering="crispEdges" d="{edge_d}"/>'


def pixel_pill(x, mid, w, h, color, face=0.12, line=0.65):
    """A badge: a pixel box tinted with its color, centered on `mid`."""
    return pixel_box(x, mid - h / 2, w, h, color, color, face, line)
