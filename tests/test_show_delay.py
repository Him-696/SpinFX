"""Rendering boundaries and sound delays for Live. No sockets or playback devices."""
from contextlib import nullcontext
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import dsp, engine, live_show


def output(delay=100, split=False):
    o = deepcopy(engine.DEFAULT)
    o.update(enabled=True, host="127.0.0.1", pixels=120, fps=50)
    o["sound"]["delay_ms"] = delay
    o["device"]["hold_ms"] = 40
    if split:
        o["strips"] = [
            dict(start=60, end=1, effect="studio", bands=15),
            dict(start=61, end=120, effect="energy", bands=15),
        ]
    return o


def show(o, left=0, right=0, mode="manual"):
    bank = {k: {"sound": dict(o["sound"], delay_ms=delay)}
            for k, delay in (("a", left), ("b", right))}
    spec = dict(queue=["user:a", "user:b"], mode=mode, count=4, fade=500,
                mix=100, colour="own", intensity=100)
    return live_show.create(o, spec, bank, {}, ("sound",))


def frame(active):
    a = dsp.reference(.9, .02)
    if active:
        a.update(level=.8, onset=True)
    else:
        a.update(level=0., onset=False, beat=0., spectrum=np.zeros(16), wave=np.zeros(128),
                 kick=0., bass=0., mid=0., high=0.)
    return a


class ShowDelay(unittest.TestCase):
    def setUp(self):
        self.now = 10.
        self.sent = []
        self.sink = SimpleNamespace(sendto=lambda data, addr: self.sent.append(data))
        clock = patch.object(engine, "time", SimpleNamespace(monotonic=lambda: self.now))
        clock.start()
        self.addCleanup(clock.stop)

    def tick(self, room, active=False, held=False):
        room.tick(self.sink, frame(active), self.now, held)
        self.assertFalse(room.err)
        self.now += .02001

    def test_ending_show_does_not_replay_buffered_studio_audio(self):
        o = output()
        room = engine.Output(o)
        room.look.master = .34
        before = room.look
        self.tick(room, True)
        self.assertTrue(before.sound.buffer)
        room.show = show(o)
        for _ in range(10):
            self.tick(room)
        room.show = None
        for _ in range(10):
            self.tick(room)
            self.assertEqual(room.look.mixed["level"], 0.)
            self.assertFalse(room.look.mixed["onset"])
        self.assertIsNot(room.look, before)
        self.assertEqual(room.look.master, .34)
        self.assertEqual(len(self.sent), 21)

    def test_direct_replacement_and_stop_preserve_other_strip_clock_and_tail(self):
        o = output(split=True)
        room = engine.Output(o)
        original = room.look.parts[0][2]
        unaffected = room.look.parts[1][2]
        self.tick(room, True)
        room.show = show(o, 20, 90)
        self.tick(room, True)
        first = room.show
        self.assertTrue(first.b.sound.buffer)
        room.pending = self.now
        room.show = show(o)
        self.tick(room)
        self.assertFalse(room.show.b.mixed["onset"])
        self.assertIsNot(room.look.parts[0][2], original)
        self.assertFalse(room.look.parts[0][2].sound.buffer)
        room.show = None
        levels = []
        for _ in range(10):
            self.tick(room)
            self.assertIs(unaffected, room.look.parts[1][2])
            levels.append(unaffected.mixed["level"])
            self.assertEqual(room.look.mixed["level"], 0.)
        self.assertGreater(max(levels), .5)
        self.assertGreater(unaffected.elapsed, .22)
        self.assertEqual(len(self.sent), 13)

    def test_stop_during_hold_discards_delayed_studio_before_short_resume(self):
        o = output()
        room = engine.Output(o)
        self.tick(room, True)
        room.show = show(o)
        self.tick(room)
        room.show = None
        self.tick(room, held=True)
        self.assertEqual(len(self.sent), 2)
        self.assertFalse(room.look.sound.buffer)
        for _ in range(8):
            self.tick(room)
            self.assertEqual(room.look.mixed["level"], 0.)

    def test_hold_follows_longest_live_delay_including_both_sides_of_a_fade(self):
        o = output()
        room = engine.Output(o)
        self.assertEqual(room.release_after_ms(), 140)
        room.show = show(o, 200, 50)
        self.assertEqual(room.release_after_ms(), 240)
        room.show = show(o, 50, 200)
        self.assertEqual(room.release_after_ms(), 240)
        room.show = show(o, 20, 300, mode="beats")
        self.assertEqual(room.release_after_ms(), 140)
        room.show.requested = True
        self.tick(room, True)
        self.assertEqual(room.release_after_ms(), 340)
        room.show = None
        self.assertEqual(room.release_after_ms(), 140)

    def test_engine_loop_sends_late_audio_before_releasing_output(self):
        o = output(delay=0)
        e = engine.Engine()
        e.update([o])
        room = e.rooms[o["id"]]
        room.show = show(o, 0, 200)
        start = self.now
        levels = []
        self.sink.setblocking = lambda value: None
        self.sink.sendto = lambda data, addr: levels.append((self.now-start, room.show.b.mixed["level"]))
        e.finish = SimpleNamespace(is_set=lambda: self.now > start+.5,
                                   wait=lambda delay: setattr(self,"now",self.now+delay))
        e.analyser.read = lambda *a, **kw: frame(self.now < start+.035)
        e.rhythm.update = lambda data, now, tab: data
        with patch.object(engine, "socket", SimpleNamespace(
                AF_INET=2, SOCK_DGRAM=2,
                socket=lambda *_: nullcontext(self.sink))):
            e.loop()
        self.assertTrue(any(t >= .19 and level > .5 for t,level in levels))
        self.assertLess(levels[-1][0], .3)
        self.assertTrue(room.health.released)


if __name__ == "__main__":
    unittest.main()
