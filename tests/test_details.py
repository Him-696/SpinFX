"""Per-effect controls must reach the renderer, including imported settings."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import details
import fx_studio
from engine import DRAW
from dsp import reference


def clip(key, opts, n=180, rows=1, duration=30):
    state = {}
    params = dict(
        palette=np.array(
            [
                [0.8, 0.2, 0.1],
                [0.1, 0.9, 0.3],
                [0.5, 0.1, 0.8],
                [0.1, 0.2, 0.9],
                [0.8, 0.3, 0.5],
            ]
        ),
        intensity=0.65,
        speed=0.54,
        details=opts,
        bands=6,
    )
    dt = 1 / 24
    return np.stack(
        [
            DRAW[key](key, n, rows, i * dt, dt, reference(i * dt, dt), params, state)
            for i in range(duration)
        ]
    )


def alternative(field, value):
    if field.get("type") == "color":
        return "#04bdb5"
    if "options" in field:
        return next(k for k in field["options"] if k != value)
    if "max" in field:
        return field["max"] if field["max"] != value else field["min"]
    return not value


class TestDetails(unittest.TestCase):
    def test_every_field_reaches_pixels(self):
        for fx in fx_studio.EFFECTS:
            key = fx["id"]
            rows = 9 if fx["layout"] == "matrix" else 1
            defaults = details.DEFAULT[key]
            details.validate(key, defaults)
            stock = clip(key, {}, rows=rows)
            np.testing.assert_array_equal(stock, clip(key, defaults, rows=rows))
            for field in details.SCHEMA[key]:
                k = field["key"]
                opts = dict(defaults)
                opts[k] = alternative(field, defaults[k])
                if (key, k) == ("bar", "path"):
                    opts[k] = "shuffle"  # Bounce initially matches loop.
                if (key, k) == ("rain", "limit"):
                    opts[k] = 1  # Force overlap within the short clip.
                # A control behind an enable switch is compared with that switch on in both samples.
                baseline = stock
                if key == "equalizer2d" and k in {
                    "frequency_range",
                    "spin_decay",
                    "spin_multiplier",
                }:
                    opts["spin"] = True
                    baseline = clip(key, dict(defaults, spin=True), rows=rows)
                if key == "flame2d" and k == "velocity":
                    opts["spawn_rate"] = 48
                    baseline = clip(key, dict(defaults, spawn_rate=48), rows=rows)
                if k in ("bands", "count") and key in (
                    "digitalrain2d",
                    "equalizer2d",
                    "waterfall2d",
                ):
                    opts[k] = 5
                details.validate(key, opts)
                with self.subTest(effect=key, control=k):
                    changed = clip(key, opts, rows=rows)
                    self.assertTrue(np.isfinite(changed).all())
                    self.assertTrue((np.abs(changed - baseline) > 1 / 255).any())

    def test_bounds(self):
        for key, fields in details.SCHEMA.items():
            for side in ("min", "max"):
                opts = dict(details.DEFAULT[key])
                for field in fields:
                    if side in field:
                        opts[field["key"]] = field[side]
                details.validate(key, opts)
                for n, rows in [(1, 1), (3, 3), (175, 7)]:
                    with self.subTest(effect=key, n=n, bound=side):
                        out = clip(key, opts, n, rows, 5)
                        self.assertTrue(np.isfinite(out).all())
                        self.assertEqual(out.shape, (5, n, 3))
                        self.assertTrue(0 <= out.min() <= out.max() <= 1)

    def test_reject_invalid(self):
        for edit in [
            dict(edge=False),
            dict(edge=1.7),
            dict(edge=0),
            dict(edge=1e8),
            dict(dynamic=1),
            dict(fall=float("nan")),
            dict(blend=[]),
            dict(origin0="Diagonal"),
            dict(count=1),
        ]:
            with self.assertRaises(ValueError):
                details.validate("energy", dict(details.DEFAULT["energy"], **edit))
        details.validate("energy", {})
        details.validate("other", {})
        with self.assertRaises(ValueError):
            details.validate("other", {"mystery": 1})
