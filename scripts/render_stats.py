#!/usr/bin/env python3
"""
Render the stats card shown beside the ASCII portrait: six count-up tiles, a
language breakdown bar, and monthly contribution bars.

The canvas matches assets/portrait.svg (840 x 880) so the two line up when the
README shows them side by side at half size; font sizes assume that 0.5x scale.

    python scripts/render_stats.py
"""
import datetime
import json
import os

from lettering import label, label_width, pixel, pixel_width
from motion import MOTION_CSS, sweep
from theme import CYAN, FRAME, GOLD, GREEN, INK, MUTED, PANEL, SOFT_INK, STROKE, TITLEBAR_H, VIOLET, window, write

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "data", "stats.json")
OUT = os.path.join(ROOT, "assets", "stats.svg")

W, H = 840, 880
PAD, GAP = 20, 14
SCALE = 2
TILE_W = (W - PAD * 2 - GAP) / 2
TILE_H = 120
TILES_TOP = TITLEBAR_H * SCALE + PAD
LANG_TOP = TILES_TOP + 3 * TILE_H + 2 * GAP + GAP
LANG_H = 150                           # the bar and a legend of up to two rows
LEGEND_LINE = 32
LEGEND_COLS = 3

# GitHub's linguist colors, except Python and PLpgSQL, whose official blues are
# indistinguishable from TypeScript's in a thin bar.
LANG_COLORS = {"TypeScript": "#3178c6", "Python": "#ffd43b", "JavaScript": "#f1e05a", "CSS": "#c084fc",
               "HTML": "#e34c26", "PLpgSQL": "#2dd4bf", "Swift": "#f05138", "Shell": "#89e051"}
FALLBACK_COLORS = [CYAN, VIOLET, GOLD, GREEN, MUTED]

NUMBER_PX = 6                          # one pixel of the big numbers; caps are 5 pixels tall
STAGGER, SLIDE, COUNT, FRAMES = 0.12, 0.45, 1.1, 18

CSS = (
    "@keyframes rise{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}"
    f".t{{opacity:0;animation:rise {SLIDE}s ease-out both}}"
    "@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}"
    ".b{transform-box:fill-box;transform-origin:bottom;animation:grow .6s ease-out both}"
    "@keyframes wipe{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
    ".w{transform-box:fill-box;transform-origin:left;animation:wipe .5s ease-out both}"
    "@keyframes show{from,to{opacity:1}}"
    ".cf,.cl{opacity:0}"
)


def short(iso, year=False):
    return datetime.date.fromisoformat(iso).strftime("%b %-d, %Y" if year else "%b %-d")


def span(streak):
    return f"{short(streak['start'])} – {short(streak['end'])}" if streak["length"] else "start one today"


def count_up(x, y, value, suffix, color, start):
    """
    Pre-rendered frames easing out into the real number. Each in-between frame is
    visible only while its CSS animation runs; the final frame stays on.
    """
    is_float = isinstance(value, float)
    frame = COUNT / FRAMES
    out = []
    for k in range(1, FRAMES + 1):
        shown = value * (1 - (1 - k / FRAMES) ** 3)
        number = f"{shown:,.1f}" if is_float else f"{round(shown):,}"
        on = start + frame * (k - 1)
        if k < FRAMES:
            cls, style = "cf", f"animation:show {frame:.3f}s {on:.3f}s"
        else:
            cls, style = "cl", f"animation:show 1s {on:.3f}s forwards"
        out.append(f'<g class="{cls}" style="{style}">' + pixel(x, y, number, NUMBER_PX, color, bold=True))
        if suffix:
            out.append(label(x + pixel_width(number, NUMBER_PX, bold=True) + 14, y, suffix, MUTED))
        out.append("</g>")
    return out


def panel(x, y, w, h, title):
    return [f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="12" fill="{PANEL}" stroke="{FRAME}" '
            f'stroke-width="{STROKE}"/>',
            label(x + 22, y + 34, title, MUTED)]


def main():
    data = json.load(open(SRC))
    repos = data["repos"]
    current, longest = data["current_streak"], data["longest_streak"]
    forks = repos["public_repos"] - repos["original_repos"]

    # The farm already headlines the yearly total and best day, so the card leads with momentum instead.
    this_month = data["monthly"][-1]
    month_name = datetime.date.fromisoformat(this_month["month"] + "-01").strftime("%B")
    active_share = data["active_days"] / len(data["days"])
    tiles = [
        ("this month", this_month["total"], "", f"contributions in {month_name}", GREEN),
        ("current streak", current["length"], "days", span(current), CYAN),
        ("active days", data["active_days"], "", f"{active_share:.0%} of the last year", GOLD),
        ("longest streak", longest["length"], "days", span(longest), INK),
        ("public repos", repos["public_repos"], "", f"{repos['original_repos']} original · {forks} forked", INK),
        ("avg / active day", data["avg_per_active_day"], "", "contributions", INK),
    ]

    parts = window(W, H, "~$ neofetch --stats", scale=SCALE, css=CSS)

    for i, (title, value, suffix, caption, color) in enumerate(tiles):
        x = PAD + (i % 2) * (TILE_W + GAP)
        y = TILES_TOP + (i // 2) * (TILE_H + GAP)
        start = i * STAGGER
        parts.append(f'<g class="t" style="animation-delay:{start:.2f}s">')
        parts += panel(x, y, TILE_W, TILE_H, title)
        parts += count_up(round(x + 22, 1), y + 76, value, suffix, color, start + SLIDE * 0.6)
        parts.append(label(x + 22, y + 102, caption, MUTED))
        parts.append("</g>")

    lang_start = len(tiles) * STAGGER + 0.3
    parts.append(f'<g class="t" style="animation-delay:{lang_start:.2f}s">')
    bar_x, bar_y, bar_w = PAD + 22, LANG_TOP + 52, W - PAD * 2 - 44
    langs = repos["languages"]
    # The legend is a grid, so its entries line up in columns whatever the names are.
    col_w = bar_w / LEGEND_COLS
    legend = [(bar_x + (i % LEGEND_COLS) * col_w, i // LEGEND_COLS, f"{lang['name']} {lang['share']:.0%}")
              for i, lang in enumerate(langs)]
    lang_h = LANG_H + max(0, legend[-1][1] - 1) * LEGEND_LINE if legend else LANG_H
    chart_top = LANG_TOP + lang_h + GAP
    chart_h = H - PAD - chart_top

    parts += panel(PAD, LANG_TOP, W - PAD * 2, lang_h, "languages")
    shown_total = sum(lang["share"] for lang in langs) or 1
    cursor = bar_x
    for i, (lang, (legend_x, row, share)) in enumerate(zip(langs, legend)):
        color = LANG_COLORS.get(lang["name"], FALLBACK_COLORS[i % len(FALLBACK_COLORS)])
        seg = bar_w * lang["share"] / shown_total
        parts.append(f'<rect class="w" x="{cursor:.0f}" y="{bar_y}" width="{max(seg - 4, 2):.0f}" height="16" '
                     f'fill="{color}" style="animation-delay:{lang_start + 0.3 + i * 0.12:.2f}s"/>')
        cursor += seg
        y = LANG_TOP + 106 + row * LEGEND_LINE
        parts.append(f'<rect x="{legend_x:.0f}" y="{y - 14}" width="12" height="12" fill="{color}"/>')
        name, pct = share.rsplit(" ", 1)
        parts.append(label(legend_x + 22, y, [(name + " ", SOFT_INK, False), (pct, MUTED, False)], SOFT_INK))
    parts.append("</g>")

    chart_start = lang_start + 0.5
    parts.append(f'<g class="t" style="animation-delay:{chart_start:.2f}s">')
    parts += panel(PAD, chart_top, W - PAD * 2, chart_h, "contributions per month")
    parts.append("</g>")
    monthly = data["monthly"]
    plot_top, plot_bottom = chart_top + 84, chart_top + chart_h - 42
    plot_left, plot_right = PAD + 22, W - PAD - 22
    slot = (plot_right - plot_left) / len(monthly)
    bar = slot * 0.6
    peak = max(m["total"] for m in monthly) or 1
    for i, month in enumerate(monthly):
        h = max(3, (plot_bottom - plot_top) * month["total"] / peak)
        x = plot_left + i * slot + (slot - bar) / 2
        delay = chart_start + 0.3 + i * 0.06
        color = GREEN if month["total"] == peak else "#26a641"
        parts.append(f'<rect class="b" x="{x:.1f}" y="{plot_bottom - h:.1f}" width="{bar:.1f}" height="{h:.1f}" '
                     f'fill="{color}" style="animation-delay:{delay:.2f}s"/>')
        initial = datetime.date.fromisoformat(month["month"] + "-01").strftime("%b")[0]
        parts.append(label(x + bar / 2, plot_bottom + 27, initial, MUTED, anchor="middle"))
        if month["total"]:
            parts.append(label(x + bar / 2, plot_bottom - h - 10, str(month["total"]),
                               INK if month["total"] == peak else SOFT_INK, anchor="middle",
                               attrs=f'class="t" style="animation-delay:{delay + 0.5:.2f}s"'))
    # Ambient, once everything has landed: a light passes along the language bar now and then,
    # and a glint climbs the busiest month.
    clip = f'<clipPath id="lb"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="16"/></clipPath>'
    css = (sweep("lg", bar_w + 40, 14.0, 0.16, axis="X", steps=28)
           + sweep("pk", -(plot_bottom - plot_top) * 0.98, 11.0, 0.14, steps=18))
    peak_i = max(range(len(monthly)), key=lambda i: monthly[i]["total"])
    peak_x = plot_left + peak_i * slot + (slot - bar) / 2
    parts.append(f'{clip}<g class="ov"><g clip-path="url(#lb)"><g class="lg" style="animation-delay:{chart_start + 4:.2f}s">'
                 f'<rect x="{bar_x - 40}" y="{bar_y}" width="24" height="16" fill="#ffffff" fill-opacity="0.3"/></g></g>'
                 f'<g class="pk" style="animation-delay:{chart_start + 6:.2f}s">'
                 f'<rect x="{peak_x:.1f}" y="{plot_bottom - 6}" width="{bar:.1f}" height="4" fill="#ffffff" fill-opacity="0.45"/></g></g>')
    style = next(i for i, p in enumerate(parts) if p.startswith("<style>"))
    parts[style] = parts[style].replace("</style>", css + MOTION_CSS + "</style>")
    parts.append("</svg>")
    write(OUT, parts)


if __name__ == "__main__":
    main()
