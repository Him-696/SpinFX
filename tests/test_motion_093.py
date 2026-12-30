"""Deterministic audio / frame cadence and sender event regressions."""

import copy, sys, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import engine, dsp
from app import STARTERS
from audio_input import AudioInput
from send_health import all_red, SendHealth


class Clock:
    """Deliver PCM up to each simulated wake. No USB, Bluetooth or network."""

    def __init__(self, offset, rate=44100, duration=2):
        self.t = 30.0
        self.end = self.t + duration
        self.count = 0
        self.next = self.t + offset
        self.analyses = []
        self.idx = 0
        self.sent = []
        self.rate = rate
        self.samples = np.random.default_rng(8543).normal(0, 0.125, rate // 60)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def sendto(self, data, addr):
        self.sent.append((self.t, self.idx, self.count))

    def monotonic(self):
        return self.t

    def setblocking(self, _):
        pass

    def wait(self, d):
        self.t += d + 0.00008
        if self.t >= self.next:
            self.next += 1 / 60
            self.count += 1
            self.e.analyser.accept(self.samples, self.rate)

    def is_set(self):
        return self.t >= self.end

    def measure(self, hold, look):
        with patch.object(engine, "time", self), patch.object(
            dsp, "time", self
        ), patch.object(engine.socket, "socket", lambda *_: self):
            e = self.e = engine.Engine()
            e.finish = self
            real = e.analyser._analyse

            def hook(data, rate, now, dt):
                self.idx = self.count
                if self.count:
                    self.analyses.append(self.count)
                return real(data, rate, now, dt)

            e.analyser._analyse = hook
            o = copy.deepcopy(engine.DEFAULT)
            o.update(STARTERS[look])
            o.update(id="test", enabled=True, host="127.0.0.1", fps=60, pixels=180)
            o["device"]["hold_ms"] = hold
            e.update([o])
            e.loop()
        return np.array(self.sent)[3:, :]


class Motion(unittest.TestCase):
    def test_deadlines_consume_latest_window_at_both_hold_times(self):
        for rate in (44100, 48000):
            for hold in (0, 5000, 10000):
                for shift in (0.001, 0.006, 0.013):
                    with self.subTest(rate=rate, hold=hold, offset=shift):
                        clock = Clock(shift, rate)
                        frames = clock.measure(
                            hold, "Energy · Smooth" if hold else "Spectrum · Studio"
                        )
                        self.assertGreater(len(frames), 110)
                        self.assertLess(
                            np.max(np.abs(np.diff(frames[:, 0]) - 1 / 60)), 0.0006
                        )
                        self.assertTrue(np.all(np.diff(frames[:, 1]) == 1))
                        self.assertTrue(np.all(frames[:, 1] == frames[:, 2]))
                        self.assertEqual(len(set(clock.analyses)), len(clock.analyses))

    def test_almost_coincident_wakeups(self):
        class AsyncClock(Clock):
            def __init__(self, offset):
                super().__init__(offset, duration=4)
                self.rng = np.random.default_rng(1641 + int(offset * 100000))
                self.dues = (
                    self.next
                    + np.arange(500) * 1.00008 / 60
                    + self.rng.uniform(0, 0.0025, 500)
                )

            def wait(self, d):
                end = self.t + d + self.rng.uniform(0.00004, 0.0005)
                while end >= self.dues[self.count]:
                    self.t = self.dues[self.count]
                    self.count += 1
                    self.e.analyser.accept(self.samples, self.rate)
                self.t = end

        for offset in [0.0001, 0.0041, 0.00875, 0.009, 0.0141]:
            with self.subTest(offset=offset):
                f = AsyncClock(offset).measure(5000, "Energy · Smooth")
                self.assertGreater(len(f), 230)
                self.assertTrue(np.all(np.diff(f[40:, 1]) == 1))
                self.assertLess(np.max(np.abs(np.diff(f[:, 0]) - 1 / 60)), 0.0011)

    def test_correction_bounded_and_only_for_matching_rates(self):
        class Sink:
            def sendto(self, *_):
                pass

        for fps in (25, 60, 90):
            o = engine.Output(
                dict(engine.DEFAULT, enabled=True, host="127.0.0.1", fps=fps)
            )
            for stamp in (None, 42, 41.999, 42.01, 41.5):
                o.reset()
                a = dict(dsp.reference(2, 0.01), hop_time=stamp)
                # Measure phase correction by itself. A real scheduling delay
                # would also trigger the independent slow-frame guard below.
                with patch.object(engine, "time", SimpleNamespace(monotonic=lambda: 42)):
                    o.tick(Sink(), a, 42, False)
                self.assertFalse(o.err)
                self.assertAlmostEqual(o.next, o.ideal)
                delta = o.next - 42 - 1 / fps
                self.assertLessEqual(abs(delta), 0.000321)
                if fps != 60 or stamp not in [42, 41.999]:
                    self.assertAlmostEqual(delta, 0)
                else:
                    self.assertGreater(delta, 0)

    def test_slow_frame_delays_dispatch_without_moving_phase_clock(self):
        clock = Clock(0)
        start = clock.t
        interval = 1 / 60
        cost = 0.009
        o = engine.Output(
            dict(engine.DEFAULT, enabled=True, host="127.0.0.1", pixels=180, fps=60)
        )
        a = dict(dsp.reference(2, 0.01), hop_time=None)
        sent = []

        def deliver(*_):
            sent.append(clock.t)
            if len(sent) == 1:
                clock.t += cost

        sink = SimpleNamespace(sendto=deliver)
        with patch.object(engine, "time", clock):
            o.tick(sink, a, clock.t, False)
            self.assertFalse(o.err)
            self.assertAlmostEqual(o.ideal, start + interval)
            self.assertAlmostEqual(o.next, start + cost + 0.75 * interval)
            self.assertGreater(o.next, o.ideal)
            clock.t = o.ideal
            o.tick(sink, a, clock.t, False)
            self.assertEqual(len(sent), 1)
            clock.t = o.next
            o.tick(sink, a, clock.t, False)
            self.assertEqual(len(sent), 2)
            self.assertAlmostEqual(sent[1] - sent[0], cost + 0.75 * interval)
            self.assertAlmostEqual(o.ideal, start + 2 * interval)

    def test_sample_clock_and_decay(self):
        a = dsp.Analyser()
        with patch.object(a, "_analyse", wraps=a._analyse) as read:
            a.accept(np.ones(735), 44100)
            stamp = a.last
            a.read(stamp, 0.004, clocked=True)
            self.assertAlmostEqual(read.call_args.args[-1], 1 / 60)
            self.assertIsNone(a.read(stamp + 0.01, 0.01, clocked=True))
            self.assertIsNotNone(a.read(stamp + 0.14, 0.01, clocked=True))
            a.accept(np.zeros(800), 48000)
            a.accept(np.zeros(800), 48000)
            a.read(a.last, 0.001, clocked=True)
            self.assertAlmostEqual(read.call_args.args[-1], 2 / 60)

    def test_red_checks_all_pixels_and_white_channel(self):
        f = np.tile(np.array([180, 0, 30], dtype="u1"), (180, 1))
        self.assertTrue(all_red(f))
        f[67] = [255, 0, 255]
        self.assertFalse(all_red(f))
        f[67] = [255, 0, 0]
        w = np.c_[f, np.zeros(180, dtype="u1")]
        self.assertTrue(all_red(w))
        w[7, 3] = 255
        self.assertFalse(all_red(w))
        self.assertFalse(all_red(w * 0))
        self.assertFalse(all_red(f[:0]))

    def test_event_history_survives_silence_and_five_second_window(self):
        stats = SendHealth()
        r = np.tile(np.array([180, 0, 0], dtype="u1"), (180, 1))
        stats.release(0)
        stats.sent(1, r, False)
        stats.sent(1.25, r * 0, False)
        self.assertEqual(stats.snapshot(1.3, True)["send_state"], "Sending black")
        stats.release(1.4)
        stats.release(2.0)
        stats.sent(9, r * 0, True)
        data = stats.snapshot(9, True)
        self.assertEqual((data["stalls"], data["last_stall_ms"]), (1, 250))
        self.assertEqual((data["red_frames"], data["last_red_s"]), (1, 8))
        self.assertEqual((data["releases"], data["frames"], data["repeats"]), (1, 1, 0))
        self.assertEqual(data["send_state"], "Sending black")
        self.assertEqual(stats.snapshot(10, True)["send_state"], "Send overdue")

    def test_count_only_completed_sends(self):
        e = engine.Engine()
        o = dict(engine.DEFAULT, pixels=520, host="127.0.0.1", enabled=True)
        e.update([o])
        room = e.rooms["main"]
        clock = Clock(0)

        def send(data, addr):
            clock.t += 0.005
            if data[0] & 1:
                raise OSError("test")

        f = np.tile(np.array([220, 0, 0], dtype="u1"), (520, 1))
        with patch.object(engine, "time", clock), patch.object(
            room.look, "render", return_value=f
        ):
            room.tick(SimpleNamespace(sendto=send), dsp.reference(1, 0.01), 30, False)
            data = room.status(clock.t)
            self.assertEqual(
                (data["sent_frames"], data["red_frames"], data["send_errors"]),
                (0, 0, 1),
            )
            clock.t = 32

            def ok(*_):
                clock.t += 0.006

            room.tick(SimpleNamespace(sendto=ok), dsp.reference(2, 0.01), 32, False)
            self.assertEqual(room.status(32.013)["last_frame_age_s"], 0.001)
            self.assertEqual(room.status(32.013)["red_frames"], 1)
        e.update([dict(o, speed=0.31)])
        self.assertEqual(e.status()[0]["sent_frames"], 1)
        e.update([dict(o, host="127.0.0.2")])
        self.assertEqual(e.status()[0]["sent_frames"], 0)

    def test_stream_events_are_not_disconnects(self):
        a = AudioInput(lambda *_: None, {})
        a._stream_start(SimpleNamespace(payload=SimpleNamespace(player=True)))
        a._stream_end(["metadata"])
        a._stream_clear(SimpleNamespace(payload=SimpleNamespace(roles=["player"])))
        a._stream_end()
        s = a.status()
        self.assertEqual(
            (
                s["stream_starts"],
                s["stream_ends"],
                s["stream_clears"],
                s["disconnects"],
            ),
            (1, 1, 1, 0),
        )
        self.assertEqual(s["stream_event"], "End")


if __name__ == "__main__":
    unittest.main()
