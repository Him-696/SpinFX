"""Exercise real lighting looks, the output sender and the HTTP/preview boundary.

Audio comes from deterministic synthetic feature frames. The HTTP client stays
on loopback and a recording socket replaces only the final DDP datagram call.
"""
import asyncio
from base64 import b64decode
from copy import deepcopy
import errno
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from aiohttp.test_utils import TestClient, TestServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import app, audio_palette, dsp, engine, live_show, routing

STEP = 1 / 60
B = "Energy · Smooth"


def output(**changes):
    o = deepcopy(engine.DEFAULT)
    o.update(host="127.0.0.33", pixels=180, enabled=True, mode="rgbw", brightness=.74)
    o.update(changes)
    return o


def spec(**changes):
    s = dict(queue=["current", "starter:" + B], mode="manual", count=4, fade=0,
             mix=0, colour="own", intensity=100, adaptive=False)
    s.update(changes)
    return s


def performance(o, bank=None, **changes):
    return live_show.create(o, spec(**changes), bank or {}, app.STARTERS, app.PRESET_KEYS)


def signal(i=0, *, beat=0, bar=0, loud=.5, quiet=False, expired=False):
    a = dsp.reference(i * STEP, STEP)
    if quiet:
        a.update(kick=0., bass=0., mid=0., high=0., level=0., beat=0., onset=False,
                 wave=np.zeros(128), spectrum=np.zeros(16))
    a.update(attack_expired=expired, music=dict(
        beat=0. if quiet else a["beat"], downbeat=0., transient=0.,
        loudness=0. if quiet else loud, counts=dict(beat=beat, downbeat=bar, transient=0),
        spectrum=a["spectrum"].tolist(), source={}, bpm=120., confidence=1.))
    return a


class Mixer(unittest.TestCase):
    def test_a_b_and_crossfader_match_two_real_independent_renderers(self):
        for mode in ("rgb", "rgbw", "w"):
            o = output(mode=mode)
            o["device"]["limit"] = 22
            original = deepcopy(o)
            left, right = engine.Look(o), engine.Look(dict(o, **app.STARTERS[B]))
            left.master = right.master = .48
            shows = [performance(o, mix=m) for m in (0, 37, 100)]
            contrasts = 0
            for i in range(20):
                a = signal(i)
                l = left.render(a, STEP)
                r = right.render(a, STEP)
                contrasts += int(np.any(l != r))
                for show, expected in zip(shows, (l, np.rint(.63*l+.37*r), r)):
                    frame = show.render(a, STEP, o, .48)
                    np.testing.assert_array_equal(frame, expected)
                    self.assertLessEqual(frame.max(), round(255*.22*.48))
            self.assertGreater(contrasts, 15)
            self.assertEqual(o, original)

    def test_fader_moves_smoothly_in_either_direction_and_respects_live_dimming(self):
        o = output()
        show = performance(o)
        for dest in (1., 0.):
            show.target = dest
            positions = []
            for i in range(25):
                show.render(signal(i), STEP, o, 1.)
                positions.append(show.position)
            self.assertTrue(0. < positions[0] < 1.)
            self.assertTrue(np.all(np.diff(positions) * (1 if dest else -1) >= 0))
            self.assertEqual(positions[-1], dest)
            self.assertFalse(show.render(signal(), STEP, dict(o, brightness=0.), 1.).any())
            self.assertFalse(show.render(signal(), STEP, o, 0.).any())
            self.assertTrue(show.render(signal(), STEP, o, 1.).any())

    def test_user_preset_cannot_override_wiring_or_hardware_limits(self):
        o = output()
        o["device"]["limit"] = 14
        o["device"]["segments"] = "180-101,1-80"
        bank = {"Saved": dict(deepcopy(app.STARTERS[B]), brightness=1.)}
        snapshot = deepcopy((o, bank))
        show = performance(o, bank, queue=["current", "user:Saved"], mix=100,
                           intensity=50, colour="keep")
        selected = show.designs[1]
        for key in ("host", "enabled", "pixels", "rows", "protocol", "mode",
                    "brightness", "device", "palette", "stops"):
            self.assertEqual(selected[key], o[key])
        self.assertEqual(selected["intensity"], bank["Saved"]["intensity"]*.5)
        for i in range(12):
            frame = show.render(signal(i), STEP, o, .6)
            self.assertLessEqual(frame.max(), round(255*.14*.6))
            self.assertFalse(frame[80:100].any())
        self.assertEqual((o, bank), snapshot)
        self.assertTrue(frame.any())

    def test_bad_parameters_are_rejected_before_playback(self):
        for bad in (dict(extra=1), dict(queue=[]), dict(queue=["current"]), dict(queue=["current"]*13),
                    dict(queue=["current","user:Missing"]), dict(queue=["current",None]),
                    dict(mode="invalid"), dict(mix=True), dict(mix=101), dict(count=0),
                    dict(count=257), dict(count=1.2), dict(fade=5001), dict(fade=-1),
                    dict(colour="spin"), dict(adaptive=1), dict(intensity=-1)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                performance(output(), **bad)

    def test_playlist_counts_edges_once_wraps_and_ignores_silent_intervals(self):
        o = output()
        for mode in ("beats", "bars"):
            show = performance(o, mode=mode, count=2,
                               queue=["current","starter:"+B,"starter:Soft focus"])
            for i in range(80):
                show.render(signal(beat=67, bar=33), STEP, o, 1.)
            self.assertEqual(show.units, 0)
            for n in range(1, 7):
                frame = signal(beat=67+n, bar=33 + (n if mode == "bars" else 0))
                for _ in range(3):
                    show.render(frame, STEP, o, 1.)
                self.assertEqual((show.transitions, show.index), (n//2, (n//2) % 3))
            for i in range(90):
                show.render(signal(quiet=True, beat=74+i, bar=40+i), STEP, o, 1.)
            self.assertEqual(show.status()["reason"], "Waiting for sound")
            show.render(signal(beat=163, bar=129), STEP, o, 1.)
            self.assertEqual((show.transitions, show.units), (3, 0))

    def test_seconds_clock_freezes_on_silence_and_fades_only_during_music(self):
        o = output()
        show = performance(o, mode="seconds", count=1, fade=500)
        for _ in range(19):
            show.render(signal(), .05, o, 1.)
        self.assertIsNone(show.b)
        show.render(signal(), .05, o, 1.)
        self.assertAlmostEqual(show.position, .1)
        for _ in range(60):
            show.render(signal(quiet=True), .05, o, 1.)
        self.assertAlmostEqual(show.position, .1)
        self.assertEqual(show.transitions, 0)
        for _ in range(10):
            show.render(signal(), .05, o, 1.)
        self.assertEqual((show.index, show.transitions), (1, 1))
        show.requested = True
        show.render(signal(), .05, o, 1.)
        self.assertEqual(show.reason, "Next look")

    def test_automatic_dj_phrase_lift_break_and_fallback(self):
        o = output()
        for label, bar, level, expected in (("Downbeat",1,.5,4), ("Energy lift",0,.86,4),
                                           ("Break",0,.15,4), ("Beat fallback",0,.5,12)):
            show = performance(o, mode="auto", count=4)
            for n in range(expected+1):
                show.render(signal(n, beat=n, bar=bar if n == expected else 0,
                                   loud=level if n == expected else .5), STEP, o, 1.)
                if n < expected:
                    self.assertEqual(show.transitions, 0)
            self.assertEqual((show.transitions,show.reason), (1,label))

    def test_long_skip_never_replays_queued_beats(self):
        show = performance(output(), mode="beats", count=1)
        show.advance(signal(beat=1), STEP)
        show.skip(.8)
        show.advance(signal(beat=25), STEP)
        self.assertEqual(show.transitions, 0)
        show.advance(signal(beat=26), STEP)
        self.assertEqual(show.transitions, 1)

    def test_adaptive_requires_sustained_load_and_then_recovers(self):
        for adaptive in (False, True):
            show = performance(output(), adaptive=adaptive)
            for i in range(90):
                show.adapt(.016, STEP)
            self.assertFalse(show.throttle)
            for i in range(50):
                show.adapt(.016, STEP)
            self.assertEqual(show.throttle, adaptive)
            for i in range(200):
                show.adapt(.001, STEP*2)
            self.assertFalse(show.throttle)


class ColourAndMapping(unittest.TestCase):
    def test_dominant_tracks_all_16_peaks_and_respects_palette_lock(self):
        for n in (5, 401):
            opts = dict(routing.MOTION, reactive_palette="dominant", palette_smooth_ms=0,
                        palette_mix=100, palette_lock=True)
            reactive = audio_palette.ReactivePalette(opts)
            ramp = np.zeros((n, 3))
            ramp[:, 0] = np.linspace(0, 1, n)
            peaks = []
            for bins in np.eye(16):
                frame = reactive.transform(ramp, {"spectrum":bins}, STEP)
                self.assertFalse(frame[:,1:].any())
                peaks.append(frame[:,0].mean())
            self.assertTrue(np.all(np.diff(peaks) > 0))
            np.testing.assert_array_equal(
                reactive.transform(ramp, {"spectrum":np.zeros(16)}, STEP), ramp)

    def test_live_colour_rules_change_rendered_pixels_without_changing_saved_colour(self):
        o = output()
        before = deepcopy(o)
        images = []
        for rule in ("own", "ratio", "spectrum", "dominant"):
            show = performance(o, mix=50, colour=rule)
            images.append(np.stack([show.render(signal(i), STEP, o, 1.) for i in range(15)]))
        self.assertEqual(len({image.tobytes() for image in images}), 4)
        self.assertEqual(o, before)

    def test_arbitrary_mapping_after_orientation_for_strips_and_rectangular_matrices(self):
        for rows, n in ((1,1), (1,17), (3,21), (4,40), (16,256)):
            for angle in ("0","90","180","270"):
                for preview in (False,True):
                    o = output(pixels=n, rows=rows, flip=True, serpentine=True)
                    o["device"].update(rotate=angle, vertical=True)
                    address = np.random.default_rng(n).permutation(n)
                    entries = [str(dst + 1) if i%5 != 3 else "-" for i,dst in enumerate(address)]
                    mapped = deepcopy(o)
                    mapped["device"]["segments"] = "map:" + ",".join(entries)
                    baseline, custom = engine.Look(o), engine.Look(mapped)
                    for i in range(3):
                        a = signal(i)
                        original = baseline.render(a, STEP, preview=preview)
                        expected = np.zeros_like(original)
                        for logical, item in enumerate(entries):
                            if item != "-":
                                expected[int(item)-1] = original[logical]
                        np.testing.assert_array_equal(custom.render(a, STEP, preview=preview), expected)

    def test_address_validation_and_maximum_matrix(self):
        for text in ("map:1,1,3,4","map:-,-,-,-","map:5,2,3,4","map:1,2,3",
                     "map:01,2,3,4","map:1,2,3,4,5","map:0,2,3,4","map:1,2,,4"):
            o = output(pixels=4, rows=2)
            o["device"]["segments"] = text
            with self.subTest(text=text), self.assertRaises(ValueError):
                engine.validate(o)
        o = output(pixels=4096, rows=64)
        o["device"]["segments"] = "map:" + ",".join(map(str, range(4096,0,-1)))
        base = output(pixels=4096, rows=64)
        expected = engine.Look(base).render(signal(), STEP)[::-1]
        np.testing.assert_array_equal(engine.Look(o).render(signal(), STEP), expected)
        with self.assertRaises(ValueError):
            engine.validate(dict(o, protocol="govee"))


class Sink:
    """Capture only fully submitted DDP packets, with an optional single drop."""

    def __init__(self):
        self.packets = []
        self.drop = False

    def sendto(self, packet, addr):
        if self.drop:
            self.drop = False
            raise BlockingIOError(errno.EAGAIN, "Simulated busy socket")
        self.packets.append((packet, addr))
        return len(packet)


class LiveOutput(unittest.TestCase):
    def test_sender_backpressure_resumes_fresh_bounded_ddp_without_replaying(self):
        o = output(pixels=800)
        o["device"]["limit"] = 25
        room = engine.Output(o)
        room.look.master = .4
        room.show = performance(o, mix=50)
        sink = Sink()
        sink.drop = True
        with patch.object(engine.time, "monotonic", side_effect=lambda: now):
            now = 16.
            room.tick(sink, signal(), now, False)
            self.assertTrue(room.err)
            self.assertFalse(sink.packets)
            room.tick(sink, signal(), now+.001, False)
            self.assertFalse(sink.packets)
            now = room.next + .001
            room.tick(sink, signal(10), now, False)
            self.assertFalse(room.err)
            self.assertEqual(len(sink.packets), 3)
            raw = b""
            for i, (part, addr) in enumerate(sink.packets):
                flags, seq, profile, chan, offset, size = struct.unpack("!BBBBIH", part[:10])
                self.assertEqual(addr, (o["host"], 4048))
                self.assertEqual((flags & 1, profile, chan, offset), (int(i==2), 27, 1, len(raw)))
                self.assertEqual(size, len(part)-10)
                raw += part[10:]
            self.assertEqual(raw, room.previous.tobytes())
            self.assertLessEqual(max(raw), round(255*.25*.4))
            self.assertGreater(max(raw), 0)

    def test_disabled_output_and_native_reservation_send_no_show_pixels(self):
        for native in (False,True):
            o = output(enabled=False, native=native)
            sink = Sink()
            room = engine.Output(o)
            room.show = performance(o, mode="seconds", count=1)
            for i in range(180):
                room.tick(sink, signal(i), 100+i*STEP, False)
            self.assertFalse(sink.packets)
            self.assertEqual(room.show.transitions, 0)

    def test_release_does_not_replay_the_previous_effect_or_reset_the_mix(self):
        o = output()
        room = engine.Output(o)
        room.show = performance(o, mix=36)
        before = (room.show.a, room.show.b)
        sink = Sink()
        with patch.object(engine.time, "monotonic", side_effect=lambda: now):
            for i in range(12):
                now = 100 + .033*i
                room.tick(sink, signal(i), now, False)
            self.assertTrue(room.previous.any())
            count = len(sink.packets)
            now += .15
            room.tick(sink, signal(quiet=True), now, True)
            self.assertEqual(len(sink.packets), count)
            now += 1.2
            room.tick(sink, signal(quiet=True), now, False)
            self.assertFalse(room.err)
            self.assertFalse(room.previous.any())
            self.assertIsNot(room.show.a, before[0])
            self.assertIsNot(room.show.b, before[1])
            self.assertEqual(room.show.status()["position"], 36)

    def test_reversed_studio_strip_crossfades_without_disturbing_other_strips(self):
        o = output(strips=[
            dict(start=54,end=3,effect="studio",bands=3),
            dict(start=65,end=124,effect="energy",bands=12),
            dict(start=180,end=140,effect="spectrum",bands=5)])
        original = engine.Look(o)
        original.master = .63
        room = engine.Output(o)
        room.look.master = .63
        saved = [part[2] for part in room.look.parts[1:]]
        sink = Sink()
        changes = []
        with patch.object(engine.time, "monotonic", side_effect=lambda: now):
            for i in range(40):
                if i == 8:
                    room.show = performance(o, mix=100, colour="dominant", intensity=65)
                if i == 30:
                    room.show = None
                now = 100 + .02*i
                audio = signal(i)
                expected = original.render(audio, .02 if i else STEP)
                room.tick(sink, audio, now, False)
                self.assertFalse(room.err)
                np.testing.assert_array_equal(room.previous[54:], expected[54:])
                self.assertFalse(room.previous[:2].any())
                if room.show:
                    changes.append(np.any(room.previous[2:54] != expected[2:54]))
        self.assertTrue(all(changes))
        self.assertEqual(saved, [part[2] for part in room.look.parts[1:]])

    def test_expired_beat_and_bar_are_consumed_without_triggering(self):
        for mode in ("beats", "bars", "auto"):
            show = performance(output(), mode=mode, count=1)
            show.advance(signal(), STEP)
            show.advance(signal(beat=1, bar=1, expired=True), STEP)
            show.advance(signal(beat=1, bar=1), STEP)
            self.assertEqual(show.transitions, 0)
            show.advance(signal(beat=2, bar=2), STEP)
            self.assertEqual(show.transitions, 1)

    def test_adaptive_will_not_oscillate_if_rendering_still_too_slow_at_60(self):
        show = performance(output(), adaptive=True)
        for i in range(500):
            show.adapt(.014, 1/30 if show.throttle else STEP)
            if i > 125:
                self.assertTrue(show.throttle)
        for i in range(160):
            show.adapt(.003, 1/30)
        self.assertFalse(show.throttle)


class PerformanceAPI(unittest.IsolatedAsyncioTestCase):
    """Real routes and preview socket. No output or receiver thread is started."""

    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.studio = app.SpinFX(Path(tmp.name))
        cfg = self.studio.cfg
        cfg["audio"]["sendspin"] = False
        cfg["outputs"] = [output(),
            output(id="off",enabled=False,host="127.0.0.34"),
            output(id="native",enabled=False,native=True,host="127.0.0.35"),
            output(id="lamp",protocol="govee",host="127.0.0.36",mode="rgb")]
        app.validate_config(cfg)
        self.before = deepcopy(cfg)
        self.studio.engine.update(cfg["outputs"],cfg["analysis"])
        self.client = TestClient(TestServer(app.application(self.studio)))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)

    async def action(self, action, *, room="main", code=200, revision=0, **payload):
        data = dict(action=action, revision=revision, **payload)
        result = await self.client.post("/api/performance/"+room, json=data)
        self.assertEqual(result.status, code, await result.text())
        if code == 200:
            return await result.json()

    async def test_invalid_starts_and_stale_revisions_are_blocked(self):
        for room in ("off","native","lamp","missing"):
            await self.action("start", room=room, show=spec(), code=400)
        await self.action("start", show=spec(), code=409, revision=4)
        for wrong in (False, .0, "0", None):
            await self.action("start", show=spec(), code=400, revision=wrong)
        await self.action("start", show=spec(queue=["current"]*3), code=400)
        await self.action("fade", mix=50, code=400)
        await self.action("next", code=400)
        self.assertTrue(all(o.show is None for o in self.studio.engine.rooms.values()))
        self.assertEqual(self.studio.cfg, self.before)

    async def test_start_fade_stop_and_quick_stop_do_not_write_presets_or_enable_other_outputs(self):
        start = await self.action("start", show=spec())
        self.assertTrue(start["active"])
        room = self.studio.engine.rooms["main"]
        self.assertIsNotNone(room.show)
        await self.action("start", show=spec(), code=400)
        await self.action("next", code=400)
        for mix in (True, 110, -1, 4.5):
            await self.action("fade", mix=mix, code=400)
        await self.action("fade", mix=68)
        self.assertEqual(room.show.target,.68)
        self.assertTrue(room.show.render(signal(), STEP, room.o, .75).any())
        status = await (await self.client.get("/api/timing")).json()
        self.assertEqual(status["outputs"][0]["performance"]["mode"], "manual")
        self.assertEqual(status["outputs"][0]["performance"]["spec"], spec(mix=68))
        self.assertTrue(all(not o["performance"] for o in status["outputs"][1:]))
        for _ in range(2):
            self.assertFalse((await self.action("stop", revision=99))["active"])
        self.assertIsNone(room.show)
        self.assertTrue(room.o["enabled"])
        self.assertEqual(self.studio.cfg,self.before)
        self.assertFalse(self.studio.path.exists())

    async def test_playlist_skip_and_output_stop_discard_live_show(self):
        await self.action("start", show=spec(mode="bars"))
        await self.action("fade", mix=10, code=400)
        await self.action("next")
        room = self.studio.engine.rooms["main"]
        room.show.render(signal(), STEP, room.o, 1.)
        self.assertEqual(room.show.index,1)
        for enabled in (False,True):
            r = await self.client.put("/api/outputs/main", json={"active":enabled})
            self.assertEqual(r.status,200,await r.text())
            self.assertIsNone(self.studio.engine.rooms["main"].show)
        self.assertEqual(self.studio.cfg["outputs"], self.before["outputs"])

    async def test_removed_preset_does_not_drop_audio_connection(self):
        idle = self.studio.cfg["outputs"][1]
        async with self.client.ws_connect("/api/monitor") as ws:
            await ws.send_json(dict(output=idle,preview_id=11,show=spec(queue=["current","user:gone"])))
            self.assertIn("preview_issue", await ws.receive_json(timeout=2.))
            await ws.send_json(dict(output=idle,preview_id=12,show=spec()))
            async with asyncio.timeout(2):
                while (result:=await ws.receive_json())["preview_id"] != 12:
                    pass
            self.assertEqual(result["performance"]["mode"],"manual")

    async def test_live_matrix_keeps_two_dimensions_and_skips_redundant_mix(self):
        import time
        o = output(pixels=512,rows=16,mode="rgb")
        room = self.studio.engine.rooms["main"] = engine.Output(o)
        room.show = performance(o)
        room.previous = np.ones((512,3),dtype=np.uint8)
        room.last = time.monotonic()
        self.studio.engine.data = signal()
        with patch.object(live_show.Show,"render",side_effect=AssertionError):
            frame = self.studio.frame(dict(look=engine.Look(o),show=performance(o),
                                           last=time.monotonic(),onset=-1e10))
        self.assertEqual(frame["tx_rows"],16)
        self.assertEqual(len(b64decode(frame["tx"])),512*3)
        self.assertFalse(frame["pixels"])

    async def test_stopped_output_can_preview_without_sending_or_leaking_to_different_preview(self):
        idle = self.studio.cfg["outputs"][1]
        self.studio.engine.data = signal(15)
        async with self.client.ws_connect("/api/monitor") as ws:
            await ws.send_json(dict(output=idle, preview_id=91, show=spec()))
            initial = await ws.receive_json(timeout=2.)
            self.assertTrue(any(b64decode(initial["pixels"])))
            self.assertEqual(initial["performance"]["position"], 0)
            await ws.send_json(dict(preview_id=90,fade=100))
            after = await ws.receive_json(timeout=2.)
            self.assertEqual(after["performance"]["position"], 0)
            await ws.send_json(dict(preview_id=91,fade=100))
            async with asyncio.timeout(2.):
                while True:
                    changed = await ws.receive_json()
                    if changed["performance"]["position"] > 0:
                        break
            self.assertTrue(all(item["performance"] is None for item in changed["outputs"]))
        self.assertFalse(self.studio.engine.rooms["off"].o["enabled"])
        self.assertTrue(all(o.previous is None for o in self.studio.engine.rooms.values()))
        self.assertEqual(self.studio.cfg,self.before)


if __name__ == "__main__":
    unittest.main()
