"""Verify panel instruments over realistic audio and edge-case layouts."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import details
import fx_panel
from dsp import reference
from engine import DEFAULT, Look

WHITE = dict(palette=np.ones((5, 3)), speed=0.54, intensity=0.65)
KEYS = [e["id"] for e in fx_panel.EFFECTS]


def clip(key, rows, params=WHITE, sounds=None):
    state = {}
    step = 1 / 24
    if sounds is None:
        sounds = [reference(i * step, step) for i in range(42)]
    return np.stack(
        [
            fx_panel.render(key, 144, rows, i * step, step, s, params, state)
            for i, s in enumerate(sounds)
        ]
    )


class PanelTests(unittest.TestCase):
    def test_schema_and_control_response(self):
        self.assertEqual(len(set(KEYS)), 3)
        for e in fx_panel.EFFECTS:
            key = e["id"]
            self.assertEqual(e["layout"], "matrix")
            self.assertEqual(e["category"], "Originals")
            self.assertGreaterEqual(len(details.SCHEMA[key]), 4)
            defaults = details.DEFAULT[key]
            stock = clip(key, 9)
            np.testing.assert_array_equal(
                stock, clip(key, 9, dict(WHITE, details=defaults))
            )
            for field in details.SCHEMA[key]:
                label = field["key"]
                with self.subTest(effect=key, control=label):
                    # Beat-count changes in Switchyard require more than one hit.
                    option = (
                        field["min"]
                        if "min" in field and field["min"] != defaults[label]
                        else field.get("max", not defaults[label])
                    )
                    custom = {**defaults, label: option}
                    details.validate(key, custom)
                    alternative = clip(key, 9, dict(WHITE, details=custom))
                    self.assertGreater(np.abs(stock - alternative).mean(), 1e-5)

    def test_panel_and_strip_have_distinct_motion_even_on_white(self):
        for rows in (1, 9, 16):
            shapes = []
            for key in KEYS:
                with self.subTest(effect=key, rows=rows):
                    rgb = clip(key, rows)
                    np.testing.assert_array_equal(rgb[:, :, 0], rgb[:, :, 2])
                    v = rgb[:, :, 0]
                    # Removing brightness variation keeps this a geometry check.
                    x = v / np.maximum(0.001, v.max(axis=1, keepdims=True))
                    self.assertGreater(x.std(axis=0).mean(), 0.047)
                    if rows > 1:
                        canvas = x.reshape(len(x), rows, -1)
                        for axis in (1, 2):
                            self.assertGreater(canvas.std(axis=axis).mean(), 0.03)
                    shapes.append(x.ravel())
            similarities = np.corrcoef(shapes)
            np.fill_diagonal(similarities, 0)
            self.assertLess(abs(similarities).max(), 0.84)

    def test_reactivity_without_an_overall_volume_change(self):
        signals = [reference(i / 24, 1 / 24) for i in range(21)]
        altered = [
            dict(
                a,
                spectrum=a["spectrum"][::-1],
                bass=1 - a["bass"],
                mid=1 - a["mid"],
                kick=1 - a["kick"],
                high=1 - a["high"],
                beat=1 - a["beat"],
                wave=-a["wave"],
            )
            for a in signals
        ]
        silent = [
            dict(
                wave=np.zeros(128),
                spectrum=np.zeros(16),
                kick=0.0,
                bass=0.0,
                mid=0.0,
                high=0.0,
                level=0.0,
                beat=0.0,
                onset=False,
            )
        ]
        for key in KEYS:
            for rows in (1, 9):
                with self.subTest(effect=key, rows=rows):
                    self.assertFalse(clip(key, rows, sounds=silent).any())
                    x, y = [
                        clip(key, rows, sounds=s)[:, :, 0] for s in (signals, altered)
                    ]
                    x /= np.maximum(0.001, x.max(axis=1, keepdims=True))
                    y /= np.maximum(0.001, y.max(axis=1, keepdims=True))
                    self.assertGreater(np.mean(abs(x - y)), 0.009)

    def test_small_pad_grids(self):
        for n, rows in ((1, 1), (4, 2), (8, 4), (16, 4), (36, 6)):
            with self.subTest(n=n, rows=rows):
                for side in range(2, 9):
                    opts = dict(details.DEFAULT["grid_steps"], side=side)
                    s = Look(
                        dict(
                            DEFAULT,
                            pixels=n,
                            rows=rows,
                            effect="grid_steps",
                            details=opts,
                        )
                    )
                    self.assertGreater(s.render(reference(0.0, 0.04), 0.04).max(), 10)

    def test_limits_column_rotation_and_no_wave(self):
        audio = dict(reference(0.1, 0.04), wave=np.zeros(128), spectrum=np.ones(16))
        with np.errstate(invalid="raise", divide="raise", over="raise"):
            for key in KEYS:
                for limit in ("min", "max"):
                    opts = {
                        s["key"]: s.get(limit, limit == "max")
                        for s in details.SCHEMA[key]
                    }
                    for pixels, rows in [
                        (1, 1),
                        (5, 5),
                        (26, 2),
                        (390, 39),
                        (4096, 64),
                    ]:
                        with self.subTest(effect=key, dim=(pixels, rows), limit=limit):
                            look = Look(
                                dict(
                                    DEFAULT,
                                    effect=key,
                                    pixels=pixels,
                                    rows=rows,
                                    details=opts,
                                    mode="rgbw",
                                    device=dict(DEFAULT["device"], rotate="90"),
                                )
                            )
                            frame = look.render(audio, 0.04)
                            self.assertEqual(frame.dtype, np.uint8)
                            self.assertEqual(frame.shape, (pixels, 4))


if __name__ == "__main__":
    unittest.main()
