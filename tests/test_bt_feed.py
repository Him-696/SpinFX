"""Synthetic PCM only. No Bluetooth adapter, microphone or real server."""

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, AsyncMock, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import bt_feed as bt

NODE = bt.Source(
    "bluez_input.11_22_33_44_55_66.1", "Tablet", "11:22:33:44:55:66", "SBC"
)
LOUD = bytes((0, 16)) * (bt.CHUNK_BYTES // 2)
QUIET = bytes(bt.CHUNK_BYTES)


async def until(predicate, timeout=5):
    async with asyncio.timeout(timeout):
        while not predicate():
            await asyncio.sleep(0.01)


class FeedTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        self.blocks = []
        self.graph = self.enterContext(patch.object(bt, "_graph", return_value=[]))
        self.pulse = self.enterContext(
            patch.object(bt, "find_pulse", return_value=None)
        )
        self.stack = self.enterContext(
            patch.object(bt, "AudioStack", autospec=True)
        ).return_value
        self.stack.exited = asyncio.Event()
        self.which = self.enterContext(
            patch.object(bt.shutil, "which", return_value="ok")
        )
        self.enterContext(patch.object(bt, "POLL", 0.02))
        self.discover = self.enterContext(
            patch.object(bt, "_discover", side_effect=LookupError("No server"))
        )
        self.feed = bt.Feed(self.path, None, lambda *x: self.blocks.append(x))
        self.addAsyncCleanup(self.feed.stop)

    def test_filter_and_url(self):
        def record(**kwargs):
            props = {
                "media.class": "Audio/Source",
                "node.name": NODE.node_name,
                "node.description": NODE.description,
                "api.bluez5.address": NODE.address,
                "api.bluez5.codec": "sbc",
            }
            return {
                "type": "PipeWire:Interface:Node",
                "info": {"props": props | kwargs},
            }

        self.assertEqual(
            bt._inputs(
                [
                    record(),
                    record(**{"media.class": "Audio/Sink"}),
                    record(**{"node.name": "alsa_input.mic"}),
                    record(**{"api.bluez5.address": "bad"}),
                    record(**{"api.bluez5.codec": "mSBC"}),
                    record(**{"node.name": ""}),
                    record(**{"api.bluez5.codec": "CVSD"}),
                    record(**{"api.bluez5.codec": ""}),
                ]
            ),
            [NODE],
        )
        self.assertEqual(
            bt.Feed(self.path, "ma.local", None)._url, "ws://ma.local:8927/sendspin"
        )
        with self.assertRaises(ValueError):
            bt.Feed(self.path, "ws://user:pass@ma.local", None)

    async def test_no_stack_and_partial_startup(self):
        self.assertFalse(self.feed.status()["ready"])
        with self.assertRaises(RuntimeError):
            self.feed.open_link()
        self.which.return_value = None
        with self.assertRaises(RuntimeError):
            await self.feed.start()
        self.stack.start.assert_not_called()
        self.which.return_value = "ok"
        self.stack.start.side_effect = OSError("private detail")
        with self.assertRaises(OSError):
            await self.feed.start()
        self.stack.stop.assert_awaited_once()
        self.assertFalse(self.feed.status()["ready"])
        self.assertNotIn("private detail", self.feed.status()["error"])

    async def test_local_delivery_when_server_reader_stalls(self):
        async def burst(node):
            for i in range(25):
                yield bytes([i]) * bt.CHUNK_BYTES

        source = Mock()
        source.client.connected = True
        source.status.return_value.paired = True
        source.client.now_us.side_effect = range(20_000, 520_000, 20_000)
        self.feed._source = source
        with patch.object(bt, "_pipe_pcm", burst):
            await self.feed._record(NODE)
        self.assertEqual(len(self.blocks), 24)  # Initial all-zero block stays silent.
        self.assertEqual(self.feed._queue.qsize(), 3)
        self.assertEqual(self.feed._queue.get_nowait()[0][0], 22)
        self.feed._queue.task_done()
        self.feed._clear()
        self.assertTrue(self.feed._queue.empty())

    async def test_switch_on_and_immediately_off(self):
        await self.feed.start()
        await self.feed.stop()
        self.assertFalse(self.feed.status()["ready"])
        self.stack.stop.assert_awaited_once()
        self.assertFalse(self.blocks)

    async def test_exact_target_no_fallback(self):
        commands = []

        @asynccontextmanager
        async def pipe(*args):
            commands.extend(args)
            process = AsyncMock()
            process.stdout.readexactly.return_value = QUIET
            yield process

        with patch.object(bt, "_read_process", pipe):
            reader = bt._pipe_pcm(NODE)
            self.assertEqual(await anext(reader), QUIET)
            await reader.aclose()
        self.assertEqual(commands[-1], "-")
        self.assertIn("--target=" + NODE.node_name, commands)
        self.assertIn("node.dont-fallback = true", " ".join(commands))
        self.assertIn("node.dont-reconnect = true", " ".join(commands))

    async def test_no_server_disconnect_ambiguity_and_reconnect(self):
        ended = []

        async def stream(device):
            try:
                yield LOUD
                await asyncio.Event().wait()
            finally:
                ended.append(device)

        with patch.object(bt, "_pipe_pcm", stream), patch.object(
            bt, "record_pulse", stream
        ):
            await self.feed.start()
            await self.feed.start()
            self.stack.start.assert_awaited_once()
            await until(lambda: self.feed.status()["error"] == "No server")
            self.assertEqual(self.feed.status()["device"], "")
            self.assertFalse(self.blocks)
            self.graph.return_value = [NODE]
            await until(lambda: self.feed.status()["signal"])
            self.assertEqual(self.blocks, [(LOUD, 48000, 2)])
            self.assertEqual(self.feed.status()["device"], NODE.description)
            self.graph.return_value = [NODE, NODE]
            await until(lambda: "Disconnect" in self.feed.status()["error"])
            self.assertEqual(ended, [NODE])
            self.assertFalse(self.feed.status()["signal"])
            self.pulse.side_effect = RuntimeError("ambiguous")
            self.graph.return_value = []
            await until(
                lambda: self.pulse.await_count > 1
                and "Disconnect" in self.feed.status()["error"]
            )
            self.pulse.side_effect = None
            self.pulse.return_value = "bluez_source.SYNTHETIC.a2dp_source"
            await until(lambda: len(self.blocks) >= 2)
            self.assertEqual(
                self.feed.status()["device"], "Bluetooth via Home Assistant"
            )
            self.graph.return_value = [NODE]
            await until(lambda: len(self.blocks) >= 3)
            self.assertEqual(ended, [NODE, self.pulse.return_value])
            self.stack.exited.set()
            await until(lambda: self.stack.stop.await_count == 1)
            self.assertFalse(self.feed.status()["ready"])
            self.assertIn("stopped", self.feed.status()["error"])
            self.assertFalse(self.feed.status()["signal"])
            self.assertEqual(ended, [NODE, self.pulse.return_value, NODE])
            await self.feed.stop()
            await self.feed.stop()
            self.stack.stop.assert_awaited_once()

    async def test_real_toothspin_pair_and_request_synthetic_audio(self):
        from aiohttp import web
        from aiohttp.test_utils import TestServer
        from aiosendspin.models.types import PairMethod, PairingCodeFormat
        from aiosendspin.noise import Identity, InMemoryServerPairingStore
        from aiosendspin.noise.pairing import PairingAttempt
        from aiosendspin.server import SendspinServer
        from aiosendspin.server.roles.source import SourceStreamStartedEvent

        server = SendspinServer(
            asyncio.get_running_loop(),
            Identity.generate(),
            "Local test",
            pairing_store=InMemoryServerPairingStore(),
        )
        app = web.Application()
        app.router.add_get(server.API_PATH, server.on_client_connect)
        http = TestServer(app, host="127.0.0.1")
        await http.start_server()
        self.addAsyncCleanup(http.close)
        self.addAsyncCleanup(server.close)
        self.discover.side_effect = None
        self.discover.return_value = f"ws://127.0.0.1:{http.port}/sendspin", None
        self.graph.return_value = [NODE]

        async def stream(node):
            while True:
                await asyncio.sleep(0.02)
                yield LOUD

        self.enterContext(patch.object(bt, "_pipe_pcm", stream))
        self.addAsyncCleanup(self.feed.stop)
        await self.feed.start()
        status = self.feed.status
        await until(lambda: status()["connected"])
        client = self.feed._source.client
        client_id = client.identity.peer_id
        self.assertFalse(status()["paired"])
        self.assertFalse(status()["link_open"])
        self.assertIsNone(status()["pin"])
        self.assertEqual(server.get_client(client_id).name, "SpinFX Bluetooth")

        async def provided_code():
            await until(lambda: status()["link_requested"])
            self.assertIsNone(status()["pin"])
            self.feed.open_link()
            self.assertTrue(status()["link_open"])
            await until(lambda: status()["pin"] is not None)
            return status()["pin"].replace("-", "").replace(" ", "")

        async with asyncio.timeout(8):
            await server.initiate_pairing(
                client_id,
                PairingAttempt(
                    method=PairMethod.DYNAMIC_PAIRING_CODE,
                    pairing_code_provider=provided_code,
                    pairing_format=PairingCodeFormat.DIGITS,
                ),
            )
        await until(lambda: status()["paired"] and client.is_time_synchronized())
        await until(lambda: not status()["link_open"] and status()["pin"] is None)
        self.assertFalse(status()["streaming"])
        self.assertGreater(len(self.blocks), 0)
        peer = server.get_client(client_id)
        await until(lambda: "source@v1" in peer.active_role_ids)
        events = []
        peer.add_event_listener(lambda _, event: events.append(event))
        role = peer.role("source@v1")
        role.request_start()
        await until(
            lambda: any(isinstance(e, SourceStreamStartedEvent) for e in events)
        )
        self.assertTrue(status()["streaming"])
        handle = next(
            e.handle for e in events if isinstance(e, SourceStreamStartedEvent)
        )
        received = bytearray()
        async with asyncio.timeout(5):
            async for audio, stamp in handle:
                received.extend(audio)
                # Sendspin can repacketize the 20 ms capture blocks.
                if LOUD in received:
                    break
            else:
                self.fail("No matching synthetic input reached the live source.")
        role.request_stop()
        await until(lambda: not status()["streaming"])
        await self.feed.stop()
        self.assertFalse(status()["ready"])
        self.assertIsNone(status()["pin"])
        await self.feed.start()
        await until(lambda: status()["connected"] and status()["paired"])
        self.assertEqual(self.feed._source.client.identity.peer_id, client_id)
        await self.feed.stop()
