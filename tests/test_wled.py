"""Offline checks for SpinFX's WLED collection. Run with Python unittest."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from fx_wled import EFFECTS, render

IDS = {132, 133, 135, 136, 139, 143, 144, 156, 157, 158, 165}
PALETTE = np.array(
    [
        [1.0, 0.09, 0.05],
        [0.62, 0.04, 1.0],
        [0.03, 0.43, 0.96],
        [0.06, 0.82, 0.3],
        [1.0, 0.85, 0.2],
    ],
    dtype=np.float32,
)


def frame(i, loud=True):
    k = i % 17
    level = (0.1 + 0.88 * np.exp(-k * 0.18)) if loud else 0.0
    spectrum = level * (0.52 + 0.48 * np.cos(np.arange(16) * 0.58 - 0.49 * i))
    return dict(
        level=level,
        onset=(k == 0 and loud),
        beat=level,
        kick=level,
        bass=level * 0.83,
        mid=level * 0.67,
        high=level * 0.43,
        spectrum=spectrum,
        wave=level * np.sin(np.arange(128) * 0.09),
    )


class WledTests(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(len(EFFECTS), len(IDS))
        self.assertEqual({e["wled_id"] for e in EFFECTS}, IDS)
        self.assertEqual({e["id"] for e in EFFECTS}, {f"wled-{i}" for i in IDS})
        self.assertEqual(sum(e["layout"] == "matrix" for e in EFFECTS), 2)

    def test_audio_motion_and_silence(self):
        options = dict(speed=0.58, intensity=0.69, palette=PALETTE)
        for n, rows in [(157, 1), (256, 16)]:
            signatures = set()
            for effect in EFFECTS:
                key = effect["id"]
                with self.subTest(key=key, rows=rows):
                    state = {}
                    silent = render(
                        key, n, rows, 0.0, 1 / 60, frame(0, False), options, state
                    )
                    self.assertLessEqual(float(silent.max()), 0.001)
                    movie = np.stack(
                        [
                            render(
                                key, n, rows, i / 60, 1 / 60, frame(i), options, state
                            )
                            for i in range(54)
                        ]
                    )
                    self.assertEqual(movie.shape, (54, n, 3))
                    self.assertTrue(np.isfinite(movie).all())
                    self.assertTrue(0.0 <= movie.min() <= movie.max() <= 1.0)
                    self.assertGreater(float(movie.max()), 0.1)
                    # Light quantity must change even when colours collapse to white.
                    white = movie.max(axis=2)
                    self.assertGreater(float(np.ptp(white, axis=0).max()), 0.04)
                    signatures.add((white * 255).astype(np.uint8).tobytes())
            self.assertEqual(len(signatures), len(EFFECTS))

    def test_both_knobs_have_an_effect(self):
        samples = [frame(i) for i in range(34)]
        for effect in EFFECTS:
            key = effect["id"]
            with self.subTest(key=key):
                clips = []
                for speed, intensity in [(0.45, 0.5), (0.81, 0.5), (0.45, 0.96)]:
                    state = {}
                    opts = dict(speed=speed, intensity=intensity, palette=PALETTE)
                    clips.append(
                        np.stack(
                            [
                                render(key, 230, 1, i / 60, 1 / 60, sound, opts, state)
                                for i, sound in enumerate(samples)
                            ]
                        )
                    )
                for clip in clips[1:]:
                    self.assertGreater(float(np.abs(clips[0] - clip).mean()), 0.0001)

    def test_geometry_changes_and_extremes(self):
        state = {}
        with np.errstate(invalid="raise", divide="raise", over="raise"):
            for item in EFFECTS:
                for n, rows in [(1, 1), (2, 2), (11, 1), (39, 3), (512, 1)]:
                    for speed in [0.0, 1.0]:
                        with self.subTest(key=item["id"], n=n, speed=speed):
                            settings = dict(
                                speed=speed, intensity=1.0 - speed, palette=PALETTE
                            )
                            result = render(
                                item["id"],
                                n,
                                rows,
                                1.0,
                                0.25,
                                frame(0),
                                settings,
                                state,
                            )
                            self.assertEqual(result.shape, (n, 3))
                            self.assertTrue(np.isfinite(result).all())


if __name__ == "__main__":
    unittest.main()
