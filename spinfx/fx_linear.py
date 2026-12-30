"""Strip-first SpinFX Originals. Physical wiring is handled by the engine.

Each function returns luminance and a continuous colour coordinate. A neutral
strip keeps the motion of each effect. All memories are local and bounded.
"""

from functools import lru_cache
from math import exp, sin, tau
import numpy as np

EFFECTS = []
_ARTISTS = {}
_DEFAULTS = {}
_BANDS = dict(
    kick="Sub & kick",
    bass="Bass",
    mid="Mids",
    high="Treble",
    beat="Beat",
    level="Loudness",
)


def _range(key, label, d, lo, hi, unit, hint):
    return (key, label, d, lo, hi, 1, unit, hint)


def _scale(key, label, hint, lo=10, hi=220):
    return _range(key, label, 100, lo, hi, "%", hint)


def _source(label, d, hint):
    return ("source", label, d, _BANDS, hint)


def _switch(key, label, d, hint):
    return (key, label, d, hint)


def _instrument(name, description, *fields):
    def add(fn):
        key = "line_" + fn.__name__
        _ARTISTS[key] = fn, fields
        EFFECTS.append(
            dict(
                id=key,
                name=name,
                description=description,
                category="Originals",
                layout="strip",
            )
        )
        _DEFAULTS[key] = {field[0]: field[2] for field in fields}
        return fn

    return add


def register_controls(register, number, amount, pick, toggle):
    for e in EFFECTS:
        key = e["id"]
        controls = []
        for f in _ARTISTS[key][1]:
            kind = type(f[2])
            factory = toggle if kind is bool else pick if kind is str else number
            controls.append(factory(*f))
        register(key, e["name"], *controls)


def sat(x):
    return np.clip(x, 0, 1)


def soft(x):
    a = sat(x)
    return a * a * (3 - 2 * a)


def bell(x, width):
    return np.exp(-0.5 * (x / width) ** 2)


def cycle(x):
    return 0.5 - 0.5 * np.cos(tau * x)


def mirror(x):
    return 1 - abs(x % 2 - 1)


@lru_cache(maxsize=12)
def _axes(n, rows):
    if n == rows:
        rows = 1
    w = n // rows
    i = np.arange(n)
    x, y = (i % w + 0.5) / w, (i // w + 0.5) / rows - 0.5
    x.flags.writeable = y.flags.writeable = False
    return x, y, 1 / w


class Line:
    def __init__(self, n, rows, t, dt, a, p, state):
        x, self.y, self.dx = _axes(n, rows)
        self.s = state
        self.audio = a
        self.level, self.k, self.b, self.m, self.h, self.beat = (
            a[k] for k in ("level", "kick", "bass", "mid", "high", "beat")
        )
        self.spec = np.asarray(a["spectrum"], dtype=float)
        self.hit = bool(a["onset"])
        self.depth = p["intensity"]
        rate = 0.18 + 1.58 * p["speed"]
        self.dt = dt * rate
        self.t = state["time"] = (
            state["time"] + self.dt if "time" in state else t * rate
        )
        self.turn = state["turn"] = state.get("turn", self.t) + self.dt * (
            0.53 + 0.88 * self.b + 0.53 * self.k
        )
        self.tick = state["hits"] = (state.get("hits", 0) + self.hit) % 65536
        self.x = x
        if rows > 1 and rows < n:
            self.x = mirror(
                x
                + self.y
                * (0.07 + 0.12 * self.m)
                * np.sin(tau * (0.31 * self.t + 0.67 * x + self.y))
            )
        self.light = min(
            1.0,
            0.94 * self.level
            + 0.56 * max(self.k, self.b, self.m, self.h)
            + 0.15 * self.beat,
        )
        self.light = state["light"] = max(
            self.light, state.get("light", 0) * exp(-dt * 5)
        )

    def ease(self, key, target, seconds, start=None):
        old = self.s.get(key, target if start is None else start)
        value = self.s[key] = target + (old - target) * exp(-self.dt / seconds)
        return value

    def flux(self):
        change = np.maximum(0, self.spec - self.s.get("last", 0))
        self.s["last"] = self.spec.copy()
        return change


def render(key, n, rows, t, dt, a, p, state):
    if n < 1 or rows < 1 or n % rows:
        raise ValueError("Output requires complete, nonempty rows")
    identity = (key, n, rows)
    if state.get("_line_id") != identity:
        state["_line_id"] = identity
        state["_line"] = {}
    f = Line(n, rows, t, dt, a, p, state["_line"])
    c = p.get("details") or _DEFAULTS[key]
    luminance, colour = _ARTISTS[key][0](f, c)
    pal = np.asarray(
        p["ramp"] if p.get("ramp") is not None else p["palette"], dtype=float
    )
    u = sat(colour) * (len(pal) - 1)
    i = np.minimum(len(pal) - 2, np.asarray(u, dtype=np.intp))
    rgb = pal[i] + (pal[i + 1] - pal[i]) * np.expand_dims(u - i, -1)
    brightness = sat(luminance * (0.75 + 0.65 * f.depth)) * f.light**0.68
    return sat(rgb * brightness[:, None])


@_instrument(
    "Glass Negative",
    "Capture a chord on a beat, then light up the differences as the next notes arrive.",
    _range(
        "hold",
        "Capture every",
        2,
        1,
        8,
        "hits",
        "Count fresh attacks between snapshots.",
    ),
    _range(
        "leak",
        "Memory",
        1700,
        120,
        4500,
        "ms",
        "How long a frozen chord lingers at normal speed.",
    ),
    _range(
        "shift",
        "Band offset",
        2,
        -7,
        7,
        "bands",
        "Slide the captured spectrum relative to the live one.",
    ),
    _scale("gain", "Contrast", "Bring small changes in the spectrum into view."),
    _switch(
        "both",
        "Show fading notes",
        True,
        "Light notes that have faded as well as new ones.",
    ),
)
def negative(f, c):
    s = f.s
    if "snapshot" not in s or (f.hit and (f.tick - 1) % c["hold"] == 0):
        s["snapshot"] = np.roll(f.spec, int(c["shift"]))
    frozen = s["snapshot"]
    frozen *= exp(-1000 * f.dt / c["leak"])
    diff = f.spec - frozen
    coord = 15 * mirror(f.x + 0.045 * sin(2.9 * f.t) + 0.03 * f.y)
    change = np.interp(coord, np.arange(16), diff)
    bright = abs(change) if c["both"] else np.maximum(0, change)
    return (
        0.1 + bright * c["gain"] * 0.015 + 0.11 * cycle(coord / 3 - f.t),
        0.5 + 0.78 * change,
    )


@_instrument(
    "Flipboard",
    "New notes flip individual split flaps. The bright hinge shows which frequency just changed.",
    _range(
        "cards", "Flaps", 12, 4, 24, "", "Set how many flaps share the frequency range."
    ),
    _range(
        "flip",
        "Flip time",
        260,
        90,
        760,
        "ms",
        "Time to turn one flap at normal speed.",
    ),
    _scale("sense", "Onset sensitivity", "Make smaller changes turn the flaps."),
    _scale("hinge", "Hinge light", "Light the moving edge of each flap.", 0),
    _switch(
        "stagger",
        "Alternate hinges",
        True,
        "Turn adjacent flaps in opposite directions.",
    ),
)
def flipboard(f, c):
    # When a short strip samples only the gaps, every flap goes black.
    # Keep at least one logical pixel in each flap.
    n = min(int(c["cards"]), round(1 / f.dx))
    phase = f.s.get("phase")
    if phase is None or len(phase) != n:
        phase = np.arange(n) * 0.137
    freq = np.linspace(0, 15, n)
    power = np.interp(freq, np.arange(16), f.spec)
    onset = np.interp(freq, np.arange(16), f.flux())
    step = np.minimum(1 - phase % 1, 1000 * f.dt / c["flip"])
    move = (phase % 1 > 1e-6) | (onset * c["sense"] > 4)
    phase = f.s["phase"] = (phase + np.where(move, step, 0)) % 2
    u = f.x * n
    j = np.minimum(u.astype(int), n - 1)
    local = u % 1
    if c["stagger"]:
        local = np.where(j % 2, 1 - local, local)
    v = phase[j]
    line = local - soft(v % 1)
    tile = soft((0.48 - abs(local - 0.5)) * 12)
    face = abs(soft(0.5 + line * 22) - np.floor(v))
    edge = bell(line, 0.085) * move[j] * 0.007 * c["hinge"]
    return (
        tile * ((0.08 + 0.59 * face) * (0.45 + 0.78 * power[j]) + edge),
        0.13 + 0.18 * f.x + 0.6 * face + 0.27 * edge,
    )


@_instrument(
    "Wet Ink",
    "The loudest notes leave drops of ink. It spreads through the paper as bass tilts the page.",
    _range(
        "dry",
        "Drying time",
        790,
        180,
        3400,
        "ms",
        "Let old marks fade before the next phrase.",
    ),
    _scale(
        "spread",
        "Absorption",
        "Increase how quickly ink soaks across the strip.",
        0,
        300,
    ),
    _scale(
        "tilt",
        "Page tilt",
        "Shift wet marks sideways in response to low notes.",
        0,
        300,
    ),
    _scale("tip", "Nib size", "Change the width of fresh dabs."),
    _switch("paper", "Light paper", False, "Use dark ink on a bright background."),
)
def ink(f, c):
    n = 96
    j = np.arange(n)
    prev = f.s.get("wet", np.zeros(n))
    # Advect the ink before spreading. Positive convex weights keep it bounded.
    tilt = (f.b - 0.27) * f.dt * 0.68 * c["tilt"]
    v = np.interp(j - tilt, j, prev, left=0, right=0)
    alpha = 0.48 * (1 - exp(-f.dt * c["spread"] * 0.68))
    v += alpha * (np.roll(v, -1) + np.roll(v, 1) - 2 * v)
    v *= exp(-1000 * f.dt / c["dry"])
    flux = f.flux()
    mark = int(np.argmax(0.6 * f.spec + flux))
    strength = (
        0.92 if f.hit else min(0.65, float(flux.max()) * 1.5 + f.level * f.dt * 3)
    )
    dab = bell(j - (4 + 5.8 * mark), 0.021 * c["tip"] * (1 + 0.75 * f.k))
    f.s["wet"] = ink = v + (1 - v) * strength * dab
    density = np.interp(f.x * (n - 1), j, ink)
    shade = 1 - density if c["paper"] else density
    return 0.055 + shade * 1.17, 0.12 + density * 0.9
