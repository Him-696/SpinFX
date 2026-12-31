"""Offline WLED Audio Sync v2 byte layout, pacing, and runtime ownership."""
from copy import deepcopy
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))

import app
import engine
import native_sync as sync

# RFC 5737 TEST-NET-1. Do not publish or contact any real controller.
IP = "192.0.2.1"
TEST_HOSTS = {IP, "192.0.2.2", "192.0.2.3"}
original_local = engine.local


def allow_fixture(addr):
    # Test-only substitute for the LAN allow-list, leaving all other validation intact.
    return addr if addr in TEST_HOSTS else original_local(addr)


def use_test_net(case):
    for mod in (app, engine):
        check = patch.object(mod, "local", allow_fixture)
        check.start()
        case.addCleanup(check.stop)

NATIVE = dict(engine.DEFAULT, native=True, host=IP)


class Recorder:
    """No network traffic, including during HTTP tests."""
    def __init__(self):
        self.received = []
        self.busy = False

    def sendto(self, data, address):
        if self.busy:
            raise BlockingIOError("Busy")
        self.received.append((data, address))
        return len(data)


def loud(**overrides):
    return dict(dict(level=.5, spectrum=np.eye(16)[3], pitch=230., onset=False),
                **overrides)


class Packets(unittest.TestCase):
    def setUp(self):
        use_test_net(self)
        self.output = engine.Output(NATIVE)
        self.sender = self.output.audio_sync
        self.sock = Recorder()

    def play(self, t=1., **overrides):
        self.output.tick(self.sock, loud(**overrides), t, False)

    def test_signature_and_padded_fields_against_wled_v16(self):
        self.play()
        self.assertFalse(self.sock.received)
        self.sender.start(IP)
        self.play(onset=True)
        [(p, addr)] = self.sock.received
        self.assertEqual(addr, (IP,11988))
        self.assertEqual(len(p), 44)
        self.assertEqual(p[:8], b"00002\0\0\0")
        self.assertEqual(struct.unpack_from("<f",p,8)[0], 127.5)
        self.assertAlmostEqual(struct.unpack_from("<f",p,12)[0], 86.7, places=4)
        self.assertEqual(p[16:18], bytes((1,0)))
        self.assertGreater(max(p[18:34]), 200)
        self.assertEqual(p[34:36], bytes(2))
        self.assertEqual(struct.unpack_from("<ff",p,36),(4096.,230.))
        self.assertEqual(self.output.status(1.)["sent_frames"],0)
        self.assertEqual(self.sender.status()["source"], "Local")

    def test_server_spectrum_loudness_and_unique_peak(self):
        self.sender.start(IP)
        music = dict(source=dict(spectrum="Sendspin",loudness="Sendspin",transient="Sendspin"),
                     spectrum=list(np.eye(16)[-1]),loudness=.25,
                     transient=.76,counts={"transient":6})
        self.play(music=music)
        self.play(1.05,music=music)
        first, second = (p for p,_ in self.sock.received)
        self.assertEqual(first[33], 255)
        self.assertEqual(first[18:31], bytes(13))
        self.assertEqual(struct.unpack_from("<f",first,8)[0], 63.75)
        self.assertEqual((first[16],second[16]), (1,0))
        self.assertEqual(self.sender.status()["source"], "Sendspin")
        for i,invalid in enumerate(([.1]*15, [np.nan]*16, "oops", None)):
            self.play(2+i, music=dict(music,spectrum=invalid))
            self.assertEqual(self.sender.status()["source"], "Local")
            self.assertEqual(self.sock.received[-1][0][33],0)
        self.play(7, music=dict(music,source=dict(spectrum="Local")))
        self.assertEqual(self.sender.status()["source"], "Local")

    def test_no_repeat_bursts_cued_onset_and_stale_attack(self):
        self.sender.start(IP)
        self.play()
        self.play(1.008,onset=True)
        self.play(1.020)
        self.play(1.034)
        self.play(1.039,onset=True)
        self.play(1.439)
        self.play(1.44)
        self.assertEqual([p[16] for p,_ in self.sock.received],[0,1,0])
        self.sender.stop()
        self.play(3)
        self.assertEqual(len(self.sock.received),3)
        self.assertFalse(self.sender.status()["active"])

    def test_silence_and_stalled_analysis(self):
        self.sender.start(IP)
        self.play(level=0)
        self.assertEqual(self.sender.status()["state"],"Waiting for sound")
        self.assertFalse(self.sock.received)
        self.play(2)
        for i in range(3,10):
            self.play(i,attack_at=2)
        self.assertEqual(len(self.sock.received),4)
        for p,_ in self.sock.received[1:]:
            self.assertEqual(p[8:40],bytes(32))
        self.assertEqual(self.sender.status()["state"],"Waiting for sound")
        self.play(11)
        self.assertEqual(self.sender.status()["state"],"Sending")

    def test_congestion_is_local_and_retries_have_a_bound(self):
        self.sender.start(IP)
        self.sock.busy=True
        self.play(onset=True)
        self.assertIn("Busy",self.sender.status()["error"])
        self.assertEqual(self.sender.status()["state"], "Error")
        self.sock.busy=False
        self.play(1.04)
        self.assertFalse(self.sock.received)
        self.play(1.11)
        self.assertEqual(self.sock.received[0][0][16],0)
        self.assertEqual(self.sender.status()["errors"],1)
        self.assertEqual(self.sender.status()["state"],"Sending")
        self.assertFalse(self.sender.status()["error"])


class Controls(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        use_test_net(self)
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.studio=app.SpinFX(Path(folder.name))
        self.studio.cfg["audio"]["sendspin"]=False
        self.studio.cfg["outputs"]=[deepcopy(NATIVE),
            dict(deepcopy(engine.DEFAULT),id="direct",host="192.0.2.2"),
            dict(deepcopy(NATIVE),id="blank",host=""),
            dict(deepcopy(NATIVE),id="local",host="127.0.0.1"),
            dict(deepcopy(engine.DEFAULT),id="other",host="192.0.2.3",protocol="govee")]
        self.studio.engine.update(self.studio.cfg["outputs"])
        self.http=TestClient(TestServer(app.application(self.studio)))
        await self.http.start_server()
        self.addAsyncCleanup(self.http.close)
        self.url="/api/outputs/{}/audio-sync"
        self.start=dict(active=True,revision=0)

    async def put(self, body, code=200, key="main"):
        response=await self.http.put(self.url.format(key),json=body)
        self.assertEqual(response.status,code,await response.text())
        if code==200:
            return await response.json()

    async def test_request_shape_stale_and_unsaved_hosts(self):
        for body in ([],{},dict(active=True),dict(self.start,host=IP),
                     dict(self.start,port=11988),dict(self.start,active=1),
                     dict(self.start,revision=False)):
            await self.put(body,400)
        await self.put(dict(self.start,revision=4),409)
        await self.put(self.start,404,"missing")
        for key in ("direct","blank","local","other"):
            await self.put(self.start,400,key)
        self.assertFalse(any(row["audio_sync"]["active"] for row in self.studio.live_outputs()))
        self.assertFalse(self.studio.path.exists())

    async def test_opt_in_never_saved_and_stop_even_with_a_stale_tab(self):
        before=deepcopy(self.studio.cfg)
        self.assertTrue((await self.put(self.start))["active"])
        self.assertEqual(self.studio.cfg,before)
        self.assertFalse(self.studio.path.exists())
        status=await (await self.http.get("/api/timing")).json()
        self.assertTrue(status["outputs"][0]["audio_sync"]["active"])
        self.assertFalse(status["outputs"][1]["audio_sync"]["active"])
        original=self.studio.engine.rooms["main"]
        before["outputs"][0]["speed"] = .7
        await self.studio.commit(before)
        self.assertTrue(self.studio.engine.rooms["main"].audio_sync.status()["active"])
        fresh=app.SpinFX(self.studio.path.parent)
        fresh.engine.update(fresh.cfg["outputs"])
        self.assertFalse(fresh.engine.rooms["main"].audio_sync.status()["active"])
        self.assertFalse((await self.put(dict(active=False,revision=0)))["active"])
        self.assertFalse(original.audio_sync.status()["active"])

    async def test_remove_or_release_disarms_outstanding_ticks(self):
        for release in (True,False):
            await self.put(dict(active=True,revision=self.studio.cfg["revision"]))
            old=self.studio.engine.rooms["main"]
            cfg=deepcopy(self.studio.cfg)
            if release:
                cfg["outputs"][0]["native"]=False
            else:
                del cfg["outputs"][0]
            await self.studio.commit(cfg)
            sock=Recorder()
            old.tick(sock,loud(),2.,False)
            self.assertEqual(sock.received,[])
            if release:
                cfg=deepcopy(self.studio.cfg)
                cfg["outputs"][0]["native"]=True
                await self.studio.commit(cfg)
                self.assertFalse(self.studio.engine.rooms["main"].audio_sync.status()["active"])


if __name__ == "__main__":
    unittest.main()
