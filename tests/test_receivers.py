"""Independent local SpinFX players. No hardware, room audio or music."""

import asyncio
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from audio_input import AudioInput
from receivers import Receivers


async def until(test):
    async with asyncio.timeout(8):
        while not test():
            await asyncio.sleep(0.01)


class TestReceivers(unittest.IsolatedAsyncioTestCase):
    async def test_default_off_and_profile_isolation(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg = {"sendspin": False, "data_dir": folder}
            pair = Receivers(None, cfg)
            await pair.start()
            self.addAsyncCleanup(pair.stop)
            self.assertEqual(pair.status()["source"], "idle")
            self.assertFalse(pair.status()["toothspin"]["enabled"])
            self.assertFalse(pair.main._jobs or pair.toothspin._jobs)
            self.assertFalse(list(Path(folder).iterdir()))
            self.assertEqual(pair.main.directory, Path(folder) / "sendspin" / "main")
            self.assertEqual(
                pair.toothspin.directory, Path(folder) / "sendspin" / "toothspin"
            )
            with self.assertRaises(ValueError):
                Receivers(None, {**cfg, "player_id": "toothspin"})
            await pair.stop()
            await pair.reconfigure(
                {**cfg, "toothspin": True, "udp": True, "microphone": True}
            )
            self.assertFalse(pair.toothspin._jobs)
            self.assertFalse(pair.toothspin.config["microphone"])
            self.assertFalse(pair.toothspin.config["udp"])
            json.dumps(pair.status(), allow_nan=False)

    async def test_priority_and_no_partial_udp_replay(self):
        seen = []
        pair = Receivers(
            lambda x, rate: seen.append(float(x[0])),
            {"sendspin": False, "toothspin": True},
        )
        with patch.object(AudioInput, "_connect", AsyncMock()):
            await pair.start()
        self.addAsyncCleanup(pair.stop)
        main, route = pair.main, pair.toothspin
        main._udp = SimpleNamespace(close=lambda: None)
        block = np.full(800, 8192, dtype="<i2").tobytes()
        main._emit("microphone", [0], 48000)
        main._receive_udp(block)
        self.assertFalse(main._room_needed())
        main._receive_udp(block[:80])
        self.assertTrue(main._remainder)
        route._emit("sendspin", [1], 48000)
        self.assertEqual(pair.status()["source"], "toothspin")
        self.assertFalse(main._remainder)
        main._last_udp -= 2
        main._receive_udp(block)
        self.assertFalse(main._room_needed())
        self.assertFalse(main._remainder)
        main._emit("sendspin", [2], 48000)
        route._emit("sendspin", [1], 48000)
        main._receive_udp(block)
        self.assertEqual(pair.status()["source"], "sendspin")
        self.assertFalse(pair.status()["toothspin"]["selected"])
        main._last_primary -= 0.9
        route._emit("sendspin", [1], 48000)
        self.assertEqual(seen, [0, 0.25, 1, 2])
        main._last_primary -= 0.2
        route._emit("sendspin", [1], 48000)
        self.assertEqual(pair.status()["source"], "toothspin")
        main.last_route -= 1.01
        self.assertTrue(main._room_needed())
        main._receive_udp(block)
        self.assertEqual(pair.status()["source"], "udp")
        self.assertEqual(seen, [0, 0.25, 1, 2, 1, 0.25])

    async def test_secondary_offset_affects_playout_only_on_its_route(self):
        cfg = {"sendspin": False, "offset_ms": -140, "toothspin": True}
        seen = []
        pair = Receivers(lambda x, rate: seen.append(time.monotonic()), cfg)
        with patch.object(AudioInput, "_connect", AsyncMock()):
            await pair.start()
        self.addAsyncCleanup(pair.stop)
        route = pair.toothspin
        route._client = SimpleNamespace(
            now_us=lambda: time.monotonic_ns() // 1000,
            compute_play_time=lambda stamp: stamp,
            is_time_synchronized=lambda: True,
            connected=True,
        )
        await pair.reconfigure({**cfg, "toothspin_offset_ms": 80})
        self.assertIs(pair.toothspin, route)
        self.assertEqual(pair.main.offset_us, -140000)
        start = time.monotonic()
        route._buffer(round(start * 1e6), np.zeros(6400), 48000)
        await until(lambda: len(seen) >= 2)
        self.assertGreaterEqual(seen[0] - start, 0.075)
        self.assertFalse(pair.status()["connected"])
        self.assertTrue(pair.status()["toothspin"]["connected"])
        await pair.reconfigure({**cfg, "toothspin": False})
        self.assertFalse(route._queue)
        self.assertFalse(pair.status()["playing"])
        self.assertFalse(pair.status()["toothspin"]["enabled"])

    async def test_two_real_players_switching_and_identity(self):
        """Two solo groups on one localhost Sendspin server, actual FLAC decode."""
        from aiohttp import web
        from aiohttp.test_utils import TestServer
        from aiosendspin.noise import Identity, InMemoryServerPairingStore
        from aiosendspin.server import AudioFormat, SendspinServer

        server = SendspinServer(
            asyncio.get_running_loop(),
            Identity.generate(),
            "Local MA",
            pairing_store=InMemoryServerPairingStore(),
        )
        app = web.Application()
        app.router.add_get(server.API_PATH, server.on_client_connect)
        http = TestServer(app, host="127.0.0.1")
        await http.start_server()
        self.addAsyncCleanup(http.close)
        self.addAsyncCleanup(server.close)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        cfg = dict(
            sendspin=True,
            toothspin=True,
            data_dir=directory.name,
            name="SpinFX Living Room",
            server_url=f"ws://127.0.0.1:{http.port}/sendspin",
        )
        levels = []
        pair = Receivers(lambda x, rate: levels.append(float(np.mean(x))), cfg)
        self.addAsyncCleanup(pair.stop)
        await pair.start()
        await until(
            lambda: pair.status()["connected"]
            and pair.status()["toothspin"]["connected"]
        )
        a = pair.status()["player_id"]
        b = pair.status()["toothspin"]["player_id"]
        self.assertNotEqual(a, b)
        await server.approve_unpaired(a)
        await server.approve_unpaired(b)
        await until(
            lambda: pair.status()["synced"]
            and pair.status()["toothspin"]["synced"]
            and len(server.clients) == 2
        )
        clients = {c.client_id: c for c in server.clients}
        self.assertEqual(clients[a].name, "SpinFX Living Room")
        self.assertEqual(clients[b].name, "SpinFX · ToothSpin")
        self.assertIsNot(clients[a].group, clients[b].group)
        clients[a].group.set_group_name("Media room")
        await until(lambda: pair.status()["group_name"] == "Media room")
        self.assertNotEqual(pair.status()["toothspin"]["group_name"], "Media room")

        async def feed(group, sample, count):
            stream = group.start_stream()
            data = np.full(4800, sample, dtype="<i2").tobytes()
            for _ in range(count):
                stream.prepare_audio(data, AudioFormat(48000, 16, 1))
                await stream.commit_audio()

        await feed(clients[b].group, -8192, 35)
        await until(lambda: len(levels) >= 4)
        self.assertEqual(pair.status()["source"], "toothspin")
        self.assertTrue(all(n < -0.2 for n in levels))
        await feed(clients[a].group, 8192, 7)
        await until(lambda: pair.status()["source"] == "sendspin")
        self.assertTrue(pair.status()["toothspin"]["playing"])
        self.assertFalse(pair.status()["toothspin"]["selected"])
        await until(lambda: pair.status()["source"] == "toothspin")
        # A single contiguous run of positive blocks interrupts the negative
        # input. The two decoders must never interleave their samples.
        self.assertGreater(sum(x > 0.2 for x in levels), 12)
        transitions = [
            x > 0
            for i, x in enumerate(levels)
            if not i or (x > 0) != (levels[i - 1] > 0)
        ]
        self.assertEqual(transitions, [False, True, False])
        self.assertEqual(pair.status()["toothspin"]["codec"], "FLAC")
        self.assertEqual(pair.status()["toothspin"]["decode_errors"], 0)
        clients[a].group.stop_stream()
        clients[b].group.stop_stream()

        original = pair.main._client
        await pair.reconfigure({**cfg, "toothspin": False})
        self.assertFalse(pair.status()["toothspin"]["connected"])
        self.assertIs(pair.main._client, original)
        self.assertTrue(original.connected)
        await pair.reconfigure(cfg)
        await until(lambda: pair.status()["toothspin"]["connected"])
        self.assertEqual(pair.status()["toothspin"]["player_id"], b)
        second = pair.toothspin._client
        await pair.reconfigure({**cfg, "sendspin": False})
        self.assertIs(pair.toothspin._client, second)
        self.assertTrue(second.connected)
        self.assertFalse(pair.status()["connected"])
        await pair.stop()
        # Fresh objects confirm the identities persisted to separate profiles.
        fresh = Receivers(None, cfg)
        self.addAsyncCleanup(fresh.stop)
        await fresh.start()
        await until(
            lambda: fresh.status()["connected"]
            and fresh.status()["toothspin"]["connected"]
        )
        self.assertEqual(fresh.status()["player_id"], a)
        self.assertEqual(fresh.status()["toothspin"]["player_id"], b)
        json.dumps(fresh.status(), allow_nan=False)


class TestDirectRadio(unittest.IsolatedAsyncioTestCase):
    async def test_direct_stereo_mono_and_synchronised_priority(self):
        calls = []
        pair = Receivers(lambda x, rate: calls.append((x, rate)), {"sendspin": False})
        await pair.start()
        self.addAsyncCleanup(pair.stop)
        pcm = np.tile(np.array([8192, 16384], dtype="<i2"), 960).tobytes()
        pair.from_bluetooth(pcm, 48000, 2)
        self.assertEqual(pair.status()["source"], "bluetooth")
        self.assertEqual(calls[-1][1], 48000)
        np.testing.assert_allclose(calls[-1][0], np.full(960, 0.375))
        self.assertFalse(pair.main._room_needed())
        pair.main._emit("sendspin", [0.5], 48000)
        pair.from_bluetooth(pcm, 48000, 2)
        self.assertEqual(pair.status()["source"], "sendspin")
        self.assertEqual(len(calls), 2)
        pair.main._last_primary = float("-inf")
        pair.toothspin._last_delivery = time.monotonic()
        pair.from_bluetooth(pcm, 48000, 2)
        self.assertEqual(len(calls), 2)
        pair.toothspin._last_delivery = float("-inf")
        pair.from_bluetooth(pcm, 48000, 2)
        self.assertEqual(len(calls), 3)
        await pair.stop()
        pair.from_bluetooth(pcm, 48000, 2)
        self.assertEqual(len(calls), 3)


if __name__ == "__main__":
    unittest.main()
