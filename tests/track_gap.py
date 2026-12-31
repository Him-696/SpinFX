"""Exercise the saved SpinFX engine with in-memory Sendspin signals over loopback only."""

import asyncio, sys, tempfile, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import numpy as np
from aiohttp import web
from aiohttp.test_utils import TestServer
from aiosendspin.noise import Identity, InMemoryServerPairingStore
from aiosendspin.server import AudioFormat, SendspinServer
from app import SpinFX, validate_config


class Sink(asyncio.DatagramProtocol):
    def __init__(self):
        self.frames = []

    def datagram_received(self, data, addr):
        self.frames.append((time.monotonic(), data))


async def until(f):
    async with asyncio.timeout(10):
        while not f():
            await asyncio.sleep(0.02)


async def run(root, hold=10000):
    loop = asyncio.get_running_loop()
    server = SendspinServer(
        loop,
        Identity.generate(),
        "Local test",
        pairing_store=InMemoryServerPairingStore(),
    )
    backend = web.Application()
    backend.router.add_get(server.API_PATH, server.on_client_connect)
    async with TestServer(backend, host="127.0.0.1") as http:
        studio = SpinFX(root)
        studio.cfg["audio"].update(
            sendspin=True,
            toothspin=False,
            microphone=False,
            udp=False,
            server_url=f"ws://127.0.0.1:{http.port}/sendspin",
        )
        outputs = studio.cfg["outputs"]
        from app import STARTERS

        outputs[0].update(STARTERS["Energy · Smooth"])
        outputs[0].update(
            host="127.0.0.7",
            react_bands=11 if hold == 10000 else 15,
            pixels=180,
            fps=60,
            brightness=1.0,
            enabled=True,
        )
        outputs[0]["device"].update(hold_ms=hold, fade_ms=0, transition="dissolve")
        validate_config(studio.cfg)
        studio.audio = studio.receiver(studio.cfg)
        ports = [
            await loop.create_datagram_endpoint(Sink, local_addr=(o["host"], 4048))
            for o in outputs
        ]
        try:
            await studio.start()
            status = studio.audio.status
            await until(lambda: status()["connected"])
            peer = status()["player_id"]
            await server.approve_unpaired(peer)
            await until(lambda: status()["synced"])
            group = server.get_client(peer).group
            from aiosendspin.models import AudioCodec

            assert (
                server.get_client(peer)
                .roles_by_family("player")[0]
                .set_preferred_format(AudioFormat(44100, 16, 1), AudioCodec.FLAC)
            )
            rng = np.random.default_rng(983)
            events = []
            epochs = []
            ref = time.monotonic()

            def mark(msg):
                events.append(
                    [
                        round(time.monotonic() - ref, 3),
                        msg,
                        status()["source"],
                        status()["synced"],
                        status()["codec"],
                        status()["sample_rate"],
                        status()["blocks"],
                        [len(s.frames) for _, s in ports],
                    ]
                )
                print(events[-1], flush=True)

            async def burst(count, sounding):
                t0 = time.monotonic()
                for j in range(count):
                    level = (2500 + 10000 * np.exp(-0.6 * (j % 7))) if sounding else 0
                    samples = rng.uniform(-level, level, 4410).astype("<i2")
                    push.prepare_audio(samples.tobytes(), AudioFormat(44100, 16, 1))
                    await push.commit_audio()
                    await asyncio.sleep(max(0, t0 + (j + 1) * 0.1 - time.monotonic()))
                epochs.append((t0, time.monotonic(), sounding))

            for j in range(3):
                push = group.start_stream()
                mark("start")
                await burst(70 if not j else 43, True)
                if j == 1:
                    mark("silent samples")
                    await burst(32, False)
                    mark("resume audio")
                    await burst(38, True)
                group.stop_stream()
                mark("stop")
                if j == 0:
                    await asyncio.sleep(2.8)
                if j == 1:
                    await asyncio.sleep(6.6)
            await asyncio.sleep(0.3)
            mark("end")
            for o, (_, sink) in zip(outputs, ports):
                times = np.array([t for t, _ in sink.frames])
                clips = [
                    np.diff(times[(times > a + 1.1) & (times < b - 0.2)]) * 1000
                    for a, b, vol in epochs
                    if vol
                ]
                gaps = np.concatenate(clips)
                allgaps = np.diff(times)
                raw = np.stack(
                    [
                        np.frombuffer(d[10:], dtype="uint8").reshape(-1, 3)
                        for t, d in sink.frames
                    ]
                ).astype(int)
                red = (raw[:, :, 0].min(axis=1) >= 12) & (
                    raw[:, :, 1:].max(axis=2) <= raw[:, :, 0] / 3
                ).all(axis=1)
                off = raw.max(axis=(1, 2)) == 0
                print(
                    o["id"],
                    dict(
                        frames=len(times),
                        red=int(red.sum()),
                        black=int(off.sum()),
                        fps=round(1000 / float(gaps.mean()), 2),
                        stable_ms=np.percentile(gaps, [1, 5, 50, 95, 99, 100])
                        .round(2)
                        .tolist(),
                        std_ms=round(float(gaps.std()), 2),
                        gap_events=[
                            (round(float(t - ref), 2), round(float(g), 3))
                            for t, g in zip(times, allgaps)
                            if g >= 0.08
                        ],
                    ),
                )
                print(
                    "black longer than .12s",
                    [
                        (
                            round(float(times[a] - ref), 2),
                            round(float(times[b - 1] - times[a]), 2),
                        )
                        for a, b in np.flatnonzero(
                            np.diff(np.r_[False, off, False])
                        ).reshape(-1, 2)
                        if b - a > 7
                    ],
                )
            print(
                "events",
                [
                    (
                        m["id"],
                        m["red_frames"],
                        m["stalls"],
                        m["releases"],
                        m["send_errors"],
                        m["sent_frames"],
                    )
                    for m in studio.engine.status()
                ],
                {
                    k: status()[k]
                    for k in (
                        "stream_starts",
                        "stream_ends",
                        "stream_clears",
                        "disconnects",
                    )
                },
            )
            print(
                {
                    k: status()[k]
                    for k in ("drops", "decode_errors", "blocks", "connected", "synced")
                }
            )
            assert status()["synced"] and status()["connected"]
            assert status()["decode_errors"] == 0
            assert status()["sample_rate"] == 44100 and status()["codec"] == "FLAC"
            assert status()["disconnects"] == 0
            assert status()["stream_starts"] == status()["stream_ends"] == 3
            sender = studio.engine.status()[0]
            # Gaps are 2.8 and 6.6 seconds. A 5-second hold releases once
            # in the longer gap. A 10-second hold must bridge both.
            expected = int(hold == 5000)
            assert sender["releases"] == expected and sender["send_errors"] == 0
            assert sender["red_frames"] == 0 and not red.any() and off.any()
            assert len(times) > 1200 and np.sum(allgaps > 1.0) == expected
            assert all(
                len(packet) == 550 and packet[0] == 65
                for _, packet in ports[0][1].frames
            )
            if hold == 10000:
                assert allgaps.max() < 0.35
                # A real stop must still release. Start the clock after
                # the playout tail and verify both sides of the threshold.
                await asyncio.sleep(9)
                assert studio.engine.status()[0]["releases"] == 0
                await until(lambda: studio.engine.status()[0]["releases"] == 1)
                print("Confirmed release after a genuine stop.")
        finally:
            await studio.close()
            await server.close()
            for p, s in ports:
                p.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        asyncio.run(run(Path(folder), 5000 if "--short" in sys.argv else 10000))
