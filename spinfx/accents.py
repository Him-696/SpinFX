"""Optional post-processing in logical LED space. Each Look owns its transients."""

import math
import numpy as np

sources = dict(
    off="Off", kick="Kick", bass="Bass", low="Kick or bass", mid="Mids", high="Treble"
)
layer_sources = dict(sources, level="All sound", pulse="Beat", downbeat="Downbeat",
                     transient="Transient", loudness="Loudness", spectral="Spectrum")
CUES = dict(pulse="beat", downbeat="downbeat", transient="transient")
FIELDS = [
    (
        "Lit sections",
        "span",
        "Lit width",
        100,
        (5, 100, 1, "%"),
        "Keep part of each section dark. Start at 35% for narrow islands of light.",
    ),
    (
        "Lit sections",
        "pieces",
        "Sections",
        1,
        (1, 16, 1, ""),
        "Repeat the window along the strip. Four gives you four separate pools of light.",
    ),
    (
        "Lit sections",
        "anchor",
        "Position",
        50,
        (0, 100, 1, "%"),
        "Place each window on the left, centre or right. Lower Lit width first to make room.",
    ),
    (
        "Lit sections",
        "travel",
        "Move on sound",
        "off",
        sources,
        "Slide each window across the strip as this band rises. Try Mids with Position at 10%.",
    ),
    (
        "Lit sections",
        "feather",
        "Fade edges",
        12,
        (0, 50, 1, "%"),
        "Soften the sides of each window. Set to zero for clean cuts.",
    ),
    (
        "Lit sections",
        "floor",
        "Black out dim pixels",
        0,
        (0, 90, 1, "%"),
        "Remove faint background light before brightness is applied. Try 15% to make the beat clearer.",
    ),
    (
        "Hit glitter",
        "spark",
        "Trigger",
        "off",
        layer_sources,
        "Scatter sparks on new hits in this band. Kick or bass listens to either one. A muted band stays silent.",
    ),
    (
        "Hit glitter",
        "scatter",
        "Spark density",
        4,
        (1, 25, 1, "%"),
        "Set the share of pixels that can sparkle on one hit. Start low on a long strip.",
    ),
    (
        "Hit glitter",
        "life",
        "Spark lifetime",
        210,
        (50, 900, 5, "ms"),
        "Set how long the sparks take to disappear. Lower it if quick beats blend together.",
    ),
    (
        "Hit glitter",
        "spark_colour",
        "Spark colour",
        "tip",
        dict(
            tip="Last palette colour",
            start="First palette colour",
            white="White",
            ice="Ice blue",
            gold="Warm gold",
        ),
        "Use the end of your gradient or add a contrasting colour.",
    ),
    (
        "Hit glitter",
        "scope",
        "Where to sparkle",
        "all",
        dict(all="Whole strip", window="Inside lit sections", gaps="In the gaps"),
        "Choose whether sparks can fill the dark spaces. Use a width below 100% to create gaps.",
    ),
    (
        "Hit glitter",
        "trigger",
        "Sensitivity",
        55,
        (1, 100, 1, "%"),
        "Raise this to catch quieter hits. Reduce it if the same note triggers twice.",
    ),
]


def _mix(group, key, start):
    return (group, key + "_mix", group + " mix", start, (0, 100, 1, "%"),
            "Blend this layer over the main effect. Zero leaves the other layers unchanged.")


LAYER_FIELDS = [
    _mix("Hit glitter", "glitter", 100),
    ("Bass chase", "chase", "Chase trigger", "off", layer_sources,
     "Each new hit sends a beam down the strip. Fast pairs of hits launch separate beams."),
    _mix("Bass chase", "chase", 62),
    ("Bass chase", "chase_ms", "Crossing time", 440, (120, 1600, 10, "ms"),
     "Time for a beam to reach the opposite end. Try 500 ms at 120 BPM."),
    ("Bass chase", "chase_dir", "Beam direction", "alternate",
     dict(forward="Forward", reverse="Reverse", alternate="Alternate", out="Centre out"),
     "Alternate swaps ends on each hit. Centre out sends two mirrored beams."),
    ("Voice trail", "trail", "Trail source", "off", layer_sources,
     "Mids make a ribbon follow syllables and midrange instruments. This does not isolate vocals."),
    _mix("Voice trail", "trail", 52),
    ("Voice trail", "trail_ms", "Trail lifetime", 390, (80, 1400, 10, "ms"),
     "Time for the last painted point to fade. Shorten it to separate quick phrases."),
    ("Islands", "islands", "Island trigger", "off", layer_sources,
     "Each attack lights the next pool. The previous pool fades independently."),
    _mix("Islands", "islands", 48),
    ("Islands", "island_count", "Number of islands", 4, (2, 12, 1, ""),
     "Divide the width into pools without cutting holes in the main effect."),
    ("Full-width pulse", "wash", "Pulse trigger", "off", layer_sources,
     "Lift the entire strip briefly on each hit. Try Beat for a gentle pulse."),
    _mix("Full-width pulse", "wash", 22),
    ("Full-width pulse", "wash_ms", "Pulse lifetime", 180, (50, 800, 10, "ms"),
     "Time for a pulse to disappear. Shorten it if the next beat arrives too soon."),
]
FIELDS.extend(LAYER_FIELDS)


class _Detector:
    """Consume each cue once per layer. Keep the two low-band detectors independent."""
    def __init__(self, source, threshold):
        self.source = source
        self.threshold = threshold
        self.keys = ("kick", "bass") if source == "low" else (source,)
        self.history = {k: (0., 0., True) for k in self.keys}
        self.count = 0
        self.wait = 0.

    def read(self, m, dt):
        self.wait = max(0., self.wait - dt)
        cue = CUES.get(self.source)
        counts = (m.get("music") or {}).get("counts") or {}
        event = 0.
        level = 0.
        fresh = not m.get("attack_expired")
        for k in self.keys:
            v = min(1., max(0., m.get(k, m.get("beat", 0.) if k == "pulse" else 0.)))
            level = max(level, v)
            if cue in counts:
                count = counts[cue]
                if count != self.count and v > .05:
                    event = v
                self.count = count
                continue
            last, baseline, ready = self.history[k]
            rise = max(v - baseline, 1.3 * (v - last))
            edge = rise > self.threshold and ready
            if edge:
                event = max(event, v)
            ready = (not edge and ready) or rise < self.threshold * .38
            baseline += (v - baseline) * (-math.expm1(-dt / .105))
            self.history[k] = (v, baseline, ready)
        if event and not self.wait and fresh:
            self.wait = .058
            return event, level
        return 0., level if fresh else 0.


class Accents:
    """Draw in logical space, before mapping, channel extraction and device limits."""
    def __init__(self, o):
        s = self.s = o["focus"]
        # Only the Studio preview requests per-layer measurements. A sender never
        # allocates a meter or scans the frame a second time.
        self.preview_levels = None
        self.layers = {}
        for name in ("spark", "chase", "trail", "islands", "wash"):
            mix = s[("glitter" if name == "spark" else name) + "_mix"]
            if s[name] != "off" and mix:
                threshold = .036 + .0036 * (100 - s["trigger"]) if name == "spark" else .119
                self.layers[name] = (_Detector(s[name], threshold), mix * .01)
        self.mask = s["span"] != 100 or s["floor"]
        self.active = self.mask or bool(self.layers)
        self.slide = self.skipped = 0.
        self.loc = None
        if not self.active:
            return
        stops = [c for _, c in o["stops"]] or o["palette"]
        def rgb(hex_code):
            return np.frombuffer(bytes.fromhex(hex_code[1:]), dtype=np.uint8) / 255.
        self.colours = np.asarray([rgb(c) for c in stops])
        self.tint = rgb(dict(start=stops[0], tip=stops[-1], ice="#71dfff",
                             gold="#ffb342", white="#ffffff")[s["spark_colour"]])

    def skip(self, seconds):
        self.skipped += max(0., seconds)

    def _layout(self, w, rows):
        self.loc = (w, rows)
        self.step = min(w, self.s["pieces"]) / w
        self.u = np.tile(((np.arange(w) + .5) * self.step) % 1, rows)
        self.x = np.tile(np.linspace(0., 1., w), rows) if w > 1 else np.array([.5])
        self.y = np.repeat((np.arange(rows) + .5) / rows, w)
        self.stars = np.zeros(w * rows)
        self.rng = np.random.default_rng(712)
        self.beams = []
        self.hits = 0
        self.ribbon = np.zeros(w * rows)
        self.head = None
        self.cells = np.zeros(min(w, self.s["island_count"]))
        self.next_cell = 0
        self.wash_age = math.inf
        self.wash_peak = 0.
        n = len(self.cells)
        pos = np.tile((np.arange(w) + .5) / w, rows) * n
        self.cell_index = pos.astype(int)
        self.cell_x = pos - self.cell_index - .5
        self.cell_y2 = ((self.y - .5) / max(.44, 1 / rows)) ** 2

    def _window(self, m, d):
        s = self.s
        if s["span"] == 100:
            return 1.
        width = max(self.step, s["span"] * .01)
        target = s["anchor"] * .01
        if s["travel"] != "off":
            v = (max(m.get("kick", 0), m.get("bass", 0))
                 if s["travel"] == "low" else m.get(s["travel"], 0))
            self.slide += (min(1., max(0., v)) - self.slide) * (-math.expm1(-d / .068))
            target += (1 - target) * self.slide
        centre = width * .5 + (1 - width) * target
        edge = width * .5 - abs(self.u - centre)
        feather = s["feather"] * .01 * width
        window = (
            np.clip(edge / max(self.step, feather) + .5, 0, 1)
            if feather else (
                (self.u >= centre - width * .5 - 1e-9)
                & (self.u < centre + width * .5 - 1e-9)
            ).astype(float)
        )
        return window[:, None]

    def _glitter(self, event, d, window):
        s, n = self.s, len(self.x)
        scope = {"all": 1., "window": window, "gaps": 1. - window}[s["scope"]]
        self.stars = np.maximum(0., self.stars - d * 1000 / s["life"])
        if event:
            choice = self.rng.choice(n, max(1, round(s["scatter"] * .01 * n)), replace=False)
            # On a short strip every random sample can miss a narrow window.
            # Keep the existing scatter pattern unless the entire hit would vanish.
            if isinstance(scope, np.ndarray) and not np.any(scope[choice] > .1):
                valid = np.flatnonzero(scope > .1)
                if valid.size:
                    choice = self.rng.choice(valid, 1)
            self.stars[choice] = 1.
        return (self.stars**2)[:, None] * self.tint * scope

    def _chase(self, event, d):
        s = self.s
        duration = s["chase_ms"] * .001
        self.beams = [(age + d, strength, direction) for age, strength, direction in self.beams
                      if age + d < duration * 1.24]
        if event:
            direction = s["chase_dir"]
            if direction == "alternate":
                direction = "reverse" if self.hits % 2 else "forward"
            self.hits += 1
            self.beams = self.beams[-3:] + [(0., event, direction)]
        if not self.beams:
            return None
        width = self.loc[0]
        image = np.zeros((len(self.x), 3))
        for age, strength, direction in self.beams:
            x = self.x
            if direction == "reverse":
                x = 1 - x
            elif direction == "out":
                x = abs(2 * x - 1)
            delta = age / duration - x
            # Widen the leading edge enough to remain visible on short runs.
            radius = max(.032, (1.5 if direction == "out" else .82) / max(1, width - 1))
            if width == 1:
                delta = np.array([age / duration])
            head = np.maximum(0., 1 - abs(delta) / radius)
            tail = np.maximum(0., 1 - abs(delta - .09) / .14) ** 2
            glow = (head[:, None] * self.colours[-1] + .64 * tail[:, None] * self.colours[0])
            strength *= max(0., min(1., (1.24 - age / duration) / .24))
            np.maximum(image, glow * strength, out=image)
        return image

    def _trail(self, event, level, d, m):
        s = self.s
        if d * 1000 >= s["trail_ms"]:
            self.head = None
        self.ribbon = np.maximum(0., self.ribbon - d * 1000 / s["trail_ms"])
        if s["trail"] in CUES:
            level = event
        if level > .03:
            # The cursor follows loudness and, for mids, the changing balance
            # of lower vs upper midrange. It never borrows another band.
            pos = .05 + .90 * level
            if s["trail"] == "mid" and "spectrum" in m:
                mids = m["spectrum"][5:11]
                power = float(np.sum(mids))
                if power > 0:
                    pos = .05 + .54 * level + .36 * float(np.sum(mids[3:])) / power
            start = pos if self.head is None else self.head
            self.head = start + (pos - start) * (-math.expm1(-d / .045))
            a, b = sorted((start, self.head))
            distance = np.maximum(0., np.maximum(a - self.x, self.x - b))
            radius = max(.052, 1. / self.loc[0])
            line = np.maximum(0., 1 - distance / radius) * math.sqrt(level)
            if self.loc[1] > 1:
                line *= np.maximum(0., 1 - abs(self.y - (1 - pos)) / max(.19, 1 / self.loc[1]))
            np.maximum(self.ribbon, line, out=self.ribbon)
        else:
            self.head = None
        if not self.ribbon.any():
            return None
        hot = self.ribbon[:, None]
        return hot * (hot * self.colours[-1] + (1 - hot) * self.colours[len(self.colours)//2])

    def _islands(self, event, d):
        self.cells = np.maximum(0., self.cells - d / .32)
        if event:
            self.cells[self.next_cell] = math.sqrt(event)
            self.next_cell = (self.next_cell + 1) % len(self.cells)
        if not self.cells.any():
            return None
        n = len(self.cells)
        idx = self.cell_index
        radius = np.maximum(.22 + .205 * self.cells[idx], .65 * n / self.loc[0])
        distance = (self.cell_x / radius) ** 2 + self.cell_y2
        pool = (np.maximum(0., 1 - distance) * self.cells[idx])[:, None]
        return pool * self.colours[idx % len(self.colours)]

    def _wash(self, event, d):
        self.wash_age += d * 1000 / self.s["wash_ms"]
        if event:
            self.wash_age, self.wash_peak = 0., event
        if self.wash_age >= 1:
            return None
        return self.wash_peak * (1. - self.wash_age) ** 2 * self.colours[-1]

    def apply(self, frame, m, dt, rows, palette=None):
        if not self.active:
            return frame
        if palette is not None:
            # Follow the same live gradient and colour cycling as the base effect.
            self.colours = palette
            if self.s["spark_colour"] == "tip":
                self.tint = palette[-1]
            elif self.s["spark_colour"] == "start":
                self.tint = palette[0]
        w = len(frame) // rows
        if w == 1:
            w, rows = len(frame), 1
        if self.loc != (w, rows):
            self._layout(w, rows)
        d = self.skipped + max(0., dt)
        self.skipped = 0.
        window = self._window(m, d)
        if self.s["floor"]:
            frame = frame * np.clip(
                (frame.max(axis=1, keepdims=True) - self.s["floor"] * .01) * 14, 0, 1
            )
        body = frame * window if self.mask else frame
        light = None
        for name, (detector, strength) in self.layers.items():
            event, level = detector.read(m, d)
            if name == "spark":
                layer = self._glitter(event, d, window)
                if strength == 1.:
                    if self.preview_levels is not None:
                        self.preview_levels[name] = float(np.max(layer))
                    # Original saved glitter uses the brighter value per channel.
                    body = np.maximum(body, layer)
                    continue
            elif name == "chase":
                layer = self._chase(event, d)
            elif name == "trail":
                layer = self._trail(event, level, d, m)
            elif name == "islands":
                layer = self._islands(event, d)
            else:
                layer = self._wash(event, d)
            if layer is not None:
                contribution = layer * strength
                if self.preview_levels is not None:
                    self.preview_levels[name] = min(1., float(np.max(contribution)))
                light = contribution if light is None else light + contribution
        if light is None:
            return body
        # Composite into remaining headroom. Soft-knee overlap keeps the
        # base effect legible when several sources strike together.
        lift = np.minimum(light, .64) + .26 * (1 - np.exp(-np.maximum(0., light - .64) / .26))
        return body + (1 - np.minimum(body, 1.)) * lift
