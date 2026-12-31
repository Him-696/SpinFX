"""Release compatibility, independent live gradients and controller ownership."""
import copy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import app, audio_palette, dsp, engine, routing, tuning


class LiveColour(unittest.TestCase):
    def test_sound_modes_and_custom_ramps(self):
        signatures = set()
        for mode in ("ratio", "hue", "spectrum"):
            for n in (5, 401):
                x = np.linspace(0, 1, n)
                base = np.stack([x, x * 0, x * .1], axis=1)
                original = base.copy()
                options = dict(tuning.MOTION, reactive_palette=mode, palette_smooth_ms=0)
                palette = audio_palette.ReactivePalette(options)
                def draw(bins):
                    return palette.transform(base, {"spectrum": bins}, 1 / 60)
                self.assertTrue(np.array_equal(draw(np.zeros(16)), base))
                a, b = draw(np.arange(16) / 15), draw(np.arange(15, -1, -1) / 15)
                self.assertGreater(np.abs(a-b).sum(), .1)
                self.assertTrue(np.array_equal(base, original))
                for image in (a, b):
                    self.assertTrue(np.isfinite(image).all())
                    self.assertTrue(np.min(image) >= 0 and np.max(image) <= 1)
                signatures.add(a.tobytes())
                palette.lock = True
                self.assertFalse(draw(np.ones(16))[:, 1].any())
        self.assertEqual(len(signatures), 6)

    def test_spectrum_includes_each_bin(self):
        opt = dict(tuning.MOTION, reactive_palette="spectrum", palette_smooth_ms=0)
        palette = audio_palette.ReactivePalette(opt)
        for bins in np.eye(16):
            changed = palette.transform(np.zeros((5,3)), {"spectrum": bins}, .016)
            self.assertEqual(np.count_nonzero(changed.any(axis=1)), 1)

    def test_glide_uses_elapsed_seconds(self):
        output = []
        for fps in (15, 60, 100):
            palette = audio_palette.ReactivePalette(dict(tuning.MOTION, reactive_palette="ratio"))
            for _ in range(fps):
                result = palette.transform(np.zeros((5, 3)), {"spectrum": np.ones(16)*.3}, 1/fps)
            output.append(result)
        np.testing.assert_allclose(output[0], output[1])
        np.testing.assert_allclose(output[1], output[2])

    def test_all_renderers_and_muted_bands(self):
        signal = dsp.reference(.3, .016)
        saved = copy.deepcopy(engine.DEFAULT)
        for mode in ("ratio", "hue", "spectrum"):
            for rows in (1, 8):
                for fx in engine.EFFECTS:
                    o = dict(saved, effect=fx["id"], pixels=128, rows=rows,
                             motion=dict(saved["motion"], reactive_palette=mode),
                             stops=[[0,"#f10140"],[37,"#789011"],[100,"#cc5123"]])
                    look = engine.Look(o)
                    frame = look.render(signal, .016)
                    self.assertEqual(frame.shape, (128, 3))
                    self.assertTrue(look.motion.reactive.levels.max() > 0)
        only_high = engine.Look(dict(saved, react_bands=8,
                                  motion=dict(saved["motion"], reactive_palette="ratio")))
        only_high.render(signal, .016)
        self.assertFalse(only_high.motion.reactive.levels[:11].any())
        self.assertTrue(only_high.motion.reactive.levels[11:].any())
        self.assertEqual(saved, engine.DEFAULT)

    def test_old_presets_and_outputs_migrate_without_file_write(self):
        cfg = copy.deepcopy(engine.BASE)
        cfg["presets"] = copy.deepcopy(app.STARTERS)
        cfg["outputs"] = [dict(copy.deepcopy(engine.DEFAULT), id=str(i), host=f"127.0.0.{i+1}") for i in range(8)]
        legacy = copy.deepcopy(cfg)
        del legacy["audio"]["visualizer"]
        for o in legacy["outputs"]:
            del o["native"]
        for item in [*legacy["outputs"], *legacy["presets"].values()]:
            for key in audio_palette.FIELDS:
                del item["motion"][key]
        with TemporaryDirectory() as d:
            path = Path(d) / "studio.json"
            before = json.dumps(legacy).encode()
            path.write_bytes(before)
            loaded, notice = app.load_project(path)
            self.assertIsNone(notice)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(loaded, cfg)
            self.assertEqual(routing.migrate(loaded), cfg)

    def test_reservation_conflicts(self):
        o = dict(engine.DEFAULT, host="127.0.0.49", native=True)
        engine.validate(o)
        for bad in (dict(enabled=True), dict(native=1), dict(protocol="govee")):
            with self.assertRaises(ValueError):
                engine.validate(dict(o, **bad))
        self.assertNotIn("native", app.PRESET_KEYS)
        for changes in (dict(reactive_palette="random"),dict(palette_mix=101),
                        dict(palette_smooth_ms=-1),dict(palette_lock="false")):
            with self.assertRaises(ValueError):
                engine.validate(dict(o, motion=dict(o["motion"], **changes)))


if __name__ == "__main__":
    unittest.main()
