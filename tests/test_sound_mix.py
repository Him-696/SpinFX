"""Nine-source Sound mix. In-memory frames only, no controller or player."""

from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import app
import engine
import routing
import sound


DT = 1 / 60
BANDS = ("kick", "bass", "mid", "high")
SIGNALS = ("beat", "downbeat", "transient", "spectrum", "loudness")
ALL = 511


def frame(active, value=.2, count=1):
    """One independent analysis frame, with positive RMS for a live stream."""
    bands = [value if active & (1 << i) else 0. for i in range(4)]
    music = {key: value if active & (16 << i) else 0.
             for i, key in enumerate(SIGNALS)}
    music["spectrum"] = [music["spectrum"]] * 16
    music["counts"] = {key: count if music[key] else 0 for key in SIGNALS[:3]}
    return dict(
        zip(BANDS, bands),
        spectrum=np.repeat(bands, (2, 3, 6, 5)),
        level=max(bands), wave=np.zeros(128), pitch=0., rms=.1,
        beat=0., onset=False, music=music,
    )


def strips(first, second):
    return [
        dict(start=1, end=60, effect="studio", bands=first),
        dict(start=120, end=61, effect="energy", bands=second),
    ]


class SoundMix(unittest.TestCase):
    def test_every_nonempty_selection_includes_only_its_sources(self):
        self.assertEqual(sound.ALL_SOURCES, ALL)
        inputs = [frame(1 << i) for i in range(9)]
        for mask in range(1, ALL + 1):
            response = sound.Response(sound.DEFAULT, mask)
            for i, source in enumerate(inputs):
                out = response.apply(source, DT)
                expected = bool(mask & (1 << i))
                context = (mask, (BANDS + SIGNALS)[i])
                self.assertEqual(out["level"] > 0, expected, context)
                self.assertEqual(bool(out["spectrum"].any()), expected, context)
                self.assertEqual(any(out[k] > 0 for k in BANDS), expected, context)

    def test_gain_order_and_individual_mutes_in_full_mix(self):
        for i, key in enumerate(BANDS + SIGNALS):
            source = frame(1 << i)
            baseline = sound.Response(sound.DEFAULT, ALL).apply(source, DT)
            for multiplier in (0., .5, 2.):
                gains = [1.] * 9
                gains[i] = multiplier
                mix = sound.Response(sound.DEFAULT, ALL, gains[:4], gains[4:])
                actual = mix.apply(source, DT)
                self.assertAlmostEqual(
                    actual["level"], baseline["level"] * multiplier,
                    msg=(key, multiplier),
                )
                if not multiplier:
                    self.assertFalse(actual["onset"], key)
                    self.assertFalse(actual["spectrum"].any(), key)
                    other = frame(ALL ^ (1 << i))
                    self.assertGreater(mix.apply(other, DT)["level"], 0, key)

    def test_music_only_isolation_and_stale_input(self):
        # Each cue must reach the effect even when no raw FFT lane is active.
        data = dict(frame(ALL), focus_lanes=(0, 0, 0, 0))
        original = data["spectrum"].copy()
        for bit in (16, 32, 64, 128, 256):
            mix = sound.Response(sound.DEFAULT, bit)
            self.assertGreater(mix.apply(data, DT)["level"], 0)
            for stale in (dict(rms=0.), dict(attack_expired=True)):
                quiet = mix.apply(dict(data, **stale), DT)
                self.assertEqual(quiet["level"], 0.)
                self.assertFalse(quiet["onset"])
                self.assertFalse(quiet["spectrum"].any())
        np.testing.assert_array_equal(data["spectrum"], original)

    def test_repeated_analysis_frame_does_not_replay_a_hit(self):
        for bit in (16, 32, 64):
            response = sound.Response(sound.DEFAULT, bit | 256)
            data = frame(bit | 256)
            self.assertTrue(response.apply(data, DT)["onset"])
            self.assertFalse(response.apply(data, .3)["onset"])
            # Same strength over sustained loudness but a fresh event ID.
            fresh = frame(bit | 256, count=2)
            self.assertTrue(response.apply(fresh, .3)["onset"])

    def test_spectrum_preserves_frequency_and_uses_fine_eq(self):
        data = frame(128)
        bins = np.linspace(.02, .32, 16)
        data["music"]["spectrum"] = bins.tolist()
        mix = sound.Response(dict(sound.DEFAULT, eq8=-20), 128)
        out = mix.apply(data, DT)
        bins[8] *= .1
        np.testing.assert_allclose(out["spectrum"], bins)

    def test_split_mix_and_reverse_range_are_independent(self):
        cfg = dict(engine.DEFAULT, pixels=120, effect="energy", strips=strips(16 | 1, 256))
        for source in (16, 1, 256, 16 | 256, 32):
            look = engine.Look(cfg)
            actual = look.render(frame(source, .85), DT)
            for idx, mask in enumerate((16 | 1, 256)):
                single = engine.Look(dict(engine.DEFAULT, effect="energy", pixels=60,
                                          react_bands=mask))
                expected = single.render(frame(source, .85), DT)
                part = actual[:60] if idx == 0 else actual[60:][::-1]
                np.testing.assert_array_equal(part, expected)

    def test_existing_outputs_and_presets_do_not_opt_in(self):
        cfg = deepcopy(engine.BASE)
        output = cfg["outputs"][0]
        output.pop("signal_gains")
        output.update(react_bands=5, gains=[.8, .4, 1., .3], strips=strips(5, 8))
        preset = {k: deepcopy(output[k]) for k in app.PRESET_KEYS if k != "signal_gains"}
        cfg["presets"] = {"Saved": preset, "Legacy": deepcopy(preset)}
        del cfg["presets"]["Legacy"]["react_bands"]
        restored = app.validate_config(routing.migrate(cfg))
        saved, legacy = (restored["presets"][k] for k in ("Saved", "Legacy"))
        self.assertEqual(saved["react_bands"], 5)
        self.assertEqual(legacy["react_bands"], 15)
        self.assertEqual(output["strips"], strips(5, 8))
        for item in (output, saved, legacy):
            self.assertEqual(item["signal_gains"], [1.] * 5)
            self.assertEqual(item["gains"], [.8, .4, 1., .3])
        saved["react_bands"] = 32 | 128 | 4
        saved["signal_gains"][1] = 1.7
        self.assertEqual(output["signal_gains"][1], 1.)
        self.assertEqual(legacy["signal_gains"][1], 1.)
        reload = json.loads(json.dumps(restored))
        self.assertEqual(app.validate_config(routing.migrate(reload)), restored)

    def test_validation_rejects_unknown_sources_and_invalid_gains(self):
        for invalid in (0, 512, -1, True, 15.5):
            with self.assertRaises(ValueError):
                engine.validate(dict(engine.DEFAULT, react_bands=invalid))
            with self.assertRaises(ValueError):
                engine.validate(dict(engine.DEFAULT, strips=strips(15, invalid)))
        for invalid in ([1.] * 4, [1.] * 6, [True] * 5, [-.1] * 5,
                        [3.1] * 5, [float("nan")] * 5):
            with self.assertRaises(ValueError):
                engine.validate(dict(engine.DEFAULT, signal_gains=invalid))
        engine.validate(dict(engine.DEFAULT, react_bands=ALL, strips=strips(256, ALL),
                             signal_gains=[0., .1, 1., 2., 3.]))


if __name__ == "__main__":
    unittest.main()
