"""Per-look audio regressions. Only synthetic analysis envelopes are used."""

import math
import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import sound
from dsp import reference


def frame(v=0.2, hit=False):
    return dict(
        level=v,
        kick=v,
        bass=v,
        mid=v,
        high=v,
        pitch=220.0,
        confidence=0.8,
        beat=float(hit),
        onset=hit,
        spectrum=np.full(16, v, float),
        wave=np.full(128, -v, float),
    )


def response(**kw):
    return sound.Response(dict(sound.DEFAULT, **kw))


class SoundTests(unittest.TestCase):
    def test_identity_and_validation(self):
        a = reference(0.13, 0.01)
        self.assertIs(response().apply(a, 0.01), a)
        self.assertEqual(set(sound.DEFAULT), {f["key"] for f in sound.SCHEMA})
        for patch in (
            dict(high_cut=100, low_cut=100),
            dict(gate=True),
            dict(detector=[]),
            dict(gain_db=math.nan),
            dict(retrigger_ms=math.inf),
            dict(unknown=1),
        ):
            with self.assertRaises(ValueError):
                response(**patch)
        for f in sound.SCHEMA:
            for val in f["options"] if "options" in f else (f["min"], f["max"]):
                with self.subTest(key=f["key"], value=val):
                    r = response(**{f["key"]: val})
                    b = r.apply(a, 0.01)
                    self.assertTrue(np.isfinite(b["spectrum"]).all())
                    self.assertTrue(0 <= b["level"] <= 1.0)

    def test_all_bands_and_crossovers(self):
        a = frame()
        for i in range(16):
            trim = response(**{f"eq{i}": -20}).apply(a, 0.02)
            expected = np.full(16, 0.2)
            expected[i] = 0.02
            np.testing.assert_allclose(trim["spectrum"], expected)
        b = response(sub_db=-20, sub_split=145, high_cut=2500).apply(a, 0.02)
        np.testing.assert_allclose(b["spectrum"][:3], 0.02)
        self.assertAlmostEqual(b["bass"], 0.2)
        self.assertAlmostEqual(b["kick"], 0.02)
        self.assertAlmostEqual(b["high"], 0.0)
        partial = response(low_cut=60).apply(a, 0.02)
        self.assertTrue(0 < partial["spectrum"][0] < 0.2)
        np.testing.assert_array_equal(a["spectrum"], np.full(16, 0.2))
        np.testing.assert_array_equal(a["wave"], np.full(128, -0.2))

    def test_gate_hold_hysteresis(self):
        r = response(gate=50, hold_ms=60)
        a = r.apply(frame(0.42, True), 0.02)
        self.assertFalse(a["onset"])
        self.assertEqual((a["pitch"], a["level"], a["beat"]), (0, 0, 0))
        self.assertTrue(r.apply(frame(0.51, True), 0.02)["onset"])
        self.assertEqual(r.apply(frame(0.41), 0.1)["level"], 0.41)
        self.assertEqual(r.apply(frame(0.3), 0.04)["level"], 0.3)
        self.assertEqual(r.apply(frame(0.3), 0.03)["level"], 0.0)

    def test_gate_does_not_reset_retrigger(self):
        r = response(gate=40, hold_ms=0, retrigger_ms=300)
        self.assertTrue(r.apply(frame(0.5, True), 0.01)["onset"])
        self.assertFalse(r.apply(frame(0.1), 0.05)["onset"])
        reopened = r.apply(frame(0.5, True), 0.05)
        self.assertFalse(reopened["onset"])
        self.assertEqual(reopened["beat"], 0.0)
        self.assertTrue(r.apply(frame(0.5, True), 0.21)["onset"])

    def test_input_dynamics(self):
        self.assertAlmostEqual(response(gain_db=-20).apply(frame(), 0.1)["level"], 0.02)
        self.assertAlmostEqual(response(curve=2).apply(frame(), 0.1)["level"], 0.04)
        self.assertGreater(response(compress=100).apply(frame(), 0.1)["level"], 0.2)
        for n in (1, 6, 10):
            r = response(attack_ms=100, release_ms=200)
            for _ in range(n):
                v = r.apply(frame(1.0), 0.1 / n)
            self.assertAlmostEqual(v["mid"], 1 - math.exp(-1))
            tail = r.apply(frame(0), 0.2)
            self.assertAlmostEqual(tail["mid"], v["mid"] * math.exp(-1))

    def test_beats(self):
        a = frame(0.0)
        a["spectrum"][1] = 0.8
        self.assertFalse(response(detector="high").apply(a, 0.04)["onset"])
        r = response(detector="low", decay_ms=100, retrigger_ms=200)
        self.assertTrue(r.apply(a, 0.04)["onset"])
        self.assertAlmostEqual(r.apply(frame(0), 0.1)["beat"], math.exp(-1))
        self.assertFalse(r.apply(a, 0.04)["onset"])
        r.apply(frame(0.0), 0.04)
        self.assertTrue(r.apply(a, 0.04)["onset"])
        for sensitivity, result in ((0.5, False), (2, True)):
            r = response(detector="level", sensitivity=sensitivity)
            self.assertEqual(r.apply(frame(0.05), 0.05)["onset"], result)

    def test_delayed_hits_survive_jitter_once(self):
        r = response(delay_ms=100)
        self.assertFalse(r.apply(frame(0.4, True), 0.05)["onset"])
        self.assertEqual(r.apply(frame(0.2), 0.05)["pitch"], 0.0)
        self.assertTrue(r.apply(frame(0.1), 0.05)["onset"])
        held = r.apply(frame(0.3), 0.01)
        self.assertFalse(held["onset"])
        self.assertAlmostEqual(held["level"], 0.4)
        self.assertEqual(held["pitch"], 220.0)
        self.assertAlmostEqual(r.apply(frame(0.9), 0.09)["level"], 0.1)
