"""Independent layer mixes. All frames are simulated, with output disabled."""

from copy import deepcopy
import json
import unittest

from test_composer import layer, recipe, composer, engine, STEP
from test_sound_mix import frame


def meter(mask, **kwargs):
    return layer(source=f"mix:{mask}", kind="bar", trigger="level",
                 threshold=0, colour="fixed", hex="#ffffff", **kwargs)


def look(*layers, **options):
    return engine.Look(dict(engine.DEFAULT, composition=recipe(*layers), pixels=96, **options))


class CreatorMix(unittest.TestCase):
    def test_every_mix_survives_save_and_only_reads_selected_inputs(self):
        inputs = [frame(1 << i, .7) for i in range(9)]
        for mask in range(1, 512):
            instance = look(meter(mask))
            restored = composer.validate(json.loads(json.dumps(instance.o["composition"])))
            self.assertEqual(composer.input_mask(restored), mask)
            self.assertEqual(len(instance.layer_inputs), mask.bit_count())
            for i, sample in enumerate(inputs):
                # Reset layer history so a preceding note cannot leave a trail.
                instance.state.clear()
                visible = instance.render(sample, STEP).any()
                self.assertEqual(bool(visible), bool(mask & (1 << i)), (mask, i))

    def test_same_inputs_share_filters_but_layers_keep_independent_areas(self):
        for active in (2, 16, 8, 64, 16 | 64, 128, 256):
            instance = look(meter(2 | 16, end=50), meter(8 | 64, start=50),
                            meter(511, mute=True), react_bands=4)
            result = instance.render(frame(active, .8), STEP)
            self.assertEqual(len(instance.layer_inputs), 4)
            self.assertEqual(bool(result[:48].any()), bool(active & 18))
            self.assertEqual(bool(result[48:].any()), bool(active & 72))
        instance = look(*[meter(511) for _ in range(8)])
        self.assertEqual(len(instance.layer_inputs), 9)
        instance.render(frame(511), STEP)
        instance.skip(.5)
        for response in instance.layer_inputs.values():
            self.assertAlmostEqual(response.clock, STEP + .5)

    def test_main_filter_reused_once_including_delay_and_gains(self):
        settings = dict(engine.DEFAULT["sound"], delay_ms=100)
        instance = look(meter(16 | 2), react_bands=16, sound=settings,
                        gains=[1, 0, 1, 1])
        self.assertIs(instance.layer_inputs[4], instance.sound)
        for _ in range(6):
            self.assertFalse(instance.render(frame(16, .75), STEP).any())
        self.assertTrue(instance.render(frame(16, .75), STEP).any())
        self.assertAlmostEqual(instance.sound.clock, STEP * 7)
        instance.skip(.1)
        self.assertAlmostEqual(instance.sound.clock, STEP * 7 + .1)
        instance = look(meter(16 | 2), gains=[1, 0, 1, 1], signal_gains=[0, 1, 1, 1, 1])
        self.assertFalse(instance.render(frame(511), STEP).any())

    def test_edge_over_held_bass_and_separate_strict_trigger(self):
        instance = look(layer(source="mix:18", trigger="hit"))
        for _ in range(12):
            instance.render(frame(2, .9), STEP)
        current = instance.state["composer"][-1][0]
        self.assertEqual(current.hits, 1)
        instance.render(frame(18, .9), STEP)
        self.assertEqual(current.hits, 2)
        strict = look(layer(source="mix:18", trigger="bar_strict"))
        sample = frame(18, .9)
        self.assertFalse(strict.render(sample, STEP).any())
        sample["markers"] = dict(epoch=1, available=["bar"], bar=(22, 1.))
        for _ in range(12):
            strict.render(sample, STEP)
        self.assertEqual(strict.state["composer"][-1][0].hits, 1)

    def test_unrecognised_routes_rejected(self):
        for source in ('mix:0', 'mix:512', 'mix:042', 'mix:-1', 'mix:1 ', 'mix:1.0',
                       'mix:01', 'mix:1\n', 'mix:1' * 400, 'mix:True', {}, 16, None):
            with self.assertRaises(ValueError, msg=repr(source)):
                composer.validate(recipe(layer(source=source)))
