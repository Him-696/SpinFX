"""SpinFX Originals. Logical coordinates, no I/O, no global animation state.
Luminance is composed separately from the palette for monochrome strips.
Geometry samples pixel centres with soft edges and subpixel kernels.
"""

from functools import lru_cache
from math import cos, exp, pi, sin, tau
import numpy as np

EFFECTS = []
_RENDERERS = {}


def look(key, title, description):
    def register(fn):
        EFFECTS.append(
            dict(
                id=key,
                name=title,
                category="Originals",
                layout="strip",
                description=description,
            )
        )
        _RENDERERS[key] = fn
        return fn

    return register


def sat(v):
    return np.clip(v, 0.0, 1.0)


def gauss(v, width):
    return np.exp(-0.5 * np.square(v / width))


def smooth(v):
    v = sat(v)
    return v * v * (3.0 - 2.0 * v)


def ramp(palette, phase):
    u = sat(phase) * (len(palette) - 1)
    lo = np.minimum(len(palette) - 2, np.asarray(u, dtype=np.intp))
    blend = np.expand_dims(u - lo, -1)
    return palette[lo] * (1.0 - blend) + palette[lo + 1] * blend


@lru_cache(maxsize=12)
def _grid(n, rows):
    if rows == n:
        rows = 1
    width = n // rows
    p = np.arange(n)
    x, y = (p % width + 0.5) / width, (p // width + 0.5) / rows - 0.5
    x.flags.writeable = y.flags.writeable = False
    return x, y, 1.0 / width, 1.0 / rows, rows > 1


class Frame:
    """Shared real-time signals. A new Frame owns no mutable history of its own."""

    __slots__ = (
        "x",
        "y",
        "dx",
        "dy",
        "panel",
        "t",
        "dt",
        "k",
        "b",
        "m",
        "h",
        "s",
        "beat",
        "hit",
        "mix",
        "a",
        "spec",
        "drive",
        "light",
    )

    def __init__(self, n, rows, now, dt, au, p, state):
        self.x, self.y, self.dx, self.dy, self.panel = _grid(n, rows)
        self.s = state
        rate = 0.32 + 1.36 * p["speed"]
        self.dt = max(0.0, min(0.10, dt)) * rate
        self.t = state["clock"] = (
            state["clock"] + self.dt if "clock" in state else now * rate
        )
        self.a = p["intensity"]
        self.k, self.b, self.m, self.h = au["kick"], au["bass"], au["mid"], au["high"]
        self.beat, self.hit = au["beat"], bool(au["onset"])
        self.mix = 0.50 * au["level"] + 0.23 * self.b + 0.17 * self.m + 0.10 * self.h
        self.spec = np.asarray(au["spectrum"], dtype=float)
        self.drive = state["drive"] = state.get("drive", self.t) + self.dt * (
            0.72 + self.a * (1.15 * self.k + 0.56 * self.m + 0.78 * self.beat)
        )
        target = (
            0.13 + 0.75 * np.sqrt(self.mix) + 0.12 * max(self.k, self.beat)
        ) * min(1.0, self.mix * 36)
        prev = state.get("light", target)
        self.light = state["light"] = target + (prev - target) * exp(
            -max(0, dt) * (22 if target > prev else 8)
        )

    def dots(self, px, py, width, power, hue, height=0.08):
        """Blend weighted subpixel light spots to soften crossings."""
        layer = gauss(self.x[:, None] - px, max(0.6 * self.dx, width))
        if self.panel:
            layer *= gauss(self.y[:, None] - py, max(0.55 * self.dy, height))
        layer *= power
        total = layer.sum(axis=1)
        tint = (layer * hue).sum(axis=1) / np.maximum(0.00001, total)
        return (1.0 - np.exp(-1.7 * total)), tint


def render(key, n, rows, t, dt, audio, params, state):
    """Render logical RGB, row-major, before master gain, mapping or transmission."""
    if n < 1 or rows < 1 or n % rows:
        raise ValueError("Output requires complete, nonempty rows")
    if state.get("original_geometry") != (key, n, rows):
        state["original"] = {}
        state["original_geometry"] = (key, n, rows)
    f = Frame(n, rows, t, dt, audio, params, state["original"])
    value, tint = _RENDERERS[key](f)
    col = ramp(np.asarray(params.get("ramp", params["palette"])), tint)
    # Partial compensation keeps dark stops visible while preserving black.
    col = col / (0.24 + 0.76 * np.max(col, axis=-1, keepdims=True))
    luminance = sat(value * (0.90 + 0.26 * f.a)) * f.light
    return sat(col * np.expand_dims(luminance, -1)).astype(np.float32, copy=False)


@look(
    "moon-transit",
    "Moon Transit",
    "A dark moon slips over a bass-lit sun. High notes catch the rim.",
)
def _moon(f):
    x = f.x - 0.5
    r = np.hypot(x, f.y)
    off = 0.36 * sin(0.86 * f.drive)
    d = np.hypot(x - off, f.y - 0.07 * cos(1.72 * f.drive)) - (
        0.198 + 0.085 * f.beat * f.a
    )
    size = 0.29 + 0.12 * f.b * f.a
    blur = 0.022 + 0.51 * f.dx
    face = smooth(0.5 + (size - r) / blur) * (0.55 + 0.23 * (1.0 - r))
    halo = (0.29 + 0.38 * f.m) * gauss(r - size, 0.076)
    rim = gauss(d, 0.020 + blur * 0.36) * (0.64 + 0.65 * f.h)
    visible = smooth(0.5 + d / blur)
    return (
        visible * (face + halo) + rim * (0.42 + 0.58 * gauss(r - size, 0.12)),
        0.14 + 1.48 * r + 0.16 * rim,
    )


@look(
    "neon-marquee",
    "Neon Marquee",
    "Banks of theatre bulbs click forward on hits. Treble lights the filaments.",
)
def _marquee(f):
    timer = f.s.get("age", 0.45) + f.dt
    advance = (f.hit and timer > 0.15) or timer > 0.72
    if advance:
        timer = 0.0
    f.s["age"] = timer
    step = f.s["step"] = (f.s.get("step", 0) + int(advance)) % 5
    bulbs = max(3, min(17, round(0.36 / f.dx)))
    j = f.x * bulbs
    r = np.abs((j % 1) - 0.5)
    if f.panel:
        r = np.hypot(r, (f.y * 5 + 0.5) % 1 - 0.5)
    stripe = np.floor(j) + np.floor(f.y * 5 + 0.5)
    distance = (stripe - step + 1.0 - smooth(timer / 0.19) + 2.5) % 5 - 2.5
    bulbs_on = 0.14 + (0.76 + 0.29 * f.b) * gauss(distance, 0.67 + f.a * 0.36)
    core = gauss(r, 0.13 + 0.085 * f.h)
    return bulbs_on * (0.91 * core + 0.31 * gauss(r, 0.34)), 0.5 + 0.42 * np.sin(
        1.2566 * stripe
    )


@look(
    "crystal-fault",
    "Crystal Fault",
    "Floating facets slide past each other. Their shared edges catch bright cymbal hits.",
)
def _facets(f):
    count = 12 if f.panel else 6
    k = np.arange(count)
    px = ((k + 0.5) / (4 if f.panel else count)) % 1 + 0.071 * np.sin(
        f.drive * 1.2 + k * 2
    )
    py = k // 4 / 3 - 0.33 + 0.14 * np.cos(f.drive * 0.74 + k * 4)
    d2 = (f.x[:, None] - px) ** 2
    if f.panel:
        d2 += (f.y[:, None] - py) ** 2
    closest = d2.argmin(axis=1)
    d0 = d2[np.arange(len(f.x)), closest]
    d1 = np.partition(d2, 1, axis=1)[:, 1]
    edge = gauss(np.sqrt(d1) - np.sqrt(d0), 0.019 + 0.020 * f.a * f.h + 0.42 * f.dx)
    faces = 0.145 + 0.24 * f.spec[closest] + 0.14 * np.sin(closest * 2.3 + f.drive)
    return faces + edge * (0.69 + 0.25 * f.beat), (closest * 0.618034) % 1 + 0.22 * edge


@look(
    "coral-lab",
    "Coral Lab",
    "Bass feeds growing colonies. A new drum hit plants a bright spore.",
)
def _coral(f):
    # One-dimensional Gray–Scott reaction in a periodic bed at a fixed step.
    count = 91
    if "u" not in f.s:
        v = 0.46 * gauss((np.arange(count) + 6) % 13 - 6, 1.7)
        f.s.update(u=1.0 - v, v=v, ticks=0)
    u, v = f.s["u"], f.s["v"]
    if f.hit:
        pos = int(count * ((f.drive * 0.381966) % 1))
        v[(np.arange(5) + pos) % count] = 0.54
    ticks = f.s["ticks"] + f.dt * 32.0
    feed, kill = 0.022 + 0.024 * f.b, 0.054 + 0.013 * f.h
    for _ in range(int(ticks)):
        uv = u * v * v
        u += 0.85 * (
            0.21 * (np.roll(u, 1) + np.roll(u, -1) - 2 * u) - uv + feed * (1 - u)
        )
        v += 0.85 * (
            0.086 * (np.roll(v, 1) + np.roll(v, -1) - 2 * v) + uv - (feed + kill) * v
        )
    f.s["ticks"] = ticks % 1
    if v.max() < 0.13:
        v[::9] = 0.44
    q = (
        (f.x + 0.022 * sin(f.drive * 1.28) + 0.09 * np.sin(f.y * 8) * sin(f.t * 0.6))
        % 1
    ) * count
    j = q.astype(int)
    g = v[j] * (1.0 - (q - j)) + v[(j + 1) % count] * (q - j)
    return (
        0.054 + g * (1.48 + 0.67 * f.m * f.a) + 0.23 * gauss(g - 0.32, 0.07),
        1.0 - u[j] + 0.64 * g,
    )


@look(
    "velvet-curtain",
    "Velvet Curtain",
    "The drapes part with the bass. Mids stretch and gather the folds.",
)
def _curtains(f):
    r = np.abs(2 * f.x - 1)
    opening = 0.29 + 0.17 * sin(1.8 * f.drive) + f.a * (0.39 * f.b + 0.17 * f.beat)
    hem = np.minimum(0.91, opening * (1.0 - 0.35 * np.sin(4.0 * f.y)))
    u = sat((r - hem) / np.maximum(0.07, 1.0 - hem))
    ridges = 0.5 + 0.5 * np.cos((4.0 + f.m) * tau * u + 1.2 * np.sin(f.y * 4))
    velvet = smooth((r - hem) / (0.04 + f.dx)) * (0.20 + 0.62 * ridges)
    edge = gauss(r - hem, 0.023 + 0.021 * f.h + f.dx)
    footlights = 0.19 * gauss(r, 0.2 + 0.2 * f.b)
    return (
        velvet + 0.91 * edge + footlights,
        0.16 + 0.35 * u + 0.4 * edge + 0.13 * ridges,
    )


@look(
    "thunderhead",
    "Thunderhead",
    "A crooked fork of light grows from the loudest band, then leaves a fading trace.",
)
def _thunder(f):
    age = f.s.get("age", 1.5) + f.dt
    if age > 1.16 or (f.hit and age > 0.29):
        age = 0.0
        i = f.s["fork"] = f.s.get("fork", 0) + 1
        f.s["root"] = 0.12 + 0.76 * ((np.argmax(f.spec) / 16 + i * 0.381966) % 1)
    f.s["age"] = age
    i = f.s["fork"]
    x = f.x - f.s["root"]
    y = f.y + 0.5 if f.panel else np.abs(x) * 1.38
    kink = 0.036 * np.sin(28 * y + i) + 0.015 * np.cos(68 * y)
    d = np.minimum(abs(x - kink - 0.28 * y), abs(x + kink + 0.41 * y))
    if not f.panel:
        d *= 0.21 + 0.16 * np.sin(32 * f.x + i)
    head = age * (1.9 + f.a)
    glow = (
        gauss(d, 0.026 + f.dx * 0.6)
        * smooth((head - y) / 0.14)
        * np.exp(-2.35 * np.maximum(0.0, age - 0.43 * y))
    )
    cloud = gauss(x, 0.16 + 0.12 * f.b) * (0.17 + 0.17 * f.m) * gauss(y, 0.48)
    return 0.045 + cloud + 1.31 * glow, 0.12 + 0.76 * glow + 0.10 * y


@look(
    "kintsugi",
    "Kintsugi",
    "Each beat splits a ceramic piece and lights the join. The surface heals between phrases.",
)
def _kintsugi(f):
    elapsed = f.s.get("elapsed", 0.0) + f.dt
    if "joints" not in f.s:
        f.s["joints"] = [[0.38, 0.34, 0.51], [0.76, 0.77, -0.22]]
    joints = f.s["joints"]
    if (f.hit and elapsed > 0.17) or elapsed > 0.82:
        elapsed = 0.0
        if len(joints) >= 8:
            joints.pop(0)
        edges = np.array(sorted([0.0, 1.0] + [j[0] for j in joints]))
        lengths = np.diff(edges)
        i = int(np.argmax(lengths))
        mark = edges[i] + lengths[i] * (0.32 + 0.36 * f.m)
        joints.append([mark, 0.0, 0.4 * cos(mark * 28)])
    f.s["elapsed"] = elapsed
    for joint in joints:
        joint[1] += f.dt
    anchors, ages, tilt = np.array(joints).T
    y = f.y[:, None]
    crack = (
        anchors
        + y * tilt * 0.5
        + (0.027 + 0.023 * f.m) * np.sin(27 * y + anchors * 12 + 1.19 * f.drive)
    )
    dist = np.abs(f.x[:, None] - crack)
    flux = gauss(dist, 0.011 + 0.55 * f.dx + 0.024 * f.b * np.exp(-3 * ages))
    flux *= (0.31 + 0.87 * np.exp(-ages)) * smooth(ages * 7)
    mosaic = np.sum(f.x[:, None] > crack, axis=1)
    glint = flux.max(axis=1)
    surface = 0.17 + 0.11 * np.cos(mosaic * 4.3 + 0.84 * f.t)
    return surface + glint, 0.1 + 0.31 * surface + 0.74 * glint
