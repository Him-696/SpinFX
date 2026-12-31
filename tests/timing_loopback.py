"""Exercise SpinFX's combined player and visualizer on loopback.

The generated noise stays inside this process. No controllers, real players,
subscriptions or external services are involved.
"""

import asyncio
from pathlib import Path
import sys
import tempfile
from time import monotonic

import numpy as np
from aiohttp import web
from aiohttp.test_utils import TestServer
from aiosendspin.audio.codecs import create_encoder
from aiosendspin.models.visualizer import BeatAvailability, BeatTiming
from aiosendspin.noise import Identity, InMemoryServerPairingStore
from aiosendspin.server import SendspinServer, AudioFormat

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from receivers import Receivers
from dsp import Analyser
from music_signals import Rhythm


async def wait_for(test):
    async with asyncio.timeout(8):
        while not test():
            await asyncio.sleep(.01)


def verify_audio(source, first_stamp, playheads, played, status):
    # Until the producer flushes, only whole FLAC frames have gone on the
    # wire. The last one may leave a short, playable 60 Hz analysis block.
    assert status["codec"] == "FLAC"
    frame = create_encoder("flac", sample_rate=48000, bit_depth=16, channels=1).frame_samples
    source = np.concatenate(source)
    sent = len(source) // frame * frame
    hop = 48000 // 60
    full, tail = divmod(sent, hop)
    assert not status["queue_drops"] and not status["queued"]
    assert len(played) + status["late_drops"] == full + bool(tail)
    assert sum(len(x) == hop for x in played) >= 100
    previous = -1
    for stamp, samples in zip(playheads, played, strict=True):
        pos = round((stamp - first_stamp) * 48000 / 1e6)
        assert previous < pos < sent and pos % hop == 0, (previous, pos, sent)
        assert len(samples) == min(hop, sent - pos), (pos, len(samples), sent)
        np.testing.assert_array_equal(samples * 32768, source[pos:pos + len(samples)])
        previous = pos
    print("FLAC samples", sent, "full hops", full, "tail", tail, "late", status["late_drops"])


async def exercise(scheduled, bars):
    server = SendspinServer(asyncio.get_running_loop(), Identity.generate(),
                            "Timing test", pairing_store=InMemoryServerPairingStore())
    app = web.Application()
    app.router.add_get(server.API_PATH, server.on_client_connect)
    async with TestServer(app, host="127.0.0.1") as http:
        with tempfile.TemporaryDirectory() as directory:
            delivered, playheads = [], []
            source, played = [], []
            def consume(samples, rate):
                playheads.append(receivers.main.timing.playhead)
                played.append(samples.copy())
                delivered.append((len(samples), rate, receivers.markers(monotonic())))
            settings = dict(sendspin=True, visualizer=True, data_dir=directory,
                            offset_ms=250, server_url=f"ws://127.0.0.1:{http.port}/sendspin")
            receivers = Receivers(consume, settings)
            try:
                await receivers.start()
                await wait_for(lambda: receivers.status()["connected"])
                ident = receivers.status()["player_id"]
                await server.approve_unpaired(ident)
                await wait_for(lambda: receivers.status()["synced"])
                subscriber = server.get_client(ident)
                role = subscriber.roles_by_family("visualizer")[0]
                role.set_tracks_downbeats(tracks=bars)
                group = subscriber.group
                viz = group.group_role("visualizer")
                assert viz is not None and viz.beats_wanted
                stream = group.start_stream()
                if not scheduled:
                    viz.set_beat_availability(BeatAvailability.UNAVAILABLE)
                fmt = AudioFormat(48000,16,1)
                rng = np.random.default_rng(101)
                start = monotonic()
                # Auto-scheduling rebases a slow producer's clock, inserting
                # real gaps. Supply one continuous timeline for this fixture.
                first_stamp = server.clock.now_us() + 700000
                for i in range(45):
                    amplitude = 15000 if i in (5, 12, 17, 26, 38, 41) else 40
                    buf = rng.integers(-amplitude, amplitude, 2400, dtype="<i2")
                    source.append(buf)
                    stream.prepare_audio(buf.tobytes(), fmt)
                    stamp = await stream.commit_audio(play_start_us=first_stamp + i * 50000)
                    if i == 0:
                        requested = [BeatTiming(stamp+300000+j*250000, j%4==0) for j in range(6)]
                        viz.append_beat_schedule(requested)
                    await asyncio.sleep(max(0,start+.05*(i+1)-monotonic()))
                await asyncio.sleep(1.15)
                status = receivers.status()
                marks = status["timing"]
                beats = {m["beat"][0] for _, _, m in delivered if m and m.get("beat")}
                downbeats = {m["bar"][0] for _, _, m in delivered if m and m.get("bar")}
                print(f"Scheduled {scheduled}, bars {bars}, audio hops {len(delivered)}, {marks}")
                assert all(rate == 48000 for _, rate, _ in delivered)
                verify_audio(source, first_stamp, playheads, played, status)
                assert not status["decode_errors"]
                assert status["stream_timing"]["start_decode_count"] == 1
                assert status["stream_timing"]["start_decode_ms"] >= 0
                offered = {k for _, _, m in delivered if m for k in m["available"]}
                assert ("beat" in offered) == scheduled and ("bar" in offered) == (bars and scheduled)
                assert marks["peaks"] > 0
                # Run every delivered window through the same feature merge as
                # the output thread. All measurements come from the real v1
                # negotiated SDK stream on loopback, including periodic data.
                assert {"spectrum", "loudness"} <= offered
                detector, analyser = Rhythm(), Analyser()
                frames = []
                for samples, stamp, (_, rate, cues) in zip(played, playheads, delivered, strict=True):
                    analyser.accept(samples, rate)
                    audio = analyser.read(analyser.last, len(samples) / rate)
                    audio["markers"] = cues
                    frames.append(detector.update(audio, stamp * 1e-6)["music"])
                sources = {k for f in frames for k, v in f["source"].items() if v == "Sendspin"}
                remote = {"spectrum", "loudness", "transient"}
                if scheduled:
                    remote.add("beat")
                    if bars:
                        remote.add("downbeat")
                assert sources == remote, (sources, remote)
                for kind in ("spectrum", "loudness"):
                    values = [f[kind] for f in frames if f["source"][kind] == "Sendspin"]
                    assert len(values) > 20
                    if kind == "spectrum":
                        assert all(len(v) == 16 for v in values)
                    assert np.max(values) > .15 and np.min(values) >= 0 and np.max(values) <= 1
                for key in remote - {"spectrum", "loudness"}:
                    assert any(f[key] > 0 and f["source"][key] == "Sendspin" for f in frames), key
                print("Verified live Sendspin inputs", sorted(sources))
                # The live scheduler intentionally drops overdue PCM hops. On
                # a busy runner a missing beat is acceptable only if no audio
                # block was delivered in the entire 100 ms timing window.
                expected = {b.timestamp_us for b in requested} if scheduled else set()
                gaps = {t for t in expected if not any(t <= p <= t+100000 for p in playheads)}
                print("Missing audio windows", len(gaps), "of", len(expected))
                assert len(gaps) <= 1 and marks["late"] >= len(gaps)
                assert beats == expected - gaps, (beats, expected, gaps)
                assert downbeats == ({b.timestamp_us for b in requested if b.is_downbeat} - gaps
                                    if scheduled and bars else set())
                for stamp, (_, _, m) in zip(playheads, delivered):
                    for key in ("beat", "bar", "peak"):
                        if m and key in m:
                            assert 0 <= stamp - m[key][0] <= 200000
                assert marks["beats"] == len(beats) and marks["bars"] == len(downbeats)
                group.stop_stream()
                await wait_for(lambda: not receivers.main.timing.snapshot)
                if scheduled and bars:
                    await wait_for(lambda: receivers.status()["stream_ends"] > 0)
                    stream = group.start_stream()
                    for _ in range(10):
                        stream.prepare_audio(buf.tobytes(), fmt)
                        await stream.commit_audio()
                        await asyncio.sleep(.05)
                    await wait_for(lambda: receivers.status()["stream_timing"]["resume_count"] > 0)
                    resumed = receivers.status()["stream_timing"]
                    assert resumed["start_decode_count"] == 2
                    assert resumed["resume_event"] in ("End", "Clear") and resumed["resume_ms"] > 0
                    print("Restart", resumed)
                    group.stop_stream()
            finally:
                await receivers.stop()
                await server.close()
            assert receivers.markers(monotonic()) is None


async def main():
    await exercise(True, True)
    await exercise(True, False)
    await exercise(False, False)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions before running.")
    asyncio.run(main())
