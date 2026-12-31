"""Offline motion, monochrome and edge-case regressions for SpinFX Originals."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from fx_original import EFFECTS, render


def audio(i, energy=1.0):
    a = (0.5 + 0.49 * np.cos(i * 0.21)) * energy
    b = (0.5 + 0.43 * np.sin(i * 0.13)) * energy
    hit = np.exp(-(i % 23) * 0.29) * energy
    return dict(
        beat=hit,
        onset=bool(i % 23 == 0 and energy),
        kick=hit,
        level=(a + b + hit) / 3.0,
        bass=a,
        mid=b,
        high=(1 - a) * energy,
        spectrum=(0.52 + 0.48 * np.cos(0.38 * i + np.arange(16) * 0.73)) * energy,
        wave=energy * np.sin(np.arange(128) * 0.21),
    )


WHITE = np.ones((5, 3), dtype=np.float32)
COLOURS = np.array(
    [
        [0.3, 0.05, 0.9],
        [1, 0.32, 0.1],
        [0.07, 0.04, 0.72],
        [0.0, 0.51, 0.72],
        [0.1, 0.9, 0.05],
    ],
    dtype=np.float32,
)


def clip(key, n=144, rows=1, speed=0.54, intensity=0.68, energy=1.0, count=120):
    state = {}
    params = dict(speed=speed, intensity=intensity, palette=WHITE)
    return np.stack(
        [
            render(key, n, rows, i / 60, 1 / 60, audio(i, energy), params, state)
            for i in range(count)
        ]
    )


class OriginalTests(unittest.TestCase):
    def test_identities(self):
        self.assertEqual(len(EFFECTS), 7)
        for field in ["id", "name", "description"]:
            self.assertEqual(len(set(e[field] for e in EFFECTS)), len(EFFECTS))
        self.assertTrue(all(e["category"] == "Originals" for e in EFFECTS))

    def test_white_motion_and_distinct_patterns(self):
        movies = []
        for item in EFFECTS:
            key = item["id"]
            with self.subTest(key=key):
                c = clip(key)
                self.assertEqual(c.shape, (120, 144, 3))
                self.assertTrue(np.array_equal(c[:, :, 0], c[:, :, 2]))
                v = c[:, :, 0]
                self.assertGreater(float(v.max()), 0.23)
                self.assertGreater(float(v.std(axis=1).mean()), 0.031)
                # Remove the global exposure envelope. A fixed shape driven by
                # a volume fader alone should fail this check.
                shapes = v / np.maximum(v.max(axis=1, keepdims=True), 0.002)
                self.assertGreater(float(shapes.std(axis=0).mean()), 0.049)
                movies.append(shapes.ravel())
        correlations = np.corrcoef(movies)
        np.fill_diagonal(correlations, 0)
        self.assertLess(float(abs(correlations).max()), 0.85)

    def test_silent_start(self):
        for item in EFFECTS:
            with self.subTest(key=item["id"]):
                self.assertFalse(clip(item["id"], energy=0.0, count=8).any())

    def test_controls_and_input(self):
        for item in EFFECTS:
            key = item["id"]
            for settings in [dict(speed=0.91), dict(intensity=0.14), dict(energy=0.09)]:
                with self.subTest(key=key, settings=settings):
                    a = clip(key, count=42)
                    b = clip(key, count=42, **settings)
                    self.assertGreater(float(abs(a - b).mean()), 0.001)

    def test_palette_matrix_bounds_and_reselection(self):
        state = {"host": 7}
        with np.errstate(invalid="raise", divide="raise", over="raise"):
            for item in EFFECTS:
                for n, rows in [(1, 1), (8, 8), (20, 4), (233, 1), (400, 20)]:
                    with self.subTest(key=item["id"], n=n):
                        for i in range(8):
                            p = dict(palette=COLOURS, speed=i % 2, intensity=1 - i % 2)
                            c = render(
                                item["id"],
                                n,
                                rows,
                                i / 4,
                                0.25,
                                audio(i, int(i > 0)),
                                p,
                                state,
                            )
                            self.assertEqual(c.shape, (n, 3))
                            self.assertTrue(np.isfinite(c).all())
                            self.assertTrue(0.0 <= c.min() <= c.max() <= 1.0)
        self.assertEqual(state["host"], 7)


if __name__ == "__main__":
    unittest.main()
