"""Measure 180-pixel DDP output after closing the last Studio monitor.
Uses only a localhost Sendspin server, a temporary player and calibration noise.
Run separately with UDP 4048 free on 127.0.0.9.
"""

import os, asyncio, json, sys, tempfile, time
from pathlib import Path
import numpy as np
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from aiosendspin.noise import Identity, InMemoryServerPairingStore
from aiosendspin.server import AudioFormat, SendspinServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from app import SpinFX, application, validate_config


class Sink(asyncio.DatagramProtocol):
    def __init__(self):
        self.frames = []

    def datagram_received(self, data, addr):
        self.frames.append((time.monotonic(), data))


async def until(f):
    async with asyncio.timeout(9):
        while not f():
            await asyncio.sleep(0.02)


async def run(root):
    loop = asyncio.get_running_loop()
    server = SendspinServer(
        loop, Identity.generate(), "Test", pairing_store=InMemoryServerPairingStore()
    )
    backend = web.Application()
    backend.router.add_get(server.API_PATH, server.on_client_connect)
    async with TestServer(backend, host="127.0.0.1") as http:
        studio = SpinFX(root)
        studio.cfg["audio"].update(
            sendspin=False,
            toothspin=True,
            server_url=f"ws://127.0.0.1:{http.port}/sendspin",
        )
        output = studio.cfg["outputs"][0]
        output.update(
            host="127.0.0.9",
            pixels=180,
            enabled=True,
            effect=os.environ.get("SPINFX_TEST_EFFECT", "energy"),
            mode=os.environ.get("SPINFX_TEST_MODE", "rgb"),
            fps=60,
            brightness=0.35,
            flip=True,
        )
        validate_config(studio.cfg)
        studio.audio = studio.receiver(studio.cfg)
        receiver, sink = await loop.create_datagram_endpoint(
            Sink, local_addr=(output["host"], 4048)
        )
        try:
            await studio.start()
            async with TestClient(TestServer(application(studio))) as ui:
                ws = await ui.ws_connect("/api/monitor")
                await ws.send_json(dict(output=output, demo=False, preview_id=99))
                await ws.receive_json(timeout=3)
                status = lambda: studio.audio.status()["toothspin"]
                await until(lambda: status()["connected"])
                peer = status()["player_id"]
                await server.approve_unpaired(peer)
                await until(lambda: status()["synced"])
                group = server.get_client(peer).group
                push = group.start_stream()
                rng = np.random.default_rng(1634)
                start = time.monotonic()
                for i in range(425):
                    if i == 105:
                        await ws.close()
                        await until(lambda: not studio.clients)
                        cutoff = time.monotonic()
                        assert len(sink.frames) > 10
                    level = 1000 + 18000 * np.exp(-0.6 * (i % 6))
                    data = rng.uniform(-level, level, 4800).astype("<i2").tobytes()
                    push.prepare_audio(data, AudioFormat(48000, 16, 1))
                    await push.commit_audio()
                    await asyncio.sleep(
                        max(0, start + (i + 1) * 0.1 - time.monotonic())
                    )
                assert not studio.clients and studio.engine.worker.is_alive()
                open_times = [t for t, d in sink.frames if t < cutoff]
                frames = [(t, d) for t, d in sink.frames if t >= cutoff]
                gaps = np.diff([t for t, _ in frames])
                print(
                    json.dumps(
                        dict(
                            closed_seconds=round(time.monotonic() - cutoff, 2),
                            frames=len(frames),
                            distinct_pixels=len(set(data[10:] for _, data in frames)),
                            open_fps=round(1 / np.mean(np.diff(open_times)), 2),
                            p95_closed_gap_ms=round(1000 * np.percentile(gaps, 95), 2),
                            received_fps=round(1 / np.mean(gaps), 2),
                            longest_gap_ms=round(1000 * max(gaps), 2),
                            output=studio.engine.status()[0],
                            decode_errors=status()["decode_errors"],
                        )
                    )
                )
                expected = 10 + 180 * (4 if output["mode"] == "rgbw" else 3)
                assert all(len(data) == expected and data[0] & 1 for _, data in frames)
                assert (
                    len(frames) > 1440
                    and len(set(data[10:] for _, data in frames)) > 120
                )
                assert (
                    status()["decode_errors"] == 0
                    and studio.audio.status()["source"] == "toothspin"
                )
                group.stop_stream()
        finally:
            await studio.close()
            await server.close()
            receiver.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        asyncio.run(run(Path(folder)))
