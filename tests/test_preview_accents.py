"""After-effects in preview and simulated DDP output, without any external devices."""
import base64
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import app
import engine
from music_signals import Rhythm
from test_music_signals import signal


def configuration(effect="energy", n=240):
    o = deepcopy(engine.DEFAULT)
    o.update(pixels=n, effect=effect, brightness=1., speed=1., intensity=.94,
             gains=[1.46, 1., 1., 1.],
             palette=["#112149", "#0071bb", "#23dbda", "#ff7414", "#fff0b5"])
    o["focus"].update(spark="transient", glitter_mix=62, chase="pulse", chase_mix=59,
                      islands="downbeat", islands_mix=56)
    o["motion"].update(reactive_palette="spectrum", palette_mix=76, palette_smooth_ms=1810,
                       palette_lock=False)
    return o


class PreviewAccents(unittest.TestCase):
    def test_cues_survive_delay_once_and_reach_ddp_at_the_same_time(self):
        for effect in ("energy", "mix_zone_gear"):
            for delay in (0, 100, 500):
                with self.subTest(effect=effect, delay=delay):
                    o = configuration(effect)
                    o["sound"]["delay_ms"] = delay
                    o.update(fps=50, host="127.0.0.1", enabled=True)
                    output = engine.Output(o)
                    preview = engine.Look(dict(o, enabled=False, host=""))
                    events = []
                    sink = SimpleNamespace(sendto=lambda data, addr: events.append(data[10:]))
                    clock = Rhythm()
                    scheduled = dict(epoch=1, available=("beat", "peak", "bar"),
                                     beat=(100, 1.), peak=(100, .8), bar=(100, 1.))
                    for i in range(delay // 20 + 9):
                        sample = clock.update(signal(.42, markers=scheduled), i * .020)
                        expected = preview.render(sample, .020, preview=True)
                        # Keep the engine's render-cost clock on the same simulated
                        # timeline, even when CI deschedules this test process.
                        now = 1. + i * .020001
                        with patch.object(engine, "time", SimpleNamespace(monotonic=lambda: now)):
                            output.tick(sink, sample, now, False)
                        self.assertEqual(len(events), i + 1)
                        np.testing.assert_allclose(
                            np.frombuffer(events[-1], np.uint8).reshape(-1, 3), expected, atol=1)
                        for look in (output.look, preview):
                            self.assertEqual(look.accents.hits, int(i >= delay // 20))
                            if i < delay // 20:
                                self.assertNotIn("music", look.mixed)
                            if i == delay // 20:
                                self.assertEqual(look.accents.stars.max(), 1.)
                                self.assertEqual(look.accents.next_cell, 1)
                            if i > delay // 20:
                                self.assertLess(look.accents.stars.max(), 1.)
                                self.assertEqual(look.accents.next_cell, 1)

    def test_long_strip_preview_keeps_single_spark_in_narrow_window(self):
        # At the lowest preview resolution point sampling can miss every
        # sparkle in a small window. The preview must keep its brightest LED.
        with TemporaryDirectory() as folder:
            studio = app.SpinFX(Path(folder))
            studio.cfg["analysis"]["monitor_pixels"] = 60
            opts = configuration(n=600)
            opts["focus"].update(chase="off", islands="off", spark_colour="white",
                                 glitter_mix=100, scope="window", span=5, feather=0, anchor=0)
            opts["palette"] = ["#000000"] * 5
            opts["motion"].update(reactive_palette="off")
            ctx = dict(look=engine.Look(opts), last=1., onset=-1e10)
            studio.engine.data = Rhythm().update(signal(.8), 1.)
            with patch.object(app, "time", SimpleNamespace(monotonic=lambda: 1.02)):
                frame = studio.frame(ctx)
            pixels = np.frombuffer(base64.b64decode(frame["pixels"]), np.uint8).reshape(-1, 3)
            self.assertEqual(pixels.shape, (60, 3))
            self.assertEqual(pixels.max(), 255)
            self.assertFalse(pixels[3:].any())
            self.assertEqual(frame["layer_levels"], {"spark": 1.})
            self.assertIsNone(frame["preview_palette"])

    def test_live_monitor_keeps_odd_pixel_and_dynamic_effect_colours(self):
        with TemporaryDirectory() as folder:
            studio = app.SpinFX(Path(folder))
            opts = configuration(n=600)
            ctx = dict(look=engine.Look(opts), last=1., onset=-1e10)
            studio.engine.data = Rhythm().update(signal(.8), 1.)
            sender = engine.Output(opts)
            wire = np.zeros((600, 3), np.uint8)
            wire[111] = (252, 127, 83)
            sender.previous, sender.last = wire, 1.
            studio.engine.rooms[opts["id"]] = sender
            with patch.object(app, "time", SimpleNamespace(monotonic=lambda: 1.02)):
                frame = studio.frame(ctx)
            sent = np.frombuffer(base64.b64decode(frame["tx"]), np.uint8).reshape(-1,3)
            self.assertEqual(sent.shape, (240,3))
            np.testing.assert_array_equal(sent[sent.any(axis=1)], [[252,127,83]])
            self.assertEqual(len(sender.previous), 600)
            self.assertIsNone(sender.look.accents.preview_levels)
            np.testing.assert_array_equal(frame["preview_palette"],
                np.rint(ctx["look"].params["palette"] * 255).astype(np.uint8))

    def test_bucket_downsampling_preserves_real_colours_and_endpoints(self):
        rgb = np.zeros((607, 3), np.uint8)
        rgb[[0, -1]] = [0, 90, 0]
        rgb[21], rgb[22] = [100, 0, 0], [0, 0, 120]
        reduced = app.preview_strip(rgb, 60)
        self.assertEqual(reduced.shape, (60, 3))
        np.testing.assert_array_equal(reduced[[0, -1]], rgb[[0, -1]])
        np.testing.assert_array_equal(reduced[2], [0, 0, 120])
        self.assertIs(app.preview_strip(rgb, len(rgb)), rgb)
        self.assertIs(app.preview_strip(rgb, 720), rgb)
