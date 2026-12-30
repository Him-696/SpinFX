"""Govee LAN colour rendering and routing, with only loopback UDP and test doubles."""

from copy import deepcopy
import json
from pathlib import Path
import socket
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import app, dsp, engine, govee
from band_review import isolated


def lamp(**changes):
    o = dict(
        engine.DEFAULT,
        protocol="govee",
        host="127.0.0.1",
        enabled=True,
        pixels=180,
        brightness=1.0,
        effect="mix_zone_gold",
    )
    return dict(o, **changes)


class Loopback:
    """Use one deterministic clock for output deadlines and actual send times."""

    def __init__(self):
        self.now = 10.0
        self.sent = []

    def monotonic(self):
        return self.now

    def sendto(self, data, target):
        self.sent.append((self.now, data, target))
        return len(data)

    def draw(self, room, sound, dt=0.02, held=False):
        self.now += dt
        room.tick(self, sound, self.now, held)


def decode(data):
    obj = json.loads(data)
    colour = obj["msg"]["data"]["color"]
    assert set(colour) == set("rgb")
    assert obj == {
        "msg": {"cmd": "colorwc", "data": {"color": colour, "colorTemInKelvin": 0}}
    }
    assert all(type(x) is int and 0 <= x <= 255 for x in colour.values())
    return tuple(colour[c] for c in "rgb")


class GoveeColour(unittest.TestCase):
    def test_dominant_colour_tracks_level_without_muddy_blending(self):
        rgb = np.array([[0, 100, 80]] * 20, dtype=np.uint8)
        self.assertEqual(govee.representative(rgb), (0, 100, 80))
        self.assertEqual(govee.representative(rgb * 0), (0, 0, 0))
        self.assertEqual(govee.representative(rgb // 2), (0, 50, 40))
        rgb[:8] = [100, 0, 0]
        rgb[0] = [100, 100, 100]
        self.assertEqual(govee.representative(rgb), (0, 100, 80))
        self.assertEqual(govee.representative(rgb[::-1]), (0, 100, 80))
        rgb[:] = [[80, 0, 5], [80, 5, 0]] * 10
        red, green, blue = govee.representative(rgb)
        self.assertEqual(red, 80)
        self.assertEqual(green, blue)
        rgb[1:] = 0
        self.assertTrue(35 < max(govee.representative(rgb)) < 80)

    def test_random_strip_and_matrix_levels_never_exceed_rendered_peak(self):
        rng = np.random.default_rng(102)
        for n in (1, 19, 180, 512, 4096):
            for limit in (1, 32, 127, 255):
                rgb = rng.integers(0, limit + 1, (n, 3), dtype=np.uint8)
                original = rgb.copy()
                result = govee.representative(rgb)
                self.assertTrue(all(0 <= x <= rgb.max() for x in result))
                self.assertEqual(decode(govee.packet(result)), result)
                np.testing.assert_array_equal(rgb, original)

    def test_local_only_one_target_per_device(self):
        self.assertEqual(engine.DEFAULT["protocol"], "wled")
        self.assertNotIn("protocol", app.PRESET_KEYS)
        for bad in ("Govee", "", None, 1, "cloud", "ddp", []):
            with self.subTest(protocol=bad), self.assertRaises(ValueError):
                engine.validate(lamp(protocol=bad))
        for bad in ("", "lamp.local", "192.168.1.255", "239.255.255.250", "8.8.8.8"):
            with self.subTest(host=bad), self.assertRaises(ValueError):
                engine.validate(lamp(host=bad))
        with self.assertRaises(ValueError):
            app.validate_config(
                dict(engine.BASE, outputs=[lamp(), lamp(id="other", protocol="wled")])
            )

    def test_migrating_a_1_0_project_keeps_wled_targets_and_presets(self):
        o = lamp(
            protocol="wled",
            mode="rgbw",
            device=dict(engine.DEFAULT["device"], hold_ms=10000),
        )
        expected = dict(
            engine.BASE,
            outputs=[o],
            presets={"Saved": {k: o[k] for k in app.PRESET_KEYS}},
        )
        old = deepcopy(expected)
        old["outputs"][0].pop("protocol")
        old["outputs"][0].pop("composition")
        old["presets"]["Saved"].pop("composition")
        with TemporaryDirectory() as root:
            path = Path(root) / "studio.json"
            path.write_text(json.dumps(old))
            upgraded, notice = app.load_project(path)
            self.assertEqual(upgraded, expected)
            self.assertIsNone(notice)
            self.assertEqual(json.loads(path.read_text()), old)
            upgraded["outputs"][0]["protocol"] = "govee"
            app.write_file(path, upgraded)
            self.assertEqual(app.load_project(path)[0], upgraded)

    def test_real_udp_loopback_only_sends_documented_colour(self):
        room = engine.Output(lamp())
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as rx, socket.socket(
            socket.AF_INET, socket.SOCK_DGRAM
        ) as tx:
            rx.bind(("127.0.0.1", 4003))
            rx.settimeout(0.5)
            tx.setblocking(False)
            room.tick(tx, isolated(0), 10.0, False)
            self.assertFalse(room.err)
            colour = decode(rx.recv(2048))
            self.assertEqual(colour, govee.representative(room.previous))
            self.assertEqual(colour, room.status(10.0)["last_rgb"])
            room.tick(tx, isolated(0), 11.0, True)
            rx.setblocking(False)
            with self.assertRaises(BlockingIOError):
                rx.recv(2048)


class GoveeOutput(unittest.TestCase):
    def setUp(self):
        self.bus = Loopback()
        clock = patch.object(engine, "time", self.bus)
        clock.start()
        self.addCleanup(clock.stop)

    def test_mixed_outputs_with_independent_band_selection(self):
        outputs = [
            lamp(id="strip", protocol="wled", react_bands=2),
            lamp(id="kick", host="127.0.0.2", react_bands=1),
            lamp(id="hats", host="127.0.0.3", react_bands=8),
        ]
        system = engine.Engine()
        system.update(outputs)
        for i, active in ((0, "kick"), (3, "hats"), (1, None)):
            self.bus.sent.clear()
            for room in system.rooms.values():
                self.bus.draw(room, isolated(i))
                self.assertFalse(room.err)
            ddp = self.bus.sent[0]
            self.assertEqual(ddp[2], ("127.0.0.1", 4048))
            self.assertEqual(ddp[1][:1], b"A")
            self.assertEqual(any(ddp[1][10:]), i == 1)
            self.assertEqual(len(self.bus.sent), 1 + int(active is not None))
            if active:
                chosen = system.rooms[active]
                self.assertEqual(self.bus.sent[1][2], (chosen.o["host"], 4003))
                self.assertEqual(
                    decode(self.bus.sent[1][1]), govee.representative(chosen.previous)
                )
        states = system.status()
        self.assertEqual([s["sent_frames"] for s in states], [3, 1, 1])
        self.assertEqual([s["target_fps"] for s in states], [60, 5, 5])
        self.assertEqual([s["destination_id"] for s in states], [1, None, None])

    def test_pacing_and_diagnostics_are_per_successful_command(self):
        room = engine.Output(lamp(fps=100))
        for i in range(321):
            self.bus.draw(room, dsp.reference(i / 100, 0.01), 0.01)
        self.assertFalse(room.err)
        status = room.status(self.bus.now)
        sent = self.bus.sent
        self.assertTrue(10 <= len(sent) <= 17)
        self.assertTrue(
            all(dt >= 0.2 - 1e-9 for dt in np.diff([t for t, _, _ in sent]))
        )
        self.assertTrue(all(max(decode(data)) > 0 for _, data, _ in sent))
        self.assertEqual(status["sent_frames"], len(sent))
        self.assertLessEqual(status["frames_per_second"], 5)
        self.assertEqual(status["stalls"], 0)
        self.assertEqual(status["render_fps"], 100)
        self.assertEqual(status["last_rgb"], decode(sent[-1][1]))
        self.assertGreater(room.look.elapsed, 3)

    def test_skip_duplicates_black_and_silence_until_resume(self):
        room = engine.Output(lamp())
        sound = isolated(1)
        frame = np.tile(np.array([8, 39, 90], dtype=np.uint8), (180, 1))

        def draw(_a, _dt):
            room.look.mixed = _a
            return frame.copy()

        with patch.object(room.look, "render", draw):
            for _ in range(25):
                self.bus.draw(room, sound)
            frame[:, 1] += 1
            self.bus.draw(room, sound)
            self.assertEqual(len(self.bus.sent), 1)
            self.assertEqual(room.status(self.bus.now)["send_state"], "Holding colour")
            frame[:] = 0
            self.bus.draw(room, sound)
            frame[:] = [120, 40, 0]
            self.bus.draw(room, dict(sound, level=0))
            for _ in range(4):
                self.bus.draw(room, sound, held=True)
            self.assertEqual(len(self.bus.sent), 1)
            self.assertEqual(room.status(self.bus.now)["releases"], 1)
            frame[:] = [8, 39, 90]
            self.bus.draw(room, sound)
        self.assertEqual(len(self.bus.sent), 2)
        self.assertEqual(self.bus.sent[0][1], self.bus.sent[1][1])
        self.assertEqual(room.status(self.bus.now)["stalls"], 0)

    def test_rgbw_brightness_cap_master_and_mutes(self):
        for mode in ("rgb", "rgbw", "w"):
            o = lamp(mode=mode, device=dict(engine.DEFAULT["device"], limit=40))
            room = engine.Output(o)
            room.look.master = 0.5
            self.bus.draw(room, isolated(0))
            self.assertFalse(room.err)
            colour = decode(self.bus.sent[-1][1])
            self.assertTrue(0 < max(colour) <= 51)
            self.assertEqual(colour, govee.representative(engine.view(room.previous)))
            if mode == "w":
                self.assertEqual(len(set(colour)), 1)
        self.bus.sent.clear()
        for option in (
            dict(brightness=0.0),
            dict(enabled=False),
            dict(gains=[0.0, 1.0, 1.0, 1.0]),
            dict(device=dict(engine.DEFAULT["device"], limit=0)),
        ):
            room = engine.Output(lamp(**option))
            self.bus.draw(room, isolated(0))
            self.assertFalse(room.err)
        self.assertFalse(self.bus.sent)

    def test_duplicate_filter_must_respect_lower_output_ceiling(self):
        sender = govee.Sender()
        frame = np.array([[100, 50, 0]], dtype=np.uint8)
        sender.send(self.bus, "127.0.0.1", frame, 100, False)
        self.bus.now += 0.25
        sender.send(self.bus, "127.0.0.1", frame, 99, False)
        self.assertEqual(max(decode(self.bus.sent[-1][1])), 99)

    def test_live_edits_respect_pacing_and_switching_protocol_resets_destination(self):
        system = engine.Engine()
        o = lamp(device=dict(engine.DEFAULT["device"], fade_ms=200))
        for settings in (
            {},
            {"effect": "spectrum"},
            {"pixels": 100},
            {"enabled": False},
            {"enabled": True},
        ):
            o = dict(o, **settings)
            system.update([o])
            self.bus.draw(system.rooms["main"], isolated(0))
        self.assertEqual(len(self.bus.sent), 1)
        self.bus.draw(system.rooms["main"], isolated(1), 0.21)
        self.assertEqual(len(self.bus.sent), 2)
        system.update([dict(o, protocol="wled")])
        room = system.rooms["main"]
        self.assertIsNone(room.fading)
        self.assertEqual(room.status(self.bus.now)["sent_frames"], 0)
        self.bus.draw(room, isolated(1))
        self.assertEqual(self.bus.sent[-1][2], ("127.0.0.1", 4048))
        system.update([dict(o, host="127.0.0.5")])
        room = system.rooms["main"]
        self.assertIsNone(room.govee.last_rgb)
        self.bus.draw(room, isolated(2))
        self.assertEqual(self.bus.sent[-1][2], ("127.0.0.5", 4003))

    def test_send_error_does_not_count_or_hold_a_failed_colour(self):
        room = engine.Output(lamp())
        with patch.object(self.bus, "sendto", side_effect=BlockingIOError("busy")):
            self.bus.draw(room, isolated(0))
        status = room.status(self.bus.now)
        self.assertEqual(status["send_errors"], 1)
        self.assertEqual(status["sent_frames"], 0)
        self.assertIsNone(status["last_rgb"])
        self.assertIn("busy", room.err)
        self.bus.draw(room, isolated(0), 0.1)
        self.assertFalse(self.bus.sent)
        self.bus.draw(room, isolated(0), 1.01)
        self.assertEqual(len(self.bus.sent), 1)
        self.assertFalse(room.err)


if __name__ == "__main__":
    unittest.main()
