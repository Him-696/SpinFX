"""Factory and personal preset invariants."""

import copy
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from app import STARTERS, PRESET_KEYS, validate_config
from engine import DEFAULT, BASE, Look, EFFECTS
from dsp import reference
from routing import migrate


class LibraryTests(unittest.TestCase):
    def test_factory_presets_do_not_address_hardware(self):
        self.assertEqual(len(STARTERS), 10)
        for title, p in STARTERS.items():
            self.assertEqual(set(p), set(PRESET_KEYS))
            self.assertFalse(
                set(p)
                & {
                    "host",
                    "enabled",
                    "pixels",
                    "device",
                    "mode",
                    "fps",
                    "brightness",
                    "rows",
                    "id",
                    "name",
                    "serpentine",
                }
            )
            for n, r in ((180, 1), (256, 16), (512, 16)):
                l = Look(dict(DEFAULT, **p, pixels=n, rows=r))
                frames = np.stack(
                    [l.render(reference(i / 30, 1 / 30), 1 / 30) for i in range(40)]
                )
                self.assertGreater(float(frames.max()), 8, title)
                self.assertTrue((frames[1:] != frames[:-1]).any(), title)

    def test_optional_brightness_and_device_isolation(self):
        cfg = copy.deepcopy(BASE)
        preset = cfg["presets"]["A"] = copy.deepcopy(STARTERS["Floodlights"])
        for level in (None, 0, 0.2, 1):
            if level is not None:
                preset["brightness"] = level
            validate_config(cfg)
        for k, v in [
            ("brightness", True),
            ("brightness", 1.1),
            ("brightness", -1),
            ("enabled", True),
            ("host", "127.0.0.1"),
            ("device", DEFAULT["device"]),
            ("rows", 16),
        ]:
            with self.assertRaises(ValueError):
                validate_config(dict(cfg, presets={"Unsafe": {**preset, k: v}}))

    def test_separate_collections_and_capacity(self):
        cfg = copy.deepcopy(BASE)
        cfg["presets"] = {
            str(i): copy.deepcopy(STARTERS["Soft focus"]) for i in range(60)
        }
        validate_config(cfg)
        cfg["presets"]["0"]["details"]["dry"] = 8
        self.assertNotEqual(cfg["presets"]["1"]["details"]["dry"], 8)
        cfg["presets"]["61"] = STARTERS["Neon quay"]
        with self.assertRaises(ValueError):
            validate_config(cfg)

    def test_catalogue_geometry(self):
        added = [x for x in EFFECTS if x["id"].startswith(("line_", "grid_"))]
        self.assertEqual(len({x["name"] for x in added}), 6)
        self.assertEqual(sum(e["layout"] == "matrix" for e in EFFECTS), 14)
        self.assertEqual(sum(e["layout"] == "strip" for e in added), 3)
        self.assertEqual(sum(e["layout"] == "matrix" for e in added), 3)
        for item in added:
            self.assertEqual(item["category"], "Originals")
            self.assertEqual(
                item["layout"], "matrix" if item["id"].startswith("grid_") else "strip"
            )


if __name__ == "__main__":
    unittest.main()
