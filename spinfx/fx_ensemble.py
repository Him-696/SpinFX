"""SpinFX four-part originals. No I/O, music clock, global animation or random state.

The four slots sample post-mix meters or individual sources. A separate quiet gate limits tails. All shapes are
constructed in logical space. Brightness and palette coordinates are separate
so the designs work on a single white channel too.
"""

from functools import lru_cache
from math import exp, tau, pi
import numpy as np
from fx_original import ramp

EFFECTS = []
_PAINTERS = {}
_DEFAULTS = {}
_METERS = dict(k="kick", b="bass", m="mid", h="high")
_SILENT = (0.,) * 9


@lru_cache(maxsize=256)
def _route(order):
    """Compile a validated assignment without enumerating its combinations.

    Letters retain the old four post-mix readings (including music projected
    into those meters). Digits index the isolated Kick through Loudness levels.
    Only a complete set of legacy meters ever received the shared beat.
    """
    slots = tuple(_METERS[c] if c in _METERS else int(c) - 1 for c in order)
    direct = frozenset(i for i in slots if isinstance(i, int))
    return slots, direct, not direct and len(set(slots)) == 4


def input_mask(o):
    """Request one filter per distinct enabled, audible direct assignment."""
    if o["effect"] not in _PAINTERS or not o["details"]:
        return 0
    _, direct, _ = _route(o["details"]["order"])
    if not direct:
        return 0
    gains = o["gains"] + o["signal_gains"]
    return o["react_bands"] & sum(1 << i for i in direct if gains[i])


def instrument(title, description, roles, control1, control2, matrix=False):
    def add(fn):
        key = "mix_" + fn.__name__
        names = roles.split("|")
        assert len(names) == 4 and key not in _PAINTERS
        EFFECTS.append(
            dict(
                id=key,
                name=title,
                description=description,
                roles=names,
                category="Originals",
                layout="matrix" if matrix else "strip",
            )
        )
        _PAINTERS[key] = (fn, control1, control2, matrix)
        _DEFAULTS[key] = dict(
            shape=control1[1],
            texture=control2[1],
            punch=100,
            relax=95,
            glide=28,
            order="kbmh",
        )
        return fn

    return add


def register_controls(register, number, amount, pick, toggle):
    for effect in EFFECTS:
        key = effect["id"]
        _, one, two, _ = _PAINTERS[key]

        def field(name, spec):
            label, d, lo, hi, hint = spec
            return number(name, label, d, lo, hi, 1, "", hint)

        register(
            key,
            effect["name"],
            field("shape", one),
            field("texture", two),
            amount(
                "punch",
                "Accent strength",
                "Emphasise sudden rises in each band.",
                0,
                180,
            ),
            number(
                "glide",
                "Motion smoothing",
                28,
                0,
                140,
                2,
                " ms",
                "Smooth the movement of the shapes independently of the light response. Zero follows the meters directly.",
            ),
            number(
                "relax",
                "Settle time",
                95,
                35,
                360,
                5,
                " ms",
                "Ease each shape back after a hit.",
            ),
            (
                "kbmh",
                dict(key="order", type="motion_route", label="Movement inputs",
                     help="Assign a source to a movement in Advanced. Auto follows the mix."),
            ),
        )


@lru_cache(maxsize=16)
def _geometry(n, rows, matrix):
    w = n // rows
    i = np.arange(n)
    if w == 1:
        w, rows = n, 1
    u, v = (i % w + 0.5) / w, (i // w + 0.5) / rows
    if matrix and rows == 1:
        # Diagonal, gently folded section through the 2D field for strip previews.
        v = 0.5 + 0.3 * np.sin((u - 0.5) * tau * 1.3)
    x = 2 * u - 1
    y = 2 * v - 1
    radius = np.hypot(x, y)
    theta = np.arctan2(y, x) / tau
    for vec in (u, v, x, y, radius, theta):
        vec.flags.writeable = False
    return u, v, x, y, radius, theta, 1 / w, (1 / rows if rows > 1 else 1 / w)


def clip(z):
    return np.minimum(1.0, np.maximum(z, 0.0))


def wave(z):
    return 0.5 + 0.5 * np.cos(tau * z)


def dist(z):
    return np.abs(z - np.rint(z))


def bell(z, s):
    return np.exp(-0.5 * (z / s) ** 2)


def fill(distance, width, aa):
    return clip(0.5 + (width - np.abs(distance)) / (2 * aa))


def fract(z):
    return z - np.floor(z)


def fold(z):
    return 2 * dist(z / 2)


def pick(z, *values):
    return np.asarray(values)[np.asarray(z, dtype=np.intp) % len(values)]


# These defaults are only read. Each instrument publishes a new array
# when it advances, so avoid constructing throw-away defaults every frame.
_ZERO = np.zeros(4)
_PHASE_WEIGHTS = np.array([0.57, 0.34, 0.40, 0.28])
_READY = np.ones(4, dtype=bool)
_AGE = np.full(4, 30.0)
_COUNT = np.zeros(4, dtype=np.int64)
for _constant in (_ZERO, _PHASE_WEIGHTS, _READY, _AGE, _COUNT):
    _constant.flags.writeable = False


class _Music:
    """A level, a rise and an accumulated displacement per role.

    Velocity comes from changes in sound. A sustained input allows travel to settle. A positive edge pushes first, then yields smoothly to the level.
    """

    def __init__(self, n, rows, matrix, dt, a, p, s, c):
        self.s = s
        self.u, self.v, self.x, self.y, self.r, self.angle, self.dx, self.dy = (
            _geometry(n, rows, matrix)
        )
        self.aa = min(0.16, 0.65 * max(self.dx, self.dy))
        d = self.dt = min(0.20, max(0.00001, dt))
        self.speed = 0.23 + 1.42 * p["speed"]
        self.depth = p["intensity"]
        slots, direct, shared_beat = _route(c["order"])
        if direct:
            levels = p.get("layer_inputs", _SILENT)
            values = np.array([a[i] if isinstance(i, str) else levels[i] for i in slots], float)
        else:
            values = np.array([a[i] for i in slots], float)
        prev = s.get("prev", _ZERO)
        s["prev"] = values
        # Short and slow envelopes make accents visible even when a second
        # instrument sustains. Meter gain and gating were applied upstream.
        fast = s.get("fast", _ZERO)
        fast = s["fast"] = fast + (values - fast) * (
            1
            - np.exp(
                -d
                * self.speed**0.14
                / np.where(values > fast, 0.018, c["relax"] * 0.001)
            )
        )
        slow = s.get("slow", _ZERO)
        slow = s["slow"] = slow + (fast - slow) * (1 - exp(-d / 0.155))
        pos = np.maximum(0, fast - slow)
        self.accent = accent = clip(pos * 2.35)
        aim = clip(
            0.82 * fast + (0.36 + 0.32 * self.depth) * accent * c["punch"] * 0.01
        )
        # Movement glides even on an abrupt step. The light still reacts on
        # the first frame. Speed also acts on looks with no travelling phase.
        last = s.get("motion", _ZERO)
        self.lanes = s["motion"] = last + (aim - last) * (
            1 - exp(-d * 1000 * self.speed**0.5 / max(0.01, c["glide"]))
        )
        self.k, self.b, self.m, self.h = self.lanes
        # Distribute accumulated travel over ~100 ms. Saturated inputs and
        # long time intervals are bounded. No continuous wall-time drift.
        change = np.maximum(values - prev, 0.0)
        impulse = s.get("travel", _ZERO) + np.minimum(change, 0.75) * self.speed
        s["travel"] = impulse * exp(-d / 0.105)
        self.phase = s["phase"] = (
            s.get("phase", _ZERO) + (impulse - s["travel"]) * 0.62
        )
        self.t = float(self.phase @ _PHASE_WEIGHTS)
        self.width = c["shape"]
        self.extra = c["texture"]
        # Strip patterns on panels keep their horizontal character.
        self.line = rows in (1, n)
        self.z = (
            self.u
            if matrix or rows in (1, n)
            else fold(self.u + 0.093 * self.y * (self.m - self.b))
        )
        self.rad = abs(2 * self.z - 1)
        energy = float(values.max())
        self.timeline = None

        # Separate sustained pressure from edges. Every lane has its own
        # retrigger guard, including after a role swap. No global beat clock.
        self.raw = values
        seconds = d * self.speed
        self.delta = seconds
        gate = clip(5.7 * pos + change * 1.4)
        ready = s.get("ready", _READY)
        age = np.minimum(30.0, s.get("age", _AGE) + seconds)
        self.hit = ready & (gate >= 0.44) & (age >= 0.090)
        self.age = s["age"] = np.where(self.hit, 0.0, age)
        self.count = s["count_in"] = (
            s.get("count_in", _COUNT) + self.hit
        )
        s["ready"] = (ready & ~self.hit) | (gate < 0.18)
        # A quiet source must release even if a painter retains a long trail.
        # A genuine peak may propagate after its attack rather than blinking
        # on every coincident high note.
        self.gate = s["quiet"] = max(
            min(1.0, energy * 20.0), s.get("quiet", 0.0) * exp(-d / 0.073)
        )
        # Brightness on a per-painter basis. The accent combines positive
        # band edges and the beat reconstructed from the selected bands.
        self.strike = min(
            1.0,
            c["punch"]
            * 0.01
            * (
                0.84 * (a["beat"] if shared_beat else 0.0)
                + 0.51 * float(self.accent.max())
            ),
        )

    def dynamics(self, lead, decay, cut=0.0, curve=1.0):
        """A painter chooses its own lead signal and release, in seconds."""
        level = min(1.0, 0.24 + 0.84 * float(lead) + 0.09 * float(self.raw.max()))
        self.gain = self.gate * max(
            level, self.s.get("exposure", 0.0) * exp(-self.dt / decay)
        )
        self.s["exposure"] = self.gain
        self.cut, self.curve = cut, curve

    def trail(self, value, tau_s, key="trace"):
        """Persist a spatial exposure, never a reference to a mutable frame."""
        self.s[key] = np.maximum(value, self.s.get(key, 0.0) * exp(-self.delta / tau_s))
        return self.s[key]

    def history(self, seconds, lane=None):
        """Write once per frame, then allow any number of independent taps.

        Mirrored storage gives contiguous per-band views across wraparound.
        Retain the initial zero at t=0. Decimate excessively small steps
        (slow time modulation) to cover at least five seconds in 640 samples.
        """
        if self.timeline is None:
            s = self.s
            cap = 640
            if "hist" not in s:
                s["hist"] = np.zeros((4, 2 * cap))
                s["time"] = np.zeros(2 * cap)
                s.update(clock=0.0, at=0, count=1, anchor=0.0)
            t = s["clock"] = s["clock"] + self.dt
            times, values = s["time"], s["hist"]
            i = s["at"]
            if s["count"] == 1 or times[i] - s["anchor"] >= 1 / 120 - 1e-9:
                s["anchor"] = times[i]
                i = s["at"] = (i + 1) % cap
                s["count"] = min(cap, s["count"] + 1)
            times[i] = times[i + cap] = t
            values[:, i] = values[:, i + cap] = self.lanes
            end = i + cap + 1
            sl = slice(end - s["count"], end)
            self.timeline = t, times[sl], values[:, sl]
        t, when, data = self.timeline
        pos = t - seconds / max(0.45, self.speed)
        if lane is not None:
            return np.interp(pos, when, data[lane], left=0)
        return tuple(np.interp(pos, when, channel, left=0) for channel in data)


def render(key, n, rows, t, dt, a, p, state):
    if n < 1 or rows < 1 or n % rows:
        raise ValueError("Expected complete LED rows")
    paint, _, _, matrix = _PAINTERS[key]
    c = p.get("details") or _DEFAULTS[key]
    ident = (key, n, rows, c["order"])
    if state.get("shape") != ident:
        state.clear()
        state.update(shape=ident, music={})
    f = _Music(n, rows, matrix, dt, a, p, state["music"], c)
    light, colour = paint(f)
    # Soft shoulder avoids losing outlines when several bands peak together.
    lum = clip((light - f.cut) / (1.0 - f.cut))
    if f.curve != 1.0:
        lum = lum**f.curve
    lum = lum * (1.32 - 0.32 * lum)
    palette = p.get("ramp")
    rgb = ramp(p["palette"] if palette is None else palette, colour)
    gain = f.gain * (0.70 + 0.46 * f.depth)
    return clip(rgb * (lum * gain)[:, None])


@instrument(
    "Aftershock",
    "Each kick sends a separate wave out from the centre. Bass fills its wake, mids shape the echoes and treble throws sparks.",
    "Fault opening|Inner pressure|Echo spacing|Sparks",
    ("Aftershocks", 4, 1, 9, "Count secondary waves behind each edge."),
    ("Spread", 65, 20, 100, "Set how far the fault can split."),
)
def aftershock(f):
    # The fault propagates at finite speed. Sample the kick *at launch* so
    # a second kick can leave two independent wavefronts on the same strip.
    f.dynamics(f.k + 0.22 * f.b, 0.26, 0.055, 1.06)
    r = f.rad
    scale = 0.33 + 0.0067 * f.extra
    age = r * 0.395 / scale
    k, b, m, h = f.history(age)
    prior = f.history(age + 0.054, 0)
    front = clip((k - prior) * 2.25)
    rings = wave(r * (f.width + f.m * 3.0) - f.phase[0]) ** 3
    furnace = bell(r, 0.06 + 0.24 * f.k + 0.22 * f.b)
    dust = wave(r * 35 + f.phase[3]) ** 8
    glow = front * (0.85 - 0.28 * r) + b * (0.33 + 0.43 * rings) + 0.28 * m * rings
    reach = fill(r, scale, 0.08)
    return (
        0.7 * furnace * (0.12 + f.k + f.b + 0.71 * f.strike)
        + glow * reach
        + 0.93 * dust * (0.5 * f.h + 0.5 * h)
        + 0.23 * f.m * rings,
        0.04 + 0.48 * r + 0.64 * front + 0.42 * dust * f.h + 0.22 * furnace,
    )


@instrument(
    "Slipstream",
    "Four comets accelerate on separate bands. Two run each way and coast after the note ends.",
    "Inside runner|Long tail|Counterflow|Fast tip",
    ("Reach", 81, 30, 100, "How far the four heads can run."),
    ("Wake", 18, 5, 48, "Set the length of each wake."),
)
def slipstream(f):
    # Four moving comets coast after a note. A change of velocity bends
    # their paths instead of pegging every head to a meter.
    f.dynamics(max(f.b, f.h), 0.22, 0.035, 0.84)
    speed = (
        f.s.get("coast", np.zeros(4)) * exp(-f.delta / 0.17) + f.accent * f.delta * 8.4
    )
    f.s["coast"] = speed
    f.s["race"] = race = fract(
        f.s.get("race", np.array([0.08, 0.59, 0.70, 0.27])) + speed * f.delta * 1.9
    )
    u = f.z
    glow = 0 * u
    pigment = 0 * u
    for j, lane in enumerate(f.lanes):
        x = u if j < 2 else 1 - u
        head = 0.5 + (race[j] - 0.5) * f.width * 0.01 + 0.19 * lane
        d = fract(head - x + 0.12) - 0.12
        width = 0.013 + 0.032 * lane + f.dx
        tail = clip(1 - d / (f.extra * 0.012 * (1.65 if j == 1 else 1))) ** 2 * clip(
            0.5 + d / (2 * width)
        )
        light = (0.23 + 0.90 * lane) * np.maximum(bell(d, width), tail * 0.83)
        glow += light
        pigment += light * (0.02 + 0.30 * j + 0.25 * bell(d, width))
    return glow, pigment / (glow + 0.002)


@instrument(
    "Keyhole",
    "Two bright shutters squeeze a moving pool of colour. High notes cut little windows through the shutters.",
    "Aperture|Centre offset|Inner bands|Pinholes",
    ("Iris size", 64, 20, 98, "Set the opening at full kick."),
    ("Windows", 12, 4, 26, "Choose how many small windows line the shutters."),
)
def keyhole(f):
    f.dynamics(f.m + 0.35 * f.h, 0.13, 0.055)
    x = f.z - (0.75 - 0.49 * f.b)
    w = 0.028 + 0.005 * f.width * f.k
    iris = fill(x, w, 0.012 + f.dx)
    inside = fract(0.5 + x / (w + 0.02) * (0.70 + 2.28 * f.m))
    # Two different blades. Narrow pinholes only appear in the opaque area.
    pins = fill(dist(f.z * f.extra), 0.04 + 0.13 * f.h, 0.044)
    halo = bell(abs(x) - w, 0.016 + f.dx)
    return (
        iris * (0.56 + 0.44 * inside)
        + halo * 0.64
        + (1 - iris) * (0.036 + 0.77 * f.h * pins),
        0.01
        + 0.94 * (x > 0) * (1 - iris)
        + iris * (0.32 + 0.37 * inside)
        + 0.56 * halo,
    )


@instrument(
    "Carbon Copy",
    "A broad brush prints on the left. Smaller copies follow, each one a little further behind the beat.",
    "Live stroke|Ink weight|Copy reach|Registration marks",
    ("Copy delay", 280, 70, 780, "Delay in milliseconds at normal speed."),
    ("Copies", 3, 1, 6, "Print extra impressions on the second side."),
)
def carbon(f):
    f.dynamics(f.h + 0.65 * f.k, 0.14, 0.06, 0.91)
    # The left stroke has discrete, progressively smaller impressions.
    x = f.z
    copies = f.extra
    q = clip((x - 0.42) / 0.58) * copies
    column = np.floor(q)
    age = (1 + column) * f.width * 0.001
    a, b, m, h = f.history(age)
    left = x < 0.42
    u = np.where(left, x / 0.42, fract(q))
    pos = np.where(left, 0.10 + 0.72 * f.k, 0.10 + (0.28 + 0.51 * f.m) * a)
    w = np.where(left, 0.07 + 0.20 * f.b, 0.043 + 0.17 * b)
    ink = fill(u - pos, w, 0.025 + f.dx) * np.where(
        left, 0.82, 0.33 + 0.48 * m + 0.23 * f.m
    )
    register = bell(dist(u * 3), 0.066) * np.where(left, f.h, 0.35 * h + 0.65 * f.h)
    return (
        ink * (0.66 + 0.50 * f.strike)
        + 0.76 * register
        + 0.33 * bell(u - pos, 0.035)
        + 0.32 * f.strike * fill(u - 0.5, 0.43, 0.02),
        np.where(left, 0.03 + 0.19 * u, 0.95 - 0.39 * q / copies) + 0.21 * register,
    )


@instrument(
    "Interlock",
    "Two sets of teeth zip together in sequence. Mids move the closing point and treble lights the seam.",
    "Upper teeth|Lower teeth|Tooth spacing|Contact light",
    ("Teeth", 7, 2, 17, "Choose the number of interlocking pairs."),
    ("Bite", 80, 25, 125, "Set how far the teeth can reach."),
)
def interlock(f):
    f.dynamics(f.k * 0.46 + f.b * 0.46 + f.h * 0.34, 0.10, 0.11)
    x = f.z * f.width
    tooth = np.floor(x)
    s = fract(x)
    # A staggered zip. The two edges cannot close all at once.
    a, b, m, h = f.history(0.22 * tooth / f.width)
    cursor = 0.05 + 0.86 * f.m
    shove = 0.23 * np.tanh(11 * (cursor - f.z))
    left = clip(0.16 + shove + (0.42 * a + 0.33 * f.k) * 0.01 * f.extra)
    right = clip(0.16 + shove + (0.42 * b + 0.33 * f.b) * 0.01 * f.extra)
    l = fill(s, left, 0.047)
    r = fill(1 - s, right, 0.047)
    spark = bell(s - left, 0.07) + bell(1 - s - right, 0.07)
    return (
        0.76 * l
        + 0.44 * r
        + 0.55 * (f.h + h * 0.4) * spark
        + 0.24 * bell(f.z - cursor, 0.06),
        0.06 + 0.80 * r - 0.45 * l * r + 0.3 * spark * f.h,
    )


@instrument(
    "Breakwater",
    "Low notes build a sea wall. The midrange rolls up against it and treble throws spray over the crest.",
    "Breaker height|Wall position|Swell|Spray",
    ("Swells", 5, 1, 12, "Set the number of waves before the wall."),
    ("Foam reach", 64, 18, 100, "Set the distance the spray reaches beyond the wall."),
)
def breakwater(f):
    f.dynamics(f.b + 0.52 * f.m, 0.38, 0.05, 0.96)
    wall = 0.28 + 0.52 * f.b
    d = f.z - wall
    tide = f.history(0.33 * f.z, 2)
    line = wave(f.width * d - f.phase[2] * 0.8 + 0.34 * f.m)
    breaker = bell(d, 0.034 + 0.12 * f.k)
    water = clip(0.5 - 33 * d) * (0.14 + 0.54 * (0.2 + line) * (0.7 * tide + 0.3 * f.m))
    # Ballistic foam starts at the wall then falls back on the sea side.
    speed = clip(f.age[0] / 0.48)
    reach = f.extra * 0.005 * (4 * speed * (1 - speed))
    drops = wave(f.z * 27 - 0.42 * f.phase[3]) ** 4
    foam = bell(d - 0.53 * reach, 0.038 + reach * 0.43) * drops
    return (
        water
        + breaker * (0.42 + 0.71 * f.k)
        + foam * (0.27 + 0.82 * f.h)
        + 0.42 * f.h * drops * clip(d * 7),
        0.03 + 0.31 * line + 0.37 * clip(f.z / wall) + 0.46 * breaker + 0.66 * foam,
    )


@instrument(
    "Tug of War",
    "Bass and kick pull left. Mids and treble pull right. A weighted knot swings past the balance point and springs back.",
    "Left pull|Left grips|Right pull|Right grips",
    ("Tension", 80, 24, 110, "How far the knot can move."),
    ("Grips", 9, 3, 20, "Set the grip count on both sides."),
)
def tug(f):
    f.dynamics(max(f.b, f.m), 0.23, 0.09)
    pos, v = f.s.get("rope", (0.5, 0.0))
    force = 0.92 * (f.m - f.k) + 0.52 * (f.h - f.b)
    target = 0.5 + 0.00275 * f.width * force
    for _ in range(steps := 1 + int(105 * f.delta)):
        dt = f.delta / steps
        v = (v + (target - pos) * dt * 500) * exp(-dt * 28)
        pos = min(0.94, max(0.06, pos + v * dt))
    f.s["rope"] = pos, v
    d = f.z - pos
    tension = np.where(d < 0, f.k, f.m)
    hands = np.where(d < 0, f.b, f.h)
    rope = fill(abs(d), 0.13 + 0.36 * tension, 0.022)
    teeth = fill(dist(f.extra * d + 0.35 * hands), 0.06 + 0.19 * hands, 0.05)
    knot = bell(d, 0.027 + 0.028 * (f.b + f.h))
    return 0.92 * knot + rope * (
        0.16 + 0.31 * tension + teeth * (0.21 + 0.50 * hands)
    ), 0.02 + 0.93 * clip(0.5 + 80 * d) + 0.48 * knot * np.sign(-d)


@instrument(
    "Velodrome",
    "Split lanes bend back on themselves. The fastest rising band takes the lead at the turning point.",
    "First bend|Chaser|Return lane|Passing lights",
    ("Track bends", 3, 1, 7, "Fold the course into tighter turns."),
    ("Runner size", 24, 9, 56, "Broaden each rider and its halo."),
)
def velodrome(f):
    f.dynamics(0.56 * f.k + 0.53 * f.m + 0.3 * f.h, 0.21, 0.035, 0.86)
    # A race follows a bent course. The return pass runs against the lead.
    z = f.z
    lanes = fold(f.width * z)
    sprint = fract(f.phase[0] * 0.65 + 0.23 * f.k)
    chase = fract(0.5 + f.phase[1] * 0.39 + 0.18 * f.b)
    a = bell(dist(lanes - sprint), 0.0028 * f.extra + 0.018)
    b = bell(dist(lanes - chase), 0.0037 * f.extra)
    near = clip(0.5 + 0.5 * np.cos(tau * (z - 0.45 * f.m)))
    overtake = f.trail(a * b, 0.14)
    lap = bell(lanes - 0.085 - 0.82 * f.m, 0.062)
    stripe = fill(dist(z * f.width * 5), 0.06 + 0.16 * f.h, 0.06)
    return (
        a * (0.23 + 0.78 * near)
        + b * (0.87 - 0.65 * near)
        + 0.46 * lap
        + 0.48 * overtake
        + 0.61 * stripe * f.h,
        0.08 + 0.70 * b + 0.29 * overtake + 0.20 * lap + 0.16 * f.h,
    )


@instrument(
    "Seismograph",
    "Each sound writes its own trace. The brightest colour shows which band dominated at that instant.",
    "Deep trace|Low trace|Vocal trace|Fine trace",
    (
        "History",
        1200,
        260,
        2000,
        "Milliseconds of history across the strip at normal speed.",
    ),
    ("Paper folds", 2, 1, 6, "Fold the trace into repeated sections."),
)
def seismo(f):
    f.dynamics(0.57 * f.h + 0.32 * f.m, 0.22, 0.043, 0.94)
    z = fold(f.z * f.extra)
    age = z * f.width * 0.001
    data = np.stack(f.history(age))
    delayed = np.stack(f.history(age + 0.044))
    # Each new attack cuts a bright, narrow tick into a dimmer recording.
    delta = clip((data - delayed) * 2.0)
    strength = (
        delta
        * (
            0.4
            + 0.6
            * wave(np.array([2, 4, 6, 9])[:, None] * z + np.arange(4)[:, None] * 0.25)
        )
    ).max(axis=0)
    level = (data**2).mean(axis=0)
    x = (delta + 0.14 * data) ** 2
    col = (x[1] * 0.33 + x[2] * 0.66 + x[3]) / (0.002 + x.sum(axis=0))
    stylus = bell(z, 0.046 + 0.08 * f.h)
    # A raised pen and the four ticks are live; the oscillogram is history.
    # Each microphone band also moves its own head before paper advances.
    nib = f.lanes[np.minimum(3, (z * 4).astype(int))]
    ticks = fill(dist(z * 4 - 0.2), 0.30 * nib, 0.067)
    carriage = bell(z - 0.15 - 0.69 * f.strike, 0.051)
    return (0.125 + 0.38 * level + 0.61 * strength) * (
        1 - 0.38 * z
    ) + 0.55 * stylus + 0.44 * carriage + 0.42 * ticks * nib, col * (
        1 - 0.48 * f.strike
    ) + 0.25 * stylus + 0.60 * carriage + 0.35 * ticks


@instrument(
    "Recoil",
    "Two spring-loaded pistons fire inwards, overshoot and settle. The two halves can bounce out of phase.",
    "Left spring|Right spring|Sleeve length|Contact rings",
    ("Stiffness", 17, 7, 32, "How quickly the springs respond."),
    ("Damping", 56, 23, 100, "Turn up to stop bouncing sooner."),
)
def recoil(f):
    # Damped, opposed plungers. The piston position retains momentum
    # while the transient immediately lights the corresponding contacts.
    f.dynamics(0.85 * f.k + 0.29 * f.b, 0.17, 0.046)
    x, v = f.s.get("springs", (np.zeros(2), np.zeros(2)))
    target = f.lanes[:2]
    steps = 1 + int(140 * f.delta)
    for _ in range(steps):
        dt = f.delta / steps
        v = (v + dt * f.width**2 * (target - x)) * exp(
            -2 * f.width * f.extra * 0.01 * dt
        )
        x = clip(x + dt * v)
    f.s["springs"] = x, v
    d = 1 - f.rad - np.where(f.z < 0.5, x[0], x[1]) * 0.91
    sleeve = fill(d + 0.15, 0.07 + 0.30 * f.m, 0.044)
    rings = wave(5 * d + f.h * 0.42) ** 2 * f.h
    # Dyed cylinders and a bright cap. A short pulse travels through
    # the installed sleeve and dies out long before the next impact.
    cap = bell(d, 0.058 + f.dx)
    contact = clip(0.5 + 9 * (f.strike - 0.82 + f.rad * 0.57))
    return (
        0.72 * cap
        + sleeve * (0.16 + 0.52 * rings + 0.52 * contact)
        + 0.32 * bell(d + 0.21 + 0.28 * f.h, 0.06) * f.h
        + 0.26 * bell(d + 0.32, 0.17),
        0.04
        + 0.73 * (f.z > 0.5)
        + 0.27 * cap
        + 0.13 * rings
        + (0.5 - (f.z > 0.5)) * 0.92 * contact,
    )


@instrument(
    "Punch Tape",
    "Four bands punch a running sequence of slots. A sharp rise stamps a second mark beside its slot.",
    "First hole|Second hole|Third hole|Fourth hole",
    ("Frames", 7, 2, 15, "How many recorded groups fit on the strip."),
    ("Step time", 125, 45, 220, "Milliseconds between groups at normal speed."),
)
def tape(f):
    f.dynamics(max(f.h, f.k), 0.086, 0.073)
    # The tape advances one group at a time. Each recorded packet holds
    # the four samples taken on its own edge; live contacts are at the left.
    tick = f.extra * 0.001
    clock = f.s["paper"] = f.s.get("paper", 0.0) + f.delta
    phase = fract(clock / tick)
    position = f.z * f.width * 4
    slot = np.floor(position)
    band = slot.astype(int) % 4
    group = slot // 4
    old = np.stack(f.history((group + phase) * tick))
    sample = old[band, np.arange(len(band))]
    value = np.where(group == 0, f.lanes[band], sample)
    hit = f.accent[band]
    d = fract(position) - 0.5
    hole = fill(d, 0.045 + 0.36 * value, 0.079)
    stamp = bell(abs(d) - 0.39, 0.07 + 0.17 * f.dx) * hit
    return (
        hole * (0.11 + 0.9 * value)
        + 0.88 * stamp
        + 0.15 * (group == 0)
        + 0.48 * f.strike * fill(d, 0.26, 0.075),
        0.02 + 0.29 * band + 0.18 * hit + 0.26 * f.strike,
    )


@instrument(
    "Braided River",
    "Two flowing streams weave past one another. Mids bend the channels and treble outlines the crossings.",
    "Near stream|Far stream|Channel bend|Crossing foam",
    ("Bends", 4, 1, 10, "Set the number of meanders."),
    ("Ripples", 9, 3, 18, "Define fine ripples carried by both currents."),
)
def braid(f):
    f.dynamics(0.77 * f.b + 0.36 * f.m, 0.42, 0.018, 0.81)
    z = f.z
    left = f.history(z * 0.68, 0)
    right = f.history((1 - z) * 0.55, 1)
    bend = 0.22 * f.m * np.sin(tau * z * f.width)
    a = wave(z * 1.7 + bend - 0.47 * f.phase[0] - 0.28 * f.k + 0.25 * left)
    b = wave(z * 2.3 - bend + 0.48 * f.phase[1] + 0.31 * f.b - 0.32 * right)
    foam = wave(f.extra * z + 0.39 * f.phase[3]) ** 2
    one = a * (0.19 + 0.69 * left + 0.26 * f.k)
    two = b * (0.22 + 0.64 * right + 0.27 * f.b)
    seam = np.sqrt(a * b) * f.h
    return (
        one + two + 0.62 * seam * foam,
        (0.04 * one + 0.96 * two) / (0.04 + one + two) + 0.40 * seam * foam,
    )


@instrument(
    "Equal Shares",
    "Four pools compete for the same strip. A louder band takes territory from the others without changing their order.",
    "First pool|Second pool|Third pool|Fourth pool",
    (
        "Elasticity",
        16,
        5,
        32,
        "Higher settings give more territory to the loudest pool.",
    ),
    ("Border", 24, 6, 66, "Adjust the softness of the four edges."),
)
def shares(f):
    # Four territories, a moving boundary and a brief white border on a takeover.
    f.dynamics(0.8 * f.b + 0.20 * f.h, 0.26, 0.034)
    mass = (f.lanes + 0.018) ** (f.width * 0.1) + 0.039
    bounds = np.r_[0.0, np.cumsum(mass) / mass.sum()]
    u = f.z
    previous = f.s.get("borders", bounds)
    f.s["borders"] = bounds
    v = 0 * u
    pigment = 0 * u
    for i, level in enumerate(f.lanes):
        a, b = bounds[i : i + 2]
        p = (u - a) / (b - a)
        island = fill(p - 0.5, 0.479, f.extra * 0.0014)
        displacement = min(0.95, abs(b - previous[i + 1]) * 11)
        edge = bell(p - 0.96, 0.04 + f.extra * 0.0012)
        v += (
            island * (0.12 + 0.80 * level + 0.18 * f.accent[i])
            + 0.75 * edge * displacement
        )
        pigment += island * (0.02 + i * 0.32) + 0.63 * edge * displacement
    return v, pigment


@instrument(
    "Match Cut",
    "Each impact exposes a short slice of the previous sound against the current one. Their differences burn bright.",
    "Splice position|Cut angle|Ghost exposure|Edge burn",
    ("Look back", 380, 70, 1000, "Milliseconds to look back at normal speed."),
    ("Slices", 3, 1, 10, "Divide the edit into repeated cuts."),
)
def splice(f):
    f.dynamics(0.82 * f.k + 0.23 * f.h, 0.071, 0.08)
    # Store the exposed side on attack rather than alternating every frame.
    switch = f.count[0] % 2
    z = f.z if switch else 1 - f.z
    u = fract(z * f.extra)
    old = f.history(f.width * 0.001 * (0.43 + 0.57 * z))
    offset = (z - 0.5) * (0.94 * f.b - 0.47)
    cut = clip(0.06 + 0.78 * f.k + offset)
    matte = clip(0.5 + (cut - u) / 0.038)
    negative = abs(old[1] - f.b) + abs(old[2] - f.m)
    exposed = 0.09 + 0.86 * clip(negative + 0.4 * f.m)
    edge = bell(u - cut, 0.026 + 0.142 * f.h)
    return (
        matte * (0.23 + 0.55 * f.b + 0.15 * f.k)
        + (1 - matte) * exposed
        + 0.70 * edge * f.h,
        0.035 + 0.92 * matte + 0.46 * edge - 0.32 * old[2] * matte,
    )


@instrument(
    "Fireflies",
    "Four families of lights wake independently. The tips spread into little halos as a note hangs in the air.",
    "Wide halos|Second cluster|Drifting lights|Needle sparks",
    ("Swarm size", 17, 6, 28, "Set the number of lights."),
    ("Softness", 32, 8, 72, "Widen the glow around each point."),
)
def fireflies(f):
    # Each rise seeds a reproducible new generation. Older lights live at
    # their original pixels until their stored phosphor decays.
    f.dynamics(0.85 * f.h + 0.21 * f.m, 0.25, 0.022, 0.80)
    n = f.width
    cells = f.z * n
    i = np.floor(cells).astype(int)
    family = (i * 3 + i // 5) % 4
    present = f.lanes[family]
    age = f.age[family]
    seed = f.count[family]
    code = fract((i + 3) * 0.61803399 + seed * 0.381 * (1 + (i * 7) % 13))
    delay = code * 0.14
    drift = (
        0.21 * np.sin(3.7 * i + age * 3.8) * np.minimum(1, np.maximum(0, 1.4 - age) * 2)
    )
    x = fract(cells) - 0.21 - 0.57 * code - drift
    rel = age - delay
    glow = clip(1 - np.abs(rel - 0.04) / (0.16 + 0.24 * code))
    grain = clip(0.07 + 1.68 * present - code * 0.92)
    kernel = 0.036 + 0.003 * f.extra * (0.39 + 0.69 * glow) + 0.12 * n * f.dx
    v = (
        grain * bell(x, kernel) * (0.64 + 0.62 * glow)
        + 0.48 * bell(x, kernel * 1.97) * present**2
    )
    light = f.trail(v, 0.13)
    return light, 0.01 + 0.26 * family + 0.18 * code + 0.17 * glow


@instrument(
    "Turnstile",
    "Rows of slats swivel open. Each slat has a bright leading edge and a darker face that catches a different band.",
    "Opening angle|Hinge bias|Alternating faces|Leading edge",
    ("Slats", 8, 3, 24, "Choose the number of shutters."),
    ("Perspective", 76, 15, 125, "Change how far the hinges tip sideways."),
)
def turnstile(f):
    f.dynamics(0.41 * f.k + 0.68 * f.m, 0.21, 0.10)
    z = f.z * f.width
    index = np.floor(z)
    alt = index % 2
    u = fract(z)
    a, b, m, h = f.history(index / f.width * 0.43)
    # Cascade the delayed openings, keeping the two live sides independent.
    door = clip((1 - alt) * (0.63 * a + 0.43 * f.k) + alt * (0.63 * m + 0.43 * f.m))
    x = np.where(alt > 0, 1 - u, u)
    opening = 0.06 + 0.8 * door + (0.5 - f.b) * 0.003 * f.extra
    face = fill(x, opening, 0.045)
    spec = bell(x - opening, 0.046 + 0.095 * f.h)
    shadow = clip(0.5 + (door - 0.5) * x)
    return (
        face * (0.20 + 0.69 * shadow) + spec * (0.28 + 0.86 * f.h),
        0.04 + 0.78 * alt + (0.48 - 0.75 * alt) * shadow + 0.44 * spec,
    )


@instrument(
    "Magnetic Field",
    "Four poles slide along the strip. Their fields merge into bright islands with dark lines between them.",
    "Left pole|Inner left|Inner right|Right pole",
    ("Field radius", 54, 15, 100, "Extend the magnetic influence of each pole."),
    ("Threshold", 62, 18, 110, "Change how easily neighbouring islands meet."),
)
def magnets(f):
    f.dynamics(max(f.m, f.b), 0.27, 0.063, 0.84)
    # Opposite charges cancel. Equal charges merge, retaining a dark seam
    # where the field reverses. Poles may actually cross the neighbours.
    z = f.z
    field = 0 * z
    flux = 0 * z
    for i, v in enumerate(f.lanes):
        sign = 1 if i % 2 == 0 else -1
        x = (i + 0.5) / 4 + sign * (v - 0.33) * 0.205
        size = (0.033 + 0.00165 * f.width) * (0.62 + 0.59 * v)
        q = (0.37 + v) / (1 + ((z - x) / size) ** 2)
        field += sign * q
        flux += q
    contour = abs(field)
    rim = bell(contour - 0.007 * f.extra, 0.087)
    light = clip((contour - 0.0024 * f.extra) * 1.4)
    return (
        0.72 * light + 0.60 * rim + 0.25 * flux * clip(contour * 8),
        0.5 + 0.45 * np.tanh(4.1 * field) + 0.24 * rim,
    )


@instrument(
    "Diffraction",
    "Coarse and fine stripes overlap to make wide travelling bands. Changing their spacing makes the pattern reverse.",
    "Coarse spacing|Fine spacing|Phase offset|Fringe sharpness",
    ("Lines", 10, 3, 22, "Set the density of the fine stripes."),
    ("Detune", 32, 6, 90, "Offset the two sets of lines."),
)
def diffraction(f):
    f.dynamics(f.h + 0.34 * f.b, 0.094, 0.085, 1.11)
    x = f.z - 0.5
    p = f.width * x
    detune = x * (0.044 * f.extra + 0.97 * f.k - 1.95 * f.b)
    a = wave(p + f.k * 0.8 - 0.43 * f.m)
    b = wave(p + detune + 0.31 * f.m - 0.25 * f.b)
    fade = wave(detune + f.k * 0.8 - 0.74 * f.m + 0.25 * f.b)
    moire = abs(a - b)
    fringe = moire ** (0.55 + 1.84 * f.h)
    return (
        0.17 * a + 0.82 * fringe + 0.36 * fade * f.h,
        0.04 + 0.8 * fade + 0.12 * fringe,
    )


@instrument(
    "Orrery",
    "A large sun moves between two smaller moons. A fourth band adds bright rims where their shadows cross.",
    "Sun radius|Orbit centre|Moon separation|Silver rim",
    ("Orbit size", 66, 20, 110, "Scale the distance between the moons."),
    ("Moon size", 37, 12, 75, "Grow the two dark bodies."),
)
def orrery(f):
    f.dynamics(f.b + 0.51 * f.h, 0.24, 0.086)
    # A continuous backlight is occulted by solid bodies. Opposed phases
    # keep both shadows moving even when the sun briefly holds still.
    z = f.z
    c = 0.22 + 0.56 * f.b
    x = z - c
    size = 0.19 + 0.31 * f.k
    sun = fill(x, size, 0.041 + f.dx)
    orbit = 0.045 + 0.0039 * f.width * (0.35 + f.m)
    a = x - orbit * np.cos(3.62 * f.phase[2] + 2.51 * f.m)
    b = x + orbit * np.sin(f.phase[1] * 2.25 + 1.6 * f.h)
    edge = np.minimum(abs(a) - 0.0023 * f.extra, abs(b) - 0.0015 * f.extra)
    rim = bell(edge, 0.012 + f.dx + 0.037 * f.h)
    light = sun * clip(0.5 + edge * 37)
    return (
        light * (0.56 + 0.42 * bell(x, size * 0.74)) + 0.95 * rim * (0.26 + 0.82 * f.h),
        0.02 + 0.87 * sun - 0.28 * clip(x / size + 0.5) + 0.34 * rim,
    )


@instrument(
    "Shatterline",
    "Each kick breaks the beam in a new place. Bass separates the pieces, mids tilt them and treble lights the cracks.",
    "Break point|Separation|Fragment sizes|Fracture light",
    ("Shards", 7, 3, 20, "Set the number of fragments."),
    ("Gap size", 39, 10, 75, "Open larger gaps between fragments."),
)
def shards(f):
    f.dynamics(0.72 * f.k + 0.62 * f.h, 0.103, 0.035)
    # The fracture pattern is held until the next hit. Each piece responds
    # to a different distance from the crack, then falls back into place.
    count = f.width
    i = np.arange(count + 1)
    seed = f.count[0] % 113
    bounds = (
        i + 0.28 * np.sin(i * 5.3 + seed * 2.5) * np.sin(np.pi * i / count)
    ) / count
    j = np.clip(np.searchsorted(bounds, f.z) - 1, 0, count - 1)
    left, right = bounds[j], bounds[j + 1]
    p = (f.z - left) / (right - left)
    origin = 0.055 + 0.89 * f.k
    distance = abs(0.5 * (left + right) - origin)
    burst = clip(1 - f.age[0] * 2.1 - distance * 0.85)
    gap = clip(0.012 * f.extra * (0.05 + 0.41 * f.b + 0.45 * burst))
    slant = 0.17 * np.sin(j * 5.7 + seed) * (0.1 + f.m)
    q = p - 0.5 + slant
    width = clip(0.48 - gap * 0.54 + 0.11 * f.m * np.cos(j * 4))
    shard = fill(q, width, 0.053)
    edge = bell(abs(q) - width, 0.075)
    flare = bell(f.z - origin, 0.061)
    return (
        shard * (0.13 + 0.56 * burst + 0.34 * f.b + 0.11 * np.cos(j))
        + 0.88 * edge * f.h
        + 0.57 * flare,
        fract(0.03 + 0.618 * j + seed * 0.17) * 0.78 + 0.18 * flare + 0.26 * edge,
    )


@instrument(
    "Pressure Lock",
    "Four chambers share a glowing reservoir. A full chamber spills its light over the valve into the next.",
    "Chamber one|Chamber two|Chamber three|Chamber four",
    ("Valve level", 67, 27, 91, "How far a chamber fills before it spills."),
    ("Transfer", 83, 16, 130, "Control the spill into the next chamber."),
)
def locks(f):
    # Leaky compartments pass only their overflow to the next chamber.
    f.dynamics(f.m + 0.22 * f.k, 0.13, 0.054)
    q = f.z * 4
    j = np.floor(q).astype(int)
    v = f.s.get("levels", np.zeros(4))
    v = (
        v * exp(-f.delta / 0.32)
        + f.lanes * (1 - exp(-f.delta / 0.32))
        + 0.22 * f.accent * (1 - exp(-f.delta / 0.068))
    )
    rate = 1 - exp(-f.delta * 0.19 * f.extra)
    spill = clip(v - 0.01 * f.width) * rate
    v = f.s["levels"] = clip(v - spill + np.roll(spill, 1) * 0.88)
    x = np.where(j % 2, 1 - fract(q), fract(q))
    body = 0.05 + 0.72 * v[j] + 0.22 * f.lanes[j]
    gate = fill(x, body, 0.022)
    valve = bell(x - body, 0.043)
    incoming = clip(np.roll(spill, 1) * 14)[j]
    return (
        gate * (0.10 + 0.44 * f.lanes[j] + 0.49 * f.strike)
        + 0.88 * valve
        + 0.60 * incoming * bell(x, 0.28),
        0.15 + 0.41 * body + 0.49 * valve + 0.34 * incoming - 0.35 * x,
    )


@instrument(
    "Accordion",
    "The ends of a concertina move independently. The compressed pleats brighten, with treble running along each ridge.",
    "Left extension|Right extension|Fold depth|Ridge light",
    ("Pleats", 9, 3, 18, "Choose how many folds meet in the middle."),
    ("Compression", 74, 24, 102, "Set the maximum inward travel."),
)
def accordion(f):
    f.dynamics(0.61 * f.b + 0.62 * f.h, 0.18, 0.13)
    # The fold near a driven end moves first. Time-delayed neighbours
    # compress unevenly instead of rescaling one repeated pattern.
    l = 0.00365 * f.extra * (1 - f.k)
    r = 1 - 0.00365 * f.extra * (1 - f.b)
    z = (f.z - l) / (r - l)
    inside = fill(z - 0.5, 0.5, 0.018)
    pressure = f.history(clip(z) * 0.27, 0) - f.history(clip(1 - z) * 0.27, 1)
    crease = fold(z * f.width * 2 + 0.4 * f.m + 0.34 * pressure)
    pleat = crease ** (0.72 + 1.8 * f.m)
    ends = bell(abs(z - 0.5) - 0.5, 0.034)
    return (
        inside * (0.11 + 0.69 * pleat + 0.61 * f.h * crease**6) + 0.76 * ends,
        0.05 + 0.54 * pleat + 0.29 * clip(z) + 0.38 * ends,
    )


@instrument(
    "Lighthouse",
    "A narrow beam sweeps according to the last few hits. Bass thickens its core while treble lights up distant buoys.",
    "Beam sweep|Beam width|Return glow|Buoys",
    ("Buoy count", 7, 3, 17, "Set the spacing of the guides."),
    ("Afterglow", 64, 10, 100, "Extend the reflected beam."),
)
def lighthouse(f):
    f.dynamics(max(f.m, f.h), 0.33, 0.025, 0.83)
    x = f.z
    # A one-way beam leaves a decaying spatial trace rather than a second
    # head mirrored from the first. New hits reveal buoys in the trail.
    c = fract(0.15 + 0.67 * f.phase[0] + 0.14 * f.k)
    d = dist(x - c)
    beam = bell(d, 0.019 + 0.093 * f.b + f.dx)
    wake = f.trail(beam, 0.004 * f.extra)
    water = clip(wake - beam)
    guide = bell(dist(f.width * x), 0.095)
    mirror = bell(dist(x + c + 0.16 * f.m), 0.039 + 0.086 * f.m)
    return (
        beam
        + 0.74 * f.m * mirror
        + 0.90 * water * (0.21 + 0.79 * f.m)
        + 0.76 * f.h * guide * (0.42 + 0.58 * wake),
        0.025 + 0.94 * beam + 0.26 * water + 0.40 * guide * f.h,
    )


@instrument(
    "Counterpoint",
    "A low phrase leaves a trail on the left. A higher phrase answers on the right and simultaneous notes meet at the centre.",
    "Left phrase|Left sustain|Right phrase|Right sustain",
    (
        "Phrase length",
        730,
        200,
        1560,
        "Milliseconds of visible memory at normal speed.",
    ),
    ("Meeting point", 45, 12, 80, "Widen the overlap around the centre."),
)
def counterpoint(f):
    f.dynamics(0.72 * f.b + 0.6 * f.h, 0.35, 0.094, 0.8)
    z = f.z
    # Two phrases are read at different times. Brightness is carried
    # into the strip by their history; contact opens the middle.
    a, b, _, _ = f.history(z * 0.001 * f.width)
    _, _, m, h = f.history((1 - z) * 0.001 * f.width)
    overlap = 0.0028 * f.extra
    left = clip(0.5 + (0.5 - z) / overlap)
    bass = clip(0.94 * a + 0.56 * b) ** 1.8
    high = clip(0.95 * m + 0.5 * h) ** 1.8
    meet = bell(z - 0.5, overlap * 0.51) * np.sqrt(f.m * f.k)
    answer = (1 - left) * high
    call = left * bass
    rise = bell(z - 0.23 * f.k, 0.035 + 0.11 * f.b)
    reply = bell(1 - z - 0.22 * f.m, 0.031 + 0.08 * f.h)
    bow = clip(1 - f.rad * (1.9 - 1.35 * f.strike))
    return (
        0.62 * (answer + call)
        + 0.68 * meet
        + 0.50 * (rise + reply)
        + 0.43 * bow * f.strike,
        0.01
        + 0.92 * (1 - left)
        + 0.35 * rise
        - 0.34 * reply
        + 0.28 * meet
        + (0.5 - left) * (-0.94) * bow,
    )


@instrument(
    "Tunnel Vision",
    "A vanishing point shifts between the speakers. Low notes push bands of light towards you, with high notes picking out the distant rings.",
    "Ring thrust|Tunnel width|Vanishing point|Far lights",
    ("Depth", 5, 2, 11, "Increase the number of receding gates."),
    ("Perspective", 60, 12, 110, "Pack distant gates more tightly."),
)
def tunnel(f):
    f.dynamics(f.k + 0.45 * f.b, 0.18, 0.045, 1.04)
    vanishing = 0.21 + 0.58 * f.m
    x = f.z - vanishing
    d = abs(x)
    perspective = np.log1p(d * (2 + 0.18 * f.extra))
    depth = (
        f.width * perspective / (1.4 + 0.006 * f.extra) - f.phase[0] * 0.77 - f.k * 0.4
    )
    # Close gates are thick and far gates are thin. Hide the far side
    # of every other hoop to preserve the perspective on a short strip.
    front = fill(dist(depth), 0.047 + 0.18 * f.b, 0.042 + 0.14 * f.dx)
    sides = clip(0.5 + 6 * np.cos(np.rint(depth) * pi) * x)
    far = bell(d, 0.077 + 0.12 * f.h)
    stars = wave(depth * 2 + f.phase[3]) ** 3
    return (
        front * (0.43 + 0.56 * sides) + far * (0.17 + 0.39 * f.h + 0.59 * f.h * stars),
        0.04 + 0.77 * clip(d * 1.7) + 0.32 * sides + 0.39 * stars * far,
    )


@instrument(
    "Wind Tunnel",
    "Low notes compact the air in front of a moving wing. Mids curl the wake and treble turns its tip white.",
    "Wing position|Pressure wave|Eddy size|Wingtip",
    ("Vortices", 6, 2, 12, "Choose the number of eddies in the wake."),
    ("Wake length", 60, 15, 100, "Set how long the turbulent region extends."),
)
def wing(f):
    f.dynamics(0.83 * f.k + 0.54 * f.m, 0.23, 0.055)
    u = f.z
    # Semi-Lagrangian advection of a wake. Store a single row so panel
    # copies share the same history even with the strip projection enabled.
    grid = np.linspace(0, 1, 192)
    centre = 0.22 + 0.62 * f.k
    wake = f.s.get("flow", np.zeros(192))
    v = 0.45 + 0.86 * f.b + 0.28 * np.sin(grid * f.width * 3.14 + 3 * f.phase[2]) * f.m
    moved = np.interp(grid + v * f.delta, grid, wake, right=0.0) * exp(
        -f.delta / (0.0029 * f.extra)
    )
    pulse = bell(grid - centre, 0.018 + 0.052 * f.h)
    f.s["flow"] = np.maximum(moved, pulse * (0.27 + 0.78 * f.m))
    d = u - centre
    wedge = clip(1 - d / (0.063 + 0.31 * f.b)) * clip(0.5 + 45 * d)
    flow = np.interp(u, grid, f.s["flow"])
    curls = wave(f.width * d + f.m + f.phase[2]) ** 2
    return (
        0.8 * wedge
        + flow * (0.28 + 0.66 * curls)
        + 0.78 * bell(d, 0.015 + f.dx + 0.065 * f.h),
        0.05 + 0.23 * curls + 0.54 * wedge + 0.72 * flow * f.h,
    )


@instrument(
    "Out of Phase",
    "Four stencils slide over each other. Two marks cancel, a third brings the light back and a fourth cuts it out again.",
    "Broad bars|Second stencil|Third stencil|Fine stencil",
    ("Prints", 4, 1, 9, "Repeat the coloured design along the strip."),
    ("Misalignment", 74, 12, 120, "Amplify differences in band movement."),
)
def register(f):
    f.dynamics(f.lanes.mean() + 0.31 * f.h, 0.078, 0.067)
    # Four binary printing plates. An even number of marks cancels,
    # revealing gaps instead of a summed sine wave.
    z = f.z * f.width
    plates = [
        fill(dist(z * freq + v * f.extra * 0.008 * sign), span, 0.036 + f.dx * freq)
        for v, freq, span, sign in zip(
            f.lanes, (1, 1.5, 2, 4), (0.29, 0.22, 0.17, 0.13), (1, -1, 1, -1)
        )
    ]
    a, b, m, h = plates
    mask = a
    for plate in plates[1:]:
        mask = mask + plate - 2 * mask * plate
    return (
        0.80 * mask + 0.12 * (a * b + m * h),
        0.08 + 0.38 * b + 0.32 * m + 0.27 * h - 0.1 * a,
    )


@instrument(
    "Ricochet",
    "A light hits the end of a rail and leaves smaller, delayed copies on the way back. The faster bands stretch the returning echoes.",
    "First impact|Rebound|Echo spacing|Tip glow",
    ("Reflections", 4, 2, 7, "How many reflections follow the first light."),
    ("Delay", 113, 38, 220, "Delay between reflections in milliseconds."),
)
def ricochet(f):
    f.dynamics(0.87 * f.k + 0.44 * f.h, 0.17, 0.034, 0.81)
    # Delay each rebound with the same monotonic history used by the
    # sound mixer. Fold a moving head at the rail ends, delaying its copies.
    j = np.arange(f.width)
    delay = j * f.extra * 0.001
    k, b, _, h = f.history(delay)
    t = f.age[0]
    v = 1.36 + 1.42 * f.b
    start = 0.09 + 0.68 * f.k + 0.29 * f.b
    path = fold(start + min(0.81, t) * v)
    stride = 0.31 + 0.67 * f.m
    pos = fold(path + stride * j * 0.4 + (0.41 * k + 0.19 * b) * np.minimum(1, j))
    glow = 0 * f.z
    colour = 0 * f.z
    for i, c in enumerate(pos):
        weight = (0.61 + 0.4 * k[i] + 0.32 * h[i]) * exp(-0.52 * i)
        tail = bell(f.z - c, 0.022 + 0.036 * f.b + f.dx + 0.034 * f.h)
        glow += weight * tail
        colour += weight * tail * (0.018 + 0.89 * i / f.width)
    rim = bell(abs(f.z - path) - 0.09 * f.h, 0.025 + f.dx)
    # Two spring buffers compress inward when the rail is struck.
    bumper = fill(1 - f.rad, 0.21 * f.strike, 0.034)
    return (
        glow + 0.58 * rim + 0.38 * f.h * bell(dist(f.z * 6), 0.081) + 0.74 * bumper,
        colour / (glow + 0.006) + 0.73 * rim + 0.8 * bumper,
    )


@instrument(
    "Tuning Fork",
    "A plucked string splits into two modes. Kick moves the nodes, bass sets their depth and high notes illuminate the still points.",
    "Node shift|Fundamental|Overtone|Nodal lights",
    ("Harmonic", 4, 2, 9, "Set the higher mode of the string."),
    ("Coupling", 66, 8, 110, "Change the strength of the overtone."),
)
def tuning(f):
    # Pluck a superposition of two standing modes. Only recent positive
    # edges energise the ringing term. A sustained note has fixed nodes.
    f.dynamics(0.75 * f.b + 0.62 * f.m + 0.19 * f.k, 0.33, 0.072)
    u = f.z
    A = np.sin(pi * u * (1 + 0.87 * f.k))
    B = np.sin(pi * u * f.width + 1.41 * f.m)
    pulse = exp(-f.age[0] * 5.6) * np.sin(33 * f.age[0])
    overtone = exp(-f.age[2] * 7.0) * np.sin(48 * f.age[2])
    y = (
        A * (0.84 * f.b + 0.64 * pulse + 0.15 * f.k)
        + B * (f.m + 0.42 * overtone) * 0.009 * f.extra
    )
    nodes = bell(y, 0.046 + 0.074 * f.h)
    return (
        0.79 * abs(y) + 0.81 * f.h * nodes + 0.13 * abs(A - B),
        0.48 + 0.58 * np.tanh(2 * y) + 0.13 * nodes,
    )


@instrument(
    "Last Word",
    "The loudest band takes over the underline. Four small bookmarks hold earlier peaks until they fade.",
    "First underline|Second underline|Third underline|Fourth underline",
    ("Persistence", 700, 130, 1600, "Peak decay in milliseconds at normal speed."),
    ("Bookmark", 54, 10, 120, "Set the thickness of the four markers."),
)
def bookmark(f):
    # Only the loudest lane underlines the text. The other three retain
    # independent markers as the active voice changes.
    f.dynamics(0.72 * f.h + 0.32 * f.m, 0.15, 0.042)
    p = f.s.get("peaks", np.zeros(4))
    peaks = f.s["peaks"] = np.maximum(f.lanes, p * np.exp(-f.delta * 1000 / f.width))
    last = f.s.get("winner", 0)
    lead = int(f.lanes.argmax())
    if f.lanes[lead] > f.lanes[last] + 0.065:
        last = lead
    f.s["winner"] = last
    u = f.z
    # A full-length underline belongs to one band at a time. Four
    # narrow marks on a separate ruler record the other peak levels.
    j = (u * 4).astype(int)
    live = f.lanes[j]
    pos = 0.06 + 0.87 * peaks[j]
    mark = bell(fract(u * 4) - pos, 0.0014 * f.extra + 0.012)
    anchor = (0.07, 0.87, 0.29, 0.62)[last]
    ink = fill(u - anchor, 0.035 + 0.35 * f.lanes[last], 0.022)
    underline = fill(fract(u * 4), 0.03 + 0.84 * live, 0.035)
    return (
        0.82 * mark + ink * (0.28 + 0.47 * f.lanes[last]) + 0.33 * underline * live,
        0.035
        + 0.90 * last / 3
        + 0.40 * mark * (1 - 2 * (last >= 2))
        - 0.19 * underline,
    )


@instrument(
    "Call Sign",
    "Each rising band sends a pulse from its own antenna. Adjacent signals reinforce each other at their meeting points.",
    "First antenna|Second antenna|Third antenna|Fourth antenna",
    ("Transit", 850, 210, 1510, "Time for a wave to cross the strip at normal speed."),
    ("Attenuation", 52, 5, 115, "Choose how quickly distance weakens a signal."),
)
def antenna(f):
    f.dynamics(0.50 * f.k + 0.62 * f.h, 0.19, 0.054, 0.92)
    glow = 0 * f.z
    hue = 0 * f.z
    peak = 0 * f.z
    nodes = 0 * f.z
    for j, centre in enumerate((0.04, 0.29, 0.62, 0.94)):
        d = abs(f.z - centre)
        age = d * f.width * 0.001
        signal = f.history(age, j)
        diff = clip((signal - f.history(age + 0.045, j)) * 2.60)
        crest = diff * np.exp(-d * f.extra * 0.019)
        nodes += bell(d, 0.021 + 0.053 * f.strike)
        mast = bell(d, 0.029 + 0.046 * f.lanes[j]) * (0.15 + f.lanes[j])
        charge = crest + 0.65 * mast
        hue += charge * (0.01 + 0.31 * j)
        glow += charge
        peak = np.maximum(peak, charge)
    collision = clip(glow - peak)
    return (
        0.57 * glow + 0.53 * collision + 0.58 * f.strike * nodes,
        hue / (glow + 0.0001) + 0.61 * collision + 0.44 * f.strike * nodes,
    )


@instrument(
    "Night Train",
    "A locomotive pulls rows of windows past a station light. The kick moves the train, bass changes the carriage length and each new high note catches the windows.",
    "Train motion|Carriage length|Station light|Lit windows",
    ("Windows", 15, 6, 30, "Set the spacing of the carriage windows."),
    ("Platform", 38, 10, 90, "Widen the pool of platform light."),
)
def train(f):
    f.dynamics(0.91 * f.b + 0.42 * f.k, 0.29, 0.025, 0.82)
    # Inertia changes velocity rather than teleporting the entire train.
    impulse = f.s["steam"] = f.s.get("steam", 0.0) * exp(-f.delta / 0.21) + f.delta * (
        3.5 * f.accent[0]
    )
    speed = impulse * (0.84 + f.b)
    advance = f.s["advance"] = (f.s.get("advance", 0.57) + speed * f.delta) % 1.4
    nose = advance + 0.12 * f.k
    u = f.z
    d = np.mod(nose - u + 0.14, 1.4) - 0.14
    wagon = clip(0.5 + (d - 0.07) * 42) * clip(0.5 + (0.23 + 0.63 * f.b - d) * 42)
    separators = fill(dist(d * 3.9), 0.04, 0.028)
    windows = fill(dist(d * f.width), 0.074 + 0.20 * f.h, 0.052)
    light = bell(u - 0.04 - 0.91 * f.m, 0.002 * f.extra)
    headlamp = bell(d, 0.038 + 0.048 * f.k)
    track = wave(u * f.width + f.h * 0.33) ** 5
    return (
        headlamp
        + light * (0.43 + 0.21 * f.m)
        + wagon * (1 - separators) * (0.14 + windows * (0.34 + 0.73 * f.h))
        + 0.24 * f.h * track,
        0.025 + 0.26 * light + 0.67 * windows * wagon + 0.92 * headlamp,
    )


@instrument(
    "Resonance Plate",
    "Two simulated vibration modes interfere. The brightest lines trace the places where the modes cancel.",
    "First mode|Second mode|Plate twist|Grain size",
    ("Mode count", 3, 1, 7, "Set the lower vibration mode."),
    ("Separation", 2, 1, 5, "Set the difference between the two modes."),
    True,
)
def resonance(f):
    f.dynamics(f.m + 0.55 * f.k, 0.14, 0.09)
    x = f.x + 0.18 * f.m * f.y
    y = f.y - 0.18 * f.m * f.x
    a = (f.width + 0.65 * f.k) * pi / 2
    b = (f.width + f.extra + 0.89 * f.b) * pi / 2
    v = (0.31 + 0.69 * f.k) * np.cos(a * x) * np.cos(b * y) - (
        0.30 + 0.70 * f.b
    ) * np.cos(b * x) * np.cos(a * y)
    grain = bell(v, 0.058 + 0.19 * f.h + 0.37 * f.aa)
    return (
        0.08 + grain * 0.80 + 0.16 * abs(v),
        0.12 + 0.43 * grain + 0.28 * wave((x - y) * 0.44 + f.m * 0.25) + 0.2 * v,
    )


@instrument(
    "Solar Sails",
    "Four curved sails unfurl around a central hub. Each responds to its own part of the sound.",
    "First sail|Second sail|Third sail|Fourth sail",
    ("Twist", 42, 4, 101, "Curve the vanes around the hub."),
    ("Reach", 83, 32, 115, "Change the outer radius."),
    True,
)
def sails(f):
    f.dynamics(f.b + 0.32 * f.k, 0.22, 0.10)
    q = 4 * (f.angle + 0.004 * f.width * f.r)
    lane = pick(np.floor(q), *f.lanes)
    d = fract(q) - 0.5
    panel = fill(d, 0.10 + 0.34 * lane, 0.07) * fill(
        f.r, 0.20 + f.extra * 0.01 * lane, f.aa
    )
    rim = bell(f.r - 0.20 - f.extra * 0.01 * lane, 0.04 + f.aa)
    return (
        0.07 + panel * (0.28 + 0.52 * lane) + 0.44 * rim + 0.40 * bell(f.r, 0.147),
        0.05 + 0.22 * (np.floor(q) % 4) + 0.17 * rim + 0.13 * lane,
    )


@instrument(
    "Glasshouse",
    "Four moving centres carve a piece of stained glass. The walls redraw where neighbouring colours meet.",
    "Upper left|Upper right|Lower left|Lower right",
    ("Wobble", 68, 12, 110, "Let the four centres move farther."),
    ("Leading", 29, 7, 85, "Adjust the line between cells."),
    True,
)
def glasshouse(f):
    f.dynamics(f.h + 0.4 * f.b, 0.14, 0.10)
    distances = []
    for j, lane in enumerate(f.lanes):
        side = -1 if j % 2 == 0 else 1
        top = -1 if j < 2 else 1
        w = f.width * 0.0068
        dx = f.x - side * (0.64 - w * lane)
        dy = f.y - top * (0.44 + w * 0.61 * np.sin(f.phase[j] * 2 + lane * 3))
        distances.append(dx * dx + dy * dy - 0.39 * lane)
    d = np.stack(distances)
    order = np.argsort(d, axis=0)
    near, second = order[:2]
    index = np.arange(f.r.size)
    gap = d[second, index] - d[near, index]
    border = bell(gap, 0.007 * f.extra + 0.42 * f.aa)
    return 0.11 + 0.51 * f.lanes[near] + 0.43 * border - 0.15 * clip(
        d[near, index]
    ), 0.08 + 0.24 * near + 0.18 * border + 0.12 * clip(d[near, index])


@instrument(
    "Octopus",
    "A soft body flexes around a dark centre. Eight jointed arms curl outwards, with tiny lights following the tips.",
    "Body size|Arm length|Curl|Suckers",
    ("Arms", 8, 3, 12, "Set the number of arms."),
    ("Bend", 63, 15, 120, "Set how tightly each arm curls."),
    True,
)
def octopus(f):
    f.dynamics(f.m + 0.32 * f.h, 0.22, 0.08)
    a = f.angle * f.width + f.extra * 0.021 * f.m * np.sin(f.r * 3.8 + f.phase[2])
    finger = bell(dist(a), 0.097 + 0.065 * f.k + 0.33 * f.aa + 0.047 * f.h)
    reach = 0.39 + 0.63 * f.b + 0.12 * np.cos(f.angle * tau * 3)
    body = bell(f.r - 0.21 - 0.22 * f.k, 0.103 + f.aa * 0.7)
    dim = fill(f.r, reach, 0.077) * clip((f.r - 0.18) * 6)
    dots = wave(f.r * 4.7 - 0.64 * f.phase[3] + 0.43 * f.h) ** 2
    return (
        0.07
        + 0.64 * body
        + dim * finger * (0.33 + 0.78 * f.h * dots)
        + 0.30 * bell(f.r - reach, 0.07) * finger,
        0.086 + 0.52 * f.r + 0.21 * body + 0.27 * dots * f.h,
    )


@instrument(
    "Switchback",
    "A mountain road twists up the panel. Low hits bring the road forward while high notes turn on pairs of headlights.",
    "Forward motion|Road width|Steering|Headlights",
    ("Hairpins", 2, 1, 5, "Set the number of turns in the road."),
    ("Bollards", 8, 3, 15, "Set the spacing of reflective marker pairs."),
    True,
)
def road(f):
    f.dynamics(f.k + 0.33 * f.h, 0.15, 0.045)
    y = f.v
    centre = (
        0.41 * np.sin(y * tau * f.width + 2.1 * f.m + 0.7 * f.phase[2]) * (1 - 0.46 * y)
    )
    d = abs(f.x - centre)
    lane = 0.068 + (0.12 + 0.29 * f.b) * y
    motion = f.extra * np.log1p(2 * y) - f.phase[0] - 0.49 * f.k
    lamp = wave(motion) ** 3
    rails = bell(d - lane, 0.04 + 0.53 * f.aa)
    cars = (
        bell(d - (0.23 + 0.47 * f.h) * lane, 0.045 + 0.55 * f.aa + 0.046 * f.h)
        * wave(motion * 0.39 + 0.36 * f.h) ** 2
    )
    return (
        0.065
        + 0.24 * fill(d, lane, f.aa)
        + rails * (0.23 + 0.52 * lamp)
        + 0.89 * f.h * cars
        + 0.23 * f.h * lamp,
        0.12 + 0.25 * y + 0.32 * lamp + 0.29 * cars + 0.14 * f.m,
    )


@instrument(
    "Lava Lens",
    "Separate blobs climb into a bright liquid lens. Their outlines merge when the low and high bands coincide.",
    "Left blob|Rising pool|Right blob|Outer sheen",
    ("Viscosity", 62, 20, 106, "Change the size of the flowing masses."),
    ("Sheen", 24, 7, 65, "Widen the reflective skin of the liquid."),
    True,
)
def lens(f):
    f.dynamics(0.78 * f.b + 0.61 * f.h, 0.21, 0.029)
    field = 0 * f.x
    for i, level in enumerate(f.lanes[:3]):
        x = f.x - (i - 1) * (0.68 - 0.23 * level)
        y = f.y - (0.55 - level * 1.12 + 0.19 * np.cos(f.phase[i] * 3 + i))
        if f.line:
            y *= 0.42
        field += (0.023 + 0.0022 * f.width * level) / (0.036 + x * x + y * y)
    skin = bell(field - 0.83, 0.009 * f.extra + 0.13 * f.aa)
    caustic = bell(field - 0.41 - 0.41 * f.h, 0.11 + 0.24 * f.h)
    # Moving bands of refraction in the fluid remain visible on a one-row section.
    sheen = wave(field * 0.33 - 0.52 * f.strike - 0.31 * f.h)
    return (
        0.045
        + 0.58 * clip((field - 0.44) * 1.65)
        + skin * (0.14 + 0.58 * f.h)
        + 0.49 * f.h * caustic
        + 0.37 * sheen * f.strike,
        0.10 + 0.27 * clip(field * 0.7) + 0.33 * f.h * skin + 0.24 * f.x + 0.49 * sheen,
    )


@instrument(
    "Origami",
    "A folded sheet lifts into peaks and valleys. Each fold catches a new colour when treble hits its ridge.",
    "Horizontal fold|Vertical fold|Crease offset|Ridge light",
    ("Folds", 4, 2, 9, "Choose the number of concertina folds."),
    ("Shear", 56, 10, 108, "Set the angle between crossing folds."),
    True,
)
def origami(f):
    f.dynamics(0.64 * f.m + 0.41 * f.h, 0.10, 0.095)
    x = fold(f.u * f.width + 0.27 * f.k + f.y * f.extra * 0.008 * f.m)
    y = fold(f.v * f.width + 0.41 * f.b - f.x * f.extra * 0.006 * f.k)
    z = abs(x - y)
    edge = bell(z, 0.05 + 0.17 * f.h + 0.33 * f.aa)
    # Side lighting switches between the inclined faces as the sheet flexes.
    side = clip(0.5 + 4 * (x - y - 0.27 + f.strike * 0.51))
    return (
        0.09
        + 0.37 * z
        + 0.16 * x * f.k
        + 0.43 * edge * (0.22 + 0.78 * f.h)
        + 0.36 * side,
        0.025 + 0.29 * x + 0.31 * y + 0.32 * edge + 0.15 * f.m + 0.38 * side,
    )


@instrument(
    "Event Horizon",
    "A rotating disc bends around a dark centre. Bright material collects along a tilted orbit and spills into a halo.",
    "Core radius|Orbit tilt|Disc thickness|Halo",
    ("Spin", 55, 8, 115, "Change the twist of the orbit."),
    ("Filaments", 4, 1, 8, "Divide the halo into finer arcs."),
    True,
)
def horizon(f):
    f.dynamics(f.k + 0.55 * f.b, 0.23, 0.043)
    y = f.y + (0.62 * f.b - 0.31) * f.x
    size = 0.15 + 0.34 * f.k
    r = np.hypot(f.x, y)
    rim = bell(r - size, 0.034 + 0.052 * f.h + 0.39 * f.aa)
    orbit = y - (0.23 + 0.56 * f.m) * bell(f.x, 0.39)
    disk = bell(orbit, 0.07 + 0.52 * f.aa + 0.095 * f.m)
    fil = wave(f.angle * f.extra + r * 0.021 * f.width - 0.58 * f.t)
    mask = clip(0.5 + (r - size) / (0.06 + f.aa))
    return (
        0.044
        + rim * (0.37 + 0.57 * f.h)
        + mask * (0.65 * disk + 0.39 * fil * bell(r - 0.7, 0.24)),
        0.10 + 0.61 * rim + 0.30 * disk + 0.19 * fil + 0.13 * f.b,
    )

# Register the strip collections after the shared helpers are available.
import fx_beams, fx_zones
