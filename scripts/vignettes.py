"""
The small animated illustration on each project card, on the farm's art grid (U units a
pixel), 22 pixels wide and 30 tall, standing on a tuft of grass:

    star     Lumi: a camera on a tripod. Its record light blinks, the lens focuses, brackets
             frame what it sees, and a green check confirms the step.
    sword    GitVenture: a treasure chest on a stone. The lid lifts, light spills out and
             coins jump: the XP a merged quest pays.
    branch   Issue-to-PR: a robot on a tripod. It blinks, runs the tests (an amber light
             pulsing), then turns green and shows a merge.
    dancer   Groovely: a dancer moving through four poses to music, her keypoints tracked.

Each draws a still picture that stands on its own; the animation is flip-book frames over it
(motion.frames), each frame a full redraw over a patch of background, so reduced motion simply
leaves the still picture.
"""
from motion import frames
from render_farm import U, Art

COLS, ROWS = 22, 30
INKY = "#1a1f2b"
STEEL, STEEL_DARK = "#6b7280", "#4b5263"
CYAN, CYAN_LIT, WHITE = "#22d3ee", "#b8f3ff", "#ffffff"
GREEN, GREEN_LIT = "#39d353", "#7ee787"
GOLD, GOLD_LIT, AMBER = "#f2cc60", "#fff3c4", "#e3a03a"
GRASS = ("#2c7a44", "#3f9d55", "#5bbd6e")


def line(art, a, b, color, thick=1):
    (ax, ay), (bx, by) = a, b
    steps = max(abs(bx - ax), abs(by - ay), 1)
    for k in range(steps + 1):
        x, y = round(ax + (bx - ax) * k / steps), round(ay + (by - ay) * k / steps)
        for t in range(thick):
            art.px[x + t, y] = color


def ground(art):
    """A tuft of grass and a soft shadow to stand on."""
    art.rect(5, ROWS - 2, 12, 1, "#0d1a14")
    for x in range(3, 19):
        h = 1 + (x * 7) % 3
        for y in range(h):
            art.px[x, ROWS - 2 - y] = GRASS[(x + y) % 3]


def tripod(art, top, mid=11):
    art.rect(mid - 2, top, 5, 2, STEEL)
    for foot in (mid - 7, mid + 7, mid):
        line(art, (mid, top + 2), (foot, ROWS - 3), STEEL if foot != mid else STEEL_DARK)


LOOP = 6.0                             # every illustration: a 6s loop of 24 quarter-second frames
FRAMES = 24


def play(still, moves, phase):
    """The still picture, then `moves` (full redraws, "" to show the still) padded with rest to one loop."""
    return still + frames(moves + [""] * (FRAMES - len(moves)), LOOP, phase)


def cover(x0, y0):
    """A patch of card background, so a frame can redraw the picture without the still one showing."""
    return f'<rect x="{x0}" y="{y0}" width="{COLS * U}" height="{ROWS * U}" fill="url(#bg)"/>'


# ---- Lumi -----------------------------------------------------------------------------------

def camera(x0, y0, lens=CYAN, brackets=False, check=False):
    art = Art(x0, y0)
    ground(art)
    tripod(art, 17)
    art.rect(6, 4, 5, 3, INKY)
    art.rect(7, 5, 3, 1, "#56698a")
    art.rect(2, 6, 18, 11, INKY)
    art.rect(3, 7, 16, 9, "#3b4a63")
    art.rect(3, 7, 16, 1, "#56698a")
    art.disc(11, 11.5, 4.2, "#8aa4c8")
    art.disc(11, 11.5, 3.2, INKY)
    art.disc(11, 11.5, 2.4, "#0e7490")
    art.disc(11, 11.5, 1.6, lens)
    art.px[10, 10] = CYAN_LIT
    art.px[17, 8] = "#f85149"                                  # record light; lumi() blinks it
    if brackets:
        for cx, cy, dx, dy in ((5, 7, 1, 1), (17, 7, -1, 1), (5, 16, 1, -1), (17, 16, -1, -1)):
            art.px[cx, cy] = art.px[cx + dx, cy] = art.px[cx, cy + dy] = CYAN_LIT
    if check:
        for x, y in ((16, 2), (17, 3), (18, 2), (19, 1), (20, 0)):
            art.px[x, y] = GREEN
    return art.svg()


def lumi(x0, y0):
    c = cover(x0, y0)
    focus = [c + camera(x0, y0, lens=CYAN_LIT), c + camera(x0, y0, lens=WHITE, brackets=True),
             c + camera(x0, y0, lens=WHITE, brackets=True), c + camera(x0, y0, lens=CYAN_LIT, brackets=True)]
    confirm = [c + camera(x0, y0, brackets=True, check=True)] * 2 + [c + camera(x0, y0, check=True)] * 4
    art = play(camera(x0, y0), ["", ""] + focus + confirm, 0.0)
    # The record light blinks all the while, over whichever frame is showing.
    dim = f'<rect x="{x0 + 17 * U}" y="{y0 + 8 * U}" width="{U}" height="{U}" fill="#5a2a2a"/>'
    return art + frames([dim, ""], 1.5)


# ---- GitVenture -----------------------------------------------------------------------------

def chest(x0, y0, lift=0, coins=()):
    art = Art(x0, y0)
    ground(art)
    art.rect(2, 22, 18, 6, "#4b5263")
    art.rect(2, 22, 18, 1, "#6b7280")
    for x in (6, 13):
        art.rect(x, 23, 1, 2, "#3a404c")
    art.rect(2, 25, 18, 1, "#3a404c")
    for x in (9, 16):
        art.rect(x, 26, 1, 2, "#3a404c")
    art.rect(3, 13, 16, 9, "#2a1a0e")
    art.rect(4, 14, 14, 7, "#8a5a2b")
    art.rect(4, 17, 14, 1, "#6b4320")
    if lift:
        art.rect(4, 13 - lift, 14, lift, GOLD_LIT)                 # light from inside
    top = 8 - lift
    art.rect(3, top, 16, 6, "#2a1a0e")
    art.rect(4, top + 1, 14, 4, "#a06a33")
    art.rect(4, top + 1, 14, 1, "#bf8445")
    for x in (7, 13):
        art.rect(x, top, 2, 6, "#d9a441")
        art.rect(x, 13, 2, 9, "#d9a441")
        art.px[x, top + 1] = GOLD_LIT
    art.rect(10, 13, 2, 3, GOLD)
    art.px[10, 14] = "#2a1a0e"
    for x, y in coins:
        art.rect(x, y, 2, 2, GOLD)
        art.px[x, y] = GOLD_LIT
    return art.svg()


def gitventure(x0, y0):
    c = cover(x0, y0)
    moves = [c + chest(x0, y0, 1), c + chest(x0, y0, 2), c + chest(x0, y0, 2),
             c + chest(x0, y0, 2, [(9, 5), (12, 6)]), c + chest(x0, y0, 2, [(8, 2), (12, 3), (14, 6)]),
             c + chest(x0, y0, 2, [(7, 0), (12, 1), (15, 3)]), c + chest(x0, y0, 2, [(6, 1), (12, 0), (16, 1)]),
             c + chest(x0, y0, 2, [(16, 0)]), c + chest(x0, y0, 2), c + chest(x0, y0, 1)]
    return play(chest(x0, y0), moves, 1.5)


# ---- Issue-to-PR ----------------------------------------------------------------------------

def robot(x0, y0, eyes="open", light=GREEN, antenna="#f85149", mouth=0, merge=False):
    art = Art(x0, y0)
    ground(art)
    tripod(art, 20)
    art.rect(11, 1, 1, 3, "#8b949e")
    art.px[11, 0] = antenna
    art.rect(2, 8, 2, 3, "#8b949e")
    art.rect(19, 8, 2, 3, "#8b949e")
    art.rect(4, 4, 15, 11, INKY)
    art.rect(5, 5, 13, 9, "#c9d1d9")
    art.rect(5, 12, 13, 2, "#8b949e")
    art.rect(6, 6, 11, 6, "#0d2b3a")
    if eyes == "open":
        art.rect(8, 7, 2, 2, CYAN)
        art.rect(13, 7, 2, 2, CYAN)
    else:
        art.rect(8, 8, 2, 1, CYAN)
        art.rect(13, 8, 2, 1, CYAN)
    for k in range(3):
        art.px[10 + k, 10] = CYAN if (k + mouth) % 3 else "#0d2b3a"
    art.rect(10, 15, 3, 1, "#6b7280")
    art.rect(7, 16, 9, 4, INKY)
    art.rect(8, 17, 7, 2, "#8b949e")
    art.rect(11, 17, 2, 1, light)
    if merge:                                                  # a merged branch, as on the card's icon
        for x, y in ((17, 0), (17, 1), (17, 2), (17, 3), (17, 4), (18, 2), (19, 1), (20, 0)):
            art.px[x + 1, y] = GREEN_LIT
    return art.svg()


def issue_to_pr(x0, y0):
    c = cover(x0, y0)
    blink = [c + robot(x0, y0, eyes="shut"), ""]
    tests = [c + robot(x0, y0, light=AMBER if k % 2 == 0 else "#5a3d14", mouth=k % 3) for k in range(6)]
    merged = [c + robot(x0, y0, light=GREEN_LIT, antenna=GREEN, merge=True)] * 5
    return play(robot(x0, y0), ["", ""] + blink + tests + merged, 3.0)


# ---- Groovely -------------------------------------------------------------------------------

# Hands, then feet, for each pose.
POSES = [((4, 3), (17, 10), (7, 26), (15, 25)),
         ((6, 2), (16, 2), (8, 26), (14, 26)),
         ((5, 10), (17, 3), (7, 25), (15, 26)),
         ((3, 8), (19, 8), (5, 23), (14, 26))]
NOTES = ["..##", "..#.#", "..#..", "###..", "###.."]


def dancer(x0, y0, pose=0, notes=0, track=False):
    art = Art(x0, y0)
    ground(art)
    left, right, lfoot, rfoot = POSES[pose]
    line(art, (9, 10), left, "#a78bfa", 2)
    line(art, (13, 10), right, "#a78bfa", 2)
    line(art, (10, 17), lfoot, "#3b5f9e", 2)
    line(art, (12, 17), rfoot, "#3b5f9e", 2)
    art.rect(9, 9, 5, 6, "#a78bfa")
    art.rect(9, 9, 5, 1, "#c4b5fd")
    art.rect(9, 15, 5, 3, "#3b5f9e")
    for foot in (lfoot, rfoot):
        art.rect(foot[0], foot[1] + 1, 3, 1, "#e6edf3")
    art.disc(11, 5.5, 2.4, "#e0a878")
    art.rect(9, 2, 5, 2, "#3b2a20")
    art.px[8, 3] = art.px[8, 4] = "#3b2a20"
    for (nx, ny), color in (((0, 1 - notes), "#c4a7ff"), ((17, 4 - notes), "#f0a3c4")):
        art.sprite(nx, max(ny, 0), NOTES, {"#": color})
    if track:
        for x, y in (left, right, lfoot, rfoot, (11, 2)):
            art.px[x, y] = CYAN
    return art.svg()


def groovely(x0, y0):
    c = cover(x0, y0)
    # Two frames (half a second) a pose, on the beat; the notes bob with it.
    moves = [c + dancer(x0, y0, p, notes=k % 2, track=True) for k, p in enumerate((1, 2, 3, 0, 1, 2, 3)) for _ in (0, 1)]
    return play(dancer(x0, y0), moves, 4.5)


DRAW = {"star": lumi, "sword": gitventure, "branch": issue_to_pr, "dancer": groovely}


def vignette(kind, x0, y0):
    return DRAW[kind](x0, y0)
