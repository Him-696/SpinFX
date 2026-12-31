"""Editor contract and deterministic, silent regression tests for created looks."""

from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import composer, dsp, engine

INFO = composer.describe()
STEP = 1 / 60
HIT = {"kick": 1.0}
WHITE = np.ones((5, 3))


def layer(**changes):
    return dict(INFO["layer"], **changes)


def recipe(*layers, layout="strip"):
    return dict(name="Test", layout=layout, layers=list(layers))


def play(value, signal=HIT, n=180, rows=1, state=None, dt=STEP, **params):
    settings = dict(dict(composition=value, palette=WHITE), **params)
    return composer.render(
        n, rows, 0, dt, signal, settings, {} if state is None else state
    )


class Recipes(unittest.TestCase):
    def test_editor_contract(self):
        data = composer.describe()
        self.assertEqual(data, json.loads(json.dumps(data, allow_nan=False)))
        self.assertEqual(
            set(data["layer"]),
            set(data["ranges"]) | set(data["options"]) | {"mute", "hex"},
        )
        self.assertGreaterEqual(len(data["options"]["kind"]), 14)
        names = set()
        for value in data["templates"]:
            self.assertEqual(value, composer.validate(value))
            names.add(value["name"])
        self.assertGreaterEqual(len(names), 6)
        self.assertEqual(len(names), len(data["templates"]))
        data["layer"]["mute"] = True
        data["templates"][0]["layers"][0]["width"] = 0
        self.assertEqual(INFO, composer.describe())
        self.assertEqual({}, composer.validate(composer.DEFAULT))
        self.assertFalse(play({}).any())

    def test_reject_malformed(self):
        good = recipe(layer())
        for value in [
            False,
            None,
            [],
            0,
            dict(good, unknown=True),
            dict(good, layout=[]),
            dict(good, layout="other"),
            recipe(),
            recipe(None),
            recipe({}),
            recipe(*([layer()] * 9)),
            dict(good, layers=(layer(),)),
        ]:
            with self.assertRaises(ValueError):
                composer.validate(value)
        for name in (
            None,
            2,
            "",
            " ",
            " hi",
            "hi ",
            "hi\nthere",
            "b" * 49,
            "__proto__",
        ):
            with self.assertRaises(ValueError):
                composer.validate(dict(good, name=name))
        bad = [
            dict(unknown="field"),
            dict(mute=1),
            dict(start=24, end=24),
            dict(top=60, bottom=58),
        ]
        bad.extend(
            dict(hex=h)
            for h in [0, None, "#fff", "#00112233", "#00000g", "00aaff", "#f8e233\n"]
        )
        for key in INFO["options"]:
            bad.extend({key: v} for v in ([], False, "?"))
        for key, (a, b, step, unit) in INFO["ranges"].items():
            bad.extend({key: v} for v in (a - 1, b + 1, True, 1.5, float("nan"), "20"))
        for change in bad:
            with self.subTest(change=change), self.assertRaises(ValueError):
                composer.validate(recipe(layer(**change)))

    def test_eight_layers_through_rgbw(self):
        value = recipe(
            *[
                layer(kind=k, source="all", colour="fixed", hex="#ffffff")
                for k in (
                    "beam",
                    "lasers",
                    "glitter",
                    "sparks",
                    "comets",
                    "radar",
                    "rain",
                    "rings",
                )
            ],
            layout="matrix"
        )
        for n, rows in [(180, 1), (4096, 64)]:
            o = dict(
                engine.DEFAULT,
                composition=value,
                mode="rgbw",
                pixels=n,
                rows=rows,
                brightness=0.28,
            )
            look = engine.Look(o)
            frame = look.render(dsp.reference(0, STEP), STEP)
            self.assertEqual(frame.shape, (n, 4))
            self.assertTrue(frame[:, 3].any())
            self.assertLessEqual(frame.max(), round(255 * 0.28))

    def test_all_templates_in_engine(self):
        for value in INFO["templates"]:
            saved = deepcopy(value)
            rows = 12 if value["layout"] == "matrix" else 1
            with self.subTest(name=value["name"]):
                look = engine.Look(
                    dict(engine.DEFAULT, composition=value, pixels=180, rows=rows)
                )
                frames = np.array(
                    [
                        look.render(dsp.reference(i * STEP, STEP), STEP)
                        for i in range(12)
                    ]
                )
                self.assertEqual(frames.dtype, np.uint8)
                self.assertEqual(frames.shape[:2], (12, 180))
                self.assertGreater(frames.max(), 10)
                self.assertTrue(np.any(np.diff(frames, axis=0)))
                self.assertEqual(value, saved)


class Signals(unittest.TestCase):
    def test_source_isolation(self):
        for source, accepted in {
            "kick": ["kick"],
            "bass": ["bass"],
            "mids": ["mid"],
            "treble": ["high"],
            "low": ["kick", "bass"],
            "all": ["kick", "bass", "mid", "high", "level"],
        }.items():
            for key in ("kick", "bass", "mid", "high", "level", "onset", "beat"):
                for trigger in ("hit", "level"):
                    result = play(
                        recipe(layer(source=source, trigger=trigger)), {key: 1.0}
                    )
                    self.assertEqual(
                        result.any(), key in accepted, (key, source, trigger)
                    )

    def test_muting_and_gate(self):
        for option in [dict(mute=True), dict(opacity=0), dict(sensitivity=15)]:
            self.assertFalse(play(recipe(layer(**option))).any())
        r = recipe(layer(threshold=40, sensitivity=200))
        self.assertFalse(play(r, {"kick": 0.19}).any())
        self.assertTrue(play(r, {"kick": 0.21}).any())

    def test_attack_without_sustained_retrigger(self):
        state = {}
        r = recipe(layer(tail=0))
        frames = np.array([play(r, state=state) for _ in range(75)])
        self.assertTrue(frames[0].any())
        self.assertTrue((frames.max(axis=(0, 2)) > 0.1).all())
        self.assertFalse(frames[24:].any())
        self.assertFalse(play(r, {}, state=state).any())
        self.assertTrue(play(r, state=state).any())
        r["layers"][0]["trigger"] = "level"
        for _ in range(75):
            self.assertTrue(play(r, state=state).any())

    def test_low_detects_kick_over_bass(self):
        r = recipe(layer(source="low", tail=0))
        state = {}
        for i in range(40):
            frame = play(r, dict(bass=1), state=state)
        self.assertFalse(frame.any())
        self.assertTrue(play(r, dict(bass=1, kick=0.4), state=state).any())

    def test_silence_at_slowest_motion(self):
        for trigger in ("level", "hit"):
            r = recipe(layer(trigger=trigger, tail=100, speed=10))
            state = {}
            params = dict(state=state, dt=STEP * 0.05, composer_dt=STEP, speed=0.0)
            self.assertTrue(play(r, **params).any())
            for _ in range(43):
                frame = play(r, {}, **params)
            self.assertFalse(frame.any())


class Pictures(unittest.TestCase):
    def test_shapes_move_and_clear(self):
        for n, rows in ((180, 1), (512, 16)):
            for trigger in ("hit", "level"):
                traces = set()
                for kind in INFO["options"]["kind"]:
                    with self.subTest(kind=kind, trigger=trigger, rows=rows):
                        value = recipe(
                            layer(kind=kind, trigger=trigger), layout="matrix"
                        )
                        state = {}
                        self.assertFalse(play(value, {}, n, rows, state).any())
                        frames = np.array(
                            [
                                play(
                                    value,
                                    HIT if trigger == "level" or i == 0 else {},
                                    n,
                                    rows,
                                    state,
                                )
                                for i in range(21)
                            ]
                        )
                        self.assertGreater(frames.max(), 0.05)
                        if kind != "bar" or trigger != "level":
                            self.assertGreater(
                                np.abs(np.diff(frames, axis=0)).max(), 0.01
                            )
                        traces.add((frames[..., 0] * 255).astype(np.uint8).tobytes())
                        for _ in range(42):
                            frame = play(value, {}, n, rows, state)
                        self.assertFalse(frame.any())
                self.assertEqual(len(traces), len(INFO["options"]["kind"]))

    def test_sizes_and_limits(self):
        extreme = dict(
            width=1, speed=300, repeat=12, sensitivity=300, threshold=95, tail=100
        )
        for kind in INFO["options"]["kind"]:
            for n, rows in [(1, 1), (7, 1), (63, 63), (99, 9), (4096, 64)]:
                r = recipe(
                    *[
                        layer(kind=kind, direction=d, **extreme)
                        for d in INFO["options"]["direction"]
                    ],
                    layout="matrix"
                )
                a = play(r, n=n, rows=rows)
                self.assertEqual(a.shape, (n, 3))
                self.assertTrue(np.issubdtype(a.dtype, np.floating))
                self.assertTrue((a >= 0).all() and (a <= 1).all())
        for n, rows in [(0, 1), (12, 0), (21, 2), (4097, 1), (100, 1.5)]:
            with self.assertRaises(ValueError):
                play(r, n=n, rows=rows)

    def test_zones_and_strip_on_panel(self):
        l = layer(
            kind="bar", trigger="level", start=25, end=50, top=20, bottom=70, width=100
        )
        a = play(recipe(l, layout="matrix"), n=200, rows=10).reshape(10, 20, 3)
        mask = np.zeros((10, 20), bool)
        mask[2:7, 5:10] = True
        np.testing.assert_array_equal(a.any(axis=2), mask)
        b = play(recipe(l), n=200, rows=10).reshape(10, 20, 3)
        np.testing.assert_array_equal(b, np.tile(a[2:3], (10, 1, 1)))

    def test_beam_directions_and_repeat(self):
        first = play(recipe(layer()))
        np.testing.assert_allclose(
            first, play(recipe(layer(direction="reverse")))[::-1], atol=1e-12
        )
        repeated = play(recipe(layer(repeat=3)))
        np.testing.assert_allclose(repeated[:60], repeated[-60:], atol=1e-12)
        middle = play(recipe(layer(direction="out")))
        edges = play(recipe(layer(direction="in")))
        self.assertGreater(middle[90, 0], edges[90, 0])
        self.assertGreater(edges[0, 0], middle[0, 0])
        r = recipe(layer(direction="alternate"))
        state = {}
        np.testing.assert_allclose(first, play(r, state=state))
        for i in range(44):
            play(r, {}, state=state)
        np.testing.assert_allclose(first[::-1], play(r, state=state), atol=1e-12)

    def test_recipe_change_and_palette_cache(self):
        state = {}
        r = recipe(layer(trigger="level"))
        pal = np.zeros((5, 3))
        pal[:, 0] = 1
        self.assertTrue(play(r, state=state, palette=pal)[:, 0].any())
        pal[:] = (0, 0, 1)
        self.assertFalse(play(r, state=state, palette=pal)[:, 0].any())
        self.assertTrue(play(r, state=state, palette=pal, ramp=WHITE)[:, 0].any())
        r["layers"][0]["mute"] = True
        self.assertFalse(play(r, state=state, palette=pal).any())
        self.assertFalse(play({}, state=state).any())
        self.assertNotIn("composer", state)

    def test_colours_and_compositing(self):
        red = layer(colour="fixed", hex="#ff0000", opacity=36)
        purple = layer(colour="fixed", hex="#fa00ff", opacity=62)
        a = play(recipe(red))
        b = play(recipe(purple))
        self.assertFalse(a[:, 1:].any())
        alpha = b[:, 2:3]
        for blend, expected in {
            "add": a + b,
            "max": np.maximum(a, b),
            "screen": a + (1 - a) * b,
            "over": a * (1 - alpha) + b,
            "cut": a * (1 - alpha),
        }.items():
            np.testing.assert_allclose(
                play(recipe(red, dict(purple, blend=blend))), expected, atol=1e-12
            )
        palette = np.arange(15).reshape(5, 3) / 15
        for index, slot in enumerate(("first", "second", "third", "fourth", "fifth")):
            actual = play(recipe(layer(colour=slot)), palette=palette)
            np.testing.assert_allclose(actual, play(recipe(layer())) * palette[index])


if __name__ == "__main__":
    unittest.main()
