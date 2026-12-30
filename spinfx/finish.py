"""Per-look spatial and colour processing, prior to physical strip mapping."""

import math
import re

import numpy as np

DEFAULT = {}
SCHEMA = []


def _slider(group, key, label, value, lo, hi, step, unit, help_text):
    DEFAULT[key] = value
    SCHEMA.append(
        dict(
            key=key,
            label=label,
            group=group,
            min=lo,
            max=hi,
            step=step,
            unit=unit,
            help=help_text,
        )
    )


_slider(
    "Layout",
    "grouping",
    "Pixel groups",
    1,
    1,
    64,
    1,
    " px",
    "Average adjacent LEDs into blocks. A short final group stays on its own row.",
)
_slider(
    "Layout",
    "tiles",
    "Copies per row",
    1,
    1,
    12,
    1,
    "×",
    "Fit several copies of the whole pattern across each row.",
)
_slider(
    "Layout",
    "offset",
    "Starting position",
    0,
    -100,
    100,
    0.1,
    "%",
    "Shift each row by a fraction of its length. Positive moves right before Reverse.",
)
_slider(
    "Layout",
    "drift",
    "Continuous drift",
    0,
    -100,
    100,
    0.5,
    "%/s",
    "Move the entire pattern. At 10% per second it crosses the strip in ten seconds.",
)
_slider(
    "Layout",
    "shear",
    "Panel slant",
    0,
    -100,
    100,
    1,
    "%",
    "On a matrix, offset the bottom row relative to the top and interpolate between them.",
)

_slider(
    "Trails",
    "blur",
    "Horizontal blur",
    0,
    0,
    24,
    1,
    " px",
    "Blend nearby LEDs within each row. Ends stay separate.",
)
_slider(
    "Trails",
    "blur_y",
    "Vertical blur",
    0,
    0,
    12,
    1,
    " px",
    "On a matrix, blend adjacent rows without joining the top and bottom.",
)
_slider(
    "Trails",
    "rise",
    "Fade in",
    0,
    0,
    400,
    5,
    " ms",
    "Time for a rising channel to reach half its target. Raise to soften sharp attacks.",
)
_slider(
    "Trails",
    "trail",
    "Afterglow",
    0,
    0,
    1200,
    5,
    " ms",
    "Time for a falling channel to travel halfway to its target. Zero drops immediately.",
)

DEFAULT["background"] = "#354277"
SCHEMA.append(
    dict(
        key="background",
        label="Background",
        group="Colour",
        type="color",
        help="Pick the colour behind the effect, then raise Background level.",
    )
)
_slider(
    "Colour",
    "background_level",
    "Background level",
    0,
    0,
    100,
    1,
    "%",
    "Fill dark areas with the background colour. Bright peaks keep their own colour.",
)
DEFAULT["background_mode"] = "fill"
SCHEMA.append(
    dict(
        group="Colour",
        key="background_mode",
        label="Background blend",
        options=dict(
            fill="Fill shadows",
            add="Add",
            empty="Empty pixels",
            screen="Screen",
            max="Lighten",
        ),
        help="Add mixes all channels. Empty pixels fills only unlit pixels. Screen preserves bright detail.",
    )
)
_slider(
    "Colour",
    "saturation",
    "Saturation",
    100,
    0,
    200,
    1,
    "%",
    "Zero converts to grey. Above 100% pushes colours further away from grey.",
)
_slider(
    "Colour",
    "hue",
    "Hue shift",
    0,
    -180,
    180,
    1,
    "°",
    "Rotate the effect colours without editing the palette. +120° takes red to green.",
)

_slider(
    "Colour motion",
    "cycle",
    "Hue rotation",
    0,
    -90,
    90,
    0.5,
    "°/s",
    "Spin through the colour wheel. A rate of 12° per second loops in 30 seconds.",
)
DEFAULT["source"] = "bass"
SCHEMA.append(
    dict(
        key="source",
        label="Motion source",
        group="Colour motion",
        options=dict(
            kick="Sub & kick",
            bass="Bass",
            mid="Mids",
            high="Treble",
            beat="Beat envelope",
            level="Overall level",
        ),
        help="Select the signal for Audio hue and Audio drift after the sound mix.",
    )
)
_slider(
    "Colour motion",
    "audio_hue",
    "Audio hue",
    0,
    -180,
    180,
    1,
    "°",
    "Bend the hue by this much at a full signal and return as the sound fades.",
)
_slider(
    "Colour motion",
    "audio_drift",
    "Audio drift",
    0,
    -100,
    100,
    0.5,
    "%/s",
    "Add travel speed at a full signal. Use a negative value to slow or reverse drift.",
)
_slider(
    "Colour motion",
    "response",
    "Motion smoothing",
    100,
    20,
    1000,
    5,
    " ms",
    "Set how quickly both audio controls follow changes. Higher values ease the motion.",
)

_slider(
    "Balance",
    "gamma",
    "Gamma",
    1,
    0.5,
    3,
    0.05,
    "",
    "Above 1 deepens midtones. Below 1 brings out faint detail.",
)
for key in ("red", "green", "blue"):
    _slider(
        "Balance",
        key,
        key.title() + " gain",
        100,
        0,
        150,
        1,
        "%",
        "Correct the " + key + " channel after gamma and before output brightness.",
    )


def validate(settings):
    if type(settings) is not dict or settings.keys() != DEFAULT.keys():
        raise ValueError("Incomplete styling settings.")
    for spec in SCHEMA:
        value = settings[spec["key"]]
        if spec.get("type") == "color":
            valid = type(value) is str and re.fullmatch(r"#[0-9a-fA-F]{6}", value)
        elif "options" in spec:
            valid = type(value) is str and value in spec["options"]
        else:
            valid = type(value) in (float, int) and spec["min"] <= value <= spec["max"]
            if spec["step"] >= 1:
                valid = valid and type(value) is int
        if not valid:
            raise ValueError("Check " + spec["label"] + ".")
    return settings


def _blur(x, radius, axis):
    """Truncated box average. Never combine the two ends of a row or column."""
    y = x.swapaxes(0, axis)
    if len(y) == 1:
        return x
    idx = np.arange(len(y))
    left = np.maximum(0, idx - radius)
    right = np.minimum(len(y), idx + radius + 1)
    total = np.empty((len(y) + 1, *y.shape[1:]), dtype=float)
    total[0] = 0
    np.cumsum(y, axis=0, out=total[1:])
    return ((total[right] - total[left]) / (right - left)[:, None, None]).swapaxes(
        0, axis
    )


def _hue(rgb, angle):
    """Vectorised HSV rotation in RGB units. Preserve the min and max per pixel."""
    r, g, b = rgb.T
    low = np.minimum(np.minimum(r, g), b)
    high = np.maximum(np.maximum(r, g), b)
    span = high - low
    numer = np.where(high == r, g - b, np.where(high == g, b - r, r - g))
    hue = numer / np.where(span == 0, 1, span)
    hue += np.where(high == r, 0, np.where(high == g, 2, 4))
    hue = (hue + angle / 60) % 6
    # Distance from the red, green and blue hue sectors on the wheel.
    out = np.empty_like(rgb, dtype=float)
    for channel, centre in enumerate((0, 2, 4)):
        d = np.abs(hue - centre)
        out[:, channel] = low + span * np.clip(2 - np.minimum(d, 6 - d), 0, 1)
    return out


class Finish:
    """One instance per preview or physical look, with independent motion and trails."""

    def __init__(self, settings):
        self.s = s = validate(settings).copy()
        self.neutral = s == DEFAULT
        self.bg = np.array(list(bytes.fromhex(s["background"][1:]))) * (
            s["background_level"] / 25500
        )
        self.balance = np.array([s[k] for k in ("red", "green", "blue")]) / 100
        self.motion = self.rotation = self.position = 0.0
        self.previous = None
        self.geometry = None

    def _layout(self, rgb, rows, shift):
        s = self.s
        panel = rgb.reshape(rows, -1, 3)
        w = panel.shape[1]
        tiles = min(s["tiles"], w)
        if self.geometry != (rows, w):
            self.geometry = (rows, w)
            self.previous = None
            self.index = np.arange(w, dtype=float)
            if s["shear"] and rows > 1:
                self.index = self.index - (
                    np.linspace(0, 1, rows)[:, None] * w * s["shear"] / 100
                )
            self.row_idx = np.arange(rows)[:, None]
        if w > 1 and (shift or tiles > 1 or (s["shear"] and rows > 1)):
            # Area sampling preserves narrow beams as copies compress them. A
            # fractional shift blends neighbouring windows, including at the seam.
            if tiles > 1:
                window = panel.copy()
                for i in range(1, tiles):
                    window += np.roll(panel, -i, axis=1)
                panel = window / tiles
            x = (self.index - shift * w) * tiles
            base = np.floor(x)
            frac = (x - base)[..., None]
            left = base.astype(np.intp) % w
            start = panel[self.row_idx, left]
            panel = start + (panel[self.row_idx, (left + 1) % w] - start) * frac
        if s["blur"]:
            panel = _blur(panel, s["blur"], 1)
        if s["blur_y"]:
            panel = _blur(panel, s["blur_y"], 0)
        if s["grouping"] > 1:
            starts = np.arange(0, w, s["grouping"])
            lengths = np.minimum(s["grouping"], w - starts)
            means = np.add.reduceat(panel, starts, axis=1) / lengths[None, :, None]
            panel = np.repeat(means, lengths, axis=1)
        return panel.reshape(-1, 3)

    def apply(self, frame, a, dt, rows):
        if self.neutral:
            return frame
        s = self.s
        dt = max(0.0, dt)
        if s["audio_hue"] or s["audio_drift"]:
            target = min(1, max(0, a[s["source"]]))
            self.motion += (target - self.motion) * -math.expm1(
                -1000 * dt / s["response"]
            )
        shift = self.position + s["offset"] / 100
        angle = (self.rotation + s["hue"] + self.motion * s["audio_hue"]) % 360
        self.position = (
            self.position + dt * (s["drift"] + self.motion * s["audio_drift"]) / 100
        ) % 1
        self.rotation = (self.rotation + dt * s["cycle"]) % 360

        rgb = self._layout(frame, rows, shift)
        if angle:
            rgb = _hue(rgb, angle)
        if s["saturation"] != 100:
            grey = rgb @ np.array([0.2126, 0.7152, 0.0722])
            rgb = np.maximum(
                0, grey[:, None] + (rgb - grey[:, None]) * (s["saturation"] / 100)
            )

        if s["rise"] or s["trail"]:
            if self.previous is None:
                self.previous = np.zeros_like(rgb)
            up = math.exp2(-1000 * dt / s["rise"]) if s["rise"] else 0
            down = math.exp2(-1000 * dt / s["trail"]) if s["trail"] else 0
            rgb = rgb + (self.previous - rgb) * np.where(rgb > self.previous, up, down)
            self.previous = rgb.copy()

        if s["background_level"]:
            mode = s["background_mode"]
            if mode == "add":
                rgb = rgb + self.bg
            elif mode == "empty":
                rgb = np.where(
                    np.max(rgb, axis=1, keepdims=True) < 1 / 255, self.bg, rgb
                )
            elif mode == "screen":
                rgb = rgb + (1 - np.clip(rgb, 0, 1)) * self.bg
            elif mode == "max":
                rgb = np.maximum(rgb, self.bg)
            else:
                rgb = (
                    rgb
                    + (1 - np.clip(np.max(rgb, axis=1, keepdims=True), 0, 1)) * self.bg
                )
        if s["gamma"] != 1:
            rgb = np.power(np.maximum(rgb, 0), s["gamma"])
        return rgb * self.balance
