"""Drive a 180-pixel DDP loopback from synthetic Bluetooth capture with no MA.

Only the Bluetooth device, audio graph and discovery are substituted. Exercise
the real feed, controller switch, analyser, renderer, monitor and packet output.
"""

import asyncio
from contextlib import ExitStack
import json
from pathlib import Path
import tempfile
import time
from unittest.mock import patch

import numpy as np
from aiohttp.test_utils import TestClient, TestServer
from closed_studio import SpinFX, application, validate_config, Sink, until
from clock_probe import clock_probe
import bt_feed
import bt_pair


async def signal(node):
    rng = np.random.default_rng(42)
    start = time.monotonic()
    i = 0
    while True:
        level = 1000 + 16000 * np.exp(-0.16 * (i % 29))
        yield rng.uniform(-level, level, 1920).astype("<i2").tobytes()
        i += 1
        await asyncio.sleep(max(0, start + i * 0.02 - time.monotonic()))


async def run(root):
    async with clock_probe() as report:
        await _run(root, report)


async def _run(root, report):
    loop = asyncio.get_running_loop()
    with ExitStack() as stack:
        radio = stack.enter_context(
            patch.object(bt_pair, "Pairing", autospec=True)
        ).return_value
        radio.status.return_value = dict(alias="Test", remaining=0)
        service = stack.enter_context(
            patch.object(bt_feed, "AudioStack", autospec=True)
        ).return_value
        service.exited = asyncio.Event()
        node = bt_feed.Source("bluez_input.test", "Test", "11:22:33:44:55:66", "SBC")
        stack.enter_context(patch.object(bt_feed, "_graph", return_value=[node]))
        stack.enter_context(patch.object(bt_feed, "_pipe_pcm", signal))
        stack.enter_context(
            patch.object(bt_feed.shutil, "which", return_value="available")
        )
        stack.enter_context(
            patch.object(bt_feed, "_discover", side_effect=LookupError("No server"))
        )
        studio = SpinFX(root)
        studio.cfg["audio"].update(sendspin=False, toothspin=False)
        output = studio.cfg["outputs"][0]
        output.update(
            host="127.0.0.9",
            pixels=180,
            enabled=True,
            effect="energy",
            fps=60,
            brightness=0.35,
            flip=True,
        )
        validate_config(studio.cfg)
        await studio.audio.reconfigure(studio.audio_settings(studio.cfg))
        receiver, sink = await loop.create_datagram_endpoint(
            Sink, local_addr=(output["host"], 4048)
        )
        try:
            await studio.start()
            async with TestClient(TestServer(application(studio))) as ui:
                ws = await ui.ws_connect("/api/monitor")
                await ws.send_json(dict(output=output, demo=False, preview_id=9))
                await ws.receive_json(timeout=3)
                await studio.bluetooth.command({"action": "on"})
                await until(lambda: len(sink.frames) > 12)
                await asyncio.sleep(6)
                await ws.close()
                await until(lambda: not studio.clients)
                cutoff = time.monotonic()
                await asyncio.sleep(32)
                running = not studio.clients and studio.engine.worker.is_alive()
                source = studio.audio.status()["source"]
                await studio.bluetooth.command({"action": "off"})
                disabled = not studio.bluetooth.status()["enabled"]
                active = [t for t, d in sink.frames if t < cutoff]
                frames = [(t, d) for t, d in sink.frames if t >= cutoff]
                arrivals = [t for t, _ in frames]
                gaps = np.diff(arrivals)
                distinct = len(set(d[10:] for _, d in frames))
                observer = await report(arrivals)
                print(
                    json.dumps(
                        dict(
                            frames=len(frames),
                            distinct=distinct,
                            before_fps=round(1 / np.mean(np.diff(active)), 2),
                            after_fps=round(1 / np.mean(gaps), 2) if gaps.size else None,
                            p95_gap_ms=round(1000 * np.percentile(gaps, 95), 2) if gaps.size else None,
                            max_gap_ms=round(1000 * max(gaps), 2) if gaps.size else None,
                            observer=observer,
                        )
                    ), flush=True
                )
                assert running and source == "bluetooth"
                radio.open.assert_not_awaited()
                assert disabled
                assert all(len(data) == 550 and data[0] & 1 for _, data in frames)
                assert len(frames) > 1440, f"Received {len(frames)} frames after closing Studio"
                assert distinct > 120, f"Received {distinct} distinct frames after closing Studio"
        finally:
            await studio.close()
            receiver.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        asyncio.run(run(Path(folder)))
