"""Shared palette and the terminal-window chrome every card is drawn inside."""
import html

from lettering import definitions, label, label_width

USER = "raghavsaravanan"
PROMPT_USER = "raghav"
# Only the ASCII portrait is set in a real font; everything else is drawn by lettering.py.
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


def window(width, height, title, scale=1.0, css=""):
    """Open an <svg> drawn as a dark terminal window. Returns a list of parts; close with '</svg>'."""
    bar = TITLEBAR_H * scale
    dot_r = 5.5 * scale
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="{FONT}">',
        f"<style>{css}{REDUCED_MOTION}</style>",
        gradient(height),
        f'<rect width="{width}" height="{height}" rx="{12 * scale:.0f}" fill="url(#bg)"/>',
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="{12 * scale:.0f}" '
        f'fill="none" stroke="{FRAME}"/>',
        f'<line x1="0" y1="{bar}" x2="{width}" y2="{bar}" stroke="{FRAME}"/>',
    ]
    for i, color in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
        parts.append(f'<circle cx="{(20 + i * 18) * scale}" cy="{bar / 2}" r="{dot_r}" fill="{color}"/>')
    caption = f"{PROMPT_USER}@github: {title}"
    size = 13 * scale
    label_w = label_width(caption, size)
    # Centered, unless a long title would crowd the traffic-light dots.
    center = max(width / 2, (20 + 2 * 18 + 5.5) * scale + 16 * scale + label_w / 2)
    parts.append(label(center, bar / 2 + 4.5 * scale, caption, size, MUTED, anchor="middle"))
    return parts


def write(path, parts):
    svg = "".join(parts)
    svg = svg.replace("</style>", "</style>" + definitions(svg), 1)
    with open(path, "w") as f:
        f.write(svg)
    print(f"wrote {path} ({len(svg) // 1024} KB)")
