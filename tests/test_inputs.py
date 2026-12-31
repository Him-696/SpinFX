"""SpinFX real loopback + deterministic timed input tests. Uses no music or LAN peers."""

import asyncio
import json
import socket
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import audio_input as capture


async def until(predicate, timeout=6):
    async with asyncio.timeout(timeout):
        while not predicate():
            await asyncio.sleep(0.01)


class TestInputs(unittest.IsolatedAsyncioTestCase):
    def test_pcm_and_server_url(self):
        a = capture._mono(
            np.array([-32768, 32767, 16384, 16384], "<i2").tobytes(), 16, 2
        )
        self.assertEqual(a.dtype, np.float32)
        np.testing.assert_allclose(a, [-1 / 65536, 0.5])
        np.testing.assert_allclose(
            capture._mono(bytes([0, 0, 128, 0, 0, 64]), 24), [-1, 0.5]
        )
        self.assertEqual(capture._server_url("ma.local"), "ws://ma.local:8927/sendspin")
        self.assertEqual(capture._server_url("wss://ma.test/s"), "wss://ma.test/s")
        with self.assertRaises(ValueError):
            capture._server_url("ws://user@ma.test")

    async def test_disabled_and_invalid(self):
        stream = capture.AudioInput(None, {"sendspin": False})
        await stream.start()
        self.assertEqual(stream.status()["source"], "idle")
        self.assertFalse(stream._jobs)
        await stream.stop()
        invalid = capture.AudioInput(
            None, {"sendspin": False, "udp": True, "udp_peer": ""}
        )
        await invalid.start()
        self.assertFalse(invalid.status()["udp_listening"])
        self.assertTrue(invalid.status()["error"])
        await invalid.stop()

    async def test_microphone_select(self):
        fake = AsyncMock(return_value='[{"name":"mic"},{"name":"output.monitor"}]')
        with (
            patch.object(capture, "_pulse", fake),
            patch.dict("os.environ", PULSE_SOURCE="mic"),
        ):
            self.assertEqual(await capture._room_device(), "mic")
        with (
            patch.object(capture, "_pulse", fake),
            patch.dict("os.environ", PULSE_SOURCE="output.monitor"),
            self.assertRaises(OSError),
        ):
            await capture._room_device()

    async def test_pcm_udp_loopback(self):
        frames = []
        stream = capture.AudioInput(
            lambda a, sr: frames.append(a),
            {"sendspin": False, "udp": True, "udp_peer": "127.0.0.1"},
        )
        await stream.start()
        self.addAsyncCleanup(stream.stop)
        self.assertTrue(stream.status()["udp_listening"])
        frame = np.full(800, 8192, "<i2").tobytes()
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as tx:
            addr = ("127.0.0.1", capture.PCM_PORT)
            tx.sendto(b"x", addr)
            tx.sendto(frame[:960], addr)
            tx.sendto(frame[960:], addr)
            await until(lambda: frames)
            self.assertEqual(stream.status()["source"], "udp")
            np.testing.assert_allclose(frames[0], 0.25)
            stream._emit("sendspin", np.zeros(800, np.float32), 48000)
            tx.sendto(frame, addr)
            await asyncio.sleep(0.05)
            self.assertEqual(len(frames), 2)
            self.assertEqual(stream.status()["source"], "sendspin")
            self.assertFalse(stream._room_needed())
            json.dumps(stream.status())

    async def test_queue_flush_offset_and_rate(self):
        calls = []
        stream = capture.AudioInput(
            lambda a, sr: calls.append((time.monotonic(), len(a), sr)),
            {"sendspin": False, "offset_ms": 70},
        )
        await stream.start()
        self.addAsyncCleanup(stream.stop)
        stream._client = SimpleNamespace(
            now_us=lambda: time.monotonic_ns() // 1000,
            compute_play_time=lambda t: t,
            is_time_synchronized=lambda: True,
        )
        stream._jobs.append(asyncio.create_task(stream._playout()))
        start = time.monotonic()
        stamp = round(start * 1e6)
        stream._buffer(stamp - 500000, np.zeros(735), 44100)
        stream._buffer(stamp, np.zeros(250), 44100)
        stream._buffer(stamp + 5669, np.zeros(1955), 44100)
        stream._flush(stamp + 25000)
        self.assertEqual(len(stream._queue), 3)
        await until(lambda: len(calls) >= 2)
        self.assertGreater(calls[0][0] - start, 0.060)
        self.assertEqual(calls[0][1:], (735, 44100))
        self.assertEqual(stream._drops, 1)
        stream._buffer(stamp + 500000, np.zeros(800), 48000)
        stream._stream_end(["player@v1"])
        self.assertEqual(stream._queue, [])

    async def test_mapped_discovery(self):
        from unittest.mock import MagicMock

        class FakeBrowser:
            def __init__(self, zc, service, handlers):
                handlers[0](
                    zc,
                    service,
                    "Music Assistant." + service,
                    SimpleNamespace(name="Added"),
                )

            async def async_cancel(self):
                pass

        fake_service = MagicMock(port=8927, properties={b"path": b"/sendspin"})
        fake_service.async_request = AsyncMock(return_value=True)
        fake_service.parsed_addresses.return_value = ["192.0.2.1"]
        fake_zc = MagicMock()
        fake_zc.async_close = AsyncMock()
        with (
            patch("zeroconf.asyncio.AsyncZeroconf", return_value=fake_zc),
            patch("zeroconf.asyncio.AsyncServiceInfo", return_value=fake_service),
            patch("zeroconf.asyncio.AsyncServiceBrowser", FakeBrowser),
            patch.object(capture.asyncio, "sleep", AsyncMock()),
        ):
            self.assertEqual(
                await capture._discover(), ("ws://192.0.2.1:8927/sendspin", None)
            )
            fake_zc.async_close.assert_awaited_once()

    async def test_clear_and_invalid_chunks(self):
        from aiosendspin.client.models import AudioFormat, PCMFormat
        from aiosendspin.models import AudioCodec

        stream = capture.AudioInput(None, {"sendspin": False})
        await stream.start()
        self.addAsyncCleanup(stream.stop)
        stream._client = object()
        fmt = AudioFormat(
            AudioCodec.PCM, PCMFormat(sample_rate=44100, channels=1, bit_depth=16)
        )
        a = np.full(1470, -16384, "<i2").tobytes()
        stream._packet(100000, a, fmt)
        self.assertEqual(len(stream._queue), 2)
        np.testing.assert_allclose(stream._queue[0][3], -0.5)
        stream._stream_clear(
            SimpleNamespace(
                payload=SimpleNamespace(roles=["player@v1"], from_timestamp=116667)
            )
        )
        self.assertEqual(len(stream._queue), 1)
        stream._packet(116667, a, fmt)
        self.assertEqual(len(stream._queue), 3)
        self.assertEqual(stream._queue[0][0], 100000)
        with self.assertLogs(capture.LOG, level="WARNING"):
            stream._packet(116667, b"X", fmt)
        self.assertEqual(stream._decode_errors, 1)
        stream._metadata(
            SimpleNamespace(
                metadata=SimpleNamespace(
                    title="Demo",
                    artist="Lab",
                    progress=SimpleNamespace(playback_speed=0),
                )
            )
        )
        self.assertEqual(stream._title, "Demo")
        self.assertFalse(stream._queue)

    async def test_sendspin_loopback(self):
        """Use the real encrypted WebSocket server and decoder on localhost only."""
        from aiohttp import web
        from aiohttp.test_utils import TestServer
        from aiosendspin.noise import Identity, InMemoryServerPairingStore
        from aiosendspin.server import AudioFormat, SendspinServer
        from dsp import Analyser
        from engine import DEFAULT, Look, packets

        server = SendspinServer(
            asyncio.get_running_loop(),
            Identity.generate(),
            "Test",
            pairing_store=InMemoryServerPairingStore(),
        )
        app = web.Application()
        app.router.add_get(server.API_PATH, server.on_client_connect)
        http = TestServer(app, host="127.0.0.1")
        await http.start_server()
        self.addAsyncCleanup(http.close)
        self.addAsyncCleanup(server.close)
        blocks = []
        frames = []
        analyser = Analyser()
        look = Look({**DEFAULT, "mode": "white", "effect": "spectrum", "pixels": 128})

        def handle(block, rate):
            stamp = time.monotonic()
            blocks.append((stamp, block, rate))
            analyser.accept(block, rate)
            data = analyser.read(stamp, 1 / 60)
            image = look.render(data, 1 / 60)
            frames.append(next(packets(image, 1)))

        with tempfile.TemporaryDirectory() as directory:
            stream = capture.AudioInput(
                handle,
                {
                    "data_dir": directory,
                    "server_url": f"ws://127.0.0.1:{http.port}/sendspin",
                },
            )
            await stream.start()
            try:
                await until(lambda: stream.status()["connected"])
                player_id = stream.status()["player_id"]
                self.assertEqual(capture._identity(stream.directory).peer_id, player_id)
                await server.approve_unpaired(player_id)
                await until(lambda: stream.status()["synced"] and server.clients)
                client = server.clients[0]
                group = client.group
                push = group.start_stream()
                # Calibration ramps test time and decoder without playing a song.
                data = np.arange(4800, dtype="<i2") * 3
                for _ in range(6):
                    push.prepare_audio(data.tobytes(), AudioFormat(48000, 16, 1))
                    await push.commit_audio()
                await until(lambda: len(blocks) >= 20)
                self.assertEqual(stream.status()["source"], "sendspin")
                self.assertEqual(len(frames), len(blocks))
                self.assertEqual(len(frames[0]), 10 + 128 * 3)
                pixels = np.frombuffer(
                    b"".join(f[10:] for f in frames), dtype=np.uint8
                ).reshape(-1, 3)
                self.assertGreater(pixels.max(), 10)
                self.assertTrue(np.all(pixels == pixels[:, :1]))
                self.assertGreater(len(set(frames)), 5)
                self.assertEqual(stream.status()["codec"], "FLAC")
                self.assertEqual(stream.status()["decode_errors"], 0)
                self.assertEqual(blocks[0][1].shape, (800,))
                self.assertEqual(blocks[0][2], 48000)
                self.assertTrue(max(b.max() for _, b, r in blocks) > 0.4)
                self.assertGreater(blocks[-1][0] - blocks[0][0], 0.25)
                group.stop_stream()
                await until(lambda: not stream.status()["queued"])
            finally:
                await stream.stop()
            self.assertFalse(stream.status()["connected"])
            await stream.start()
            try:
                await until(lambda: stream.status()["connected"])
                self.assertEqual(stream.status()["player_id"], player_id)
            finally:
                await stream.stop()


if __name__ == "__main__":
    unittest.main()
