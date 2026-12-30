"""Independent checks of geometry, marker colours, bar summaries and hot inputs."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import details
import fx_studio
from dsp import reference


def frames(key, rows, count, opts, n=180, peaks=True):
    settings = dict(details.DEFAULT[key], **opts)
    details.validate(key, settings)
    options = dict(
        palette=np.array(
            [
                [0.1, 0.3, 0.7],
                [0.6, 0.2, 0.5],
                [0.1, 0.6, 0.5],
                [0.2, 0.2, 0.5],
                [0.6, 0.1, 0.6],
            ]
        ),
        intensity=0.65,
        speed=0.54,
        details=settings,
        peaks=peaks,
    )
    state = {}
    dt = 1 / 25
    return np.stack(
        [
            fx_studio.render(
                key, n, rows, i * dt, dt, reference(i * dt, dt), options, state
            )
            for i in range(count)
        ]
    )


class TestMatrixControls(unittest.TestCase):
    def test_level_statistics(self):
        b = np.linspace(0, 1, 16)
        b[1] = 0.94
        mean, rms, peak = [
            fx_studio._matrix_bins(b, 4, k, {}) for k in ("mean", "rms", "peak")
        ]
        self.assertTrue((mean < rms).all())
        self.assertTrue((rms < peak).all())

    def test_validate_marker(self):
        for value in ("red", "#abc", 175, "#FF00FG", " #009966"):
            with self.assertRaises(ValueError):
                details.validate(
                    "equalizer2d",
                    dict(details.DEFAULT["equalizer2d"], peak_color=value),
                )
        red = frames("equalizer2d", 9, 12, dict(peak_color="#ff0000", peak_percent=20))
        self.assertTrue((red == [1, 0, 0]).all(axis=-1).any())
        plain = frames("equalizer2d", 9, 12, {}, peaks=False)
        tinted = frames("equalizer2d", 9, 12, dict(peak_color="#ffaa00"), peaks=False)
        np.testing.assert_array_equal(plain, tinted)

    def test_reject_retired_matrix_modes(self):
        import engine

        for key in ("waterfall2d", "digitalrain2d", "flame2d"):
            with self.assertRaises(ValueError):
                engine.Look(dict(engine.DEFAULT, effect=key, rows=8))

    def test_unusual_dimensions(self):
        looks = {
            "equalizer2d": dict(
                spin=True,
                ring=True,
                center=True,
                summary="peak",
                spin_multiplier=-190,
                bands=64,
                filter_ms=50,
                power_gradient="stretch",
                peak_color="#f69043",
            ),
        }
        for key, options in looks.items():
            for n, rows in ((1, 1), (7, 7), (143, 11), (301, 1), (4096, 64)):
                with self.subTest(key=key, n=n, rows=rows):
                    output = frames(key, rows, 18, options, n=n)
                    self.assertEqual(output.shape, (18, n, 3))
                    self.assertTrue(np.isfinite(output).all())
                    self.assertGreaterEqual(output.min(), 0)
                    self.assertLessEqual(output.max(), 1)
