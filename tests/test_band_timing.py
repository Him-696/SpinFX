"""Attack freshness is per output, before any intentional visual delay."""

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


class BandTiming(unittest.TestCase):
    def capture(self, suppress_global=False):
        # Four tones exercise the actual spectral lane selector.
        analyser = dsp.Analyser()
        t = np.arange(1024 if suppress_global else 800) / 48000
        analyser.accept(
            sum(0.17 * np.sin(2 * np.pi * f * t) for f in (55, 160, 750, 4400)),
            48000,
        )
        self.stamp = analyser.last
        if suppress_global:
            analyser.last_onset = self.stamp
        self.frame = analyser.read(self.stamp + 0.025, 0.01, clocked=True)
        self.assertEqual(self.frame["onset"], not suppress_global)

    def room(self, mask, **settings):
        return engine.Output(dict(
            engine.DEFAULT, enabled=True, host="127.0.0.1", react_bands=mask,
            sound=dict(sound.DEFAULT, **settings),
        ))

    def draw(self, room, age):
        now = self.stamp + age
        # Engine.loop clears the global onset on repeat reads of one hop.
        frame = self.frame if room.last is None else dict(self.frame, onset=False)
        with patch.object(engine, "time", SimpleNamespace(monotonic=lambda: now)):
            room.tick(SimpleNamespace(sendto=lambda *_: None), frame, now, False)
        return room.look.mixed

    def test_selected_and_full_mix_expire_at_the_same_time(self):
        self.capture()
        for mask in (1, 2, 4, 8, 11, 15):
            with self.subTest(mask=mask):
                for age in (0.2, 0.081, 0.079):
                    result = self.draw(self.room(mask), age)
                    self.assertEqual(result["onset"], age < 0.08)
                    self.assertGreater(result["level"], 0)
                    if mask != 15 and age > 0.08:
                        self.assertEqual(result["beat"], 0)
        self.assertTrue(self.frame["onset"])

    def test_local_rise_without_a_global_onset_or_60hz_stamp(self):
        self.capture(suppress_global=True)
        self.assertNotIn("hop_time", self.frame)
        for mask in (1, 2, 4, 8, 15):
            with self.subTest(mask=mask):
                settings = dict(detector="level") if mask == 15 else {}
                self.assertTrue(self.draw(self.room(mask, **settings), 0.025)["onset"])
                self.assertFalse(self.draw(self.room(mask, **settings), 0.2)["onset"])

    def test_user_delay_preserves_only_hits_that_arrived_fresh(self):
        self.capture()
        for mask in (1, 2, 4, 8, 15):
            for initial in (0.025, 0.2):
                with self.subTest(mask=mask, initial=initial):
                    room = self.room(mask, delay_ms=200)
                    hits = [
                        self.draw(room, initial + step * 0.05)["onset"]
                        for step in range(6)
                    ]
                    self.assertEqual(hits, [False] * 4 + [initial < 0.08, False])


if __name__ == "__main__":
    unittest.main()
