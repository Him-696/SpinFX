"""Independent, one-based WLED ranges, from saved project through DDP."""

from copy import deepcopy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from app import validate_config
from band_review import isolated
import composer
import details
import dsp
import engine
import routing

STEP = 1 / 60


def strip(start, end, effect="studio", bands=15):
    return dict(start=start, end=end, effect=effect, bands=bands)


def project(**changes):
    output = deepcopy(engine.DEFAULT)
    output.update(pixels=100, strips=[strip(3, 42), strip(96, 57, "energy", 4)])
    output.update(changes)
    return output


def mixed_eight():
    effects = ("studio", "energy", "wavelength", "mix_keyhole", "mix_ray_crossfire",
               "wled-132", "line_flipboard", "mix_zone_bloom")
    return project(
        pixels=960, mode="rgbw",
        strips=[strip(120*i+1, 120*(i+1), key, 1 << (i % 4))
                for i, key in enumerate(effects)],
    )


class Strips(unittest.TestCase):
    def test_project_roundtrip_and_legacy_defaults(self):
        self.assertNotIn("strips", engine.DEFAULT)
        cfg = deepcopy(engine.BASE)
        cfg["outputs"] = [project()]
        restored = routing.migrate(json.loads(json.dumps(cfg)))
        self.assertEqual(validate_config(restored), cfg)
        old = engine.Look(engine.DEFAULT)
        empty = engine.Look(dict(engine.DEFAULT, strips=[]))
        for i in range(3):
            a = isolated(i)
            np.testing.assert_array_equal(old.render(a, STEP), empty.render(a, STEP))
        self.assertEqual(cfg["outputs"][0]["strips"][1]["start"], 96)

    def test_strict_schema(self):
        first, second = project()["strips"]
        for invalid in (
            None, 0, {}, [first], [first, second, None],
            [strip(1, 1)] + [strip(i, i, "energy") for i in range(2, 10)],
            [dict(first, effect="energy"), second],
            *([first, dict(second, **edit)] for edit in (
                dict(bands=0), dict(bands=512), dict(bands=True), dict(bands=4.0),
                dict(effect="equalizer2d"), dict(effect="studio"), dict(effect=[]),
                dict(effect="missing"), dict(start=101), dict(end=0), dict(end=False),
                dict(start=41), dict(end=42), dict(start=1, end=100),
                dict(start=91.0), dict(extra=None),
            )),
        ):
            with self.subTest(strips=invalid), self.assertRaises(ValueError):
                engine.validate(project(strips=invalid))
        for bad in (
            dict(protocol="govee"), dict(rows=2), dict(native=True),
            dict(device=dict(routing.DEVICE, segments="1-50")), dict(unknown=1)
        ):
            with self.subTest(change=bad), self.assertRaises(ValueError):
                engine.validate(project(**bad))

    def test_ranges_match_separate_looks_including_studio_roles_and_creator(self):
        for mode in ("rgb", "rgbw", "w", "neutral"):
            for composition in ({}, composer.describe()["templates"][0]):
                parent = project(
                    mode=mode, composition=composition, effect="mix_keyhole",
                    details=dict(details.DEFAULT["mix_keyhole"], order="mmkk"),
                    react_bands=1,
                )
                opts = parent.copy()
                del opts["strips"]
                opts.update(pixels=40, react_bands=15)
                studio = engine.Look(opts)
                other = engine.Look(dict(opts, effect="energy", details={},
                                         composition={}, react_bands=4))
                mapped = engine.Look(parent)
                for i in range(8):
                    a = dsp.reference(i * STEP, STEP)
                    pixels = mapped.render(a, STEP, preview=True)
                    expected = np.zeros_like(pixels)
                    expected[2:42] = studio.render(a, STEP)
                    expected[56:96] = other.render(a, STEP)[::-1]
                    np.testing.assert_array_equal(pixels, expected)
                    np.testing.assert_array_equal(mapped.mixed["spectrum"], studio.mixed["spectrum"])

    def test_four_independent_masks_exclude_other_instruments(self):
        o = project(pixels=240, strips=[
            strip(i*60+1, (i+1)*60, "energy" if i else "studio", 1 << i)
            for i in range(4)
        ])
        for lane in range(4):
            look = engine.Look(o)
            frames = np.stack([look.render(isolated(lane), STEP) for _ in range(6)])
            lit = frames.reshape(6, 4, 60, 3).any(axis=(0, 2, 3))
            np.testing.assert_array_equal(lit, np.arange(4) == lane)

    def test_every_strip_effect_and_single_pixel_boundary(self):
        base = strip(1, 1)
        for key in sorted(engine.STRIP_EFFECTS):
            with self.subTest(effect=key):
                o = project(strips=[base, strip(2, 2, key), strip(100, 3, key, 13)])
                look = engine.Look(o)
                self.assertFalse(look.render(isolated(1), STEP)[2:].any())
                pixels = look.render(isolated(2), STEP)
                self.assertEqual(pixels.shape, (100, 3))
        eight = [strip(1, 1)] + [strip(i, i, "energy") for i in range(2, 9)]
        self.assertEqual(engine.Look(project(strips=eight)).render(isolated(1), STEP).shape, (100, 3))

    def test_eight_effects_react_only_to_assigned_instrument(self):
        for lane in range(4):
            look = engine.Look(mixed_eight())
            frames = np.stack([look.render(isolated(lane), STEP) for _ in range(8)])
            lit = frames.reshape(8, 8, 120, 4).any(axis=(0, 2, 3))
            np.testing.assert_array_equal(lit, np.arange(8) % 4 == lane)

    def test_two_controllers_each_send_one_frame_and_respect_hold(self):
        options = project(
            host="127.0.0.1", enabled=True, pixels=800, mode="rgbw",
            strips=[strip(1, 350, bands=1), strip(800, 401, "energy", 2)],
        )
        other = dict(options, id="other", host="127.0.0.2",
                     strips=[strip(1, 350, bands=4), strip(800, 401, "spectrum", 8)])
        controller = engine.Engine()
        controller.update([options, other])
        for room in controller.rooms.values():
            packets = []
            sock = SimpleNamespace(sendto=lambda p, dst: packets.append((p, dst)))
            with patch.object(engine, "time", SimpleNamespace(monotonic=lambda: t)):
                t = 12
                room.tick(sock, isolated(0), t, False)
                self.assertEqual(len(packets), 3)
                self.assertTrue(all(dst == (room.o["host"], 4048) for _, dst in packets))
                self.assertEqual([p[0] for p, _ in packets], [64, 64, 65])
                self.assertEqual([p[1] for p, _ in packets], [1, 2, 3])
                self.assertEqual(b"".join(p[10:] for p, _ in packets), room.previous.tobytes())
                self.assertEqual(room.previous.any(), room.o["id"] == "main")
                self.assertFalse(room.previous[350:].any())
                t += 0.2
                room.tick(sock, isolated(1), t, True)
                self.assertEqual(len(packets), 3)
                self.assertEqual(room.status(t)["releases"], 1)
                t += 0.2
                room.tick(sock, isolated(3), t, False)
                self.assertEqual(room.previous.any(), room.o["id"] == "other")
                self.assertEqual(len(packets), 6)
        controller.update([dict(options, enabled=False)])
        controller.rooms["main"].tick(sock, isolated(2), 20, False)
        self.assertEqual(len(packets), 6)

    def test_live_edits_and_transitions_never_fill_unassigned_pixels(self):
        controller = engine.Engine()
        split = project(host="127.0.0.1", enabled=True, brightness=1)
        split["device"].update(fade_ms=1000, limit=60)
        single = dict(split)
        del single["strips"]
        sock = SimpleNamespace(sendto=lambda *_: None)
        t = 10
        with patch.object(engine, "time", SimpleNamespace(monotonic=lambda: t)):
            def render(o, master=50):
                controller.update([o], dict(routing.ANALYSIS, master=master))
                result = controller.rooms["main"]
                result.tick(sock, dsp.reference(t, STEP), t, False)
                self.assertFalse(result.err)
                self.assertLessEqual(result.previous.max(), int(255 * master / 100 * 0.60 + 0.5))
                return result

            first = render(single)
            t += 0.05
            active = render(split)
            self.assertIsNot(first, active)
            self.assertIsNone(active.fading)
            self.assertTrue(active.previous.any())
            self.assertFalse(active.previous[42:56].any())
            t += 0.05
            changed = deepcopy(split)
            changed["strips"][1]["effect"] = "wavelength"
            faded = render(changed)
            self.assertIsNotNone(faded.fading)
            self.assertFalse(faded.previous[42:56].any())
            t += 0.05
            off = render(dict(changed, brightness=0, fps=30))
            self.assertIs(off, faded)
            self.assertIsNone(off.fading)
            self.assertFalse(off.previous.any())
            t += 0.05
            self.assertFalse(render(changed, master=0).previous.any())
            t += 0.05
            active = render(changed)
            self.assertTrue(active.previous.any())
            t += 0.05
            dark = render(dict(changed, effect="energy", brightness=0))
            self.assertIsNone(dark.fading)
            self.assertFalse(dark.previous.any())
            t += 0.05
            muted = render(dict(changed, gains=[0, 0, 0, 0]))
            self.assertIsNone(muted.fading)
            self.assertFalse(muted.previous.any())
            t += 0.05
            active = render(changed)
            remapped = deepcopy(changed)
            remapped["strips"][0].update(end=11)
            t += 0.05
            shifted = render(remapped)
            self.assertIsNone(shifted.fading)
            self.assertFalse(shifted.previous[11:56].any())
            muted = deepcopy(remapped)
            muted["strips"][0]["bands"] = 8
            t += 0.05
            controller.update([muted], dict(routing.ANALYSIS, master=50))
            updated = controller.rooms["main"]
            updated.tick(sock, isolated(0), t, False)
            self.assertIsNone(updated.fading)
            self.assertFalse(updated.previous.any())
            t += 0.05
            self.assertIsNone(render(single).fading)


if __name__ == "__main__":
    unittest.main()
