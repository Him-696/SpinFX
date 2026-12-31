"""Additional Keyhole simulation. Run separately from receiver_check.py.

An in-memory Sendspin server and a DDP sink share this process. A second
interpreter runs the real SpinFX player and renderer with a disposable project.
Only loopback sockets and synthetic samples are used. The independent clock
process reports overlapping delays without adjusting either timing limit.
"""

import asyncio
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import monotonic

import numpy as np
from aiohttp import web
from aiohttp.test_utils import TestServer
from aiosendspin.models import AudioCodec
from aiosendspin.noise import Identity, InMemoryServerPairingStore
from aiosendspin.server import AudioFormat, SendspinServer
from aiosendspin.server.roles.metadata import Metadata

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from app import BASE, SpinFX, VERSION, validate_config
from clock_probe import clock_probe
from send_health import all_red
from track_gap import Sink, until

DDP_HOST = "127.0.0.72"
TITLE = "Metadata alone"


def emit(phase, **fields):
    print(json.dumps(dict(phase=phase, **fields)), flush=True)


async def player(folder, port):
    cfg = deepcopy(BASE)
    cfg["audio"].update(
        sendspin=True, visualizer=True, toothspin=False, microphone=False,
        udp=False, server_url=f"ws://127.0.0.1:{port}/sendspin",
    )
    output = cfg["outputs"][0]
    output.update(host=DDP_HOST, effect="mix_keyhole", mode="rgbw",
                  pixels=180, fps=60, brightness=0.79, enabled=True)
    output["device"].update(hold_ms=10000, watch_latency=False)
    (folder / "studio.json").write_text(json.dumps(validate_config(cfg)))
    studio = SpinFX(folder)
    status = studio.audio.status
    sent = []
    try:
        await studio.start()
        health = studio.engine.rooms[output["id"]].health
        original = health.sent

        def observe(when, image, same, *parts):
            sent.append(when)
            original(when, image, same, *parts)

        health.sent = observe
        await until(lambda: status()["connected"])
        emit("ready", player_id=status()["player_id"])
        await until(lambda: status()["synced"])
        emit("synced")
        await until(lambda: status()["title"] == TITLE)
        await asyncio.sleep(1)
        emit("metadata", blocks=status()["blocks"])
        # Wait for the genuine final stop, including the analyser tail. A
        # premature handback is counted even if audio restarts successfully.
        async with asyncio.timeout(70):
            while status()["stream_ends"] < 3 or not health.releases:
                await asyncio.sleep(0.05)
        state = status()
        keys = ("synced", "codec", "sample_rate", "blocks", "drops", "late_drops",
                "queue_drops", "stream_starts", "stream_ends", "stream_timing",
                "disconnects", "decode_errors", "peak_playout_late_ms")
        emit("result", audio={k: state[k] for k in keys}, sent=sent,
             release_at=health.release_at, releases=health.releases,
             send_errors=health.errors, red_frames=health.red, stalls=health.stalls)
    finally:
        await studio.close()


async def receive(child, phase, timeout=20):
    line = await asyncio.wait_for(child.stdout.readline(), timeout)
    if not line:
        raise RuntimeError(f"SpinFX exited before reporting {phase}")
    message = json.loads(line)
    if message.pop("phase") != phase:
        raise RuntimeError(f"Expected SpinFX to report {phase}")
    return message


async def play(server, child, sink):
    peer = (await receive(child, "ready"))["player_id"]
    await server.approve_unpaired(peer)
    await receive(child, "synced")
    client = server.get_client(peer)
    group = client.group
    fmt = AudioFormat(44100, 16, 1)
    assert client.roles_by_family("player")[0].set_preferred_format(fmt, AudioCodec.FLAC)
    meta = group.group_role("metadata")
    meta.set_metadata(Metadata(title=TITLE, artist="Local test"))
    assert not (await receive(child, "metadata"))["blocks"]
    assert not any(any(d[10:]) for _, d in sink.frames)
    rng = np.random.default_rng(4381)
    intervals = []

    async def feed(name, count, sounding):
        start = monotonic()
        for i in range(count):
            gain = 2400 + 9500 * np.exp(-0.6 * (i % 7)) if sounding else 0
            data = rng.uniform(-gain, gain, 4410).astype("<i2")
            stream.prepare_audio(data.tobytes(), fmt)
            await stream.commit_audio()
            await asyncio.sleep(max(0, start + (i + 1) * 0.1 - monotonic()))
        intervals.append((name, start, monotonic(), sounding))

    for index, pause in enumerate((2.8, 6.6, 0)):
        stream = group.start_stream()
        meta.set_metadata(Metadata(title=f"Noise {index}", artist="Local test"))
        await feed(f"stream {index + 1}", 50, True)
        if index == 1:
            await feed("silent samples", 32, False)
            await feed("resume", 38, True)
        group.stop_stream()
        if pause:
            start = monotonic()
            await asyncio.sleep(pause)
            intervals.append((f"{pause}s input pause", start, monotonic(), False))
    end = monotonic()
    await asyncio.sleep(0.3)
    # CPython 3.12 uses the same monotonic clock across these processes.
    cutoff = monotonic()
    packets = list(sink.frames)
    result = await receive(child, "result", timeout=25)
    return intervals, end, cutoff, packets, result


async def check(report, intervals, end, cutoff, packets, result):
    ts = np.array([t for t, _ in packets])
    sent = np.array([t for t in result.pop("sent") if t <= cutoff])
    assert len(ts) > 1 and len(sent) > 1, "Missing DDP frames"
    assert all(len(d) == 730 and d[0] == 65 and d[2] == 27 for _, d in packets)
    lit = np.array([any(d[10:]) for _, d in packets])
    red = sum(bool(all_red(np.frombuffer(d[10:], np.uint8).reshape(-1, 4)))
              for _, d in packets)
    release = result.pop("release_at") - end
    print(json.dumps(dict(result, sent=len(sent), received=len(ts), received_red=red,
                          release_after_stop_s=round(release, 3),
                          observer=await report(ts))), flush=True)
    for label, times in (("Send", sent), ("Receive", ts)):
        gaps = np.diff(times)
        when = times[gaps.argmax() + 1]
        where = next((k for k, a, b, _ in intervals if a <= when <= b), "boundary")
        print(label, "p50, p95, p99, max (ms)",
              np.round(np.percentile(gaps, [50, 95, 99, 100]) * 1000, 2),
              "largest during", where, flush=True)
    for name, start, stop, active in intervals:
        steady = lit[(ts > start + 1.5) & (ts < stop - 0.1)]
        assert len(steady), f"No frames during {name}"
        if active:
            assert steady.any(), f"No lit frames during {name}"
        else:
            tail = lit[(ts > stop - 0.6) & (ts < stop - 0.1)]
            assert len(tail) and not tail.any(), f"Unexpected light at end of {name}"

    state = result["audio"]
    assert state["stream_timing"]["start_decode_count"] == 3
    assert state["stream_timing"]["resume_count"] == 2
    assert state["drops"] == state["late_drops"] + state["queue_drops"]
    assert state["queue_drops"] == 0
    assert state["stream_starts"] == state["stream_ends"] == 3
    assert state["synced"] and not state["disconnects"] and not state["decode_errors"]
    assert state["codec"] == "FLAC" and state["sample_rate"] == 44100
    assert not red and not result["red_frames"] and not result["send_errors"]
    assert result["releases"] == 1 and 9 <= release <= 19, "Unexpected WLED handback"
    assert np.diff(ts).max() < 0.350, "Packet gap exceeded 350 ms"
    assert np.diff(sent).max() < 0.350, "Dispatch gap exceeded 350 ms"
    print("Separate playback checks passed.")


async def main():
    loop = asyncio.get_running_loop()
    server = SendspinServer(loop, Identity.generate(), "Separate loopback test",
                            pairing_store=InMemoryServerPairingStore())
    app = web.Application()
    app.router.add_get(server.API_PATH, server.on_client_connect)
    async with TestServer(app, host="127.0.0.1") as http, clock_probe() as report:
        port, sink = await loop.create_datagram_endpoint(Sink, local_addr=(DDP_HOST, 4048))
        child = None
        try:
            child = await asyncio.create_subprocess_exec(
                sys.executable, "-B", str(Path(__file__).resolve()), "--player", str(http.port),
                stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, limit=262144,
            )
            measurements = await play(server, child, sink)
            assert await asyncio.wait_for(child.wait(), timeout=10) == 0
            await check(report, *measurements)
        finally:
            if child is not None and child.returncode is None:
                child.kill()
                await asyncio.wait_for(child.communicate(), timeout=10)
            await server.close()
            port.close()


if __name__ == "__main__":
    if not __debug__ or VERSION != "1.5.0-beta.2":
        raise RuntimeError("Run with assertions enabled against SpinFX 1.5.0-beta.2")
    if sys.argv[1:2] == ["--player"]:
        with TemporaryDirectory() as tmp:
            asyncio.run(player(Path(tmp), int(sys.argv[2])))
    else:
        asyncio.run(main())
