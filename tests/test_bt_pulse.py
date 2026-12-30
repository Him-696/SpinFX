"""PulseAudio fallback, using simulated source listings and PCM."""

import asyncio
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import bt_pulse as bt

NAME = "bluez_source.11_22_33_44_55_66.a2dp_source"
SOURCE = {
    "name": NAME,
    "driver": "module-bluez5-device.c",
    "monitor_of_sink": "n/a",
    "properties": {
        "device.api": "bluez",
        "device.bus": "bluetooth",
        "bluetooth.protocol": "a2dp_source",
    },
}


class PulseFallback(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.query = self.enterContext(
            patch.object(bt, "_pulse", return_value=json.dumps([SOURCE]))
        )
        self.spawn = self.enterContext(patch.object(asyncio, "create_subprocess_exec"))
        self.child = self.spawn.return_value = SimpleNamespace(
            stdout=asyncio.StreamReader(),
            returncode=None,
            terminate=Mock(),
            wait=AsyncMock(),
        )

    async def test_only_bluez_incoming_media(self):
        rejected = [
            None,
            "invalid",
            {},
            {"name": "room"},
            dict(SOURCE, name=NAME + ".monitor"),
            dict(SOURCE, monitor_of_sink=0),
            dict(SOURCE, driver="module-null-source.c"),
            dict(SOURCE, name="alsa_input.pci-0000.analog-stereo"),
            dict(SOURCE, name="bluez_source.fake.a2dp_source"),
            dict(SOURCE, name=NAME.replace("a2dp_source", "headset_head_unit")),
            dict(SOURCE, properties={}),
            dict(SOURCE, properties={"bluetooth.protocol": "a2dp_sink"}),
            dict(SOURCE, properties={"bluetooth.protocol": "hfp_hf"}),
            dict(SOURCE, properties={"bluetooth.protocol": "hsp_ag"}),
            dict(SOURCE, properties={**SOURCE["properties"], "device.api": "alsa"}),
        ]
        self.query.return_value = json.dumps(rejected)
        self.assertIsNone(await bt.find_pulse())
        self.query.return_value = json.dumps(rejected + [SOURCE])
        self.assertEqual(await bt.find_pulse(), NAME)
        self.query.assert_awaited_with("--format=json", "list", "sources")
        self.spawn.assert_not_called()

    async def test_missing_and_ambiguous(self):
        self.query.side_effect = [OSError(), TimeoutError(), "invalid", "{}", "[]"]
        for _ in range(5):
            self.assertIsNone(await bt.find_pulse())
        self.query.side_effect = None
        self.query.return_value = json.dumps(
            [SOURCE, dict(SOURCE, name=NAME.replace("11", "A1"))]
        )
        with self.assertRaises(RuntimeError):
            await bt.find_pulse()
        self.spawn.assert_not_called()

    async def test_source_disappeared_before_record(self):
        self.query.return_value = "[]"
        for name in (NAME, None, "@DEFAULT_SOURCE@", NAME + ".monitor"):
            self.assertEqual([b async for b in bt.record_pulse(name)], [])
        self.spawn.assert_not_called()

    async def test_frames_and_partial_eof(self):
        self.child.stdout.feed_data(b"a" * 3840 + b"b" * 3840 + b"incomplete")
        self.child.stdout.feed_eof()
        blocks = [b async for b in bt.record_pulse(NAME)]
        self.assertEqual(blocks, [b"a" * 3840, b"b" * 3840])
        self.assertEqual(
            self.spawn.call_args.args, (sys.executable, "-I", "-S", bt.__file__, NAME)
        )
        self.child.terminate.assert_called_once()
        self.child.wait.assert_awaited_once()

    async def test_cancel_blocked_read(self):
        read = asyncio.create_task(anext(bt.record_pulse(NAME)))
        await asyncio.sleep(0)
        read.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await read
        self.child.terminate.assert_called_once()
        self.child.wait.assert_awaited_once()
