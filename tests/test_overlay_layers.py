"""Deterministic overlay timing, visual separation, migration and hardware pipeline."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import accents, app, engine
from band_review import isolated

DT = 1/60
STACK = dict(spark="kick", glitter_mix=68, trail="mid", chase="bass",
             islands="low", wash="pulse")
LOUD = dict(kick=1, bass=1, mid=1, high=1, pulse=1)
BLACK = np.zeros((180,3))


def layer(**settings):
    return accents.Accents(dict(engine.DEFAULT, focus=dict(engine.DEFAULT["focus"], **settings)))


class Overlays(unittest.TestCase):
    def test_masks_and_glitter_preserved_on_old_outputs_and_presets(self):
        cfg = deepcopy(engine.BASE)
        cfg["outputs"][0]["focus"].update(spark="low", span=25, pieces=3, scope="gaps")
        cfg["presets"] = {"Before": {k: deepcopy(cfg["outputs"][0][k]) for k in app.PRESET_KEYS}}
        old = deepcopy(cfg)
        for item in (old["outputs"][0], old["presets"]["Before"]):
            for _, k, *_ in accents.LAYER_FIELDS:
                del item["focus"][k]
        with TemporaryDirectory() as root:
            path = Path(root) / "studio.json"
            raw = json.dumps(old)
            path.write_text(raw)
            loaded, notice = app.load_project(path)
            self.assertEqual(loaded, cfg)
            self.assertIsNone(notice)
            self.assertEqual(path.read_text(), raw)
            loaded["outputs"][0]["focus"].update(STACK)
            loaded["presets"]["Before"]["focus"].update(STACK)
            app.write_file(path, loaded)
            self.assertEqual(app.load_project(path)[0], loaded)

    def test_every_layer_adds_a_different_shape_preserving_the_base(self):
        frame = np.tile([.32,.17,.09], (180,1))
        shapes = set()
        for key in ("spark", "chase", "trail", "islands", "wash"):
            fx = layer(**{key:STACK[key]}, glitter_mix=68)
            np.testing.assert_array_equal(fx.apply(frame, {}, DT, 1), frame)
            image = fx.apply(frame, LOUD, DT, 1)
            self.assertTrue(np.all(image >= frame))
            self.assertLessEqual(image.max(), 1.)
            shape = (image > frame).any(axis=1)
            self.assertGreater(shape.sum(), 0)
            if key == "wash":
                self.assertTrue(shape.all())
                self.assertLessEqual((image-frame).max(), .22)
            else:
                self.assertLess(shape.sum(), 80)
            shapes.add(shape.tobytes())
        self.assertEqual(len(shapes), 5)

    def test_chase_launch_direction_and_pair_of_independent_heads(self):
        for direction in ("forward", "reverse", "out"):
            fx = layer(chase="bass", chase_ms=400, chase_dir=direction)
            self.assertFalse(fx.apply(BLACK, dict(high=1), DT, 1).any())
            fx.apply(BLACK, dict(bass=1), DT, 1)
            half = fx.apply(BLACK, {}, .20, 1)
            if direction == "out":
                np.testing.assert_allclose(half, half[::-1], atol=1e-12)
                self.assertTrue(half[45].any() and half[134].any())
            else:
                self.assertLess(abs(half.max(axis=1).argmax() - 90), 2)
                j = fx.apply(BLACK, {}, .10, 1).max(axis=1).argmax()
                self.assertLess(abs(j - (134 if direction == "forward" else 45)), 2)
        fx = layer(chase="bass", chase_ms=400)
        self.assertTrue(fx.apply(BLACK, dict(bass=1), DT, 1)[0].any())
        fx.apply(BLACK, {}, .10, 1)
        pair = fx.apply(BLACK, dict(bass=1), .10, 1)
        self.assertTrue(pair[90].any() and pair[-1].any())
        self.assertFalse(pair[:20].any())

    def test_voice_ribbon_moves_leaves_a_tail_then_disappears(self):
        fx = layer(trail="mid", trail_ms=300)
        self.assertFalse(fx.apply(BLACK, dict(bass=1, high=1), DT, 1).any())
        first = fx.apply(BLACK, dict(mid=.3), DT, 1)
        next_frame = fx.apply(BLACK, dict(mid=1), .03, 1)
        self.assertTrue(next_frame[first.max(axis=1).argmax()].any())
        self.assertGreater(next_frame.max(axis=1).argmax(), first.max(axis=1).argmax())
        self.assertTrue(fx.apply(BLACK, {}, .08, 1).any())
        self.assertFalse(fx.apply(BLACK, {}, .25, 1).any())

    def test_islands_step_on_attacks_not_held_notes(self):
        fx = layer(islands="low")
        self.assertFalse(fx.apply(BLACK, dict(mid=1), DT, 1).any())
        first = fx.apply(BLACK, dict(bass=.9), DT, 1)
        self.assertTrue(first[:45].any())
        self.assertFalse(first[45:].any())
        self.assertFalse(fx.apply(BLACK, dict(bass=.9), .35, 1).any())
        second = fx.apply(BLACK, dict(kick=1, bass=.9), DT, 1)
        self.assertTrue(second[45:90].any())
        self.assertFalse(second[:45].any())

    def test_marker_ids_consumed_once_even_if_silent_or_stale(self):
        for source, cue in accents.CUES.items():
            fx = layer(wash=source, wash_ms=100)
            def hit(i, value=1., stale=False):
                return fx.apply(BLACK, {source:value, "attack_expired":stale,
                                "music":{"counts":{cue:i}}}, .12, 1).any()
            self.assertFalse(hit(0))
            self.assertTrue(hit(1))
            self.assertFalse(hit(1))
            self.assertFalse(hit(2, 0.))
            self.assertFalse(hit(2))
            self.assertFalse(hit(3, stale=True))
            self.assertFalse(hit(3))
            self.assertTrue(hit(4))

    def test_glitter_scope_never_misses_a_tiny_target(self):
        fx = layer(spark="kick", scope="window", span=5, anchor=0, feather=0, scatter=1)
        for _ in range(20):
            out = fx.apply(BLACK[:20], dict(kick=1), .06, 1)
            self.assertTrue(out[0].any())
            self.assertFalse(out[1:].any())
            fx.apply(BLACK[:20], {}, .3, 1)

    def test_stacked_layers_expire_respect_zero_mix_and_follow_palette(self):
        fx = layer(**STACK)
        self.assertTrue(fx.apply(BLACK, LOUD, DT, 1).any())
        fx.skip(.6)
        self.assertFalse(fx.apply(BLACK, {}, DT, 1).any())
        fx = layer(**dict(STACK, glitter_mix=0, chase_mix=0, islands_mix=0, trail_mix=0, wash_mix=0))
        self.assertIs(fx.apply(BLACK, LOUD, DT, 1), BLACK)
        fx = layer(**STACK)
        image = fx.apply(BLACK, LOUD, DT, 1, np.tile([0.,1.,0.], (5,1)))
        self.assertFalse(image[:, [0,2]].any())
        self.assertTrue(image[:, 1].any())
        self.assertLess(image.max(), .91)

    def test_all_looks_on_strip_and_matrix_with_device_cap(self):
        for effect in engine.EFFECTS:
            for n, rows in ((180,1),(96,8)):
                o = deepcopy(engine.DEFAULT)
                o.update(effect=effect["id"], pixels=n, rows=rows, brightness=1.)
                o["focus"].update(STACK)
                o["device"].update(limit=20)
                fx = engine.Look(o)
                frame = fx.render(isolated(0), DT)
                self.assertEqual(frame.shape, (n,3))
                self.assertLessEqual(frame.max(), 51)
                fx.skip(.85)
                self.assertTrue(np.isfinite(fx.render(isolated(1), DT)).all())

    def test_one_pixel_range_and_band_mute(self):
        out = deepcopy(engine.DEFAULT)
        out.update(pixels=12, rows=1, effect="energy")
        out["focus"].update(STACK)
        out["strips"] = [dict(start=1,end=1,effect="studio",bands=1),
                         dict(start=12,end=6,effect="energy",bands=4)]
        fx = engine.Look(out)
        pixels = fx.render(isolated(0), DT)
        base = engine.Look(dict(out, focus=engine.DEFAULT["focus"])).render(isolated(0), DT)
        self.assertTrue((pixels[0] > base[0]).any())
        self.assertFalse(pixels[1:5].any())
        # Energy has an idle centre LED. Muted layers must leave that exact base.
        np.testing.assert_array_equal(pixels[5:], base[5:])


if __name__ == "__main__":
    unittest.main()
