"""Deterministic regressions for 1.4.0. No real peer or wall-clock sleeps."""

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))

import dsp
import engine
import sound
from audio_input import AudioInput


class Timing(unittest.TestCase):
    def test_no_extra_wakes_or_replayed_audio_after_351_6_ms_pause(self):
        for rate in (44100, 48000):
            for trim in (-30, 0, 70):
                with self.subTest(rate=rate, offset_ms=trim):
                    seen = []
                    stream = AudioInput(
                        lambda x, sr: seen.append((x[0], sr)),
                        dict(offset_ms=trim, visualizer=True),
                    )
                    stream._running = True
                    stamp = 1000000
                    clock = stamp + trim * 1000
                    stream._client = SimpleNamespace(
                        connected=True,
                        is_time_synchronized=lambda: True,
                        compute_play_time=lambda ts: ts,
                        now_us=lambda: clock,
                    )
                    hop = rate // 60
                    stream._wake.clear()
                    stream._buffer(stamp, np.repeat(np.arange(24), hop), rate)
                    self.assertTrue(stream._wake.is_set())
                    stream._wake.clear()
                    stream._buffer(stamp + 400000, np.zeros(hop), rate)
                    self.assertFalse(stream._wake.is_set())
                    self.assertAlmostEqual(stream._deliver_due(), 0.016667)
                    clock += 351600
                    self.assertAlmostEqual(stream._deliver_due(), 0.015067)
                    self.assertEqual(seen, [(0, rate), (21, rate)])
                    self.assertEqual(stream.timing.playhead, stamp + 350000)
                    state = stream.status()
                    self.assertEqual(state["late_drops"], 20)
                    self.assertEqual(state["drops"], 20)
                    self.assertEqual(state["queue_drops"], 0)
                    self.assertAlmostEqual(state["peak_playout_late_ms"], 334.93)
                    stream._buffer(stamp + 360000, np.zeros(hop), rate)
                    self.assertTrue(stream._wake.is_set())
                    self.assertAlmostEqual(stream._deliver_due(), 0.0084)
                    stream._flush()
                    self.assertIsNone(stream._deliver_due())
                    self.assertEqual(len(seen), 2)

    def test_full_queue_is_distinct_from_late_playout(self):
        stream = AudioInput(None, {})
        stream._buffer(0, np.zeros(2162 * 800, dtype=np.float32), 48000)
        d = stream.status()
        self.assertEqual((d["drops"], d["queue_drops"], d["late_drops"]), (2, 2, 0))

    def test_pause_preserves_continuous_motion_and_counts_gap(self):
        o = engine.Output(dict(engine.DEFAULT, host="127.0.0.1", enabled=True, fps=60))
        original = o.look
        original.master = 0.35
        a = dict(dsp.reference(1, 1/60), onset=False)
        sent = []
        sock = SimpleNamespace(sendto=lambda *_: sent.append(t))
        with patch.object(engine, "time", SimpleNamespace(monotonic=lambda: t)):
            for t, onset in [(5, False), (5.001, True), (5.3516, False)]:
                o.tick(sock, dict(a, onset=onset), t, False)
            self.assertEqual(sent, [5, 5.3516])
            self.assertIs(o.look, original)
            self.assertFalse(o.look.mixed["onset"])
            self.assertEqual(o.status(t)["last_stall_ms"], 351.6)
            self.assertGreaterEqual(o.next - t, 0.75/60)
            t += 0.001
            o.tick(sock, dict(a, onset=True), t, False)
            t = o.next
            o.tick(sock, a, t, False)
            self.assertTrue(o.look.mixed["onset"])
            o.tick(sock, a, t, True)
            t += 0.4
            o.tick(sock, a, t, False)
            self.assertIsNot(o.look, original)
            self.assertEqual(o.look.master, 0.35)
            self.assertEqual(o.status(t)["stalls"], 1)

    def test_stale_and_future_delayed_attacks(self):
        a = dict(dsp.reference(1, 1/60), onset=True)
        quiet = dict(a, onset=False)
        for delay in (100, 400):
            response = sound.Response(dict(sound.DEFAULT, delay_ms=delay))
            self.assertFalse(response.apply(a, 1/60)["onset"])
            response.skip(0.3516 - 0.08)
            self.assertFalse(response.apply(quiet, 0.08)["onset"])
            self.assertEqual(response.apply(quiet, 0.05)["onset"], delay == 400)
            self.assertFalse(response.apply(quiet, 0.05)["onset"])

    def test_band_edges_and_zero_fft(self):
        rng = np.random.default_rng(71)
        for size in (1024, 2048, 4096, 8192):
            for rate in (8000, 44100, 48000, 96000):
                bank = dsp._Bank(size, rate, "peak", 24)
                freq = rng.random(size//2 + 1)
                expected = [freq[i:j].max() for i, j in zip(bank.starts, bank.ends)]
                np.testing.assert_array_equal(bank.read(freq), expected)
        analyser = dsp.Analyser()
        analyser.accept(rng.random(800), 48000)
        previous = analyser.read(analyser.last, 1/60)
        with patch.object(np.fft, "rfft", side_effect=AssertionError):
            current = analyser.read(analyser.last+0.2, 1/60)
        self.assertGreater(current["level"], 0)
        self.assertLess(current["level"], previous["level"])


if __name__ == "__main__":
    unittest.main()
