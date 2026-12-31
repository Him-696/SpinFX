"""Audio optimisations must not alter channel selection or pixels."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from audio_input import _mono
import dsp
import engine
import sound


class AudioEquivalence(unittest.TestCase):
    def test_stereo_matches_row_mean_and_anti_phase(self):
        rng = np.random.default_rng(45)
        for depth in (16, 24, 32):
            limit = 1 << (depth - 1)
            for n in (1, 735, 800, 960):
                stereo = rng.integers(1-limit, limit, (n, 2), dtype="<i4")
                for invert in (False, True):
                    if invert:
                        stereo[:, 1] = -stereo[:, 0]
                    raw = stereo.view("u1").reshape(-1, 4)[:, :depth//8].tobytes()
                    baseline = stereo.astype(np.float32) * (1 / limit)
                    expected = baseline[:, 0] if invert else baseline.mean(axis=1)
                    result = _mono(raw, depth, 2)
                    np.testing.assert_array_equal(result, expected)
                    self.assertTrue(result.flags.c_contiguous)

    def test_no_work_for_all_bands_and_one_peak_scan_for_shared_focus(self):
        analyser = dsp.Analyser()
        rng = np.random.default_rng(12)
        for sr in (44100, 48000):
            analyser.accept(rng.normal(size=sr//60), sr)
            current = analyser.samples.copy()
            expected = dsp._active_lanes(
                np.abs(np.fft.rfft((current - current.mean()) * analyser.window)),
                sr / len(current),
            )
            with patch.object(dsp, "_active_lanes", wraps=dsp._active_lanes) as scan:
                frame = analyser.read(analyser.last, 1/60)
                sound.Response(sound.DEFAULT).apply(frame, 1/60)
                delayed = sound.Response(dict(sound.DEFAULT, delay_ms=5000))
                delayed.apply(frame, 1/60)
                self.assertNotIn("focus_lanes", delayed.buffer[0][1])
                scan.assert_not_called()
                for mask in range(1, 15):
                    a = sound.Response(sound.DEFAULT, mask).apply(frame, 1/60)
                    b = sound.Response(sound.DEFAULT, mask).apply(
                        dict(frame, focus_lanes=expected), 1/60
                    )
                    np.testing.assert_array_equal(a["spectrum"], b["spectrum"])
                    for key in (*dsp.KEYS, "beat", "level", "onset"):
                        self.assertEqual(a[key], b[key])
                scan.assert_called_once()
                self.assertIsNone(frame["focus_lanes"]._state[0])

    def test_expired_window_equals_real_silence(self):
        for size in ("1024", "2048", "8192"):
            for bank in ("peak", "rms", "log", "mel"):
                a, b = dsp.Analyser(), dsp.Analyser()
                for obj in (a, b):
                    obj.configure(dict(fft=size, bank=bank, threshold=0.001, isolation=50))
                    obj.accept([np.nan, np.inf, -np.inf], 44100)
                    np.testing.assert_array_equal(obj.samples[-3:], [0, 1, -1])
                    obj.read(obj.last, 1/60)
                x = a.read(a.last + 0.25, 0.08)
                y = b._analyse(np.zeros(int(size)), 44100, b.last + 0.25, 0.08)
                for key in y:
                    np.testing.assert_array_equal(x[key], y[key])

    def test_one_capture_time_across_fast_and_late_outputs(self):
        from types import SimpleNamespace
        data = np.random.default_rng(144).standard_normal(800)
        analysis = dsp.Analyser()
        analysis.accept(data, 48000)
        capture = analysis.last
        frame = analysis.read(capture + 0.025, 0.01, clocked=True)
        self.assertTrue(frame["onset"])
        self.assertEqual(frame["attack_at"], capture)
        for offset in (0.025, 0.079, 0.081, 0.5):
            room = engine.Output(dict(engine.DEFAULT, enabled=True, host="127.0.0.1"))
            room.tick(SimpleNamespace(sendto=lambda *_: None), frame, capture + offset, False)
            self.assertEqual(room.look.mixed["onset"], offset < 0.08)
        self.assertTrue(frame["onset"])

    def test_rgbw_on_non_contiguous_strips(self):
        rgb = np.random.default_rng(14).random((343, 3))
        for view in (rgb[:1], rgb[::-1], rgb[1:201:2]):
            white = view.min(axis=1, keepdims=True)
            expected = np.hstack((view - white, white))
            np.testing.assert_array_equal(engine.display(view, "rgbw"), expected)


if __name__ == "__main__":
    unittest.main()
