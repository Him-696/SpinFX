"""No-network coverage of the clock, routing, layer gating and local intervals."""
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import composer
import dsp
import engine
import sound
from music_timing import MusicTiming, StreamTiming
from receivers import Receivers


def cue(stamp, bar=False, peak=None):
    return NS(timestamp_us=stamp, is_downbeat=bar if peak is None else None, peak_strength=peak)


def start(clock, bars=True):
    clock.start(NS(types=("beat", "peak"), tracks_downbeats=bars))


def layer(trigger, **opts):
    config = dict(composer.describe()["layer"], trigger=trigger, **opts)
    return composer._Layer(config, 180, 1, False)


LOUD = (1, 1, 1, 1, 1)
QUIET = (0, 0, 0, 0, 0)
STEP = 1 / 60


class Timing(unittest.TestCase):
    def setUp(self):
        self.clock = MusicTiming(True)
        start(self.clock)

    def test_packet_order_not_arrival_and_no_double_fire(self):
        c = self.clock
        frames = [cue(150000, True), cue(50000), cue(40000, peak=51)]
        c.receive(frames * 2)
        self.assertIsNone(c.snapshot)
        c.play(39999)
        self.assertNotIn("peak", c.snapshot)
        c.play(40000)
        self.assertEqual(c.snapshot["peak"], (40000, .2))
        self.assertNotIn("beat", c.snapshot)
        c.play(50000)
        prior = c.snapshot
        self.assertNotIn("bar", prior)
        c.play(150000)
        self.assertEqual(c.snapshot["bar"], c.snapshot["beat"])
        self.assertEqual(prior["beat"][0], 50000)
        c.receive(frames)
        c.play(360000)
        self.assertNotIn("beat", c.snapshot)
        self.assertEqual(c.totals, dict(peaks=1, beats=2, bars=1, late=0, dropped=0))
        c.play(3_000_000)
        self.assertEqual(c.snapshot["available"], ("peak",))

    def test_advertising_alone_never_lights_a_status(self):
        c = self.clock
        c.play(1000)
        self.assertFalse(c.status(True)["available"])
        c.receive([cue(2000), cue(3200)])
        c.play(2500)
        self.assertEqual(c.status(True)["available"], ["beat"])
        c.receive([cue(5000, True), cue(6000, peak=190)])
        c.play(6000)
        self.assertEqual(set(c.status(True)["available"]), {"beat", "bar", "peak"})
        c.play(15000000)
        self.assertFalse(c.status(True)["available"])

    def test_visualizer_update_keeps_pending_downbeat_but_rejects_new_ones(self):
        c = self.clock
        c.receive([cue(50000, True)])
        c.start(NS(types=("peak",), tracks_downbeats=False))
        c.receive([cue(80000, True), cue(100000, peak=153)])
        c.play(50000)
        self.assertEqual(c.snapshot["bar"], (50000, 1.0))
        self.assertEqual(c.snapshot["bar"], c.snapshot["beat"])
        c.play(100000)
        self.assertEqual(c.totals["bars"], 1)
        self.assertEqual(c.totals["beats"], 1)
        self.assertEqual(c.snapshot["peak"], (100000, .6))
        c.play(250001)
        self.assertEqual(c.snapshot["available"], ("peak",))

    def test_late_and_clear(self):
        c = self.clock
        c.receive([cue(1), cue(210000), cue(250000, True)])
        c.play(180000)
        self.assertEqual(c.totals["late"], 1)
        c.clear(250000)
        self.assertIsNone(c.snapshot)
        c.play(250000)
        self.assertEqual(c.snapshot["beat"][0], 210000)
        self.assertNotIn("bar", c.snapshot)
        c.end()
        self.assertFalse(c.types or c.pending or c.snapshot)
        start(c, False)
        c.receive([cue(280000, True)])
        c.play(360000)
        self.assertNotIn("bar", c.snapshot["available"])
        self.assertNotIn("bar", c.snapshot)

    def test_local_fallback_and_marker_priority(self):
        for trigger in ("bar", "beat", "peak"):
            with self.subTest(trigger=trigger):
                self.assertTrue(layer(trigger).signal(LOUD, STEP, 1))
                self.assertFalse(layer(trigger+"_strict").signal(LOUD, STEP, 1))
                obj = layer(trigger)
                waiting = dict(available=(trigger,), epoch=4)
                self.assertFalse(obj.signal(LOUD, STEP, 1, waiting))
                event = {**waiting, trigger: (111, 1)}
                self.assertTrue(obj.signal(LOUD, STEP, 1, event))
                for _ in range(12):
                    obj.signal(LOUD, STEP, 1, event)
                self.assertEqual(obj.hits, 1)
                obj.signal(LOUD, STEP, 1, {**waiting, trigger: (333, 1)})
                self.assertEqual(obj.hits, 2)
                for _ in range(50):
                    obj.signal(QUIET, STEP, 1, waiting)
                self.assertFalse(obj.events)

    def test_gate_and_silent_marker_consumption(self):
        marker = dict(epoch=1, available=("beat",), beat=(102, 1))
        obj = layer("beat", source="bass")
        self.assertFalse(obj.signal((1, 0, 1, 1, 1), STEP, 1, marker))
        self.assertFalse(obj.signal(LOUD, STEP, 1, marker))
        self.assertFalse(obj.hits)
        self.assertTrue(obj.signal(LOUD, STEP, 1, dict(marker, beat=(103, 1))))
        self.assertFalse(obj.signal(LOUD, STEP, 1, dict(epoch=2, available=("beat",))))

    def test_every_shape_in_look(self):
        spec = composer.describe()
        marker = dict(epoch=1, available=("bar",), bar=(101, 1))
        for i, kind in enumerate(spec["options"]["kind"]):
            panel = i >= 12
            recipe = dict(name="Timed", layout="matrix" if panel else "strip", layers=[
                dict(spec["layer"], kind=kind, trigger="bar_strict", source="all")
            ])
            composer.validate(recipe)
            look = engine.Look(dict(engine.DEFAULT, composition=recipe, pixels=180,
                                    rows=12 if panel else 1))
            audio = dict(dsp.reference(0, STEP), markers=marker)
            self.assertFalse(look.render(dict(audio, markers=None), STEP).any(), kind)
            frames = [look.render(audio, STEP) for _ in range(12)]
            self.assertTrue(np.any(frames), kind)
            self.assertEqual(look.state["composer"][-1][0].hits, 1)

    def test_extra_delay_and_seek(self):
        response = sound.Response(dict(sound.DEFAULT, delay_ms=50))
        audio = dict(dsp.reference(0, STEP), markers=dict(epoch=1, beat=(20,1)))
        for _ in range(3):
            self.assertFalse(response.apply(audio, STEP).get("markers"))
        self.assertEqual(response.apply(audio, STEP)["markers"]["beat"], (20,1))
        self.assertFalse(response.apply(dict(audio, markers=dict(epoch=2)), STEP).get("markers"))

    def test_routes_and_visualizer_only_seek(self):
        pair = Receivers(lambda *a: None, dict(visualizer=True, toothspin=True))
        for receiver in (pair.main, pair.toothspin):
            receiver._running = True
            start(receiver.timing)
            receiver.timing.receive([cue(1000)])
            receiver.timing.play(1000)
        pair.toothspin._emit("sendspin", np.zeros(800), 48000)
        self.assertIs(pair.markers(time.monotonic()), pair.toothspin.timing.snapshot)
        pair.main._emit("sendspin", np.zeros(800), 48000)
        self.assertIs(pair.markers(time.monotonic()), pair.main.timing.snapshot)
        pair.main._stream_clear(NS(payload=NS(roles=["visualizer@v1"])))
        self.assertIsNone(pair.markers(time.monotonic()))
        self.assertEqual(pair.status()["stream_clears"], 0)
        pair.main.timing.play(2000)
        pair.main._emit("microphone", np.zeros(800), 48000)
        self.assertIsNone(pair.markers(time.monotonic()))
        self.assertFalse(pair.status()["timing"]["available"])

    def test_transition_clock(self):
        s = StreamTiming()
        s.mark("Clear", 10, [(100, 7, 0, None)])
        s.delivered(7, 10.01)
        self.assertIsNone(s.results["resume_ms"])
        s.mark("Start", 10.3)
        s.decoded(10.321)
        s.decoded(10.4)
        s.delivered(8, 10.5)
        s.delivered(9, 10.6)
        self.assertEqual(s.results, dict(start_decode_count=1, start_decode_ms=21,
                                        resume_event="Clear", resume_count=1, resume_ms=500))
        s.mark("End", 12)
        s.reset()
        s.delivered(10, 15)
        self.assertEqual(s.results["resume_count"], 1)


if __name__ == "__main__":
    unittest.main()
