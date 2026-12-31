"""Real source and player roles on localhost with simulated MA group selection.

The source supplies synthetic calibration levels instead of Bluetooth audio.
The server policy below substitutes for MA's Live sources selection. No real
Music Assistant, ToothSpin, Bluetooth stack, phone or LED controller is used.
"""

import asyncio
from dataclasses import replace
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from receivers import Receivers


async def until(predicate):
    async with asyncio.timeout(6):
        while not predicate():
            await asyncio.sleep(0.01)


class SourceRoute(unittest.IsolatedAsyncioTestCase):
    async def test_capture_through_server_to_lights_only(self):
        from aiohttp import web
        from aiohttp.test_utils import TestServer
        from aiosendspin.client import SendspinClient
        from aiosendspin.models import AudioCodec, Roles
        from aiosendspin.models.player import SupportedAudioFormat
        from aiosendspin.models.types import SignalState
        from aiosendspin.noise import (
            Identity,
            InMemoryServerPairingStore,
            InMemoryClientPairingStore,
        )
        from aiosendspin.server import SendspinServer
        from aiosendspin.server.roles.source import (
            SourceSignalChangedEvent,
            SourceStreamStartedEvent,
        )

        server = SendspinServer(
            asyncio.get_running_loop(),
            Identity.generate(),
            "Test server",
            pairing_store=InMemoryServerPairingStore(),
        )
        app = web.Application()
        app.router.add_get(server.API_PATH, server.on_client_connect)
        http = TestServer(app, host="127.0.0.1")
        await http.start_server()
        self.addAsyncCleanup(http.close)
        self.addAsyncCleanup(server.close)
        address = f"ws://127.0.0.1:{http.port}/sendspin"

        # Real SpinFX receiver. No main player, speakers or room microphone.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        blocks = []
        pair = Receivers(
            lambda x, rate: blocks.append((float(x.mean()), rate)),
            dict(
                data_dir=folder.name, server_url=address, sendspin=False, toothspin=True
            ),
        )
        self.addAsyncCleanup(pair.stop)
        await pair.start()
        await until(lambda: pair.status()["toothspin"]["connected"])
        light_id = pair.status()["toothspin"]["player_id"]
        await server.approve_unpaired(light_id)
        await until(lambda: pair.status()["toothspin"]["synced"])
        destination = server.get_client(light_id)
        self.assertEqual(destination.name, "SpinFX · ToothSpin")

        # Ephemeral, explicitly approved source on the isolated test server.
        store = InMemoryClientPairingStore()
        await store.store_pairing_config(
            replace(await store.get_pairing_config(), unpaired_access_enabled=True)
        )
        identity = Identity.generate()
        source = SendspinClient(
            identity=identity,
            client_name="Synthetic Bluetooth bridge",
            roles=[Roles.SOURCE],
            source_name="Calibration input",
            pairing_store=store,
        )
        commands = []

        def command(message):
            if message.source:
                commands.append(message.source.command)

        source.add_server_command_listener(command)
        self.addAsyncCleanup(source.disconnect)
        await server.approve_unpaired(identity.peer_id, approved_roles={"source"})
        await source.connect(address)
        await until(source.is_time_synchronized)
        peer = server.get_client(identity.peer_id)
        await until(lambda: peer.role("source@v1") is not None)
        role = peer.role("source@v1")
        events = []
        peer.add_event_listener(lambda _, event: events.append(event))
        await source.set_source_signal(SignalState.PRESENT)
        await until(
            lambda: any(
                isinstance(e, SourceSignalChangedEvent)
                and e.signal == SignalState.PRESENT
                for e in events
            )
        )
        self.assertFalse(blocks)
        role.request_start()
        await until(lambda: "start" in commands)
        capture = source.create_source_capture(
            SupportedAudioFormat(
                codec=AudioCodec.PCM, sample_rate=48000, channels=1, bit_depth=16
            )
        )
        await capture.start()
        await until(
            lambda: any(isinstance(e, SourceStreamStartedEvent) for e in events)
        )
        handle = next(
            e.handle for e in events if isinstance(e, SourceStreamStartedEvent)
        )

        # Simulate a single MA routing decision. Only forward PCM returned by the
        # actual server-side source iterator, never the local calibration array.
        push = destination.group.start_stream()
        self.addCleanup(destination.group.stop_stream)
        stamps = []

        async def relay():
            async for pcm, timestamp in handle:
                stamps.append(timestamp)
                push.prepare_audio(pcm, handle.audio_format)
                await push.commit_audio()

        async with asyncio.timeout(6), asyncio.TaskGroup() as tasks:
            tasks.create_task(relay())
            for level in (8192, 8192, -8192, -8192, 8192, 8192, 8192):
                samples = np.full(4800, level, dtype="<i2").tobytes()
                await asyncio.sleep(0.1)
                await capture.feed(samples, source.now_us() - 100000)
            await capture.stop()
        await source.set_source_signal(SignalState.ABSENT)
        await until(lambda: len(blocks) >= 26)
        self.assertGreater(len(stamps), 3)
        self.assertTrue(all(b > a for a, b in zip(stamps, stamps[1:])))
        self.assertTrue(all(rate == 48000 for _, rate in blocks))
        self.assertGreater(blocks[0][0], 0.2)
        self.assertLess(min(level for level, _ in blocks), -0.2)
        self.assertGreater(blocks[-1][0], 0.2)
        state = pair.status()
        self.assertFalse(state["connected"])
        self.assertEqual(state["source"], "toothspin")
        self.assertTrue(state["toothspin"]["selected"])
        self.assertEqual(state["codec"], "FLAC")
        self.assertEqual(state["decode_errors"], 0)


if __name__ == "__main__":
    unittest.main()
