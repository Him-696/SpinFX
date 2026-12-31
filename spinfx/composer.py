"""Declarative layer recipes for SpinFX. All history belongs to the current Look.

A layer addresses a rectangle in logical space before rotation and wiring. Per-hit
animations start at their own source's leading edge. No wall clock, source code,
audio samples, file names or arbitrary expressions are read from a recipe.
"""

from copy import deepcopy
from math import cos, exp, pi, sin, tau
import re

import numpy as np
from fx_original import ramp
from sound import ALL_SOURCES

DEFAULT = {}
_LAYER = dict(
    kind="beam",
    source="kick",
    trigger="hit",
    blend="add",
    colour="palette",
    hex="#ffae64",
    direction="forward",
    mute=False,
    start=0,
    end=100,
    top=0,
    bottom=100,
    width=12,
    tail=26,
    speed=100,
    repeat=1,
    sensitivity=100,
    opacity=100,
    threshold=18,
)
_OPTIONS = dict(
    kind=dict(
        beam="Light beam",
        bar="Level bar",
        glitter="Glitter",
        pulse="Bloom",
        bounce="Bounce",
        wave="Travelling wave",
        lasers="Laser fan",
        ripple="Ripples",
        comets="Comets",
        blocks="Stepping stones",
        sparks="Spark shower",
        curtain="Shutters",
        rings="Rings · 2D",
        columns="Columns · 2D",
        orbit="Orbit · 2D",
        rain="Rain · 2D",
        radar="Radar · 2D",
    ),
    source=dict(
        kick="Kick",
        bass="Bass",
        mids="Mids",
        treble="Treble",
        all="All sound",
        low="Kick + bass",
        loudness="Loudness",
        spectral="Spectrum centre",
    ),
    trigger=dict(
        hit="On hit", level="Follow level", beat="Beat", bar="Downbeat",
        peak="Transient", beat_strict="Beat only", bar_strict="Downbeat only",
        peak_strict="Transient only",
    ),
    blend=dict(
        add="Add", max="Lighten", screen="Screen", over="Paint over", cut="Cut out"
    ),
    colour=dict(
        palette="Full gradient",
        first="Colour 1",
        second="Colour 2",
        third="Colour 3",
        fourth="Colour 4",
        fifth="Colour 5",
        fixed="Fixed colour",
    ),
    direction=dict(
        forward="Forward",
        reverse="Reverse",
        out="Centre out",
        **{"in": "Edges in"},
        alternate="Alternate",
    ),
)
_RANGES = {
    k: [lo, hi, 1, "" if k == "repeat" else "%"]
    for k, lo, hi in [
        ("start", 0, 99),
        ("end", 1, 100),
        ("top", 0, 99),
        ("bottom", 1, 100),
        ("width", 1, 100),
        ("tail", 0, 100),
        ("speed", 10, 300),
        ("repeat", 1, 12),
        ("sensitivity", 1, 300),
        ("opacity", 0, 100),
        ("threshold", 0, 95),
    ]
}
_SLOT = {"first": 0, "second": 1, "third": 2, "fourth": 3, "fifth": 4}
_TRACKS = {
    "kick": (0,),
    "bass": (1,),
    "mids": (2,),
    "treble": (3,),
    "low": (0, 1),
    "loudness": (5,),
    "spectral": (6,),
    "all": (0, 1, 2, 3, 4),
}


def _layer(kind, source, colour="palette", **kwargs):
    return dict(_LAYER, kind=kind, source=source, colour=colour, **kwargs)


def _recipe(name, layout, *pieces):
    return dict(name=name, layout=layout, layers=list(pieces))


_TEMPLATES = [
    _recipe(
        "Twin rails",
        "strip",
        _layer("beam", "kick", "first", width=9, tail=34, speed=92),
        _layer(
            "beam", "bass", "fourth", direction="reverse", width=14, tail=48, speed=77
        ),
        _layer("lasers", "mids", "third", width=7, direction="out", speed=112),
        _layer("glitter", "treble", "fifth", width=10, speed=155, tail=13),
    ),
    _recipe(
        "Gold dust",
        "strip",
        _layer(
            "bar",
            "bass",
            "fixed",
            hex="#f97524",
            trigger="level",
            start=15,
            end=85,
            direction="out",
            width=73,
            tail=44,
        ),
        _layer(
            "glitter",
            "low",
            "fixed",
            hex="#ffdb63",
            width=33,
            tail=46,
            direction="alternate",
        ),
        _layer(
            "beam",
            "mids",
            "fixed",
            hex="#fff4c6",
            width=5,
            speed=74,
            direction="alternate",
        ),
        _layer("sparks", "treble", "fifth", width=14, direction="in", speed=144),
    ),
    _recipe(
        "Bandstand",
        "strip",
        _layer("bounce", "kick", "first", end=23, width=15),
        _layer("bar", "bass", "second", trigger="level", start=25, end=48, width=92),
        _layer("pulse", "mids", "third", trigger="level", start=50, end=73, width=66),
        _layer("blocks", "treble", "fifth", start=75, tail=23, width=22, speed=148),
    ),
    _recipe(
        "Vocal ribbons",
        "strip",
        _layer("wave", "mids", trigger="level", width=52, tail=63, speed=49),
        _layer("curtain", "bass", trigger="level", blend="cut", width=44, speed=73),
        _layer("ripple", "kick", "fourth", width=9, start=18, end=82),
        _layer("glitter", "treble", "fifth", width=10, opacity=78),
    ),
    _recipe(
        "Afterburner",
        "strip",
        _layer(
            "comets", "bass", trigger="level", tail=66, speed=93, direction="reverse"
        ),
        _layer("sparks", "kick", "fifth", tail=25, width=16, direction="out"),
        _layer(
            "lasers",
            "mids",
            "second",
            trigger="level",
            width=9,
            speed=53,
            direction="alternate",
        ),
        _layer("blocks", "treble", "fourth", width=18, repeat=3, speed=135, opacity=75),
    ),
    _recipe(
        "Echo pool",
        "matrix",
        _layer("rings", "low", width=14, tail=48, speed=66),
        _layer("orbit", "mids", "fourth", trigger="level", width=19, speed=46),
        _layer("glitter", "treble", "fifth", width=8, tail=36),
    ),
    _recipe(
        "Night skyline",
        "matrix",
        _layer("columns", "bass", trigger="level", width=52, top=36, tail=56, speed=38),
        _layer("rain", "treble", "fifth", top=2, bottom=61, width=11, speed=76),
        _layer("beam", "kick", "fourth", top=90, width=22, direction="alternate"),
        _layer("lasers", "mids", "third", bottom=78, width=7, speed=55),
    ),
    _recipe(
        "Radar rain",
        "matrix",
        _layer("radar", "mids", trigger="level", width=10, tail=65, speed=41),
        _layer(
            "rain", "treble", "second", width=24, tail=34, opacity=82, blend="screen"
        ),
        _layer("rings", "kick", "fifth", direction="reverse", width=10, speed=84),
        _layer(
            "pulse",
            "bass",
            "third",
            trigger="level",
            start=40,
            end=60,
            top=40,
            bottom=60,
            width=81,
        ),
    ),
    _recipe(
        "Binary suns",
        "matrix",
        _layer("orbit", "kick", "third", width=24, end=53, tail=36),
        _layer(
            "orbit",
            "bass",
            "first",
            width=26,
            start=47,
            direction="reverse",
            speed=81,
            tail=43,
        ),
        _layer(
            "rings",
            "mids",
            "fourth",
            trigger="level",
            repeat=2,
            width=19,
            speed=42,
            opacity=74,
        ),
        _layer(
            "sparks", "treble", "fifth", width=11, direction="out", start=21, end=79
        ),
    ),
    _recipe(
        "Barline express",
        "strip",
        _layer("beam", "all", "second", trigger="beat", direction="alternate",
               threshold=6, width=8, tail=22, speed=113),
        _layer("ripple", "all", "fifth", trigger="bar", direction="out",
               threshold=6, width=15, tail=37, speed=49),
        _layer("glitter", "treble", "fourth", trigger="peak", width=9,
               start=12, end=88, tail=20, speed=176),
        _layer("bar", "bass", "first", trigger="level", width=76,
               start=43, end=57, opacity=67, direction="out"),
    ),
    _recipe(
        "Orbital bloom",
        "matrix",
        _layer("orbit", "all", "fourth", trigger="beat", threshold=6,
               direction="alternate", width=23, tail=38, speed=83),
        _layer("rings", "all", "second", trigger="bar", threshold=6,
               width=15, tail=31, speed=41, direction="out"),
        _layer("rain", "treble", "fifth", trigger="peak", width=13,
               speed=140, tail=16, opacity=73),
        _layer("pulse", "mids", "third", trigger="level", width=67,
               start=35, end=65, top=35, bottom=65),
    ),
]


def describe():
    """Return independent editor defaults. Editing a template cannot edit another."""
    return deepcopy(
        dict(layer=_LAYER, options=_OPTIONS, ranges=_RANGES, templates=_TEMPLATES)
    )


def source_mask(source):
    """Explicit, independent layer inputs. The original named routes stay intact."""
    if type(source) is str and re.fullmatch(r"mix:[1-9][0-9]{0,2}", source):
        mask = int(source[4:])
        if mask <= ALL_SOURCES:
            return mask
    return 0


def input_mask(recipe):
    """Only allocate response filters for inputs used by visible layers."""
    mask = 0
    for layer in recipe.get("layers", ()):
        if not layer["mute"] and layer["opacity"]:
            mask |= source_mask(layer["source"])
    return mask


def validate(value):
    if type(value) is not dict:
        raise ValueError("Choose a saved composition.")
    if not value:
        return value
    if value.keys() != {"name", "layout", "layers"}:
        raise ValueError("A composition needs a name, layout and layers.")
    name = value["name"]
    if (
        type(name) is not str
        or not 1 <= len(name) <= 48
        or name.strip() != name
        or not name.isprintable()
        or name in ("__proto__", "prototype", "constructor")
    ):
        raise ValueError(
            "Use a name of 1 to 48 characters without spaces at either end."
        )
    if type(value["layout"]) is not str or value["layout"] not in ("strip", "matrix"):
        raise ValueError("Choose LED strip or Matrix.")
    layers = value["layers"]
    if type(layers) is not list or not 1 <= len(layers) <= 8:
        raise ValueError("Use 1 to 8 layers.")
    for i, o in enumerate(layers, 1):
        if type(o) is not dict or o.keys() - {"pixel_zone"} != _LAYER.keys():
            raise ValueError(f"Layer {i} has missing or unknown controls.")
        if "pixel_zone" in o:
            zone = o["pixel_zone"]
            if not (
                type(zone) is list and len(zone) == 3 and all(type(n) is int for n in zone)
                and 0 <= zone[1] < zone[2] <= zone[0] <= 4096
                and o["start"] == zone[1] * 100 // zone[0]
                and o["end"] == (zone[2] * 100 + zone[0] - 1) // zone[0]
            ):
                raise ValueError(f"Check the imported LED bounds on layer {i}.")
        if type(o["mute"]) is not bool:
            raise ValueError(f"Check the mute switch for layer {i}.")
        for key, choices in _OPTIONS.items():
            if key == "source" and source_mask(o[key]):
                continue
            if type(o[key]) is not str or o[key] not in choices:
                raise ValueError(f"Check {key} on layer {i}.")
        for key, (lo, hi, step, unit) in _RANGES.items():
            if type(o[key]) is not int or not lo <= o[key] <= hi:
                raise ValueError(f"Use {lo} to {hi}{unit} for {key} on layer {i}.")
        if o["start"] >= o["end"] or o["top"] >= o["bottom"]:
            raise ValueError(f"Give layer {i} a positive width and height.")
        if type(o["hex"]) is not str or not re.fullmatch(r"#[a-fA-F0-9]{6}", o["hex"]):
            raise ValueError(f"Choose a colour for layer {i}, such as #ffae64.")
    return value


def _range(count, start, end):
    # Equal boundaries produce equal cuts on adjacent layers. A region smaller
    # than one addressable LED is represented by its nearest pixel.
    a = min(count - 1, (start * count + 50) // 100)
    b = max(a + 1, (end * count + 50) // 100)
    return slice(a, b)


def _pixel_range(width, zone):
    # Preserve exact imported cuts, including 60/180 where 33% loses one LED.
    # Other layouts use the same rational boundary on both adjacent layers.
    total, start, stop = zone
    left = min(width - 1, (start * width + total // 2) // total)
    right = max(left + 1, (stop * width + total // 2) // total)
    return slice(left, right)


def _hash(n):
    a = np.mod(n * 0.1031 + 0.29, 1)
    a = a * (a + 33.33)
    b = 2 * a * a
    return b - np.floor(b)


def _clip(x):
    return np.minimum(1.0, np.maximum(0.0, x))


def _stroke(d, half, aa):
    return _clip(0.5 + (half - np.abs(d)) / (2 * aa))


def _beam(d, half, length, aa):
    head = _stroke(d, half, aa)
    if not length:
        return head
    fade = _clip(1 + (d + half) / length)
    return np.maximum(head, fade * fade * _clip(0.5 - d / (2 * aa)))


def _repeat(u, k):
    b = u * k
    return b - np.floor(b)


class _Layer:
    """Prepared geometry and a bounded bank of envelopes for one visual layer."""

    def __init__(self, o, w, h, matrix):
        self.o = o.copy()
        self.xs = (_pixel_range(w, o["pixel_zone"]) if "pixel_zone" in o
                   else _range(w, o["start"], o["end"]))
        self.ys = _range(h, o["top"], o["bottom"]) if matrix else slice(0, 1)
        cols = self.xs.stop - self.xs.start
        rows = self.ys.stop - self.ys.start
        self.shape = (rows, cols)
        self.panel = rows > 1
        repeat = min(cols, o["repeat"])
        x = np.tile((np.arange(cols) + 0.5) / cols, rows)
        y = np.repeat((np.arange(rows) + 0.5) / rows, cols)
        self.x = _repeat(x, repeat)
        self.y = y
        self.dx = repeat / cols
        self.dy = 1 / rows if self.panel else self.dx
        # A cylindrical projection for radial designs on a strip.
        a = self.x - 0.5
        b = y - 0.5
        self.rad = np.hypot(a, b) * 2
        self.angle = np.arctan2(b, a) / tau + 0.5
        self.noise = _hash(np.arange(cols * rows) + 0.63)
        self.col = _hash(np.tile(np.arange(cols), rows) + 1.47)
        self.colour = np.frombuffer(bytes.fromhex(o["hex"][1:]), dtype=np.uint8) / 255.0
        self.mask = source_mask(o["source"])
        self.axes = (tuple(7 + i for i in range(9) if self.mask & (1 << i))
                     if self.mask else _TRACKS[o["source"]])
        self.previous = [0.0] * len(self.axes)
        self.envelope = [0.0] * len(self.axes)
        self.armed = [True] * len(self.axes)
        self.palette = self.gradient = None
        self.age = 10.0
        self.quiet = 10.0
        self.value = 0.0
        self.phase = 0.0
        self.hits = 0
        self.events = []
        self.trail = None

        self.timing = o["trigger"].removesuffix("_strict")
        self.strict = o["trigger"].endswith("_strict")
        self.epoch = self.last_marker = None

    def signal(self, levels, dt, speed, markers=None):
        """Isolate the selected source. A sustained note fires just once.

        Detect edges before combining sources, so a loud sustained bass note
        cannot mask the leading edge of a quieter kick on the same layer.
        """
        o = self.o
        threshold = o["threshold"] * 0.01
        gain = o["sensitivity"] * 0.01
        amount = peak = 0.0
        self.age += dt
        adapt = 1.0 - exp(-dt / 0.082)
        for j, i in enumerate(self.axes):
            raw = levels[i]
            level = raw * gain
            if self.mask:
                # Accumulate with headroom, while detecting each rising edge
                # separately. A new attack can still fire over sustained bass.
                amount += (1.0 - amount) * min(1.0, level)
            else:
                amount = max(amount, level)
            edge = (raw - self.envelope[j]) * gain
            delta = (raw - self.previous[j]) * gain
            if not raw or level < threshold or edge <= 0.032 or delta < -0.055:
                self.armed[j] = True
            if (
                level >= threshold
                and raw > 0
                and (
                    self.previous[j] * gain < threshold
                    or self.previous[j] == 0
                    or (self.armed[j] and edge >= 0.108)
                    or delta >= 0.108
                )
            ):
                peak = max(peak, level)
                self.armed[j] = False
            self.previous[j] = raw
            self.envelope[j] += adapt * (raw - self.envelope[j])
        if amount < threshold:
            amount = 0.0
        amount = min(1.0, amount)
        if self.timing in ("beat", "bar", "peak"):
            schedule = markers or {}
            epoch = schedule.get("epoch")
            if epoch != self.epoch:
                self.epoch, self.last_marker = epoch, None
                self.events.clear()
                self.trail = None
            if self.timing in schedule.get("available", ()):
                # The marker decides *when*, the selected band still decides
                # *whether* and *how bright*. Consume quiet markers too, so
                # they cannot fire late when a different note arrives.
                peak = 0.0
                event = schedule.get(self.timing)
                if event and event[0] != self.last_marker:
                    self.last_marker = event[0]
                    peak = amount * event[1]
            elif self.strict:
                self.events.clear()
                self.trail = None
                peak = 0.0
            elif "local" in schedule:
                # Use independently tracked pulses, estimated bars and fast
                # attacks. Never turn all three into one generic band edge.
                peak = 0.0
                event = schedule["local"].get(self.timing)
                if event and ("local", event[0]) != self.last_marker:
                    self.last_marker = ("local", event[0])
                    peak = amount * event[1]
        self.quiet = 0.0 if amount else self.quiet + dt
        # Even a very slow trajectory cannot leave stale lights in a gap.
        if self.quiet >= 0.68:
            self.events.clear()
            self.value = 0.0
            self.trail = None
            return ()
        rate = speed * o["speed"] * 0.01
        step = dt * rate
        if o["trigger"] != "level":
            self.events = [
                (p + step, power, h) for p, power, h in self.events if p + step < 1.0
            ]
        if peak and self.age >= 0.074:
            self.age = 0.0
            self.hits += 1
            if o["trigger"] != "level":
                power = min(1.0, 0.28 + 0.82 * peak)
                # A rapid pair of kicks launches two beams rather than
                # rewinding the first beam midway. Bound the work per frame.
                if o["kind"] in ("beam", "rings", "ripple"):
                    self.events = self.events[-2:]
                else:
                    self.events = []
                self.events.append((0.0, power, self.hits))
        if o["trigger"] == "level":
            decay = 0.006 + 0.00125 * o["tail"] / max(0.6, 0.37 * rate)
            self.value = max(amount, self.value * exp(-dt / decay))
            if self.value < 0.002 or self.quiet > 0.62:
                self.value = 0.0
                return ()
            self.phase = (self.phase + step * (0.22 + 0.78 * self.value)) % 1.0
            return ((self.phase, self.value, self.hits),)
        return self.events

    def paint(self, p, energy, hits):
        o = self.o
        kind = o["kind"]
        direction = o["direction"]
        reverse = direction == "reverse" or (direction == "alternate" and hits % 2 == 0)
        inward = direction == "in"
        split = direction in ("out", "in")
        x = self.x
        y = self.y
        px = self.dx
        if split:
            x = abs(x * 2 - 1)
            px = min(1.0, 2 * px)
        if reverse or inward:
            x = 1 - x
        w = o["width"] * 0.01
        tail = o["tail"] * 0.01
        aa = max(0.0003, 0.58 * px)
        half = max(0.42 * px, 0.5 * w)
        aay = max(0.0003, 0.58 * self.dy)
        # Leave the centre of the head on the strip even at maximum width.
        head = half + p * (1 - 2 * half)
        if kind == "beam":
            # Reach the last LED before the hit fades, even when the frame
            # interval does not divide the trajectory duration evenly.
            if o["trigger"] != "level":
                head = half + min(1.0, p / 0.86) * (1 - 2 * half)
            return _beam(x - head, half, tail, aa)
        if kind == "bar":
            length = min(1.0, energy * (0.34 + 0.66 * w))
            if o["trigger"] != "level":
                length *= (1.0 - p) ** 0.7
            edge = _clip(0.5 + (length - x) / (2 * aa))
            return edge * (0.51 + 0.49 * _clip(x / max(px, length)))
        if kind == "glitter":
            # A repeatable field with independent phases. The density slider
            # changes the number of emitters without shuffling the others.
            seed = _hash(self.noise * 147 + hits * 37)
            glints = _clip((w - seed) * 20 + 0.35) * (
                0.54 + 0.46 * np.cos(tau * (x + seed * 3 - p)) ** 2
            )
            return np.maximum(glints, _stroke(x - head, px * 0.57, aa) * 0.81)
        if kind == "pulse":
            size = half * (0.7 + 0.92 * sin(p * pi))
            d = x - (0.25 + 0.5 * energy)
            if self.panel:
                d = np.hypot(d, y - 0.5)
            return _clip(1 - np.abs(d) / (max(px, size) * 1.62)) ** 0.75
        if kind == "bounce":
            # A compressed return after each collision with the end stop.
            t = p * 2.5
            arc = (t % 1) * 2 - 1
            ball = 1 - (1 - arc * arc) * (0.57 ** int(t))
            return _stroke(x - half - ball * (1 - 2 * half), half, aa)
        if kind == "wave":
            # Comb crests bunch together and spread apart as the band rises.
            arg = (
                (x - 0.5) * (2.0 + energy)
                + 0.13 * np.sin(tau * (x * 2 + p))
                + 0.19 * y
                - p
            )
            peak = 0.5 + 0.5 * np.cos(tau * arg)
            return peak ** (1 + 12 * (1 - w)) * (0.6 + 0.4 * energy)
        if kind == "lasers":
            # Project three thin beams through a shared hinge. On a strip
            # the viewer sees just a cross-section at the tips.
            hinge = 0.41 + 0.17 * sin(tau * p)
            reach = y if self.panel else 1.0
            spread = (0.05 + 0.33 * sin(p * pi)) * reach
            spine = x - hinge - 0.22 * (2 * p - 1) * reach
            d = np.minimum(abs(spine), abs(abs(spine) - spread))
            return _stroke(d, max(0.42 * px, w * 0.16), aa)
        if kind == "ripple":
            d = abs(x - 0.31)
            if self.panel:
                d = np.hypot(d, y - 0.57)
            r = p * 0.84
            return np.maximum(
                _stroke(d - r, half * 0.57, aa),
                0.61 * _stroke(d - r + 0.16, half * 0.41, aa),
            )
        if kind == "comets":
            fields = []
            for offset, scale, size in (
                (0.0, 1.0, 1.0),
                (0.34, 0.73, 0.8),
                (0.73, 0.51, 0.64),
            ):
                d = _repeat(x - offset - scale * p + 0.47, 1) - 0.47
                fields.append(
                    size * _beam(d, half * 0.49 * size, tail * size * 0.87, aa)
                )
            return np.maximum.reduce(fields)
        if kind == "blocks":
            count = max(1, min(round(1.0 / px), round(1.0 / max(0.035, w))))
            step = min(count - 1, int(p * count))
            cell = np.minimum(count - 1, np.floor(x * count))
            gap = abs(_repeat(x, count) - 0.5)
            tile = _stroke(gap, 0.38, min(0.5, aa * count))
            return (cell == step) * tile
        if kind == "sparks":
            # Scatter five fragments with different speeds and arcs. A fresh
            # hit changes their launch angles while in-flight particles coast.
            burst = 0 * x
            for j in range(5):
                a = (hits * 0.618 + j * 0.382) % 1.0
                u = 0.16 + 0.86 * min(1.0, p * (0.74 + a * 0.9))
                d = x - u + 0.23 * p * p
                if self.panel:
                    d = np.hypot(d, y - (0.66 - (0.27 + a * 0.47) * 4 * p * (1 - p)))
                else:
                    d = d + (0.25 - a * 0.52) * sin(tau * p * 0.5)
                burst = np.maximum(
                    burst, _stroke(d, max(0.38 * px, half * (0.16 + 0.29 * a)), aa)
                )
            return burst
        if kind == "curtain":
            count = min(9, max(1, round(1 / (px * 3))))
            u = _repeat(x, count)
            turn = 0.5 + 0.5 * np.cos(tau * (x * 0.72 - p))
            aperture = 0.5 * turn * (0.42 + 0.58 * w)
            return _stroke(u - 0.5, aperture, min(0.5, count * aa))
        if kind == "rings":
            radius = self.rad
            if reverse or inward:
                radius = 1.24 - radius
            r = 0.075 + 1.18 * p
            softness = max(aa, aay)
            edge = _stroke(radius - r, max(w, softness * 0.7), softness)
            return np.maximum(
                edge,
                0.63
                * _stroke(radius - r + 0.25, max(0.61 * w, softness * 0.6), softness),
            )
        if kind == "columns":
            # Separate column heights follow this source exclusively. Each
            # pillar has its own phase, even with a single source selected.
            count = max(2, min(28, round(1.0 / max(0.035, w))))
            u = np.floor(x * count)
            levels = 0.5 + 0.5 * np.sin(tau * (u * 0.317 - p)) ** 3
            size = energy * (0.16 + 0.84 * levels)
            if not self.panel:
                return size * _stroke(
                    _repeat(x, count) - 0.5, 0.36, min(0.5, aa * count)
                )
            v = y if reverse else 1 - y
            if split:
                v = abs(y * 2 - 1) if not inward else 1 - abs(y * 2 - 1)
            return _clip(0.5 + (size - v) / (2 * aay)) * (
                0.53 + 0.47 * _clip(v / (size + 0.002))
            )
        if kind == "orbit":
            progress = 1 - p if reverse or inward else p
            angle = progress * tau
            if self.panel:
                distance = np.hypot(
                    self.x - 0.5 - 0.36 * cos(angle), y - 0.5 - 0.31 * sin(angle)
                )
                return _stroke(distance, max(half, 0.44 * self.dy), max(aa, aay))
            return _stroke(x - 0.5 - 0.42 * cos(angle), half, aa)
        if kind == "rain":
            if not self.panel:
                u = _repeat(x, 5)
                d = _repeat(u - p - _hash(np.floor(x * 5)) + 0.34, 1) - 0.34
                return _beam(d, w * 0.32, tail, aa * 5)
            v = y if not reverse else 1 - y
            if split:
                v = abs(y * 2 - 1) if not inward else 1 - abs(y * 2 - 1)
            d = _repeat(v - p * (0.76 + 0.58 * self.col) - self.col + 0.29, 1) - 0.29
            return _beam(d, max(w * 0.35, 0.46 * self.dy), tail * 0.8, aay) * _clip(
                2.1 * self.col
            )
        if kind == "radar":
            if self.panel:
                angle = 1 - self.angle if reverse or inward else self.angle
                d = _repeat(angle - p + 0.62, 1) - 0.62
                echo = _beam(
                    d, max(0.009, w * 0.26), tail * 0.58, max(0.004, aa * 0.38)
                )
                return (
                    echo
                    * _clip((1.0 - self.rad) / max(0.08, aa))
                    * (0.48 + 0.52 * self.rad)
                )
            return _beam(x - (0.5 - 0.45 * cos(tau * p)), half * 0.6, tail, aa)
        raise ValueError("Unknown layer kind.")

    def draw(self, output, levels, params, dt, speed, depth):
        o = self.o
        events = self.signal(levels, dt, speed, params.get("markers"))
        if not events and self.trail is None:
            return
        light = None
        for phase, power, hits in events:
            # Hit-only trajectories finish even if the triggering sound is
            # brief. The release is finite. A held note never loops a hit.
            gain = power
            if o["trigger"] != "level":
                gain *= min(1.0, (1 - phase) * 7.0)
            field = self.paint(phase, power, hits) * gain
            light = field if light is None else np.maximum(light, field)
        if self.trail is not None:
            self.trail *= exp(-dt / (0.006 + 0.00094 * o["tail"]))
            if light is None:
                if self.trail.max() < 0.002:
                    self.trail = None
                    return
                light = self.trail
            else:
                light = np.maximum(light, self.trail)
        if o["tail"]:
            self.trail = light
        release = min(1.0, (0.68 - self.quiet) / 0.14)
        alpha = (_clip(light * depth * release) * (o["opacity"] * 0.01)).reshape(
            *self.shape, 1
        )
        target = output[self.ys, self.xs, :]
        mode = o["blend"]
        if mode == "cut":
            target *= 1 - alpha
            return
        colour = o["colour"]
        if colour == "palette":
            palette = params.get("ramp")
            if palette is None:
                palette = params["palette"]
            # Motion can rotate a palette in place between consecutive frames.
            if self.palette is None or not np.array_equal(self.palette, palette):
                self.palette = palette.copy()
                self.gradient = ramp(palette, self.x).reshape(*self.shape, 3)
            rgb = self.gradient
        elif colour == "fixed":
            rgb = self.colour
        else:
            rgb = params["palette"][_SLOT[colour]]
        tinted = rgb * alpha
        if mode == "add":
            np.minimum(1.0, target + tinted, out=target)
        elif mode == "over":
            target *= 1 - alpha
            target += tinted
        elif mode == "max":
            np.maximum(target, tinted, out=target)
        elif mode == "screen":
            target += (1 - target) * tinted


def render(n, rows, elapsed, dt, m, params, state):
    """Return linear RGB values in logical row order. Output limits apply later."""
    if (
        type(n) is not int
        or type(rows) is not int
        or not 1 <= n <= 4096
        or rows < 1
        or n % rows
    ):
        raise ValueError("Use complete rows of 1 to 4096 LEDs.")
    recipe = params.get("composition", DEFAULT)
    if not recipe:
        validate(recipe)
        state.pop("composer", None)
        return np.zeros((n, 3))
    cache = state.get("composer")
    if cache is None or cache[:2] != (n, rows) or cache[2] != recipe:
        validate(recipe)
        panel = recipe["layout"] == "matrix" and rows > 1
        height = rows if panel else 1
        width = n // rows if panel or n != rows else n
        layers = [
            _Layer(o, width, height, panel)
            for o in recipe["layers"]
            if not o["mute"] and o["opacity"]
        ]
        cache = state["composer"] = (n, rows, deepcopy(recipe), width, height, layers)
    _, _, _, width, height, layers = cache
    output = np.zeros((height, width, 3))
    levels = tuple(
        max(0.0, min(1.0, float(m.get(k, 0.0))))
        for k in ("kick", "bass", "mid", "high", "level", "loudness", "spectral")
    )
    # Keep the classic seven axes intact for pre-existing designs. The host
    # supplies the extra nine independently gated, time-aligned inputs.
    levels += params.get("layer_inputs", (0.0,) * 9)
    speed = (0.25 + 1.39 * params.get("speed", 0.54)) / 0.37
    depth = 0.56 + 0.68 * params.get("intensity", 0.65)
    # Motion scales trajectory time. Edge detection, decay and the silence
    # cut-off use actual frame time when supplied by the host.
    delta = min(0.32, max(0.0, float(params.get("composer_dt", dt))))
    if delta:
        speed *= min(0.32, max(0.0, float(dt))) / delta
    for layer in layers:
        layer.draw(output, levels, params, delta, speed, depth)
    frame = output.reshape(-1, 3)
    return np.tile(frame, (n // width, 1)) if height == 1 and n != width else frame
