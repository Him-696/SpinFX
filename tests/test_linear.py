"""Contract and motion tests for the strip instruments."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import details
import fx_linear as linear
import fx_original
from dsp import reference

IDS = [e["id"] for e in linear.EFFECTS]
WHITE = np.ones((5, 3))
PAL = np.array(
    [
        [0.4, 0.04, 0.22],
        [0.88, 0.29, 0.49],
        [0.51, 0.66, 0.02],
        [0.02, 0.05, 0.98],
        [0.26, 0.02, 0.5],
    ]
)


def clip(
    key,
    steps=52,
    n=180,
    r=1,
    speed=0.54,
    depth=0.65,
    pal=PAL,
    settings=None,
    renderer=linear.render,
    source=reference,
    dt=1 / 30,
):
    state = {}
    p = dict(speed=speed, intensity=depth, palette=pal, details=settings or {})
    return np.stack(
        [
            renderer(key, n, r, i * dt, dt, source(i * dt, dt), p, state)
            for i in range(steps)
        ]
    )


def silent(t, dt):
    return {k: v * 0 for k, v in reference(t, dt).items()}


def held(t, dt):
    return reference(0.34, dt)


def alternative(field, value):
    if "options" in field:
        return next(k for k in field["options"] if k != value)
    if "max" in field:
        return field["max"] if value != field["max"] else field["min"]
    return not value


class StripInstrumentTests(unittest.TestCase):
    def test_strip_motion_and_distinctiveness(self):
        self.assertEqual(len(set(IDS)), 3)
        movies = []

        def shapes(a):
            y = a[:, :, 0]
            return y / np.maximum(0.005, y.max(axis=1, keepdims=True))

        for key in IDS:
            with self.subTest(key=key):
                a = clip(key, pal=WHITE)
                self.assertTrue(np.array_equal(a[:, :, 0], a[:, :, 2]))
                self.assertEqual(a.shape, (52, 180, 3))
                self.assertGreater(a.max(), 0.28)
                self.assertGreater(a[:, :, 0].std(axis=1).mean(), 0.057)
                self.assertGreater(shapes(a).std(axis=0).mean(), 0.042)
                self.assertGreater(
                    np.mean(abs(shapes(a) - shapes(clip(key, pal=WHITE, source=held)))),
                    0.02,
                )
                movies.append(shapes(a).ravel())
        for e in fx_original.EFFECTS:
            old = clip(e["id"], pal=WHITE, renderer=fx_original.render)
            movies.append(shapes(old).ravel())
        c = np.corrcoef(movies)
        np.fill_diagonal(c, 0)
        self.assertLess(abs(c[: len(IDS)]).max(), 0.8)

    def test_controls(self):
        for key in IDS:
            default = details.DEFAULT[key]
            self.assertGreaterEqual(len(default), 4)
            a = clip(key)
            self.assertTrue(np.array_equal(a, clip(key, settings=default)))
            self.assertFalse(clip(key, steps=3, source=silent).any())
            self.assertGreater(np.mean(abs(a - clip(key, speed=0.1))), 0.002)
            self.assertGreater(np.mean(abs(a - clip(key, depth=0.1))), 0.002)
            for f in details.SCHEMA[key]:
                k = f["key"]
                with self.subTest(key=key, field=k):
                    cfg = {**default, k: alternative(f, default[k])}
                    details.validate(key, cfg)
                    self.assertGreater(np.max(abs(a - clip(key, settings=cfg))), 0.01)

    def test_short_strips_do_not_disappear(self):
        for key in IDS:
            for count in (1, 2, 3, 6, 8):
                with self.subTest(effect=key, pixels=count):
                    x = clip(key, steps=32, n=count, pal=WHITE)
                    self.assertGreater(x.max(), 0.06)
                    self.assertGreater(x.std(axis=0).mean(), 0.015)

    def test_geometry_and_boundaries(self):
        state = {"unrelated": 7}
        with np.errstate(invalid="raise", divide="raise", over="raise"):
            for key in IDS:
                for side in ("min", "max"):
                    c = dict(details.DEFAULT[key])
                    for field in details.SCHEMA[key]:
                        if side in field:
                            c[field["key"]] = field[side]
                    details.validate(key, c)
                    for n, r in [
                        (1, 1),
                        (13, 13),
                        (19, 1),
                        (484, 11),
                        (4096, 64),
                        (4096, 1),
                    ]:
                        with self.subTest(key=key, n=n, r=r, bound=side):
                            for i in range(4):
                                dt = (1 / 100, 1 / 60, 1 / 15, 0.32)[i]
                                a = reference(i * dt, dt)
                                a["wave"] *= 0
                                p = dict(
                                    details=c,
                                    speed=i % 2,
                                    intensity=1 - i % 2,
                                    palette=PAL,
                                )
                                data = linear.render(key, n, r, i * dt, dt, a, p, state)
                                self.assertEqual(data.shape, (n, 3))
                                self.assertTrue(np.isfinite(data).all())
                                self.assertTrue(0 <= data.min() <= data.max() <= 1)
        self.assertEqual(state["unrelated"], 7)
