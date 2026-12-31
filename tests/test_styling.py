"""Lens response, pixel masks, geometry and neutral preset compatibility."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import styling


def style(**values):
    return styling.Style({**styling.DEFAULT, **values})


def frame(n):
    return np.random.default_rng(902).random((n, 3))


class Styling(unittest.TestCase):
    def test_schema_and_identity(self):
        raw = frame(30) * 2 - 0.1
        for opts in (
            {},
            dict(shadows="#777777", source="kick", width=60),
            dict(angle=100, swing=90, lens_mix=0, mask="dots", depth=0),
        ):
            self.assertIs(style(**opts).apply(raw, {}, 1 / 60, 5), raw)
        self.assertEqual([s["key"] for s in styling.SCHEMA], list(styling.DEFAULT))
        for patch in (
            dict(tint=False),
            dict(pulse=None),
            dict(lights="fff"),
            dict(width=0),
            dict(smoothing=float("nan")),
            dict(shadows="#ff00ag"),
            dict(source="bad"),
            dict(mask=[]),
            dict(angle=181),
            dict(pitch=4.5),
            dict(something=True),
        ):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                style(**patch)
        for invalid in ([], {}, None):
            with self.assertRaises(ValueError):
                styling.validate(invalid)

    def test_axis_and_interpolation(self):
        raw = np.arange(27).reshape(9, 3).astype(float) / 26
        turn = style(angle=90).apply(raw, {}, 0.02, 3)
        expected = np.rot90(raw.reshape(3, 3, 3), -1).reshape(-1, 3)
        np.testing.assert_allclose(turn, expected, atol=1e-12)
        blend = style(angle=90, lens_mix=35).apply(raw, {}, 0.02, 3)
        np.testing.assert_allclose(blend, 0.65 * raw + 0.35 * expected, atol=1e-12)
        strip = style(zoom=200)
        for rows in (1, 9):
            close = strip.apply(raw, {}, 0.02, rows)
            np.testing.assert_allclose(close[::2], raw[2:7])
            np.testing.assert_allclose(close[1::2], (raw[2:6] + raw[3:7]) / 2)
        # At a half-strip shift, the reflected edge stays continuous.
        np.testing.assert_allclose(
            style(angle=180).apply(raw, {}, 0.02, 1), raw[[4, 3, 2, 1, 0, 1, 2, 3, 4]]
        )

    def test_geometry_and_short_beams(self):
        for n, h in ((81, 1), (81, 9), (240, 16), (180, 1), (25, 25)):
            raw = frame(n)
            patterns = set()
            for p in ("flat", "fold", "kaleido", "ripple"):
                fx = style(projection=p)
                warped = fx.apply(raw, {}, 0.02, h)
                patterns.add(warped.round(4).tobytes())
                if p == "fold" and h in (1, n):
                    np.testing.assert_allclose(warped, warped[::-1], atol=1e-12)
                np.testing.assert_allclose(fx.apply(np.ones_like(raw), {}, 0.02, h), 1)
                np.testing.assert_allclose(fx.apply(np.zeros_like(raw), {}, 0.02, h), 0)
            self.assertEqual(len(patterns), 4)
        for n in (17, 81, 180):
            for count in (2, 3, 5, 9):
                fx = style(projection="fold", facets=count)
                beam = np.zeros((n * 2, 3))
                for i in range(n):
                    beam[i] = 1
                    out = fx.apply(beam, {}, 0.02, 2)
                    self.assertGreater(out[:n].max(), 0)
                    self.assertFalse(out[n:].any())
                    beam[i] = 0

    def test_independent_rate_invariant_response(self):
        raw = frame(144)
        for field in ("pulse", "swing", "split_drive"):
            opts = dict(tint=100, source="bass", smoothing=100, **{field: 45})
            stationary = style(**opts)
            still = stationary.apply(raw, {"beat": 1, "bass": 0}, 0.05, 12)
            runs = []
            for fps in (20, 60, 100):
                moving = style(**opts)
                for _ in range(fps // 5):
                    out = moving.apply(raw, {"beat": 0, "bass": 1}, 1 / fps, 12)
                self.assertAlmostEqual(moving.signal, 1 - np.exp(-2))
                self.assertGreater(np.abs(out - still).mean(), 0.01)
                runs.append(out)
                np.testing.assert_allclose(moving.apply(raw, {"bass": 0}, 0, 12), out)
                self.assertLess(
                    np.abs(moving.apply(raw, {"bass": 0}, 2, 12) - still).max(), 1e-6
                )
            for out in runs[1:]:
                np.testing.assert_allclose(out, runs[0], atol=1e-12)
            self.assertEqual(stationary.signal, 0)

    def test_tint_tracks_peak_and_stays_dark(self):
        raw = np.repeat([0.0, 0.2, 0.5, 0.8, 1.0], 3).reshape(-1, 3)
        opts = dict(tint=100, shadows="#0000ff", lights="#ff0000", split=50, width=50)
        toned = style(**opts).apply(raw, {}, 0.01, 1)
        np.testing.assert_allclose(
            toned, [[0, 0, 0], [0, 0, 0.2], [0.25, 0, 0.25], [0.8, 0, 0], [1, 0, 0]]
        )
        for opts in (dict(tint=25), dict(tint=100, lights="#000000", width=5)):
            raw = frame(4096)
            out = style(**opts).apply(raw, {}, 0.01, 32)
            self.assertTrue(np.all(out.max(1) <= raw.max(1) + 1e-12))

    def test_masks_only_attenuate_and_align(self):
        raw = np.ones((64, 3))
        for height in (1, 8):
            result = set()
            for mask in ("bars", "dots", "rings", "diagonal"):
                out = style(mask=mask, depth=75, pitch=4).apply(raw, {}, 0.01, height)
                self.assertGreaterEqual(out.min(), 0.25)
                self.assertLessEqual(out.max(), 1)
                self.assertGreater(np.ptp(out), 0.2)
                result.add(out.round(4).tobytes())
            self.assertEqual(len(result), 4)
        bars = style(mask="bars", depth=100, pitch=4, phase=25).apply(raw, {}, 0.01, 8)
        np.testing.assert_allclose(bars[:, 0], [0.5, 1, 0.5, 0] * 16, atol=1e-12)

    def test_every_control_can_change_output(self):
        opts = dict(
            projection="kaleido",
            facets=5,
            mask="dots",
            tint=80,
            swing=25,
            pulse=35,
            split_drive=-18,
        )
        raw = frame(1024)

        def render(settings):
            return style(**settings).apply(raw, {"beat": 0.85, "kick": 0.1}, 0.15, 32)

        ref = render(opts)
        for spec in styling.SCHEMA:
            key = spec["key"]
            val = opts.get(key, styling.DEFAULT[key])
            if "options" in spec:
                trial = next(v for v in spec["options"] if v != val)
            elif "min" in spec:
                trial = spec["min"] if val != spec["min"] else spec["max"]
            else:
                trial = "#06ff90"
            with self.subTest(key=key):
                self.assertGreater(
                    np.max(np.abs(render(dict(opts, **{key: trial})) - ref)), 1e-4
                )

    def test_settings_survive_legacy_load_and_preset_round_trip(self):
        import copy, json
        from app import PRESET_KEYS, validate_config
        from engine import BASE
        from routing import migrate, describe

        cfg = copy.deepcopy(BASE)
        old = cfg["outputs"][0]
        old.pop("style")
        legacy = {k: old[k] for k in PRESET_KEYS if k != "style"}
        cfg["presets"] = {"Legacy": legacy}
        upgraded = validate_config(migrate(json.loads(json.dumps(cfg))))
        self.assertEqual(describe()["style"], styling.SCHEMA)
        self.assertEqual(upgraded["outputs"][0]["style"], styling.DEFAULT)
        look = upgraded["presets"]["Legacy"]
        self.assertEqual(look["style"], styling.DEFAULT)
        look["style"].update(mask="diagonal", tint=75, source="kick", swing=18)
        self.assertEqual(upgraded["outputs"][0]["style"], styling.DEFAULT)
        restored = validate_config(migrate(json.loads(json.dumps(upgraded))))
        self.assertEqual(restored["presets"]["Legacy"], look)

    def test_lens_and_hardware_limits(self):
        from engine import DEFAULT, Look
        from dsp import reference

        settings = dict(
            styling.DEFAULT,
            projection="kaleido",
            swing=45,
            pulse=90,
            tint=100,
            mask="rings",
        )
        for effect in ("spectrum", "grid_plan", "energy"):
            opts = dict(
                DEFAULT,
                pixels=180,
                rows=12,
                effect=effect,
                mode="rgbw",
                brightness=1,
                device=dict(DEFAULT["device"], rotate="90", limit=20),
            )
            clean, styled = Look(opts), Look(dict(opts, style=settings))
            changed = False
            for t in range(20):
                a = reference(t / 60, 1 / 60)
                plain = clean.render(a, 1 / 60)
                out = styled.render(a, 1 / 60)
                self.assertEqual(out.shape, (180, 4))
                self.assertLessEqual(out.max(), 51)
                changed |= not np.array_equal(out, plain)
            self.assertTrue(changed)

    def test_extremes_and_cache_resize(self):
        for limit in ("min", "max"):
            opts = {s["key"]: s[limit] for s in styling.SCHEMA if limit in s}
            opts.update(lens_mix=100, depth=100, tint=80)
            for p in ("flat", "fold", "kaleido", "ripple"):
                fx = style(projection=p, mask="rings", **opts)
                for n, h in (
                    (1, 1),
                    (2, 1),
                    (4, 2),
                    (37, 37),
                    (256, 128),
                    (4096, 1),
                    (4096, 256),
                    (4096, 64),
                ):
                    x = frame(n)
                    old = x.copy()
                    for dt in (0, 1 / 60, 2):
                        out = fx.apply(x, {"beat": 1}, dt, h)
                        self.assertEqual(out.shape, x.shape)
                        self.assertTrue(np.all(np.isfinite(out)))
                        self.assertGreaterEqual(out.min(), -1e-12)
                        self.assertLessEqual(out.max(), x.max() + 1e-12)
                    np.testing.assert_array_equal(x, old)


if __name__ == "__main__":
    unittest.main()
