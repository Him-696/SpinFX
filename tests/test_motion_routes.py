"""Exercise the per-movement source selector with simulated levels only."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import app
import details
import engine
import fx_ensemble
import routing
import sound
from test_sound_mix import ALL, DT, frame


KEY = "mix_ray_morse"
METERS = dict(k="kick", b="bass", m="mid", h="high")


def output(order, key=KEY, **edits):
    o = dict(engine.DEFAULT, pixels=96, effect=key, brightness=1., react_bands=ALL,
             details=dict(details.DEFAULT[key], order=order))
    return dict(o, **edits)


def readings(look):
    # Inspect the actual four painter inputs, before smoothing or trails.
    return look.state["music"]["prev"]


class MotionRoutes(unittest.TestCase):
    def test_all_assignments_validate_without_growing_the_menu(self):
        catalogue = routing.describe()
        for e in fx_ensemble.EFFECTS:
            key = e["id"]
            self.assertEqual(catalogue["detail_defaults"][key]["order"], "kbmh")
            self.assertNotIn("order", {f["key"] for f in catalogue["details"][key]})
            stock = engine.Look(dict(engine.DEFAULT, effect=key))
            manual = engine.Look(dict(stock.o, details=details.DEFAULT[key]))
            for sample in (frame(1, .7), frame(15, .4)):
                np.testing.assert_array_equal(stock.render(sample, DT), manual.render(sample, DT))
            self.assertFalse(stock.layer_inputs or manual.layer_inputs)
        for slots in product("kbmh123456789", repeat=4):
            details.validate(KEY, dict(details.DEFAULT[KEY], order="".join(slots)))

    def test_encoding_is_strict_and_limited_to_four_role_effects(self):
        for bad in ("", "12", "123", "12345", "kbmH", "K123", "12 3", "0123",
                    "1.23", "1+23", "kbm９", "٣٢١٦", "1234\n", "kbbx", 1234,
                    None, True, [], {}, "5" * 10000):
            with self.assertRaises(ValueError, msg=repr(bad)):
                engine.Look(output(bad))
        # Other effects can use a boolean named order.
        for key, defaults in details.DEFAULT.items():
            if "order" in defaults and not key.startswith("mix_"):
                with self.assertRaises(ValueError):
                    details.validate(key, dict(defaults, order="1234"))

    def test_all_72_effects_read_exactly_their_assigned_sources(self):
        self.assertEqual(len(fx_ensemble.EFFECTS), 72)
        for e in fx_ensemble.EFFECTS:
            rows = 8 if e["layout"] == "matrix" else 1
            for order in ("1234", "5678", "9999"):
                look = engine.Look(output(order, key=e["id"], rows=rows))
                for i in range(9):
                    pixels = look.render(frame(1 << i, .65), DT)
                    self.assertEqual(pixels.shape, (96, 3))
                    self.assertEqual(list(readings(look) > 0),
                                     [int(c) == i + 1 for c in order], (e["id"], i, order))

    def test_each_source_can_light_every_ensemble_effect_on_its_own(self):
        for i in range(9):
            code, bit = str(i + 1) * 4, 1 << i
            sample = frame(bit, .69)
            for e in fx_ensemble.EFFECTS:
                rows = 8 if e["layout"] == "matrix" else 1
                look = engine.Look(output(code, key=e["id"], rows=rows))
                self.assertFalse(look.render(frame(ALL ^ bit, .85), DT).any(),
                                 (e["id"], code, "unassigned input leaked"))
                self.assertTrue(any(look.render(sample, DT).any() for _ in range(31)),
                                (e["id"], code, "assigned source did not light any pixels"))

    def test_legacy_and_mixed_slots_read_the_same_post_mix_meters(self):
        sample = frame(ALL, .44)
        sample["music"]["spectrum"] = np.linspace(.08, .71, 16).tolist()
        reference = engine.Look(output("kbmh"))
        reference.render(sample, DT)
        for order in ("".join(p) for p in product("kbmh", repeat=4)):
            look = engine.Look(output(order))
            look.render(sample, DT)
            self.assertEqual(readings(look).tolist(), [reference.mixed[METERS[c]] for c in order])
            self.assertFalse(look.layer_inputs)
        mixed = engine.Look(output("k7m9"))
        mixed.render(sample, DT)
        self.assertEqual(set(mixed.layer_inputs), {6, 8})
        self.assertEqual(readings(mixed)[0], reference.mixed["kick"])
        self.assertEqual(readings(mixed)[2], reference.mixed["mid"])
        for index, bit in ((1, 64), (3, 256)):
            source = sound.Response(sound.DEFAULT, bit).apply(sample, DT)
            self.assertEqual(readings(mixed)[index], source["level"])

    def test_an_unassigned_beat_cannot_change_the_direct_painter(self):
        # A complete legacy permutation has a shared beat accent. A direct
        # permutation must not pick it up from the independently mixed audio.
        for order in ("1234", "9876"):
            matched, extra = (engine.Look(output(order, key="mix_aftershock")) for _ in range(2))
            bit = 1 << (int(order[0]) - 1)
            for i in range(40):
                active = frame(bit, .28)
                also = deepcopy(active)
                if i in (8, 24):
                    also["music"].update(beat=1., counts={"beat": i})
                    also.update(beat=1., onset=True)
                np.testing.assert_array_equal(matched.render(active, DT), extra.render(also, DT))

    def test_masks_mutes_gains_and_inactive_filters(self):
        for index in range(9):
            order = str(index + 1) * 4
            masked = engine.Look(output(order, react_bands=ALL ^ (1 << index)))
            self.assertFalse(masked.layer_inputs)
            self.assertFalse(masked.render(frame(ALL), DT).any())
            for gain in (0., .5, 2.):
                scale = [1.] * 9
                scale[index] = gain
                look = engine.Look(output(order, gains=scale[:4], signal_gains=scale[4:]))
                self.assertEqual(len(look.layer_inputs), int(gain > 0))
                pixels = look.render(frame(ALL, .2), DT)
                baseline = sound.Response(sound.DEFAULT, 1 << index).apply(frame(ALL, .2), DT)
                np.testing.assert_allclose(readings(look), baseline["level"] * gain)
                if not gain:
                    self.assertFalse(pixels.any())

    def test_gate_delay_skip_and_one_clock_per_source(self):
        controls = dict(sound.DEFAULT, gate=20, hold_ms=0, delay_ms=100)
        instance = engine.Look(output("5555", sound=controls, react_bands=16))
        self.assertIs(instance.layer_inputs[4], instance.sound)
        for _ in range(6):
            self.assertFalse(instance.render(frame(16, .8), DT).any())
        instance.render(frame(16, .8), DT)
        self.assertTrue(readings(instance).all())
        self.assertAlmostEqual(instance.sound.clock, 7 * DT)
        instance.skip(.5)
        self.assertAlmostEqual(instance.sound.clock, 7 * DT + .5)
        instance.render(frame(0), DT)
        self.assertFalse(readings(instance).any())
        # A loud unrelated source should not open a quiet direct channel.
        separate = engine.Look(output("5551", sound=controls))
        for _ in range(14):
            sample = frame(1, .9)
            sample["music"]["beat"] = .05
            separate.render(sample, DT)
        self.assertEqual(list(readings(separate) > 0), [False, False, False, True])
        separate.skip(.44)
        for channel in separate.layer_inputs.values():
            self.assertAlmostEqual(channel.clock, 14 * DT + .44)

    def test_split_strip_mask_overrides_parent_and_is_independent(self):
        parts = [dict(start=48, end=1, effect="studio", bands=16),
                 dict(start=49, end=96, effect=KEY, bands=1)]
        combined = engine.Look(output("1515", react_bands=1, strips=parts))
        first = engine.Look(output("1515", pixels=48, react_bands=16))
        second = engine.Look(output("kbmh", pixels=48, react_bands=1))
        for active in (1, 16, 17, 32, ALL):
            sample = frame(active, .55)
            pixels = combined.render(sample, DT)
            np.testing.assert_array_equal(pixels[:48][::-1], first.render(sample, DT))
            np.testing.assert_array_equal(pixels[48:], second.render(sample, DT))
            self.assertEqual(list(readings(first) > 0), [False, bool(active & 16)] * 2)

    def test_outputs_and_presets_roundtrip_without_migrating_existing_roles(self):
        for code in ("kbmh", "hkkm", "1285", "k5b9", "7777"):
            o = output(code)
            preset = {k: deepcopy(o[k]) for k in app.PRESET_KEYS}
            cfg = dict(engine.BASE, outputs=[o], presets={"Saved": preset})
            encoded = json.dumps(cfg)
            restored = app.validate_config(routing.migrate(json.loads(encoded)))
            self.assertEqual(json.dumps(restored), encoded)
            look = engine.Look(dict(engine.DEFAULT, **restored["presets"]["Saved"]))
            self.assertEqual(look.o["details"]["order"], code)
            restored["presets"]["Saved"]["details"]["order"] = "12 4"
            with self.assertRaises(ValueError):
                app.validate_config(restored)
