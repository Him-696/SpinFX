"""Regression tests for the four independent visual roles."""

from copy import deepcopy
from pathlib import Path
import itertools, json, sys, unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import dsp, app, engine, fx_ensemble as fx, details
from role_review import values
from retired import RETIRED


class Ensemble(unittest.TestCase):
    def test_independent_designs(self):
        self.assertEqual(len(fx.EFFECTS), 72)
        self.assertEqual(sum(e["layout"] == "matrix" for e in fx.EFFECTS), 8)
        self.assertEqual(
            len(set(e["name"] for e in engine.EFFECTS)), len(engine.EFFECTS)
        )
        for e in fx.EFFECTS:
            self.assertEqual(len(set(e["roles"])), 4)
            self.assertNotIn(e["id"], RETIRED)
            self.assertNotIn(e["name"].lower(), {v.lower() for v in RETIRED.values()})
            self.assertEqual(fx._DEFAULTS[e["id"]], details.DEFAULT[e["id"]])
            self.assertEqual(len(details.SCHEMA[e["id"]]), 6)

    def test_role_permutations_equal_rewiring(self):
        levels = np.array([0.31, 0.83, 0.67, 0.12])
        for e in fx.EFFECTS:
            key = e["id"]
            o = dict(
                engine.DEFAULT,
                effect=key,
                pixels=144,
                rows=9 if e["layout"] == "matrix" else 1,
            )
            for perm in itertools.permutations("kbmh"):
                order = "".join(perm)
                controls = dict(details.DEFAULT[key], order=order)
                custom = engine.Look(dict(o, details=controls))
                ref = engine.Look(o)
                for z in (levels, 1 - levels):
                    remapped = z[["kbmh".index(c) for c in perm]]
                    self.assertTrue(
                        np.array_equal(
                            custom.render(values(z), 1 / 30),
                            ref.render(values(remapped), 1 / 30),
                        ),
                        (key, order),
                    )
                preset = {k: custom.o[k] for k in app.PRESET_KEYS}
                clean = app.validate_config(
                    json.loads(
                        json.dumps(dict(engine.BASE, presets={"Rewire": preset}))
                    )
                )
                self.assertEqual(clean["presets"]["Rewire"]["details"], controls)
            for bad in ("hmbz", "hmb", "0", "kbmkb", None, 1):
                with self.assertRaises(ValueError):
                    details.validate(key, dict(details.DEFAULT[key], order=bad))

    def test_art_controls_change_the_image(self):
        signal = [dsp.reference(j / 29, 1 / 29) for j in range(27)]
        for e in fx.EFFECTS:
            key = e["id"]
            o = dict(
                engine.DEFAULT,
                effect=key,
                brightness=1.0,
                pixels=180,
                rows=10 if e["layout"] == "matrix" else 1,
            )

            def frames(d):
                look = engine.Look(dict(o, details=d))
                return np.stack([look.render(a, 1 / 29) for a in signal])

            stock = frames({})
            self.assertTrue(np.array_equal(stock, frames(details.DEFAULT[key])))
            for field in details.SCHEMA[key]:
                k = field["key"]
                alternate = dict(details.DEFAULT[key])
                alternate[k] = field["max"] if "max" in field else "hmbk"
                self.assertFalse(np.array_equal(stock, frames(alternate)), (key, k))

    def test_geometry_extremes_and_input_ownership(self):
        a = values([0.13, 0.56, 0.72, 0.32])
        original = deepcopy(a)
        for e in fx.EFFECTS:
            key = e["id"]
            for n, rows in [
                (1, 1),
                (7, 7),
                (3, 1),
                (10, 2),
                (256, 16),
                (512, 32),
                (4096, 64),
            ]:
                o = deepcopy(engine.DEFAULT)
                o.update(
                    effect=key,
                    pixels=n,
                    rows=rows,
                    mode="rgbw",
                    serpentine=True,
                    mirror=True,
                )
                o["device"]["rotate"] = "90"
                for extreme in ["min", "max"]:
                    o["details"] = {
                        s["key"]: s.get(extreme, "hbmk") for s in details.SCHEMA[key]
                    }
                    look = engine.Look(o)
                    for dt in (0.01, 0.017, 0.0667):
                        out = look.render(a, dt)
                        self.assertEqual(out.shape, (n, 4))
                        self.assertLessEqual(int(out.max()), 90)
        for k in original:
            np.testing.assert_equal(a[k], original[k])

    def test_history_clock_is_shared_by_taps(self):
        for key in ("mix_antenna", "mix_ricochet", "mix_carbon"):
            look = engine.Look(dict(engine.DEFAULT, effect=key, pixels=15))
            a = values([0.2, 0.4, 0.6, 0.8])
            for _ in range(32):
                look.render(a, 1 / 60)
            state = look.state["music"]
            self.assertAlmostEqual(state["clock"], 32 / 60)
            self.assertEqual(state["count"], 33)
        f = fx._Music.__new__(fx._Music)
        f.s = {}
        f.speed = 1
        for dt in [1 / 60, 1 / 100, 1 / 30, 0.002]:
            f.s = {}
            for i in range(1, 1000):
                f.dt = dt
                f.timeline = None
                f.lanes = np.array([1, 2, 3, 4]) * i * dt
                now = i * dt
                a = f.history(0.31)
                b = f.history(np.array([0.31, 0]), lane=2)
                if i % 79 == 0:
                    np.testing.assert_allclose(
                        a, np.array([1, 2, 3, 4]) * max(0.0, now - 0.31), atol=1e-8
                    )
                    np.testing.assert_allclose(b, [a[2], now * 3], atol=1e-8)
            self.assertLessEqual(f.s["count"], 640)
            self.assertAlmostEqual(f.s["clock"], 999 * dt)

    def test_silence_and_replay(self):
        off = values([0] * 4)
        on = values([0.8, 0.24, 0.29, 0.55])
        for e in fx.EFFECTS:
            key = e["id"]
            a = engine.Look(dict(engine.DEFAULT, effect=key, pixels=180))
            self.assertFalse(a.render(off, 1 / 60).any(), key)
            self.assertTrue(a.render(on, 1 / 60).any(), key)
            for _ in range(42):
                final = a.render(off, 1 / 60)
            self.assertFalse(final.any(), key)
            b = deepcopy(a)
            self.assertTrue(
                np.array_equal(a.render(on, 1 / 60), b.render(on, 1 / 60)), key
            )


if __name__ == "__main__":
    unittest.main()
