"""Check provider guidance and separately exercise Sendspin with synthetic input.

Usage: python tests/receiver_check.py
Use Python 3.12 and the app's requirements plus Playwright and Chromium.
Set SPINFX_CHROME if needed. Add --audio-only to skip Chromium or --no-timing for a player-only baseline.
Run on a test computer. Every address is loopback. No music service,
Home Assistant, actual account, real speaker or controller is contacted.
The simulation starts at Sendspin. It cannot validate a provider login.
"""

import asyncio
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import monotonic as now, thread_time

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "spinfx"), str(root / "tests")]
import numpy as np
from aiohttp import web
from aiohttp.test_utils import TestServer
from aiosendspin.noise import Identity, InMemoryServerPairingStore
from aiosendspin.server import AudioFormat, SendspinServer
from aiosendspin.models import AudioCodec
from aiosendspin.server.roles.metadata import Metadata
from app import BASE, SpinFX, VERSION, validate_config
from send_health import all_red
from track_gap import Sink, until
from clock_probe import clock_probe


def check_guide():
    from playwright.sync_api import sync_playwright, expect
    from isolated_studio import isolated_studio

    with isolated_studio() as (url, directory), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("SPINFX_CHROME"))
        page = browser.new_page()
        page.set_default_timeout(6000)
        project = directory / "studio.json"
        initial = project.read_bytes()
        external, errors = [], []

        def only_local(route):
            if route.request.url.startswith(url):
                route.continue_()
            else:
                external.append(route.request.url)
                route.abort()

        page.route("**/*", only_local)
        page.on("pageerror", lambda e: errors.append(str(e)))
        for width in (344, 794, 1440):
            page.set_viewport_size(dict(width=width, height=850))
            page.goto(url)
            page.locator(".card").first.wait_for()
            page.locator("[data-page=audio]").click()
            page.locator("#cxAudioGuide").click()
            page.locator("[data-cx=spotify]").click()
            guide = page.locator("#cxSteps")
            expect(guide).to_be_visible()
            assert not page.locator("#cxBody input, #cxBody form, #cxBody a[href]").count()
            for item in ("no Spotify sign-in", "Music Assistant", "permission"):
                expect(guide).to_contain_text(item)
            assert not guide.locator("a, button, input, form").count()
            assert not page.locator('input[type="password"]').count()
            assert page.url == url and project.read_bytes() == initial
            print(f"{width}px: guide visible, no login or project change.")
        print(guide.inner_text())
        # Test a malformed Sendspin setup while leaving the fake project idle.
        page.click("#cxJump")
        page.fill("#server", "http://127.0.0.1")
        page.click("#saveAudio")
        expect(page.locator("#notice")).to_contain_text("WebSocket address")
        assert project.read_bytes() == initial and not external and not errors
        print("Malformed Sendspin URL rejected. No external page requests.")
        browser.close()


async def test_audio(folder):
    async with clock_probe() as report:
        await _test_audio(folder, report)


async def _test_audio(folder, report):
    loop = asyncio.get_running_loop()
    server = SendspinServer(loop, Identity.generate(), "Loopback test",
                            pairing_store=InMemoryServerPairingStore())
    app = web.Application()
    app.router.add_get(server.API_PATH, server.on_client_connect)
    async with TestServer(app, host="127.0.0.1") as http:
        cfg = deepcopy(BASE)
        cfg["audio"].update(sendspin=True, visualizer="--no-timing" not in sys.argv, toothspin=False, microphone=False,
                            udp=False, server_url=f"ws://127.0.0.1:{http.port}/sendspin")
        output = cfg["outputs"][0]
        output.update(host="127.0.0.72", effect="mix_keyhole", mode="rgbw",
                      pixels=180, fps=60, brightness=0.79, enabled=True)
        output["device"].update(hold_ms=10000, watch_latency=False)
        (folder / "studio.json").write_text(json.dumps(validate_config(cfg)))
        studio = SpinFX(folder)
        port, sink = await loop.create_datagram_endpoint(
            Sink, local_addr=(output["host"], 4048))
        status = studio.audio.status
        # Loopback receipt and heartbeat share the event loop. The render thread
        # and separate clock process are observed independently.
        # The observer is confined to the scratch project and leaves the app untouched.
        sent, clock, costs = [], [], []
        async def heartbeat():
            while True:
                clock.append(now())
                await asyncio.sleep(.005)
        probe = asyncio.create_task(heartbeat())
        try:
            await studio.start()
            room = studio.engine.rooms[output["id"]]
            health = room.health
            tick = room.tick
            def timed_tick(*args):
                wall, cpu = now(), thread_time()
                tick(*args)
                costs.append((wall, now(), thread_time() - cpu))
            room.tick = timed_tick
            dispatch = health.sent
            def stamp(when, frame, same, *parts):
                sent.append(when)
                dispatch(when, frame, same, *parts)
            health.sent = stamp
            await until(lambda: status()["connected"])
            peer = status()["player_id"]
            await server.approve_unpaired(peer)
            await until(lambda: status()["synced"])
            player = server.get_client(peer)
            group = player.group
            fmt = AudioFormat(44100, 16, 1)
            assert player.roles_by_family("player")[0].set_preferred_format(fmt, AudioCodec.FLAC)
            meta = group.group_role("metadata")
            meta.set_metadata(Metadata(title="Metadata alone", artist="Local test"))
            await until(lambda: status()["title"] == "Metadata alone")
            await asyncio.sleep(1)
            assert not status()["blocks"] and not any(any(d[10:]) for _,d in sink.frames)
            print("Metadata received with no audio. No lit frames.")
            rng = np.random.default_rng(4381)
            intervals = []

            async def feed(name, count, sounding):
                t0 = now()
                for n in range(count):
                    gain = 2400 + 9500 * np.exp(-0.6 * (n % 7)) if sounding else 0
                    data = rng.uniform(-gain, gain, 4410).astype("<i2")
                    stream.prepare_audio(data.tobytes(), fmt)
                    await stream.commit_audio()
                    await asyncio.sleep(max(0, t0 + (n+1)*0.1 - now()))
                intervals.append((name, t0, now(), sounding))

            for idx, wait in enumerate([2.8, 6.6, 0]):
                stream = group.start_stream()
                meta.set_metadata(Metadata(title=f"Noise {idx}", artist="Local test"))
                await feed(f"stream {idx+1}", 50, True)
                if idx == 1:
                    await feed("silent samples", 32, False)
                    await feed("resume", 38, True)
                group.stop_stream()
                if wait:
                    t0 = now()
                    await asyncio.sleep(wait)
                    intervals.append((f"{wait}s input pause", t0, now(), False))
            end = now()
            await asyncio.sleep(0.3)
            packets = list(sink.frames)
            ts = np.array([t for t, _ in packets])
            dispatch_times = tuple(sent)
            print("Independent process clock (ms)", json.dumps(await report(ts)), flush=True)
            assert all(len(data) == 730 and data[0] == 65 and data[2] == 27
                       for _, data in packets)
            lit = np.array([any(data[10:]) for _,data in packets])
            red = sum(bool(all_red(np.frombuffer(d[10:], np.uint8).reshape(-1,4)))
                      for _,d in packets)
            for label, start, stop, active in intervals:
                steady = (ts > start + 1.5) & (ts < stop - 0.1)
                mask = lit[steady]
                print(f"{label}: {len(mask)} frames after 1.5s, {mask.sum()} lit.")
                assert len(mask) > 0
                if active:
                    assert mask.any()
                else:
                    # Measure decay in wall-clock time rather than assuming the
                    # input packet boundary is also the end of the visual tail.
                    remain = (ts > start) & (ts < stop) & lit
                    tail = float(ts[remain].max()-start) if remain.any() else 0
                    print(f"  Last nonzero pixel at {tail:.3f}s into the pause.")
                    end_window = (ts > stop - 0.6) & (ts < stop - 0.1)
                    assert end_window.any() and not lit[end_window].any()

            state = status()
            diag = studio.engine.status()[0]
            peak = float(np.diff(ts).max())
            print(json.dumps({k:state[k] for k in (
                "codec","sample_rate","blocks","drops","stream_starts","stream_ends",
                "disconnects","decode_errors","synced","late_drops","queue_drops",
                "peak_playout_late_ms")}))
            print(json.dumps({k:diag[k] for k in (
                "releases","send_errors","red_frames","stalls","sent_frames")}))
            print(f"{len(ts)} received frames, {red} red, maximum gap {peak*1000:.1f} ms.")
            print("Transition measurements", state["stream_timing"])
            index = int(np.argmax(np.diff(ts)))
            first, last = ts[index:index+2]
            ages = [(a,b) for a,b in zip(clock,clock[1:]) if a<=last and b>=first]
            print("Largest receive interval during", next((k for k,a,b,_ in intervals if a<=last<=b), "boundary"))
            send_gaps = np.diff(dispatch_times)
            send_peak = float(send_gaps.max())
            print("Across run, maximum send interval in ms", round(send_peak*1000,1))
            for label, gaps in (("Send", send_gaps), ("Receive", np.diff(ts))):
                print(label, "p50, p95, p99 (ms)", np.round(np.percentile(gaps, [50,95,99])*1000, 2),
                      "intervals >= 2 frame periods", int((gaps >= 2/output["fps"]).sum()))
            i = int(send_gaps.argmax())
            left, right = dispatch_times[i:i+2]
            work = [(b-a, cpu) for a,b,cpu in tuple(costs) if a <= right and b >= left]
            print("Longest output tick overlapping peak send gap (wall, CPU ms)",
                  tuple(round(v*1000,2) for v in max(work, default=(0,0))))
            print("Maximum 5 ms timer interval overlapping longest receive gap in ms",
                  round(1000*max((b-a for a,b in ages),default=0),1))
            print("Music timing requested", cfg["audio"]["visualizer"])
            assert state["stream_timing"]["start_decode_count"] == 3
            assert state["stream_timing"]["resume_count"] == 2
            assert state["drops"] == state["late_drops"] + state["queue_drops"]
            assert state["queue_drops"] == 0
            assert state["stream_starts"] == state["stream_ends"] == 3
            assert state["synced"] and not state["disconnects"] and not state["decode_errors"]
            assert state["codec"] == "FLAC" and state["sample_rate"] == 44100
            assert not red and not diag["releases"] and not diag["send_errors"]
            await asyncio.sleep(max(0, end+9-now()))
            assert not studio.engine.status()[0]["releases"]
            await until(lambda: studio.engine.status()[0]["releases"] == 1)
            print(f"Released {now()-end:.2f}s after final source stop, including the analyser tail.")
            print("Functional checks passed.")
            assert peak < 0.350, "Packet gap exceeded the separate 350 ms timing threshold"
            assert send_peak < 0.350, "Dispatch gap exceeded the 350 ms timing threshold"
            print("Timing check passed.")
        finally:
            probe.cancel()
            await asyncio.gather(probe, return_exceptions=True)
            await studio.close()
            await server.close()
            port.close()


if __name__ == "__main__":
    assert VERSION == "1.5.0-beta.5" and __debug__
    if "--audio-only" not in sys.argv:
        check_guide()
    with TemporaryDirectory() as folder:
        asyncio.run(test_audio(Path(folder)))
