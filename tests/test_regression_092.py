"""Regression checks for SpinFX 0.9.2. No hardware or network required."""

import asyncio
import copy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, Mock, patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from app import validate_config
from audio_input import _mono
from engine import BASE, DEFAULT, Engine
import bt_feed as bt
import dsp
import routing


class Rendering(unittest.TestCase):
    def test_master_holds_on_repeated_wakes(self):
        o = dict(
            copy.deepcopy(DEFAULT),
            enabled=True,
            host="127.0.0.1",
            effect="spectrum",
            palette=["#ffffff"] * 5,
            brightness=0.35,
        )
        for master in (0, 20, 65, 100):
            e = Engine()
            e.update([o], dict(routing.ANALYSIS, master=master))
            room = e.rooms["main"]
            sock = Mock()
            for t in (1.0, 1.26, 4.0, 90.0, 90.27):
                room.tick(sock, dsp.reference(t, 1 / 60), t, False)
                self.assertFalse(room.err)
                self.assertAlmostEqual(room.look.master, master / 100)
                self.assertLessEqual(
                    max(sock.sendto.call_args.args[0][10:]),
                    round(255 * 0.35 * master / 100) + int(master > 0),
                )

    def test_all_transitions_at_partial_master(self):
        for style in ("fade", "black", "left", "right", "centre", "dissolve"):
            o = dict(
                copy.deepcopy(DEFAULT),
                enabled=True,
                host="127.0.0.1",
                effect="spectrum",
                palette=["#ff0000"] * 5,
            )
            o["device"].update(transition=style, fade_ms=2000)
            cfg = dict(routing.ANALYSIS, master=20)
            with self.subTest(style=style), patch(
                "engine.time.monotonic", return_value=10
            ):
                e = Engine()
                e.update([o], cfg)
                signal = dsp.reference(1, 1 / 60)
                sock = Mock()
                e.rooms["main"].tick(sock, signal, 10, False)
                old = e.rooms["main"].previous.copy()
                other = dict(o, palette=["#0000ff"] * 5)
                e.update([other], cfg)
                room = e.rooms["main"]
                self.assertIsNotNone(room.fading)
                room.tick(sock, signal, 10, False)
                np.testing.assert_array_equal(room.previous, old)
                e.update([other], dict(cfg, master=0))
                self.assertIsNone(room.fading)
                room.tick(sock, signal, 10.1, False)
                self.assertFalse(room.previous.any())

    def test_disabled_pcm_ignores_bad_peer(self):
        cfg = copy.deepcopy(BASE)
        cfg["audio"].update(udp=False, udp_peer="wrong")
        validate_config(cfg)
        self.assertEqual(cfg["audio"]["udp_peer"], "")
        cfg["audio"].update(udp=True, udp_peer="wrong")
        with self.assertRaisesRegex(ValueError, "PCM audio sender"):
            validate_config(cfg)
        cfg["audio"].update(udp=False, udp_peer="192.168.1.7")
        validate_config(cfg)
        self.assertEqual(cfg["audio"]["udp_peer"], "192.168.1.7")

    def test_anticorrelated_stereo(self):
        raw = np.tile(np.array([8192, -8192], dtype="<i2"), 960).tobytes()
        np.testing.assert_allclose(_mono(raw, channels=2), np.full(960, 0.25))


class Capture(unittest.IsolatedAsyncioTestCase):
    async def exercise(self, address, private_live=False):
        device = bt.Source(
            "bluez_input.02_AB_CD_EF_00_00.1", "Phone", "02:AB:CD:EF:00:00", "SBC"
        )
        pulse = "bluez_source." + address + ".a2dp_source"
        received, opened = [], []
        quiet = bytes(bt.CHUNK_BYTES)
        first = b"\x05\x00" * (bt.CHUNK_BYTES // 2)
        second = b"\x06\x00" * (bt.CHUNK_BYTES // 2)

        async def samples(key):
            opened.append(key)
            while True:
                yield second if key == pulse else (first if private_live else quiet)
                await asyncio.sleep(0.002)

        with tempfile.TemporaryDirectory() as d, patch.object(
            bt, "POLL", 0.005
        ), patch.object(bt, "_graph", AsyncMock(return_value=[device])), patch.object(
            bt, "find_pulse", AsyncMock(return_value=pulse)
        ), patch.object(
            bt, "_pipe_pcm", samples
        ), patch.object(
            bt, "record_pulse", samples
        ):
            feed = bt.Feed(Path(d), None, lambda data, *_: received.append(data))
            task = asyncio.create_task(feed._listen())
            try:
                async with asyncio.timeout(3):
                    while bt._graph.await_count < 12:
                        await asyncio.sleep(0.005)
                        if task.done():
                            task.result()
                if private_live:
                    self.assertTrue(received)
                    self.assertEqual(set(received), {first})
                    self.assertNotIn(pulse, opened)
                elif address == "02_AB_CD_EF_00_00":
                    self.assertEqual(opened, [device, pulse])
                    self.assertEqual(set(received), {second})
                    self.assertEqual(feed.status()["capture"], "PulseAudio")
                else:
                    self.assertNotIn(pulse, opened)
                    self.assertFalse(received)
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)

    async def test_nonmatching_phones_are_never_substituted(self):
        await self.exercise("02_AB_CD_EF_00_01")

    async def test_zero_frames_yield_to_matching_source(self):
        await self.exercise("02_AB_CD_EF_00_00")

    async def test_active_private_path_has_no_second_reader(self):
        await self.exercise("02_AB_CD_EF_00_00", True)
