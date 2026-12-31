"""Cross-module regressions. No controller or access to saved app data required."""

import copy, json, sys, tempfile, time, unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from app import SpinFX, PRESET_KEYS, validate_config
from engine import BASE, DEFAULT, EFFECTS, Engine, Look
import routing as t
from dsp import reference


def look(**opts):
    return copy.deepcopy(dict(DEFAULT, **opts))


class Advanced(unittest.TestCase):
    def test_round_trip_old_data(self):
        old = {k: v for k, v in DEFAULT.items() if k not in t.EXTRAS and k != "device"}
        old.update(
            effect="energy", flip=True, pixels=180, gains=[0.47, 0.39, 0.49, 0.66]
        )
        preset = {k: v for k, v in old.items() if k in PRESET_KEYS}
        cfg = dict(
            revision=5,
            outputs=[old],
            presets={"Mix": preset},
            audio={**BASE["audio"], "name": "My player", "sendspin": False},
        )
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "studio.json"
            raw = json.dumps(cfg)
            f.write_text(raw)
            new = SpinFX(Path(d)).cfg
            self.assertEqual(f.read_text(), raw)
            self.assertEqual(new["revision"], 5)
            self.assertEqual(new["audio"], cfg["audio"])
            self.assertEqual(new["presets"]["Mix"]["gains"], old["gains"])
            self.assertEqual(new["outputs"][0]["device"], t.DEVICE)
            new["presets"]["Mix"]["sound"]["eq3"] = 3
            self.assertEqual(new["outputs"][0]["sound"]["eq3"], 0)
            self.assertEqual(validate_config(json.loads(json.dumps(new))), new)

    def test_strip(self):
        o = look(pixels=10)
        o["device"]["segments"] = "1-3, 9-7"
        a, b = t.indices(o)
        self.assertEqual(list(a), [0, 1, 2, 8, 7, 6])
        self.assertEqual(list(b), [0, 2, 4, 5, 7, 9])
        o["device"]["mapping"] = "copy"
        self.assertEqual(list(t.indices(o)[1]), [0, 4, 9, 0, 4, 9])
        frame = Look(o).render(reference(0, 0.02), 0.02)
        self.assertFalse(frame[[3, 4, 5, 9]].any())
        np.testing.assert_array_equal(frame[:3], frame[8:5:-1])
        for bad in ["0-1", "1-4,4-9", "11-3", "a", "1-2,", "6", "256-5"]:
            o["device"]["segments"] = bad
            with self.assertRaises(ValueError):
                Look(o)

    def test_gradient_and_modulation(self):
        n = 180
        for e in EFFECTS:
            o = look(effect=e["id"], pixels=n, rows=9 if e["layout"] == "matrix" else 1)
            o["stops"] = [
                [0, "#000000"],
                [10, "#ee0033"],
                [33, "#ef3355"],
                [100, "#080aff"],
            ]
            o["motion"].update(
                input1="kick",
                input2="bass",
                input3="pitch",
                input4="lfo",
                roll=-30,
                cycle_beats=1,
            )
            o["device"].update(rotate="90", limit=25)
            o["finish"].update(blur=2, cycle=15, trail=80, tiles=3, audio_hue=45)
            l = Look(o)
            frames = [
                l.render(dict(reference(i * 0.04, 0.04), pitch=400), 0.04)
                for i in range(24)
            ]
            with self.subTest(effect=e["id"]):
                self.assertLessEqual(np.max(frames), 64)
                self.assertEqual(frames[0].shape, (180, 3))
                self.assertFalse(np.all(np.stack(frames) == frames[0]))

    def test_validation(self):
        for bad in [
            [[0, "#ff00ff"]],
            [[0, "#FAFAFA"], [0, "#fff"]],
            [[1, "#aaaaaa"], [100, "#ffffff"]],
        ]:
            with self.assertRaises(ValueError):
                Look(look(stops=bad))
        for k, v in [
            ("monitor_fps", 0),
            ("pitch_method", "missing"),
            ("master", 150),
            ("fft", 4096),
            ("resolution", 12.2),
        ]:
            cfg = copy.deepcopy(BASE)
            cfg["analysis"][k] = v
            with self.assertRaises(ValueError):
                validate_config(cfg)

    def test_transition_and_master(self):
        a = np.zeros((180, 3), np.uint8)
        b = np.full_like(a, 200)
        for style in ("fade", "left", "right", "centre", "black", "dissolve"):
            for p in (0.0, 0.25, 0.6, 1.0):
                c = t.transition(a, b, p, style)
                self.assertEqual(c.dtype, np.uint8)
                self.assertLessEqual(c.max(), 200)
                if p == 0:
                    np.testing.assert_array_equal(c, a)
                if p == 1:
                    np.testing.assert_array_equal(c, b)
        eng = Engine()
        o = look(enabled=True, host="127.0.0.1", effect="spectrum", brightness=1.0)
        o["device"]["fade_ms"] = 2000
        eng.update([o])
        first = eng.rooms["main"]
        first.last = time.monotonic()
        first.previous = np.full((240, 3), 123, np.uint8)
        other = {**o, "effect": "energy"}
        eng.update([other])
        self.assertIsNotNone(eng.rooms["main"].fading)
        eng.update([other], dict(t.ANALYSIS, master=10))
        self.assertIsNone(eng.rooms["main"].fading)
        self.assertLessEqual(
            eng.rooms["main"].look.render(reference(0, 0.02), 0.02).max(), 26
        )
