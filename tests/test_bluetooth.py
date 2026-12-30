"""SpinFX audio routing and migration without any physical Bluetooth hardware."""

import copy, json, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from aiohttp.test_utils import TestClient, TestServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from app import SpinFX, application, validate_config, PRESET_KEYS
from engine import BASE
from receivers import TOOTHSPIN_NAME


class Routes(unittest.IsolatedAsyncioTestCase):
    def test_upgrade_080_on_disk(self):
        project = copy.deepcopy(BASE)
        a = project["audio"]
        del a["toothspin"], a["toothspin_offset_ms"]
        a.update(name="LED Studio", offset_ms=-25)
        o = project["outputs"][0]
        o.update(host="192.168.1.24", pixels=180, flip=True, brightness=0.35)
        project["presets"]["Energy"] = {k: o[k] for k in PRESET_KEYS}
        with tempfile.TemporaryDirectory() as d:
            file = Path(d, "studio.json")
            file.write_text(json.dumps(project))
            studio = SpinFX(Path(d))
            self.assertEqual(json.loads(file.read_text()), project)
            self.assertEqual(
                studio.cfg,
                dict(project, audio=dict(a, toothspin=False, toothspin_offset_ms=0)),
            )
            self.assertFalse(studio.audio.status()["toothspin"]["enabled"])
            self.assertEqual(studio.audio.main.directory.name, "main")

    def test_bad_routes(self):
        for options in [
            dict(toothspin=1),
            dict(toothspin="true"),
            dict(toothspin_offset_ms=True),
            dict(toothspin_offset_ms=3001),
            dict(toothspin_offset_ms=-3001),
            dict(toothspin_offset_ms=0.5),
            dict(toothspin=True, name=TOOTHSPIN_NAME.upper()),
        ]:
            with self.subTest(options=options), self.assertRaises(ValueError):
                validate_config(dict(BASE, audio=dict(BASE["audio"], **options)))

    async def test_save_dedicated_receiver(self):
        with tempfile.TemporaryDirectory() as directory, patch(
            "audio_input.AudioInput._connect"
        ):
            studio = SpinFX(Path(directory))
            studio.cfg["audio"].update(sendspin=False)
            studio.audio = studio.receiver(studio.cfg)
            await studio.start()
            try:
                primary = studio.audio.main
                async with TestClient(TestServer(application(studio))) as c:
                    state = await (await c.get("/api/state")).json()
                    self.assertFalse(state["studio_ingress"])
                    before = state["config"]
                    cfg = copy.deepcopy(before)
                    cfg["audio"].update(toothspin=True, toothspin_offset_ms=-60)
                    saved = await c.post("/api/save", json=cfg)
                    self.assertEqual(saved.status, 200)
                    after = await saved.json()
                    self.assertEqual(
                        (await c.post("/api/save", json=before)).status, 409
                    )
                    self.assertIs(primary, studio.audio.main)
                    self.assertEqual(SpinFX(Path(directory)).cfg, after)
                    self.assertEqual(before["outputs"], after["outputs"])
                    self.assertFalse(after["audio"]["sendspin"])
                    ws = await c.ws_connect("/api/monitor")
                    await ws.send_json(dict(output=after["outputs"][0], demo=True))
                    frame = await ws.receive_json(timeout=3)
                    self.assertEqual(frame["audio"]["source"], "idle")
                    self.assertTrue(frame["audio"]["toothspin"]["enabled"])
                    self.assertEqual(frame["audio"]["toothspin"]["offset_ms"], -60)
                    self.assertFalse(frame["audio"]["connected"])
                    self.assertIsNone(frame["tx"])
                    await ws.close()
                    after["audio"]["toothspin"] = False
                    self.assertEqual(
                        (await c.post("/api/save", json=after)).status, 200
                    )
                    self.assertIs(primary, studio.audio.main)
                    self.assertFalse(studio.audio.status()["toothspin"]["enabled"])
            finally:
                await studio.close()

    async def test_pairing_is_not_available_on_local_player_listener(self):
        with tempfile.TemporaryDirectory() as directory:
            studio = SpinFX(Path(directory))
            studio.ingress = True
            for protected in (True, False):
                async with TestClient(
                    TestServer(application(studio, protected))
                ) as client:
                    self.assertEqual((await client.get("/api/bluetooth")).status, 403)
                    req = await client.post("/api/bluetooth", json=dict(action="on"))
                    self.assertEqual(req.status, 403)
            self.assertFalse(studio.bluetooth.status()["enabled"])
            self.assertFalse(list(Path(directory).iterdir()))

    async def test_ingress_bluetooth_states_are_separate_from_effects(self):
        from aiohttp.test_utils import make_mocked_request
        from unittest.mock import AsyncMock

        with tempfile.TemporaryDirectory() as directory:
            studio = SpinFX(Path(directory))
            studio.ingress = True
            app = application(studio, True)

            async def request(method, data=None):
                r = make_mocked_request(method, "/api/bluetooth", app=app)
                r = r.clone(remote="172.30.32.2")
                if data is not None:
                    r.json = AsyncMock(return_value=data)
                return await studio.bluetooth_control(r)

            self.assertFalse(json.loads((await request("GET")).body)["enabled"])
            with self.assertRaises(ValueError):
                await request("POST", {"action": "pair"})
            result = json.loads((await request("POST", {"action": "off"})).body)
            self.assertFalse(result["enabled"])
            self.assertNotIn("pin", studio.audio.status())
            self.assertFalse(studio.path.exists())
