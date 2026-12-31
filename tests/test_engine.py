"""SpinFX release regressions. Loopback endpoints only."""

import asyncio
import base64
import copy
import socket
import struct
import sys
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np
from aiohttp.test_utils import TestClient, TestServer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "spinfx"))
from legacy_spinfx_client import SpinFXClient
from app import SpinFX, application, validate_config
from dsp import reference, Analyser
from engine import BASE, DEFAULT, EFFECTS, Look, Output, packets


class TestRender(unittest.TestCase):
    def test_effect_categories_and_preset_compatibility(self):
        from collections import Counter
        from app import PRESET_KEYS

        self.assertEqual(
            Counter(e["category"] for e in EFFECTS),
            {"Originals": 85, "WLED": 11, "Studio": 4},
        )
        studio = {e["id"]: e["name"] for e in EFFECTS if e["category"] == "Studio"}
        cfg = copy.deepcopy(BASE)
        for key, name in (
            ("energy", "Energy"),
            ("spectrum", "Spectrum"),
            ("equalizer2d", "Equalizer"),
            ("wavelength", "Wavelength"),
        ):
            self.assertEqual(studio[key], name)
            cfg["presets"][name] = {
                **{k: DEFAULT[k] for k in PRESET_KEYS},
                "effect": key,
            }
        validate_config(cfg)

    def test_library(self):
        self.assertEqual(len(EFFECTS), 100)
        for rows, mode in ((1, "rgb"), (9, "rgbw"), (1, "white")):
            hashes = set()
            for e in EFFECTS:
                with self.subTest(e=e["name"], mode=mode):
                    look = Look(
                        dict(DEFAULT, effect=e["id"], mode=mode, pixels=144, rows=rows)
                    )
                    frames = np.stack(
                        [
                            look.render(reference(i / 30, 1 / 30), 1 / 30)
                            for i in range(45)
                        ]
                    )
                    self.assertEqual(
                        frames.shape, (45, 144, 4 if mode == "rgbw" else 3)
                    )
                    self.assertGreater(int(frames.max()), 2)
                    self.assertLessEqual(int(frames.max()), 90)
                    if mode == "white":
                        self.assertTrue(
                            np.array_equal(frames[:, :, 0], frames[:, :, 2])
                        )
                    self.assertTrue(np.any(frames[1:] != frames[:-1]))
                    h = hash(frames.tobytes())
                    self.assertNotIn(h, hashes)
                    hashes.add(h)

    def test_empty_input(self):
        a = Analyser()
        for r in (44100, 48000, 96000, 22050):
            a.accept(np.zeros(480), r)
            x = a.read(time.monotonic(), 0.015)
            self.assertFalse(x["onset"])
            self.assertEqual(x["level"], 0)
            self.assertTrue(np.isfinite(x["spectrum"]).all())

    def test_packet_layout(self):
        for channels in (3, 4):
            for n in (1, 360, 480, 481, 987, 4096):
                frame = np.arange(n * channels, dtype=np.uint8).reshape(n, channels)
                pieces = list(packets(frame, 15))
                joined = b""
                for i, packet in enumerate(pieces):
                    flags, seq, mode, dest, offset, size = struct.unpack(
                        "!BBBBIH", packet[:10]
                    )
                    self.assertEqual(
                        (seq, mode, dest, offset, size),
                        (
                            (14 + i) % 15 + 1,
                            11 if channels == 3 else 27,
                            1,
                            len(joined),
                            len(packet) - 10,
                        ),
                    )
                    self.assertEqual(flags, 65 if i == len(pieces) - 1 else 64)
                    self.assertLessEqual(size, 1440)
                    joined += packet[10:]
                self.assertEqual(joined, frame.tobytes())

    def test_short_attack(self):
        o = Output(
            dict(
                DEFAULT, enabled=True, host="127.0.0.1", effect="line_flipboard", fps=15
            )
        )

        class Recorder:
            def sendto(self, part, addr):
                pass

        for t in range(32):
            a = reference(t / 100, 0.01)
            a["onset"] = t in (1, 25)
            o.tick(Recorder(), a, 100 + t / 100, False)
        self.assertEqual(o.look.state["_line"]["hits"], 2)
        self.assertFalse(o.err)

    def test_invalid_output(self):
        for patch in [
            dict(host="https://invalid"),
            dict(host="8.8.8.8"),
            dict(rows=71),
            dict(fps=999),
            dict(brightness=float("nan")),
            dict(enabled=True),
        ]:
            with self.assertRaises(ValueError):
                validate_config(dict(BASE, outputs=[dict(DEFAULT, **patch)]))


class TestApp(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.service = SpinFX(self.root)
        self.service.cfg["audio"]["sendspin"] = False
        self.service.audio = self.service.receiver(self.service.cfg)
        await self.service.start()
        self.client = TestClient(TestServer(application(self.service)))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)
        self.addAsyncCleanup(self.service.close)
        self.addCleanup(self.temp.cleanup)

    async def test_ingress_boundary(self):
        async with TestClient(TestServer(application(self.service, True))) as ingress:
            self.assertEqual((await ingress.get("/")).status, 403)
        self.assertEqual((await self.client.get("/")).status, 200)
        self.assertEqual((await self.client.get("/api/info")).status, 200)
        bad = await self.client.get(
            "/api/state", headers={"Origin": "https://example.org"}
        )
        self.assertEqual(bad.status, 403)

    async def test_settings_and_integration(self):
        m = await (await self.client.get("/api/state")).json()
        new = m["config"]
        old = copy.deepcopy(new)
        new["outputs"][0].update(host="127.0.0.1", effect="energy")
        self.assertEqual((await self.client.post("/api/save", json=new)).status, 200)
        self.assertEqual((await self.client.post("/api/save", json=old)).status, 409)
        ha = SpinFXClient(self.client.session, str(self.client.make_url("/")))
        self.assertEqual(await ha.identify(), "1.5.0-beta.5")
        snap = await ha.snapshot()
        self.assertEqual(snap.outputs["main"].effect, "Energy")
        self.assertFalse(snap.outputs["main"].enabled)
        await ha.set_enabled("main", True)
        self.assertTrue((await ha.snapshot()).outputs["main"].enabled)
        await ha.set_enabled("main", False)
        self.assertFalse(SpinFX(self.root).cfg["outputs"][0]["enabled"])

    async def test_monitor_never_plays_reference(self):
        s = self.service
        d = copy.deepcopy(s.cfg)
        d["outputs"][0].update(enabled=True, host="127.0.0.1")
        await s.commit(d)
        ws = await self.client.ws_connect("/api/monitor")
        await ws.send_json(dict(output=DEFAULT, demo=True))
        frame = await ws.receive_json(timeout=2)
        self.assertEqual(base64.b64decode(frame["pixels"]), bytes(720))
        self.assertFalse(any(frame["bands"]))
        self.assertEqual(frame["outputs"][0]["frames"], 0)
        self.assertIsNone(frame["tx"])
        self.assertEqual(s.cfg["outputs"][0]["effect"], "spectrum")
        await ws.close()

    async def test_browser_bands_to_ddp_and_release(self):
        s = self.service
        d = copy.deepcopy(s.cfg)
        d["outputs"][0].update(
            enabled=True, pixels=612, host="127.0.0.1", effect="spectrum", mode="rgbw"
        )
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as rx:
            rx.bind(("127.0.0.1", 4048))
            rx.setblocking(False)
            await s.commit(d)
            ws = await self.client.ws_connect("/api/monitor")
            await ws.send_json(dict(output=DEFAULT, demo=False))
            await ws.send_json(dict(bins=[0.6] * 16))
            async with asyncio.timeout(2):
                data = [
                    await asyncio.get_running_loop().sock_recv(rx, 2048)
                    for _ in range(2)
                ]
            self.assertEqual([q[0] for q in data], [64, 65])
            self.assertEqual([q[2] for q in data], [27, 27])
            self.assertEqual(sum(len(q) - 10 for q in data), 612 * 4)
            self.assertGreater(max(data[0][10:]), 5)
            await ws.close()
            await asyncio.sleep(1.9)
            status = s.engine.status()[0]
            self.assertEqual(status["frames_per_second"], 0)
            self.assertFalse(status["error"])


if __name__ == "__main__":
    unittest.main()
