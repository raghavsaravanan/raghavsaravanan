"""Shared palette and the framed card every image is drawn inside (the frame itself is in decor.py)."""
import html


USER = "raghavsaravanan"
# Only the ASCII portrait is set in a real font; everything else is drawn in pixels by lettering.py.
FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"

BG_TOP = "#111722"
BG_BOTTOM = "#0b0f15"
PANEL = "#161b22"
FRAME = "#30363d"
MUTED = "#7d8590"
INK = "#e6edf3"
SOFT_INK = "#c9d1d9"
CYAN = "#22d3ee"
GREEN = "#39d353"
GOLD = "#f2cc60"
VIOLET = "#a78bfa"

GREENS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]

TITLEBAR_H = 34
# Every card is drawn at about 2x, so these show as a 1px border and 12px corners on screen.
STROKE = 2
RADIUS = 24

# GitHub runs CSS inside <img> SVGs but never JavaScript. SMIL also runs, but
# browsers don't reliably replay it once an image has been painted, so anything
# that has to end up visible is animated with CSS only.
# Lettering is placed with transform attributes, so never reset transforms here; animated
# elements should rest untransformed and let "both" hold their starting pose instead.
# Under reduced motion: show final states, hide count-up frames and passing effects.
REDUCED_MOTION = (
    "@media (prefers-reduced-motion: reduce){"
    "*{animation:none!important;opacity:1!important}"
    ".tw,.cf{display:none!important}}"
)


def esc(text):
    return html.escape(str(text), quote=True)


def gradient(height):
    """Background gradient in user space, so a cover rect filled with it matches the background exactly."""
    return (f'<defs><linearGradient id="bg" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="{height}">'
            f'<stop offset="0" stop-color="{BG_TOP}"/><stop offset="1" stop-color="{BG_BOTTOM}"/>'
            "</linearGradient></defs>")


FRAME_INSET = 12                       # the iron frame's thickness; keep art and lines inside it


PLATE_X, PLATE_Y = 28, 24               # the name plate's corner, clear of the frame and the vines


def window(width, height, scale=1.0, css="", caption=None, icon=None, deco=(), seed=0):
    """
    Open an <svg> drawn as a card in the pixel world: dark background in an iron frame with
    riveted corners. Returns a list of parts; close with '</svg>'.

    `caption` puts a bronze name plate in the top-left corner, its name in the pixel face after
    an optional `icon` (draw(x, mid_y), width); keep the top PLATE_Y + 48 units clear for it.
    `deco` adds vines ("vine-l", "vine-r"; "vine-l-plain" has no hanging strands, to clear a
    plate), a lantern ("lantern-r") and grass ("grass", along the bottom; `seed` varies its
    pattern between cards of one size).
    """
    from decor import card_frame, grass, lantern, plaque, vine

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="{FONT}">',
        f"<style>{css}{REDUCED_MOTION}</style>",
        gradient(height),
        card_frame(width, height),
    ]
    if "vine-l" in deco:
        parts.append(vine(width, "left", reach=36))
    if "vine-l-plain" in deco:
        parts.append(vine(width, "left", reach=30, strands=()))
    if "vine-r" in deco:
        parts.append(vine(width, "right", reach=30, drop=20, strands=((7, 2), (16, 4), (24, 2))))
    if "grass" in deco:
        parts.append(grass(width, height, seed))
    if "lantern-r" in deco:
        parts.append(lantern(width - 76, 4))
    if caption:
        parts.append(plaque(PLATE_X, PLATE_Y, caption, h=48, icon=icon[0] if icon else None,
                            icon_w=icon[1] if icon else 0)[0])
    return parts


def write(path, parts):
    svg = "".join(parts)
    with open(path, "w") as f:
        f.write(svg)
    print(f"wrote {path} ({len(svg) // 1024} KB)")
