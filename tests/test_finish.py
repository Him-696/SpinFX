"""Independent checks of SpinFX's per-look controls. No devices required."""

import colorsys
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import finish


def make(**patch):
    return finish.Finish(dict(finish.DEFAULT, **patch))


class TestFinish(unittest.TestCase):
    def test_default_is_transparent_even_for_highlights(self):
        raw = np.array([[-0.1, 0, 1.23], [1.5, 1, 0.6]])
        self.assertIs(make().apply(raw, {}, 1 / 60, 1), raw)
        self.assertEqual([s["key"] for s in finish.SCHEMA], list(finish.DEFAULT))
        for patch in (
            dict(grouping=True),
            dict(tiles=1.5),
            dict(blur_y=-1),
            dict(cycle=float("nan")),
            dict(gamma=float("inf")),
            dict(background="#fffffg"),
            dict(background=None),
            dict(source=[]),
            dict(source="unknown"),
            dict(red=151),
            dict(foo=True),
        ):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                make(**patch)
        with self.assertRaises(ValueError):
            finish.validate({})

    def test_blend_presets(self):
        rgb = np.array([[0.0, 0.0, 0.0], [0.3, 0.7, 0.4]])
        seen = set()
        for mode in ("fill", "add", "empty", "screen", "max"):
            out = make(
                background="#ff0000", background_level=50, background_mode=mode
            ).apply(rgb, {}, 0.02, 1)
            np.testing.assert_allclose(out[0], [0.5, 0.0, 0.0])
            seen.add(tuple(out[1]))
        self.assertEqual(len(seen), 5)

    def test_grouping_boundaries_and_blur(self):
        raw = np.repeat(np.array([1.0, 0, 0, 0, 0, 0, 0, 0, 0, 1])[:, None], 3, axis=1)

        def strip(**opts):
            return make(**opts).apply(raw, {}, 0.01, 2)[:, 0]

        np.testing.assert_allclose(
            strip(grouping=2), [0.5, 0.5, 0, 0, 0, 0, 0, 0, 0, 1]
        )
        np.testing.assert_allclose(
            strip(blur=1), [0.5, 1 / 3, 0, 0, 0, 0, 0, 0, 1 / 3, 0.5]
        )
        np.testing.assert_allclose(strip(blur_y=1), [0.5, 0, 0, 0, 0.5] * 2)
        np.testing.assert_allclose(strip(offset=20), [0, 1, 0, 0, 0, 1, 0, 0, 0, 0])
        np.testing.assert_allclose(strip(shear=20), [1, 0, 0, 0, 0, 1, 0, 0, 0, 0])
        np.testing.assert_allclose(
            strip(offset=10), [0.5, 0.5, 0, 0, 0, 0.5, 0, 0, 0, 0.5]
        )

    def test_copies_preserve_narrow_beams_and_energy_per_row(self):
        raw = np.zeros((24, 3))
        raw[0, 0], raw[23, 1] = 1, 0.6
        rgb = make(tiles=3).apply(raw, {}, 0.02, 2)
        np.testing.assert_allclose(rgb[:12, 0], [1 / 3, 0, 0, 0] * 3)
        for count in (2, 3, 5, 11, 12):
            tiled = make(tiles=count, offset=-7.5, shear=4).apply(raw, {}, 0.01, 2)
            np.testing.assert_allclose(
                tiled.reshape(2, 12, 3).sum(axis=1), [[1, 0, 0], [0, 0.6, 0]]
            )

    def test_frame_rate_independent_motion_and_half_lives(self):
        on = np.ones((12, 3))
        off = np.zeros_like(on)
        for fps in (20, 60, 100):
            p = make(rise=100, trail=200)
            for _ in range(fps // 10):
                v = p.apply(on, {}, 1 / fps, 1)
            np.testing.assert_allclose(v, 0.5)
            v[:] = 0  # Caller changes cannot bleed into output history.
            for _ in range(fps // 5):
                v = p.apply(off, {}, 1 / fps, 1)
            np.testing.assert_allclose(v, 0.25)
            c = make(drift=25, cycle=60)
            beam = np.zeros_like(on)
            beam[0, 0] = 1
            for _ in range(fps + 1):
                rgb = c.apply(beam, {}, 1 / fps, 1)
            np.testing.assert_allclose(rgb[3], [1, 1, 0], atol=1e-12)
            np.testing.assert_allclose(rgb.sum(axis=0), [1, 1, 0], atol=1e-12)

    def test_hue_matches_hsv_and_background_is_independent(self):
        x = np.random.default_rng(51).random((64, 3))
        x[0] = [0, 0, 0]
        x[1] = [1, 1, 1]
        for angle in (-180, -35, 120, 165):
            rgb = make(hue=angle).apply(x, {}, 0.04, 1)
            for original, rotated in zip(x, rgb):
                h, s, v = colorsys.rgb_to_hsv(*original)
                expected = colorsys.hsv_to_rgb((h + angle / 360) % 1, s, v)
                np.testing.assert_allclose(rotated, expected, atol=1e-12)
        p = make(background="#ff0000", background_level=50, hue=120)
        np.testing.assert_allclose(
            p.apply(np.array([[0, 0, 0], [1, 0, 0]]), {}, 0.01, 1),
            [[0.5, 0, 0], [0, 1, 0]],
        )
        g = make(red=50, green=120, blue=0, gamma=2)
        np.testing.assert_allclose(
            g.apply(np.full((2, 3), 0.5), {}, 0.01, 1), [[0.125, 0.3, 0]] * 2
        )
        grey = make(saturation=0).apply(x, {}, 0.04, 1)
        np.testing.assert_allclose(grey[:, 0], grey[:, 1])
        np.testing.assert_allclose(grey[:, 1], grey[:, 2])

    def test_motion_source_and_smoothing(self):
        x = np.zeros((10, 3))
        x[0, 0] = 1
        source = next(s["options"] for s in finish.SCHEMA if s["key"] == "source")
        for key in source:
            p = make(source=key, audio_hue=120, audio_drift=100, response=20)
            a = {name: float(name != key) for name in source}
            np.testing.assert_allclose(p.apply(x, a, 0.1, 1), x)
            a[key] = 1
            rgb = p.apply(x, a, 0.1, 1)
            self.assertGreater(rgb[0, 1], 0.95)
            rgb = p.apply(x, a, 0.1, 1)
            self.assertGreater(rgb[1, 1], 0.95)
            slow = make(source=key, audio_hue=120, response=1000)
            self.assertLess(slow.apply(x, a, 0.1, 1)[0, 1], 0.2)

    def test_extreme_values_small_and_large_layouts(self):
        for bound in ("min", "max"):
            settings = {s["key"]: s[bound] for s in finish.SCHEMA if bound in s}
            p = make(**settings)
            for n, rows in ((4096, 1), (4096, 256), (23, 23), (1, 1)):
                x = np.random.default_rng(3).uniform(-0.1, 1.8, size=(n, 3))
                old = x.copy()
                for _ in range(3):
                    result = p.apply(x, {"bass": 0.65}, 0.06, rows)
                    self.assertTrue(np.isfinite(result).all())
                    self.assertEqual(result.shape, x.shape)
                np.testing.assert_array_equal(x, old)


if __name__ == "__main__":
    unittest.main()
