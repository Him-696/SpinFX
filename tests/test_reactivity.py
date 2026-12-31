"""Coverage of the curated catalogue, migration, preset validation and band isolation."""

import json, sys, tempfile, unittest
from copy import deepcopy
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "spinfx"))
import app, engine, sound, dsp, details
from retired import RETIRED
from band_review import isolated


class Catalogue(unittest.TestCase):
    def test_library_integrity(self):
        art = json.loads(
            (ROOT / "spinfx/studio/gallery.js")
            .read_text()
            .split("=", 1)[1]
            .strip()
            .rstrip(";")
        )
        self.assertEqual(set(engine.DRAW), set(art))
        self.assertEqual(len(engine.DRAW) + len(RETIRED), 194)
        self.assertFalse(RETIRED.keys() & engine.DRAW.keys())
        self.assertTrue(set(details.DEFAULT) <= set(engine.DRAW))
        self.assertTrue(set(details.SCHEMA) <= set(engine.DRAW))
        for key in RETIRED:
            with self.assertRaises(ValueError):
                engine.Look(dict(engine.DEFAULT, effect=key))
            with self.assertRaises(ValueError):
                app.validate_config(
                    dict(
                        engine.BASE,
                        presets={
                            "Old": dict(
                                app.STARTERS["Energy · Smooth"], effect=key, details={}
                            )
                        },
                    )
                )

    def test_recover_projects_for_all_retired_ids(self):
        for key in RETIRED:
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / "studio.json"
                cfg = deepcopy(engine.BASE)
                cfg["audio"]["sendspin"] = False
                o = cfg["outputs"][0]
                o.update(
                    effect=key,
                    pixels=180,
                    mode="rgbw",
                    host="127.0.0.1",
                    enabled=True,
                    brightness=0.21,
                    details={"prior": 1},
                )
                o["device"].update(hold_ms=10000, segments="1-90,180-91")
                old = {k: o[k] for k in app.PRESET_KEYS}
                o2 = dict(
                    deepcopy(o),
                    id="extra",
                    host="127.0.0.2",
                    effect="energy",
                    details={},
                )
                cfg["outputs"].append(o2)
                cfg["presets"] = {
                    "Archived": old,
                    "Saved": deepcopy(app.STARTERS["Energy · Smooth"]),
                }
                for item in [*cfg["outputs"], *cfg["presets"].values()]:
                    item.pop("react_bands")
                original = json.dumps(cfg).encode()
                p.write_bytes(original)
                current, info = app.load_project(p)
                self.assertEqual(p.read_bytes(), original)
                self.assertEqual(info["archived"], 1)
                self.assertEqual(info["paused"], [o["name"]])
                backup = p.parent / info["copy"]
                self.assertEqual(backup.read_bytes(), original)
                self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
                self.assertEqual(app.load_project(p), (current, info))
                self.assertEqual(
                    current["outputs"][0],
                    dict(
                        o, react_bands=15, enabled=False, details={}, effect="spectrum"
                    ),
                )
                self.assertEqual(current["outputs"][1], dict(o2, react_bands=15))
                self.assertEqual(
                    current["presets"], {"Saved": app.STARTERS["Energy · Smooth"]}
                )
                app.write_file(p, current)
                self.assertEqual(app.load_project(p), (current, None))
                self.assertEqual(backup.read_bytes(), original)

    def test_unknown_ids_and_invalid_masks_refused(self):
        for k in (0, -2, 512, 1024, True, "all", [], 6.5, None):
            with self.assertRaises(ValueError):
                engine.Look(dict(engine.DEFAULT, react_bands=k))
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "studio.json"
            p.write_text(
                json.dumps(
                    dict(engine.BASE, outputs=[dict(engine.DEFAULT, effect="typo")])
                )
            )
            with self.assertRaises(ValueError):
                app.load_project(p)
            self.assertEqual(list(p.parent.iterdir()), [p])

    def test_every_mix_can_be_saved_with_every_effect(self):
        for k in engine.DRAW:
            for mask in range(1, 16):
                output = dict(engine.DEFAULT, effect=k, react_bands=mask)
                preset = {name: output[name] for name in app.PRESET_KEYS}
                cfg = dict(engine.BASE, presets={"Studio": preset}, outputs=[output])
                self.assertEqual(app.validate_config(json.loads(json.dumps(cfg))), cfg)


class SoundMix(unittest.TestCase):
    def test_tones_through_fft(self):
        for rate in (44100, 48000):
            for hz, i in [(60, 0), (180, 1), (940, 2), (5700, 3)]:
                ana = dsp.Analyser()
                routes = [sound.Response(sound.DEFAULT, 1 << k) for k in range(4)]
                n = rate // 60
                times = np.arange(25 * n) / rate
                src = 0.4 * np.sin(2 * np.pi * hz * times) * np.minimum(times * 30, 1)
                levels = []
                for j in range(25):
                    ana.accept(src[j * n : (j + 1) * n], rate)
                    v = ana.read(ana.last, 1 / 60, clocked=True)
                    levels.append([r.apply(v, 1 / 60)["level"] for r in routes])
                peaks = np.max(levels, axis=0)
                self.assertGreater(peaks[i], 0.5)
                self.assertLess(np.delete(peaks, i).max(), 0.02, (rate, hz, peaks))

    def test_input_cannot_leak_broadband_features(self):
        for mask in range(1, 15):
            for i in range(4):
                for detector in ("auto", "low", "high", "level", "flux"):
                    route = sound.Response(
                        dict(sound.DEFAULT, detector=detector, gate=10), mask
                    )
                    original = isolated(i)
                    frozen = original["spectrum"].copy()
                    f = route.apply(original, 1 / 60)
                    np.testing.assert_array_equal(original["spectrum"], frozen)
                    self.assertFalse(f["wave"].any())
                    self.assertFalse(f["pitch"])
                    if not (mask & (1 << i)):
                        self.assertFalse(
                            f["onset"] or f["beat"] or f["level"] or f["spectrum"].any()
                        )
                    elif detector == "auto":
                        self.assertTrue(f["onset"] and f["level"] > 0.2)
                    for j in range(4):
                        if j != i:
                            self.assertEqual(f[dsp.KEYS[j]], 0.0)

    def test_second_lane_adds_to_mix(self):
        r = sound.Response(sound.DEFAULT, 10)
        only_bass = isolated(1)
        mixed = deepcopy(only_bass)
        mixed["spectrum"][sound.LANES[3]] = 0.58
        x = r.apply(only_bass, 1 / 60)
        y = r.apply(mixed, 1 / 60)
        self.assertGreater(y["level"], x["level"])
        self.assertGreater(y["high"], 0)
        self.assertEqual(y["bass"], x["bass"])
        self.assertEqual(y["kick"], 0)
        self.assertEqual(y["mid"], 0)

    def test_different_outputs_and_muted_gain(self):
        e = isolated(2)
        muted = engine.Look(dict(engine.DEFAULT, react_bands=5, gains=[1, 1, 0, 1]))
        allowed = engine.Look(dict(engine.DEFAULT, react_bands=4, gains=[0, 0, 1, 0]))
        default = engine.Look(engine.DEFAULT)
        self.assertEqual(muted.render(e, 0.02).max(), 0)
        self.assertGreater(allowed.render(e, 0.02).max(), 0)
        self.assertTrue(allowed.mixed["onset"])
        self.assertGreater(default.render(e, 0.02).max(), 0)
        self.assertTrue(default.mixed["beat"])
        for effect in engine.DRAW:
            look = engine.Look(dict(engine.DEFAULT, effect=effect, gains=[0, 0, 0, 0]))
            self.assertFalse(look.render(e, 0.02).any(), effect)

    def test_focus_delay_and_eq(self):
        a = dict(sound.DEFAULT, delay_ms=100, eq0=-18, eq1=-18)
        r = sound.Response(a, 5)
        inp = isolated(0)
        y = [r.apply(inp, 0.020) for _ in range(7)]
        self.assertFalse(any(d["level"] for d in y[:5]))
        self.assertLess(y[-1]["kick"], 0.15)
        self.assertGreater(y[-1]["kick"], 0.06)


if __name__ == "__main__":
    unittest.main()
