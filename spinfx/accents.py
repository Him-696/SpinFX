"""Optional post-processing in logical LED space. Each Look owns its transients."""

import math
import numpy as np

sources = dict(
    off="Off", kick="Kick", bass="Bass", low="Kick or bass", mid="Mids", high="Treble"
)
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
        sources,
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


class Accents:
    def __init__(self, o):
        s = self.s = o["focus"]
        self.active = s["span"] != 100 or s["floor"] or s["spark"] != "off"
        self.loc = None
        self.slide = self.last = self.low = self.wait = 0.0
        self.ready = True
        if not self.active:
            return
        stops = [c for _, c in o["stops"]] or o["palette"]
        tint = dict(
            start=stops[0],
            tip=stops[-1],
            ice="#71dfff",
            gold="#ffb342",
            white="#ffffff",
        )[s["spark_colour"]]
        self.tint = np.frombuffer(bytes.fromhex(tint[1:]), dtype=np.uint8) / 255.0

    def apply(self, frame, m, dt, rows):
        if not self.active:
            return frame
        s = self.s
        n = len(frame)
        w = n // rows
        if w == 1:
            w, rows = n, 1
        if self.loc != (w, rows):
            self.loc = (w, rows)
            self.count = min(w, s["pieces"])
            self.step = self.count / w
            self.u = np.tile(((np.arange(w) + 0.5) * self.step) % 1, rows)
            self.stars = np.zeros(n)
            self.rng = np.random.default_rng(712)
        d = max(0, dt)

        def band(key):
            return min(1, max(0, m.get(key, 0)))

        window = 1.0
        if s["span"] < 100:
            width = max(self.step, s["span"] * 0.01)
            target = s["anchor"] * 0.01
            if s["travel"] != "off":
                v = (
                    max(band("kick"), band("bass"))
                    if s["travel"] == "low"
                    else band(s["travel"])
                )
                self.slide += (v - self.slide) * (-math.expm1(-d / 0.068))
                target += (1 - target) * self.slide
            centre = width * 0.5 + (1 - width) * target
            edge = width * 0.5 - abs(self.u - centre)
            feather = s["feather"] * 0.01 * width
            window = (
                np.clip(edge / max(self.step, feather) + 0.5, 0, 1)
                if feather
                else (
                    (self.u >= centre - width * 0.5 - 1e-9)
                    & (self.u < centre + width * 0.5 - 1e-9)
                ).astype(float)
            )
            window = window[:, None]
        if s["floor"]:
            frame = frame * np.clip(
                (frame.max(axis=1, keepdims=True) - s["floor"] * 0.01) * 14, 0, 1
            )
        body = frame * window
        if s["spark"] == "off":
            return body
        # Detect rises separately, so a sustained bass line cannot hide a kick.
        keys = ("kick", "bass") if s["spark"] == "low" else (s["spark"],)
        v = np.array([band(k) for k in keys])
        delta = np.maximum(v - self.low, (v - self.last) * 1.3)
        self.low = self.low + (v - self.low) * (-math.expm1(-d / 0.105))
        self.last = v
        threshold = 0.036 + 0.0036 * (100 - s["trigger"])
        edge = (delta > threshold) & self.ready
        self.ready = (~edge & self.ready) | (delta < threshold * 0.38)
        self.wait -= d
        self.stars = np.maximum(0, self.stars - d * 1000 / s["life"])
        if edge.any() and self.wait <= 0:
            self.wait = 0.058
            self.stars[
                self.rng.choice(
                    n, max(1, round(s["scatter"] * 0.01 * n)), replace=False
                )
            ] = 1.0
        sparks = (self.stars**2)[:, None] * self.tint
        if s["scope"] == "window":
            sparks *= window
        if s["scope"] == "gaps":
            sparks *= 1 - window
        return np.maximum(body, sparks)
