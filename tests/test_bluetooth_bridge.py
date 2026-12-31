"""Single-app lifecycle tests with no Bluetooth, D-Bus or network connections."""

import asyncio
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from bluetooth_bridge import BluetoothBridge


class Driver:
    def __init__(self, fixture, kind):
        self.fixture = fixture
        self.kind = kind
        self.ready = self.stopped = self.opened = self.requested = False
        self.error = ""
        self.decisions = []

    async def start(self):
        if self.fixture.failure == self.kind:
            self.error = f"Cannot start {self.kind}"
            raise RuntimeError("private details")
        if self.kind == "feed" and self.fixture.wait:
            self.fixture.starting.set()
            await self.fixture.wait.wait()
        self.ready = True

    async def stop(self):
        self.stopped = True
        self.ready = self.opened = False
        if self.fixture.failure == self.kind + "_stop":
            raise RuntimeError("stop failed")

    async def open(self):
        self.opened = True

    async def close(self):
        self.opened = False

    async def confirm(self, accept, token):
        self.decisions.append((accept, token))

    def open_link(self):
        if self.fixture.failure == "link":
            raise RuntimeError("Waiting for Music Assistant.")
        self.opened = True

    def status(self):
        if self.fixture.failure == "status":
            raise OSError("unavailable")
        return dict(
            ready=self.ready,
            requested=self.requested,
            opened=self.opened,
            error=self.error,
        )


class BridgeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.file = self.root / "bluetooth.json"
        self.frames, self.phones, self.feeds = [], [], []
        self.failure = self.wait = None
        self.bridge = BluetoothBridge(
            self.root, lambda *frame: self.frames.append(frame)
        )
        self.addAsyncCleanup(self.bridge.shutdown)

        def pairing():
            phone = Driver(self, "phone")
            self.phones.append(phone)
            return phone

        def feed(root, url, callback):
            audio = Driver(self, "feed")
            audio.args, audio.send = (root, url), callback
            self.feeds.append(audio)
            return audio

        self.enterContext(
            patch.dict(
                sys.modules,
                bt_pair=SimpleNamespace(Pairing=pairing),
                bt_feed=SimpleNamespace(Feed=feed),
            )
        )

    async def cmd(self, action, **extras):
        return await self.bridge.command(dict(action=action, **extras))

    async def test_disabled_initial_state_no_import_or_write(self):
        with patch.dict(sys.modules, bt_pair=None, bt_feed=None):
            await self.bridge.resume("")
            await self.bridge.change_server("test.local")
            self.assertEqual(
                self.bridge.status(),
                dict(enabled=False, busy=False, pairing={}, audio={}, error=""),
            )
            for action in ("pair", "retry", "link"):
                with self.assertRaises(ValueError):
                    await self.cmd(action)
            self.assertFalse(self.file.exists())
            with self.assertRaisesRegex(ValueError, "Cannot start ToothSpin"):
                await self.cmd("on")
            self.assertFalse(self.bridge.status()["enabled"])
            self.assertFalse(self.file.exists())

    async def test_persistence_and_no_automatic_pairing(self):
        studio = self.root / "studio.json"
        studio.write_text("untouched")
        await self.bridge.resume(" ")
        state = await self.cmd("on")
        self.assertTrue(state["enabled"])
        self.assertFalse(state["busy"])
        self.assertEqual(self.feeds[0].args, (self.root, None))
        await self.cmd("on")
        self.assertEqual(len(self.feeds), 1)
        await self.cmd("pair")
        await self.cmd("link")
        self.assertTrue(self.phones[0].opened and self.feeds[0].opened)
        await self.bridge.shutdown()
        self.assertTrue(self.phones[0].stopped and self.feeds[0].stopped)
        self.assertEqual(json.loads(self.file.read_text()), {"enabled": True})
        await self.bridge.resume("speaker.local")
        self.assertFalse(self.phones[-1].opened or self.feeds[-1].opened)
        self.assertEqual(self.feeds[-1].args, (self.root, "speaker.local"))
        await self.cmd("off")
        self.assertEqual(json.loads(self.file.read_text()), {"enabled": False})
        await self.bridge.resume("speaker.local")
        self.assertFalse(self.bridge.status()["enabled"])
        self.assertEqual(len(self.feeds), 2)
        self.assertEqual(studio.read_text(), "untouched")
        self.assertEqual(set(self.root.iterdir()), {studio, self.file})

    async def test_local_analysis_only_when_ma_not_requesting(self):
        await self.cmd("on")
        old = self.feeds[0]
        frame = (b"test", 48000, 2)
        old.send(*frame)
        old.requested = True
        old.send(*frame)
        old.requested = False
        self.failure = "status"
        old.send(*frame)
        self.assertTrue(self.bridge.status()["audio"]["error"])
        self.failure = None
        await self.cmd("retry")
        old.send(*frame)
        self.feeds[-1].send(*frame)
        await self.cmd("off")
        self.feeds[-1].send(*frame)
        self.assertEqual(self.frames, [frame, frame])

    async def test_commands_and_validation(self):
        await self.cmd("on")
        for data in [
            [],
            None,
            {"action": []},
            {"action": "ON"},
            {"action": "off", "extra": 1},
            {"action": "approve"},
            {"action": "reject", "token": ""},
            {"action": "reject", "token": True},
            {"action": "link", "token": "abc"},
            {"action": "approve", "token": "abc", "accept": False},
        ]:
            with self.subTest(payload=data), self.assertRaises(ValueError):
                await self.bridge.command(data)
        await self.cmd("pair")
        await self.cmd("approve", token="ab12")
        await self.cmd("reject", token="ab34")
        self.assertEqual(self.phones[0].decisions, [(True, "ab12"), (False, "ab34")])
        await self.cmd("close")
        self.assertFalse(self.phones[0].opened)
        self.failure = "link"
        with self.assertRaisesRegex(ValueError, "Waiting for Music"):
            await self.cmd("link")
        self.assertTrue(self.bridge.status()["audio"]["ready"])

    async def test_server_change_only_when_enabled_and_changed(self):
        await self.bridge.change_server(" first ")
        self.assertFalse(self.feeds)
        await self.cmd("on")
        await self.bridge.change_server("first")
        self.assertEqual(len(self.feeds), 1)
        await self.bridge.change_server("second")
        self.assertTrue(self.phones[0].stopped and self.feeds[0].stopped)
        self.assertEqual(self.feeds[-1].args, (self.root, "second"))
        self.failure = "feed"
        await self.bridge.change_server("third")
        self.assertEqual(self.bridge.status()["error"], "Cannot start feed")
        self.assertTrue(self.phones[-1].stopped and self.feeds[-1].stopped)

    async def test_corrupt_preference_never_enables(self):
        for text in [
            "",
            "true",
            '{"enabled":1}',
            '{"enabled":"yes"}',
            '{"enabled":true, "pair":true}',
        ]:
            self.file.write_text(text)
            await self.bridge.resume(None)
            self.assertFalse(self.bridge.status()["enabled"])
            self.assertTrue(self.bridge.status()["error"])
        self.assertFalse(self.phones or self.feeds)

    async def test_start_failure_retry_and_safe_shutdown(self):
        self.failure = "phone"
        with self.assertRaisesRegex(ValueError, "Cannot start phone"):
            await self.cmd("on")
        self.assertFalse(self.file.exists())
        self.assertTrue(self.phones[-1].stopped)
        self.file.write_text('{"enabled":true}')
        await self.bridge.resume("")
        self.assertEqual(self.bridge.status()["error"], "Cannot start phone")
        self.failure = None
        state = await self.cmd("retry")
        self.assertTrue(state["audio"]["ready"])
        self.assertFalse(state["error"])
        self.failure = "phone_stop"
        await self.bridge.shutdown()
        self.assertTrue(self.phones[-1].stopped and self.feeds[-1].stopped)
        self.assertTrue(self.bridge.status()["error"])

    async def test_failed_switch_write_leaves_runtime_off(self):
        with patch("bluetooth_bridge.os.replace", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(ValueError, "could not be saved"):
                await self.cmd("on")
        self.assertTrue(self.phones[-1].stopped and self.feeds[-1].stopped)
        self.assertFalse(self.bridge.status()["enabled"])
        self.assertFalse(list(self.root.iterdir()))

    async def test_commands_serialised_and_status_reports_busy(self):
        self.starting, self.wait = asyncio.Event(), asyncio.Event()
        enabling = asyncio.create_task(self.cmd("on"))
        await asyncio.wait_for(self.starting.wait(), 1)
        disabling = asyncio.create_task(self.cmd("off"))
        await asyncio.sleep(0)
        self.assertFalse(disabling.done())
        self.assertTrue(self.bridge.status()["busy"])
        self.wait.set()
        await asyncio.gather(enabling, disabling)
        self.assertFalse(self.bridge.status()["busy"])
        self.assertFalse(self.bridge.status()["enabled"])
        self.assertTrue(self.phones[-1].stopped and self.feeds[-1].stopped)
