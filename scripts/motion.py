"""
Shared helpers for the profile's ambient animation.

Everything here is drawn over still art that is complete on its own. Animated layers carry the
class "ov", which reduced motion hides outright, so those readers see the still art. Motion is
pixel-style: flip-book frames with hard cuts (steps), not tweening, kept slow and mostly idle.
"""

MAX_FRAMES = 24


def frames(layers, period, phase=0.0):
    """
    Flip-book animation: each layer is an SVG string (or "" for a pause) shown for an equal
    slice of `period` seconds, one at a time, looping; `phase` shifts the whole loop.
    """
    n = len(layers)
    if not 2 <= n <= MAX_FRAMES:
        raise ValueError(f"frames() takes 2 to {MAX_FRAMES} layers, got {n}")
    out = []
    for k, layer in enumerate(layers):
        if layer:
            delay = (phase + k * period / n) % period - period          # negative: already running
            out.append(f'<g class="fx" style="animation:f{n} {period}s steps(1,end) {delay:.2f}s infinite">'
                       f"{layer}</g>")
    return f'<g class="ov">{"".join(out)}</g>'


def sweep(name, distance, period, active, axis="Y", steps=None):
    """
    Keyframes and a class for an element that moves `distance` units along an axis during the
    first `active` fraction of `period` seconds, then waits hidden. With `steps` it moves in
    that many hard jumps, like pixels.
    """
    end = f"{active * 100:.2f}%"
    timing = f"steps({steps},end)" if steps else "linear"
    return (f"@keyframes {name}{{0%{{opacity:1;transform:none}}{end}{{opacity:1;transform:translate{axis}({distance}px)}}"
            f"{active * 100 + 0.01:.2f}%,100%{{opacity:0;transform:translate{axis}({distance}px)}}}}"
            f".{name}{{opacity:0;animation:{name} {period}s {timing} infinite}}")


MOTION_CSS = (".fx{opacity:0}"
              + "".join(f"@keyframes f{n}{{0%{{opacity:1}}{100 / n:.3f}%{{opacity:0}}100%{{opacity:0}}}}"
                        for n in range(2, MAX_FRAMES + 1))
              + "@media (prefers-reduced-motion: reduce){.ov{display:none!important}}")
