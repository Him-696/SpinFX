"""Windows, hit glitter and independent band routing through the project and renderer."""

from copy import deepcopy
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import accents, app, details, engine, routing
from band_review import isolated
from role_review import values

DT = 1 / 60


def output(**settings):
    return dict(engine.DEFAULT, focus=dict(engine.DEFAULT["focus"], **settings))


def preset(o):
    return {k: deepcopy(o[k]) for k in app.PRESET_KEYS}


class Focus(unittest.TestCase):
    def test_defaults_leave_existing_looks_alone(self):
        defaults = engine.DEFAULT["focus"]
        self.assertEqual(defaults, routing.FOCUS)
        self.assertEqual(set(defaults), {x["key"] for x in routing.describe()["focus"]})
        fx = accents.Accents(engine.DEFAULT)
        source = np.linspace(0, 1, 180 * 3).reshape(-1, 3)
        self.assertIs(fx.apply(source, dict(kick=1.0, bass=1.0), DT, 1), source)
        for bad in (
            dict(span=0),
            dict(pieces=True),
            dict(spark="noise"),
            dict(scope="over"),
            dict(life=0),
            dict(trigger=101),
            dict(extra=True),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                engine.validate(output(**bad))

    def test_window_tied_edges_light_only_one_of_the_two_ends(self):
        for n, width, count in [(20, 5, 1), (180, 35, 63), (12, 5, 1)]:
            fx = accents.Accents(output(span=width, feather=0))
            self.assertEqual(
                int(fx.apply(np.ones((n, 3)), {}, DT, 1)[:, 0].sum()), count
            )

    def test_window_width_position_and_repeat(self):
        for anchor, start in ((0, 0), (50, 6), (100, 12)):
            fx = accents.Accents(output(span=40, pieces=4, anchor=anchor, feather=0))
            cell = np.zeros((20, 3))
            cell[start : start + 8] = 1
            for rows, n in ((1, 80), (2, 160), (80, 80)):
                actual = fx.apply(np.ones((n, 3)), {}, DT, rows)
                np.testing.assert_array_equal(actual, np.tile(cell, (n // 20, 1)))

    def test_feather_softens_edges_without_filling_the_gaps(self):
        fx = accents.Accents(output(span=40, pieces=2, feather=25))
        cells = fx.apply(np.ones((120, 3)), {}, DT, 1).reshape(2, 60, 3)
        profile = cells[0, :, 0]
        np.testing.assert_allclose(cells[0], cells[1])
        np.testing.assert_allclose(profile, profile[::-1])
        self.assertFalse(profile[:12].any())
        self.assertTrue(np.all(np.diff(profile[15:21]) > 0))
        self.assertEqual(profile[30], 1)

    def test_window_moves_with_selected_band_and_returns(self):
        fx = accents.Accents(output(span=20, anchor=0, travel="mid", feather=0))

        def centre(m):
            lit = fx.apply(np.ones((100, 3)), m, DT, 1)
            return np.flatnonzero(lit[:, 0]).mean()

        self.assertEqual(centre(dict(kick=1, bass=1, high=1)), 9.5)
        motion = [centre(dict(mid=1)) for _ in range(25)]
        self.assertTrue(9.5 < motion[0] < motion[4] < motion[-1])
        self.assertGreater(motion[-1], 88)
        for _ in range(25):
            end = centre({})
        self.assertEqual(end, 9.5)

    def test_floor_uses_brightest_channel_before_dimming(self):
        frame = np.array(
            [[0, 0.24, 0], [0.25, 0.25, 0.25], [0.27, 0.09, 0], [0, 0.09, 0.5]]
        )
        result = accents.Accents(output(floor=25)).apply(frame, {}, DT, 1)
        self.assertFalse(result[:2].any())
        self.assertTrue(0 < result[2, 0] < frame[2, 0])
        self.assertAlmostEqual(result[2, 0], 3 * result[2, 1])
        np.testing.assert_array_equal(result[3], frame[3])

    def test_sparks_fire_once_per_hit_then_expire(self):
        fx = accents.Accents(
            output(spark="low", scatter=25, spark_colour="white", life=100)
        )

        def draw(dt, **bands):
            return fx.apply(np.zeros((200, 3)), bands, dt, 1)

        self.assertFalse(draw(DT, mid=1, high=1).any())
        first = draw(DT, bass=0.9)
        self.assertEqual(np.count_nonzero(first[:, 0]), 50)
        np.testing.assert_allclose(draw(0.05, bass=0.9), first * 0.25)
        self.assertFalse(draw(0.06, bass=0.9).any())
        # A held bass note must not hide a new kick.
        self.assertEqual(draw(DT, bass=0.9, kick=0.9).max(), 1)
        self.assertFalse(draw(0.12, bass=0.9, kick=0.9).any())
        self.assertFalse(draw(0.12, bass=0.9).any())
        self.assertEqual(draw(DT, bass=0.9, kick=0.9).max(), 1)

    def test_spark_scope_respects_window_and_gaps(self):
        def burst(scope, span=50):
            fx = accents.Accents(
                output(
                    span=span,
                    anchor=0,
                    feather=0,
                    pieces=2,
                    spark="high",
                    scatter=25,
                    scope=scope,
                )
            )
            return fx.apply(np.zeros((200, 3)), dict(high=1), DT, 1)

        inside = burst("window")
        outside = burst("gaps")
        self.assertTrue(inside.any() and outside.any())
        self.assertFalse(inside.reshape(2, 100, 3)[:, 50:].any())
        self.assertFalse(outside.reshape(2, 100, 3)[:, :50].any())
        np.testing.assert_array_equal(inside + outside, burst("all"))
        self.assertFalse(burst("gaps", 100).any())

    def test_sensitivity_and_gradient_colour(self):
        def burst(trigger, colour):
            o = output(spark="mid", trigger=trigger, spark_colour=colour)
            o["stops"] = [[0, "#ff0000"], [100, "#0000ff"]]
            return (
                accents.Accents(o)
                .apply(np.zeros((80, 3)), dict(mid=0.1), DT, 1)
                .max(axis=0)
            )

        self.assertFalse(burst(5, "start").any())
        np.testing.assert_array_equal(burst(100, "start"), [1, 0, 0])
        np.testing.assert_array_equal(burst(100, "tip"), [0, 0, 1])

    def test_renderer_mutes_and_device_limits_apply_to_glitter(self):
        o = output(spark="kick", spark_colour="white", scatter=25)
        o.update(
            effect="mix_zone_gold",
            pixels=180,
            palette=["#000000"] * 5,
            brightness=1.0,
            mode="rgbw",
        )
        o["device"] = dict(o["device"], limit=40, segments="1-80")

        def render(master=0.5, **changes):
            look = engine.Look(dict(o, **changes))
            look.master = master
            return look.render(isolated(0), DT)

        image = render(react_bands=1)
        self.assertEqual(image[:, 3].max(), 51)
        self.assertFalse(image[:, :3].any())
        self.assertFalse(image[80:].any())
        self.assertFalse(render(master=0).any())
        self.assertFalse(render(react_bands=2).any())
        self.assertFalse(render(gains=[0.0, 1.0, 1.0, 1.0]).any())

    def test_all_role_assignments_survive_project_validation(self):
        key = "mix_zone_gold"
        self.assertNotIn(
            "order", {x["key"] for x in routing.describe()["details"][key]}
        )
        for sequence in product("kbmh", repeat=4):
            order = "".join(sequence)
            controls = dict(details.DEFAULT[key], order=order)
            o = dict(engine.DEFAULT, effect=key, details=controls)
            cfg = dict(engine.BASE, outputs=[o], presets={"Copy": preset(o)})
            clean = app.validate_config(json.loads(json.dumps(cfg)))
            self.assertEqual(clean["outputs"][0]["details"], controls)
            self.assertEqual(clean["presets"]["Copy"]["details"], controls)

    def test_repeated_roles_render_like_independent_inputs(self):
        key = "mix_zone_gold"
        o = dict(engine.DEFAULT, effect=key, pixels=180, brightness=1.0)
        z = np.array([0.77, 0.33, 0.02, 0.47])
        for order in ("kkkk", "bbbb", "mmmm", "hhhh", "kkmh", "hkmm", "bkbk"):
            custom = engine.Look(
                dict(o, details=dict(details.DEFAULT[key], order=order))
            )
            ref = engine.Look(o)
            for levels in (z, 1 - z):
                remap = levels[["kbmh".index(c) for c in order]]
                np.testing.assert_array_equal(
                    custom.render(values(levels), DT),
                    ref.render(values(remap), DT),
                    err_msg=order,
                )


class FocusPersistence(unittest.IsolatedAsyncioTestCase):
    async def test_097_migration_and_preset_round_trip(self):
        cfg = deepcopy(engine.BASE)
        cfg["audio"]["sendspin"] = False
        o = cfg["outputs"][0]
        key = "mix_aftershock"
        o.update(
            effect=key,
            details=dict(details.DEFAULT[key], order="bhmk"),
            pixels=180,
            mode="rgbw",
        )
        o["device"]["hold_ms"] = 10000
        cfg["presets"] = {"Before": preset(o)}
        legacy = deepcopy(cfg)
        del legacy["outputs"][0]["focus"]
        del legacy["presets"]["Before"]["focus"]
        with TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "studio.json"
            original = json.dumps(legacy)
            path.write_text(original)
            studio = app.SpinFX(root)
            self.assertEqual(studio.cfg, cfg)
            self.assertEqual(path.read_text(), original)
            change = deepcopy(studio.cfg)
            live = change["outputs"][0]
            live["focus"].update(span=35, pieces=4, spark="low", scope="gaps", life=315)
            live["details"]["order"] = "kkhh"
            change["presets"]["After"] = preset(live)
            await studio.commit(change)
            saved = app.SpinFX(root).cfg
            self.assertEqual(saved, change)
            self.assertEqual(saved["presets"]["Before"], cfg["presets"]["Before"])
            self.assertEqual(saved["presets"]["After"], preset(saved["outputs"][0]))
            self.assertNotIn("device", saved["presets"]["After"])
            self.assertEqual(saved["outputs"][0]["device"], o["device"])


if __name__ == "__main__":
    unittest.main()
