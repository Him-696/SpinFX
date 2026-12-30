"""Exercise the shared PCM analyser with synthetic signals and no hardware."""

import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from dsp import Analyser


def tone(hz, count=4096, rate=48000):
    return np.sin(2 * np.pi * hz * np.arange(count) / rate)


def measure(pcm, rate=48000, **cfg):
    analyser = Analyser()
    analyser.configure(cfg)
    analyser.accept(pcm, rate)
    return analyser.read(analyser.last, 0.016)


class TestAnalysis(unittest.TestCase):
    def test_legacy_peak_defaults(self):
        data = np.random.default_rng(4).uniform(-0.15, 0.15, 2048)
        signal = data - data.mean()
        # Independent reference for the original first-frame band responses.
        freq = np.abs(np.fft.rfft(signal * (np.hanning(2048) / 512)))
        edges = np.array(
            [
                28,
                65,
                100,
                145,
                215,
                315,
                445,
                635,
                910,
                1270,
                1800,
                2500,
                3550,
                4950,
                6950,
                9800,
                16500,
            ]
        )
        idx = np.round(edges * 2048 / 48000).astype(int)
        bands = np.array([freq[i:j].max() for i, j in zip(idx, idx[1:])])
        level = np.sqrt(np.mean(signal**2))
        peaks = np.maximum(0.003 + 0.035 * level, bands)
        target = np.clip((bands / peaks - 0.025) * 0.98, 0, 1) ** 0.62
        expected = target * (1 - np.exp(-0.016 / 0.014))
        result = measure(data, ignored="keep other audio settings")
        self.assertEqual(result["pitch"], 0.0)
        np.testing.assert_allclose(result["spectrum"], expected, atol=1e-15)
        self.assertEqual(measure(tone(440) * 0.0008)["level"], 0.0)
        self.assertGreater(measure(tone(440) * 0.001)["level"], 0.0)

    def test_peak_and_fundamental_differ_for_harmonics(self):
        for rate in (44100, 48000):
            data = 0.28 * tone(220, rate=rate) + 0.75 * tone(440, rate=rate)
            for method, expected in (("peak", 440), ("period", 220)):
                out = measure(data, rate, fft="4096", pitch_method=method)
                self.assertAlmostEqual(out["pitch"], expected, delta=0.4)
            self.assertEqual(
                measure(data, rate, pitch_method="peak", confidence=0.99)["pitch"], 0.0
            )
        self.assertAlmostEqual(
            measure(tone(55), pitch_method="period")["pitch"], 55, delta=0.1
        )
        self.assertEqual(
            measure(tone(55), fft="1024", pitch_method="period")["pitch"], 0.0
        )
        self.assertEqual(measure(tone(3000), pitch_method="period")["pitch"], 0.0)
        low_rate = measure(tone(1800, rate=8000), 8000, pitch_method="period")
        self.assertAlmostEqual(low_rate["pitch"], 1800, delta=2)

    def test_pitch_silence_stale_input_and_confidence(self):
        for method in ("peak", "period"):
            a = Analyser()
            a.configure(dict(pitch_method=method, threshold=0.05))
            a.accept(0.05 * tone(440), 48000)
            gated = a.read(a.last, 0.02)
            self.assertEqual(gated["pitch"], 0.0)
            self.assertFalse(gated["wave"].any())
            a.configure(dict(threshold=0.0))
            self.assertAlmostEqual(a.read(a.last, 0.02)["pitch"], 440, delta=0.5)
            self.assertEqual(a.read(a.last + 0.2, 0.02)["pitch"], 0.0)
            a.accept(np.zeros(2048), 48000)
            self.assertEqual(a.read(a.last, 0.02)["pitch"], 0.0)
            a.accept(np.random.default_rng(402).normal(0, 0.02, 2048), 48000)
            self.assertEqual(a.read(a.last, 0.02)["pitch"], 0.0)
            a.configure(dict(pitch_method="off"))
            a.accept(tone(440), 48000)
            self.assertEqual(a.read(a.last, 0.02)["pitch"], 0.0)

    def test_filter_resolution_isolation_and_frequency_mapping(self):
        # A narrow mid-band tone should still resolve in the 445–635 Hz EQ slot.
        for bank in ("mel", "log"):

            def levels(resolution):
                return measure(
                    tone(514),
                    fft="4096",
                    isolation=100,
                    bank=bank,
                    resolution=resolution,
                )["spectrum"]

            wide, fine = levels(12), levels(96)
            self.assertEqual(int(wide.argmax()), 6)
            self.assertEqual(int(fine.argmax()), 6)
            self.assertGreater(wide.sum(), fine.sum() + 0.5)
        data = 0.6 * tone(514) + 0.05 * tone(750) + 0.05 * tone(4000)
        blended = measure(data, fft="4096")["spectrum"]
        isolated = measure(data, fft="4096", isolation=100)["spectrum"]
        self.assertEqual(blended[6], isolated[6])
        self.assertLess(isolated[7], blended[7] / 5)
        self.assertEqual(blended[12], isolated[12])
        rms = measure(data, fft="4096", bank="rms")["spectrum"]
        self.assertLess(rms[12], blended[12])

    def test_validation_is_atomic_and_preserves_recent_samples(self):
        a = Analyser()
        a.accept(tone(330), 48000)
        saved = a.samples.copy()
        a.configure(dict(fft="8192", pitch_method="period", unrelated_key=3))
        np.testing.assert_array_equal(a.samples[-2048:], saved)
        for bad in (
            dict(resolution=True),
            dict(resolution=97),
            dict(resolution=11),
            dict(fft=2048),
            dict(fft="1025"),
            dict(bank="unknown"),
            dict(isolation=101),
            dict(isolation=-1),
            dict(pitch_method=False),
            dict(confidence=float("nan")),
            dict(threshold=float("inf")),
            dict(threshold=0.11),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                a.configure({"fft": "1024", **bad})
            self.assertEqual(len(a.samples), 8192)
        a.configure({"fft": "1024"})
        np.testing.assert_array_equal(a.samples, saved[-1024:])

    def test_live_reconfiguration_and_input_rate_changes(self):
        a = Analyser()
        ready = Barrier(3)

        def worker(kind):
            for i in range(48):
                ready.wait(timeout=10)
                if kind == "write":
                    rate = (8000, 44100, 48000, 96000)[i % 4]
                    a.accept(tone(300, 720, rate), rate)
                elif kind == "edit":
                    a.configure(
                        dict(
                            fft=str(1024 << (i % 4)),
                            bank=("peak", "rms", "mel", "log")[(i // 4) % 4],
                            resolution=(12, 96)[i % 2],
                            isolation=i * 2,
                            pitch_method=("peak", "period", "off")[i % 3],
                        )
                    )
                else:
                    frame = a.read(time.monotonic(), 0.01)
                    self.assertEqual(frame["wave"].shape, (128,))
                    self.assertEqual(frame["spectrum"].shape, (16,))
                    self.assertTrue(np.isfinite(frame["spectrum"]).all())
                    self.assertTrue(np.isfinite(frame["pitch"]))

        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(worker, ("write", "edit", "read")))


if __name__ == "__main__":
    unittest.main()
