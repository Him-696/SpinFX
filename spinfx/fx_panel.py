"""Panel instruments with separate luminance and gradient coordinates."""

from functools import lru_cache
from math import pi, tau, sin, exp, cos
import numpy as np
from fx_original import ramp, gauss, sat

EFFECTS = []
_draw = {}
_fields = {}
_defaults = {}


def _panel(key, title, description, *fields):
    key = "grid_" + key

    def add(func):
        EFFECTS.append(
            dict(
                id=key,
                name=title,
                category="Originals",
                layout="matrix",
                description=description,
            )
        )
        _draw[key] = func
        _fields[key] = fields
        _defaults[key] = {row[0]: row[2] for row in fields}
        return func

    return add


def register_controls(register, number, amount, pick, toggle):
    for effect in EFFECTS:
        key = effect["id"]
        specs = []
        for field in _fields[key]:
            if type(field[2]) is bool:
                specs.append(toggle(*field))
            else:
                k, title, value, lo, hi, unit, help_text = field
                specs.append(number(k, title, value, lo, hi, 1, unit, help_text))
        register(key, effect["name"], *specs)


@lru_cache(maxsize=16)
def _grid(n, rows):
    # A single column is also a strip.
    if rows == n:
        rows = 1
    w = n // rows
    i = np.arange(n)
    u, v = (i % w + 0.5) / w, (i // w + 0.5) / rows
    x, y = u * 2 - 1, v * 2 - 1
    radius, angle = np.hypot(x, y), np.arctan2(y, x)
    for a in (u, v, x, y, radius, angle):
        a.flags.writeable = False
    return u, v, x, y, radius, angle, w, rows


def _osc(x):
    return 0.5 + 0.5 * np.cos(tau * x)


def _dist(x):
    return np.abs(x - np.rint(x))


def _bins(s, pos):
    return np.interp(pos * 15, np.arange(16), s)


class _Frame:
    def __init__(self, n, rows, time, dt, a, p, s):
        self.u, self.v, self.x, self.y, self.r, self.theta, self.w, self.rows = _grid(
            n, rows
        )
        self.line = self.rows == 1
        self.dx = 1 / self.w
        self.dy = self.dx if self.line else 1 / self.rows
        self.aa = min(0.22, (0.5 * (self.dx**2 + self.dy**2)) ** 0.5)
        self.state = s
        self.k, self.b, self.m, self.h = a["kick"], a["bass"], a["mid"], a["high"]
        self.spec = np.asarray(a["spectrum"])
        self.wave = np.asarray(a.get("wave", ()))
        self.beat = a["beat"]
        self.hits = s["hits"] = (s.get("hits", 0) + int(a["onset"])) % 720720
        self.a = p["intensity"]
        self.dt = min(0.4, max(0, dt)) * (0.25 + p["speed"] * 1.47)
        self.t = s["t"] = s.get("t", time * (0.25 + p["speed"] * 1.47)) + self.dt * (
            0.76 + self.a * (0.72 * self.k + 0.64 * self.m + 0.32 * self.beat)
        )
        level = (
            0.36 * a["level"]
            + 0.32 * float(self.spec.mean())
            + 0.16 * self.b
            + 0.16 * max(self.k, self.m, self.h)
        )
        target = min(1.0, 1.18 * level**0.5 + 0.2 * self.beat) * min(1.0, level * 70)
        last = s.get("light", target)
        self.light = s["light"] = target + (last - target) * exp(
            -max(dt, 0) * (32 if target > last else 9)
        )


def render(key, n, rows, t, dt, audio, params, state):
    if n < 1 or rows < 1 or n % rows:
        raise ValueError("Output requires complete, nonempty rows")
    if state.get("panel_shape") != (key, n, rows):
        state["panel_shape"] = (key, n, rows)
        state["panel"] = {}
    f = _Frame(n, rows, t, dt, audio, params, state["panel"])
    v, tint = _draw[key](f, params.get("details") or _defaults[key])
    col = ramp(np.asarray(params.get("ramp", params["palette"])), tint)
    col = col / (0.27 + 0.73 * col.max(axis=-1, keepdims=True))
    gain = sat(v * (0.88 + 0.39 * f.a)) * f.light
    return sat(col * gain[:, None]).astype(np.float32, copy=False)


@_panel(
    "harbour",
    "Night Harbour",
    "A skyline rises with the spectrum. Treble breaks its reflection into ripples.",
    (
        "blocks",
        "Buildings",
        10,
        3,
        24,
        "",
        "Choose how many towers share the spectrum.",
    ),
    ("sky", "Tower height", 100, 30, 155, "%", "Grow or shrink the skyline."),
    ("water", "Reflection", 78, 0, 120, "%", "Set the reflected light below the quay."),
    (
        "ripple",
        "Water chop",
        95,
        0,
        200,
        "%",
        "Break the reflected lights into ripples.",
    ),
)
def _harbour(f, c):
    horizon = 0.62
    water = f.v > horizon
    if f.line:
        # The last part of a strip mirrors the city back along the waterfront.
        water = f.u > horizon
        depth = np.maximum(0, f.u - horizon)
        pos = np.where(water, (1 - f.u) / (1 - horizon), f.u / horizon)
    else:
        depth = np.maximum(0, f.v - horizon)
        pos = f.u
    ripple = (
        np.sin(depth * 37 + f.t * 3.1 + pos * 4) * (0.12 + f.h) * c["ripple"] * 0.002
    )
    block = np.clip(pos + ripple * depth, 0, 0.9999) * c["blocks"]
    ix = np.floor(block)
    band = _bins(f.spec, (ix + 0.5) / c["blocks"])
    height = (0.10 + 0.09 * _osc(ix * 0.39) + band * 0.405) * c["sky"] * 0.01
    edge = sat((0.49 - abs(block - ix - 0.5)) / (0.06 + f.dx * c["blocks"] * 0.33))
    city = 0.3 + 0.66 * edge
    if f.line:
        city *= 0.11 + 1.6 * height
    else:
        d = np.where(water, depth * 1.37, horizon - f.v)
        city *= sat(0.5 + (height - d) / (1.4 * f.dy))
        city *= (
            0.32
            + 0.60 * _osc(ix * 0.37 + np.floor(d * 18) * 0.43)
            + 0.38 * gauss(height - d, 0.028 + 0.58 * f.dy)
        )
    reflection = (
        (0.55 + 0.45 * _osc(depth * 10 + f.t * 0.4 + 4 * ripple)) * c["water"] * 0.01
    )
    return city * np.where(water, reflection, 1.0), 0.11 + 0.54 * band + 0.34 * _osc(
        ix * 0.45
    )


@_panel(
    "steps",
    "Step Lights",
    "A drum pad grid steps on attacks. Each pad glows with its own band.",
    (
        "side",
        "Pads per side",
        4,
        2,
        8,
        "",
        "Choose the square bank size, capped to fit the panel.",
    ),
    ("stride", "Step length", 1, 1, 7, " pads", "Skip pads between attacks."),
    ("tail", "Pad memory", 3, 1, 16, " pads", "Leave a trail behind the current pad."),
    ("round", "Round pads", True, "Switch between circular and square pads."),
)
def _steps(f, c):
    # If every LED sits between pads the whole panel would go dark.
    side = c["side"] if f.line else min(c["side"], f.w, f.rows)
    n = min(f.w, side * side) if f.line else side * side
    x, y = (f.u * n, f.u * 0 + 0.5) if f.line else (f.u * side, f.v * side)
    slot = np.floor(x) + side * np.floor(y)
    u, v = x % 1 - 0.5, y % 1 - 0.5
    d = np.hypot(u, v) if c["round"] else np.maximum(abs(u), abs(v))
    if f.line:
        d = abs(u) * (0.97 if c["round"] else 0.74)
    band = _bins(f.spec, slot / max(1, n - 1))
    history = (c["stride"] * f.hits - slot) % n
    active = np.exp(-history / c["tail"])
    rim = sat(0.5 + (0.37 + 0.065 * band - d) / 0.15)
    pilot = _osc(f.t - 0.18 * slot)
    return (
        rim * (0.52 * band + 0.11 * pilot + active * (0.55 + 0.54 * f.k)),
        0.06 + 0.5 * band + 0.44 * active,
    )


@_panel(
    "plan",
    "Floor Plan",
    "Sliding partitions give more space to the loudest instruments.",
    ("depth", "Subdivisions", 4, 2, 6, "", "Each pass splits the rooms in two."),
    (
        "swing",
        "Wall travel",
        95,
        0,
        130,
        "%",
        "Allow stronger bands to take more space.",
    ),
    ("grout", "Seam width", 8, 1, 25, "%", "Set the gap between rooms."),
    ("edge", "Light the seams", False, "Invert the pattern to reveal the floor plan."),
)
def _plan(f, c):
    x, y = f.u, f.v
    idx = np.zeros_like(x, dtype=int)
    for i in range(int(c["depth"])):
        vertical = i % 2 == 0 or f.line
        u = x if vertical else y
        split = 0.5 + 0.003 * c["swing"] * (
            f.spec[(idx + 3 * i) % 16] - f.spec[(idx + 3 * i + 8) % 16]
        )
        side = u >= split
        idx = idx * 2 + side
        u = np.where(side, (u - split) / (1 - split), u / split)
        if vertical:
            x = u
        else:
            y = u
    edge = np.minimum(_dist(x), _dist(y))
    band = f.spec[(idx * 7 + 5) % 16]
    glow = _osc(f.t * 0.23 + idx * 0.37)
    seam = gauss(edge, 0.008 * c["grout"])
    return (seam if c["edge"] else 1 - seam) * (
        0.1 + 0.89 * band + 0.24 * glow
    ), 0.06 + 0.53 * band + 0.37 * glow
