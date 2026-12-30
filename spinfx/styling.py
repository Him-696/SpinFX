"""Post-effect lenses, split toning and pixel-level masks in logical LED space."""

import math
import re

import numpy as np

DEFAULT = {}
SCHEMA = []


def _field(group, key, label, default, spec, hint):
    DEFAULT[key] = default
    field = dict(group=group, key=key, label=label, help=hint)
    if isinstance(spec, dict):
        field["options"] = spec
    elif spec == "color":
        field["type"] = "color"
    else:
        field.update(min=spec[0], max=spec[1], step=1, unit=spec[2])
    SCHEMA.append(field)


_PERCENT = (0, 100, "%")
_ANGLE = (-180, 180, "°")
_field(
    "Lens",
    "projection",
    "Projection",
    "flat",
    dict(flat="Original", fold="Accordion", kaleido="Kaleidoscope", ripple="Ripple"),
    "Fold a strip back and forth, reflect a matrix into petals, or bend the spacing into waves.",
)
_field(
    "Lens",
    "facets",
    "Facets",
    4,
    (2, 12, ""),
    "Set folds, petal pairs or ripples. Short displays use fewer to keep details visible.",
)
_field(
    "Lens",
    "zoom",
    "Zoom",
    100,
    (50, 250, "%"),
    "Magnify the centre. Zooming out reflects the picture at the edges.",
)
_field(
    "Lens",
    "angle",
    "Lens angle",
    0,
    _ANGLE,
    "Rotate a panel clockwise. On a strip, shift the lens along its length.",
)
_field(
    "Lens",
    "lens_mix",
    "Lens mix",
    100,
    _PERCENT,
    "Blend the lens with the original pattern. Reduce this to bring back fine detail.",
)

_field(
    "Sound response",
    "source",
    "Lens signal",
    "beat",
    dict(
        beat="Beat",
        kick="Sub & kick",
        bass="Bass",
        mid="Mids",
        high="Treble",
        level="Overall level",
    ),
    "Drives zoom, swing and the duotone split after the sound mix.",
)
_field(
    "Sound response",
    "smoothing",
    "Lens smoothing",
    150,
    (45, 1000, "ms"),
    "Higher values let the lens and colour split glide between notes.",
)
_field(
    "Sound response",
    "pulse",
    "Audio zoom",
    0,
    (-65, 150, "%"),
    "Expand on a hit or use a negative amount to pull the picture away.",
)
_field(
    "Sound response",
    "swing",
    "Audio swing",
    0,
    _ANGLE,
    "Turn a panel or slide a strip as the signal rises. The lens returns as it falls.",
)

_field(
    "Duotone",
    "tint",
    "Duotone mix",
    0,
    _PERCENT,
    "Recolour each pixel by its brightness. Raise this to use the two tints below.",
)
_field(
    "Duotone",
    "shadows",
    "Shadow tint",
    "#4670ff",
    "color",
    "Colour the dim parts of the pattern. Unlit pixels stay dark.",
)
_field(
    "Duotone",
    "lights",
    "Highlight tint",
    "#ffbb51",
    "color",
    "Colour brighter pixels. Choose a darker tint to tame the strongest peaks.",
)
_field(
    "Duotone",
    "split",
    "Colour split",
    50,
    _PERCENT,
    "Brightness at the middle of the blend. Raise it to reserve the highlight tint for peaks.",
)
_field(
    "Duotone",
    "width",
    "Blend width",
    50,
    (5, 100, "%"),
    "Narrow the blend for graphic contours or widen it for a soft wash.",
)
_field(
    "Duotone",
    "split_drive",
    "Audio split",
    0,
    (-75, 75, "%"),
    "Move the split with the lens signal. Negative values spread the highlight tint on a hit.",
)

_field(
    "Pixel texture",
    "mask",
    "Texture",
    "off",
    dict(off="Off", bars="Ribs", dots="Dot grid", diagonal="Diagonal", rings="Rings"),
    "Lay soft stripes, dots or rings over the image. On a strip these become repeating accents.",
)
_field(
    "Pixel texture",
    "depth",
    "Texture depth",
    55,
    _PERCENT,
    "Dim the spaces between accents. Zero leaves every LED at its original level.",
)
_field(
    "Pixel texture",
    "pitch",
    "Spacing",
    5,
    (2, 48, "px"),
    "Distance between accents in logical LEDs. Try 3 or 4 on a small matrix.",
)
_field(
    "Pixel texture",
    "weight",
    "Accent width",
    100,
    (25, 200, "%"),
    "Lower values carve out thinner lines and smaller dots.",
)
_field(
    "Pixel texture",
    "phase",
    "Texture offset",
    0,
    (0, 99, "%"),
    "Move the accents through one spacing interval without shifting the underlying effect.",
)


def validate(settings):
    if type(settings) is not dict or settings.keys() != DEFAULT.keys():
        raise ValueError("Incomplete lens and texture settings.")
    for field in SCHEMA:
        value = settings[field["key"]]
        if "options" in field:
            valid = type(value) is str and value in field["options"]
        elif field.get("type") == "color":
            valid = type(value) is str and re.fullmatch(r"#[0-9A-Fa-f]{6}", value)
        else:
            valid = type(value) is int and field["min"] <= value <= field["max"]
        if not valid:
            raise ValueError("Check " + field["label"] + ".")
    return settings


def _coords(length):
    return np.linspace(-1, 1, length) if length > 1 else np.zeros(1)


def _reflect(x):
    """Map any distance onto [0, 1] without a seam at either end."""
    return 1 - np.abs(np.remainder(x, 2) - 1)


def _sample(x, width):
    pos = _reflect(x * 0.5 + 0.5) * (width - 1)
    lo = pos.astype(np.intp)
    return lo, np.minimum(lo + 1, width - 1), (pos - lo)[:, None]


def _mix(a, b, u):
    return a + (b - a) * u


class Style:
    """Each look owns its envelope and one geometry cache. Input frames stay unmodified."""

    def __init__(self, settings):
        s = self.s = validate(settings).copy()
        self.lens = s["lens_mix"] and (
            s["projection"] != "flat"
            or s["zoom"] != 100
            or s["angle"]
            or s["pulse"]
            or s["swing"]
        )
        self.moving = self.lens and (s["pulse"] or s["swing"])
        self.follow = self.moving or (s["tint"] and s["split_drive"])
        self.texture = s["mask"] != "off" and s["depth"]
        self.neutral = not (self.lens or s["tint"] or self.texture)
        self.signal = 0.0
        self.size = None
        if s["tint"]:
            self.low, self.high = [
                np.frombuffer(bytes.fromhex(s[key][1:]), dtype=np.uint8) / 255.0
                for key in ("shadows", "lights")
            ]

    def _grid(self, w, h):
        # A one-column panel uses the same projection as a strip of that length.
        s = self.s
        self.size = (w, h)
        self.sampler = None
        self.footprint = None
        self.mask = None
        if self.lens:
            self.x, self.y = np.tile(_coords(w), h), np.repeat(_coords(h), w)
            self.count = min(s["facets"], max(1, (w - 1) // 2))
            self.radius = np.hypot(self.x, self.y)
            self.polar = np.arctan2(self.y, self.x)
            # Downsampling several copies can entirely miss a travelling one-LED
            # beam. Average its source footprint along x before compressing it.
            compression = self.count if s["projection"] == "fold" else 1
            if h == 1 and s["projection"] == "kaleido":
                compression = math.ceil(max(1, self.count / 2) * math.pi)
            if compression > 1 and w > 2:
                radius = min(compression // 2, (w - 1) // 2)
                pos = np.arange(w)
                lo = np.maximum(pos - radius, 0)
                hi = np.minimum(pos + radius + 1, w)
                self.footprint = lo, hi, (hi - lo)[None, :, None]
        if self.texture:
            u, v = np.tile(np.arange(w), h), np.repeat(np.arange(h), w)
            spacing = s["pitch"]
            phase = s["phase"] / 100

            def wave(t):
                return 0.5 + 0.5 * np.cos(math.tau * (t / spacing - phase))

            if s["mask"] == "rings":
                light = wave(np.hypot(u - (w - 1) / 2, v - (h - 1) / 2))
            elif s["mask"] == "diagonal":
                light = (
                    wave((u + v) / math.sqrt(2))
                    if h > 1
                    else wave(u + np.sin(u / spacing))
                )
            elif s["mask"] == "dots":
                light = wave(u) * wave(v) if h > 1 else wave(u) ** 2
            else:
                light = wave(u)
            self.mask = (1 - (1 - light ** (100 / s["weight"])) * s["depth"] / 100)[
                :, None
            ]

    def _map(self):
        """Build inverse maps for bilinear sampling in normalised logical coordinates."""
        s = self.s
        w, h = self.size
        count = self.count
        z = s["zoom"] * 0.01 * (1 + s["pulse"] * self.signal * 0.01)
        angle = math.radians(s["angle"] + s["swing"] * self.signal)
        if h > 1:
            c, b = math.cos(angle), math.sin(angle)
            x = (c * self.x + b * self.y) / z
            y = (-b * self.x + c * self.y) / z
        else:
            x = (self.x - angle / math.pi) / z
            y = self.y
        if s["projection"] == "fold":
            x = (x + 1) * count - 1
        elif s["projection"] == "kaleido":
            if h == 1:
                # Equal wings share the same centre. Curved spacing unlike accordion.
                x = 1 - 2 * np.abs(np.sin(x * max(1, count / 2) * math.pi / 2))
            else:
                count = min(count, max(1, h // 2))
                a = (self.polar - angle) * count / math.pi
                # Limit angular motion at the singularity at the centre.
                x = (2 * _reflect(a) - 1) * np.minimum(1, self.radius * min(w, h) / 3)
                y = 2 * self.radius / (math.sqrt(2) * z) - 1
        elif s["projection"] == "ripple":
            # A bounded stretch changes spacing without disconnecting adjacent LEDs.
            if h == 1:
                x = x + 0.30 / count * np.sin(x * count * math.pi)
            else:
                r = (self.radius / z) * count * math.pi
                scale = 1 + 0.8 * np.sinc(r / math.pi)
                x, y = x * scale, y * scale
        left, right, fx = _sample(x, w)
        if h == 1:
            return left, right, fx, None
        top, bottom, fy = _sample(y, h)
        return left, right, fx, (top * w, bottom * w, fy)

    def _project(self, rgb):
        if self.moving or self.sampler is None:
            self.sampler = self._map()
        left, right, fx, rows = self.sampler
        src = rgb
        if self.footprint is not None:
            lo, hi, length = self.footprint
            w, h = self.size
            sums = np.empty((h, w + 1, 3), dtype=float)
            sums[:, 0] = 0
            np.cumsum(rgb.reshape(h, w, 3), axis=1, out=sums[:, 1:])
            src = ((sums[:, hi] - sums[:, lo]) / length).reshape(-1, 3)
        if rows is None:
            warped = _mix(src[left], src[right], fx)
        else:
            top, bottom, fy = rows
            a = _mix(src[top + left], src[top + right], fx)
            b = _mix(src[bottom + left], src[bottom + right], fx)
            warped = _mix(a, b, fy)
        return (
            warped
            if self.s["lens_mix"] == 100
            else _mix(rgb, warped, self.s["lens_mix"] / 100)
        )

    def apply(self, frame, m, dt, render_rows):
        if self.neutral:
            return frame
        s = self.s
        if self.follow:
            target = max(0.0, min(1.0, m[s["source"]]))
            self.signal += (target - self.signal) * -math.expm1(
                -max(dt, 0) * 1000 / s["smoothing"]
            )
        w, h = len(frame) // render_rows, render_rows
        if w == 1:
            w, h = h, 1
        if (self.lens or self.texture) and self.size != (w, h):
            self._grid(w, h)
        rgb = self._project(frame) if self.lens else frame
        if s["tint"]:
            peak = np.maximum(0, np.max(rgb, axis=1, keepdims=True))
            centre = min(100, max(0, s["split"] + self.signal * s["split_drive"]))
            blend = np.clip((peak * 100 - centre) / s["width"] + 0.5, 0, 1)
            blend = blend * blend * (3 - 2 * blend)
            tint = _mix(self.low, self.high, blend)
            rgb = _mix(rgb, peak * tint, s["tint"] * 0.01)
        if self.texture:
            rgb = rgb * self.mask
        return rgb
