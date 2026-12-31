"""Fake snapshots and bounded HTTP fixtures only. No controller calls."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from aiohttp.test_utils import TestClient, TestServer
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import composer
import wled_inspect as wi


def controller():
    return {
        "info": {"leds": {"count": 180, "pwr": 890, "maxpwr": 1500}, "name": "Test\nLED",
                 "ver": "16.0", "live": True, "lip": "10.1.2.3", "lm": "DDP",
                 "other": "unused"},
        "state": {"on": True, "bri": 128, "lor": 0, "mainseg": 1,
                  "seg": [{"id": n, "start": n*60, "stop": (n+1)*60, "n": f"Zone {n}",
                           "grp": 1, "spc": 0, "on": True} for n in (1, 0, 2)]},
    }


class Snapshot(unittest.TestCase):
    def test_fields(self):
        raw = controller()
        report = wi.snapshot(raw)
        self.assertEqual([row['id'] for row in report["segments"]], [0, 1, 2])
        self.assertTrue(report["segments"][1]["main"])
        self.assertEqual(report["name"], "TestLED")
        self.assertEqual(report["sender"], "10.1.2.3")
        self.assertEqual(report["power_ma"], 890)
        self.assertNotIn("unused", json.dumps(report))
        self.assertFalse(report["reason"])
        self.assertFalse(any(s["problem"] for s in report["segments"]))
        raw["info"]["live"] = False
        self.assertEqual(wi.snapshot(raw)["sender"], "")

    def test_bad_geometry(self):
        for key, value in (("start", -1), ("start", True), ("stop", 182), ("stop", 59),
                           ("id", 2), ("start", "1"), ("stop", 60.2)):
            data = controller()
            data["state"]["seg"][0][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                wi.snapshot(data)
        data = controller()
        data["state"]["seg"] *= 22
        for obj in ([], None, {}, {"state": []}, data):
            with self.assertRaises(ValueError):
                wi.snapshot(obj)

    def test_unsupported(self):
        for key, value in (("grp", 2), ("spc", 1), ("of", -1), ("rev", True),
                           ("mi", True), ("startY", 1), ("stopY", 2), ("tp", True),
                           ("frz", True), ("on", False)):
            data = controller()
            data["state"]["seg"][0][key] = value
            self.assertTrue(wi.snapshot(data)["segments"][1]["problem"], key)
        for key, value in (("lor", 1), ("lor", 2), ("ledmap", 4), ("seg", [])):
            data = controller()
            data["state"][key] = value
            self.assertTrue(wi.snapshot(data)["reason"])
        data = controller()
        data["info"]["leds"]["matrix"] = {"w": 18, "h": 10}
        self.assertIn("Matrix", wi.snapshot(data)["reason"])

    def test_exact_editable_thirds(self):
        layers = [dict(composer.describe()["layer"], pixel_zone=[180, i, i+60],
                       start=i*100//180, end=((i+60)*100+179)//180, kind="bar", trigger="level")
                  for i in (0, 60, 120)]
        recipe = dict(name="Thirds", layout="strip", layers=layers)
        self.assertEqual(composer.validate(json.loads(json.dumps(recipe))), recipe)
        for n, layer in enumerate(layers):
            for scale in (1, 2, 5):
                obj = composer._Layer(layer, 180 * scale, 1, False)
                self.assertEqual(obj.xs, slice(n*60*scale, (n+1)*60*scale))
            frame = composer.render(180, 1, 0, 1/60, {"kick": 1.0},
                                    dict(composition=dict(recipe, layers=[layer]),
                                         palette=np.ones((5, 3))), {})
            self.assertTrue(frame.any())
            self.assertFalse(frame[:n*60].any() or frame[(n+1)*60:].any())
        self.assertEqual(composer._pixel_range(4096, [4096, 4095, 4096]), slice(4095, 4096))
        for invalid in ([180, 0, 0], [180, 60, 120], [180, False, 60], "1",
                        [180, 0, 181], [180, -1, 60], [4097, 0, 1], [180, 0]):
            altered = deepcopy(recipe)
            altered["layers"][0]["pixel_zone"] = invalid
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                composer.validate(altered)


class InspectorHTTP(unittest.IsolatedAsyncioTestCase):
    async def test_studio_read_only_route(self):
        from app import SpinFX, application

        with TemporaryDirectory() as temp, patch.object(wi, "_read", return_value=controller()) as read:
            studio = SpinFX(Path(temp))
            original = deepcopy(studio.cfg)
            async with TestClient(TestServer(application(studio))) as client:
                path = "/api/wled-inspect"
                payload = dict(host="192.168.1.123")
                self.assertEqual((await client.post(path, data="{}")).status, 415)
                self.assertEqual((await client.post(path, json=payload,
                                headers={"Sec-Fetch-Site": "cross-site"})).status, 403)
                self.assertEqual((await client.post(path, json={"host": "127.0.0.1"})).status, 400)
                read.assert_not_awaited()
                response = await client.post(path, json=payload)
                self.assertEqual(response.status, 200)
                self.assertEqual(response.headers["Cache-Control"], "no-store")
                self.assertEqual(len((await response.json())["segments"]), 3)
                read.assert_awaited_once_with(payload["host"])
                self.assertEqual(studio.cfg, original)

    async def test_single_local_address(self):
        async def call(payload):
            return await wi.inspect_controller(SimpleNamespace(json=AsyncMock(return_value=payload)))
        with patch.object(wi, "_read", return_value=controller()) as read:
            for host in ("127.0.0.1", "192.168.1.255", "example.com", "::1", None, 1,
                         "8.8.8.8", "169.254.1.2", "192.168.1.2/url", "192.168.1.2:80"):
                with self.subTest(host=host), self.assertRaises(ValueError):
                    await call({"host": host})
            with self.assertRaises(ValueError):
                await call({"host": "10.1.2.3", "query": "/json/cfg"})
            read.assert_not_awaited()
            result = await call({"host": "192.168.1.123"})
            read.assert_awaited_once_with("192.168.1.123")
            self.assertEqual(json.loads(result.body)["pixels"], 180)

    async def test_bounded_get_only(self):
        async def read(status, content):
            async def chunks(size):
                for offset in range(0, len(content), size):
                    yield content[offset:offset+size]

            session = MagicMock()
            response = session.get.return_value.__aenter__.return_value
            response.status = status
            response.content = SimpleNamespace(iter_chunked=chunks)
            with patch.object(wi, "ClientSession") as factory:
                factory.return_value.__aenter__.return_value = session
                result = await wi._read("192.168.1.123")
                self.assertFalse(factory.call_args.kwargs["trust_env"])
                self.assertFalse(session.get.call_args.kwargs["allow_redirects"])
                self.assertEqual(session.get.call_args.args, ("http://192.168.1.123/json/si",))
                self.assertEqual(session.get.call_count, 1)
                return result
        self.assertEqual(await read(200, json.dumps(controller()).encode()), controller())
        for status, data in ((302, b'{}'), (200, b'[]' + b' '*wi.MAX_BYTES), (200, b'not-json')):
            with self.assertRaises(ValueError):
                await read(status, data)


if __name__ == "__main__":
    unittest.main()
