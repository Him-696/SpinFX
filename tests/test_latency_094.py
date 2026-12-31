"""Deterministic replay. All pings are simulated and all LED sends stay in memory."""

import asyncio
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys, unittest, math
from unittest.mock import Mock, patch
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import latency, dsp, engine, routing
from app import SpinFX, validate_config
from latency import Evidence, Latency, read_reply


def fixture(**kw):
    settings = deepcopy(engine.DEFAULT)
    settings.update(enabled=True, host="192.168.1.222", effect="energy", pixels=180)
    settings.update(kw)
    return settings


def series(e, window):
    t = 0.0 if e.last is None else e.last + 1.5
    for x in window:
        e.record(t, x)
        t += 1.5
    return e.snapshot(e.last)


class Decision(unittest.TestCase):
    def test_isolated_spikes_one_bad_window_recovery_and_stale(self):
        e = Evidence()
        self.assertEqual(series(e, [8] * 19 + [850])["state"], "normal")
        self.assertEqual(series(e, [88] * 20)["state"], "confirming")
        self.assertEqual(series(e, [1] * 20)["state"], "normal")
        self.assertEqual(series(e, [43, 25, 110, 41, 70] * 8)["state"], "warning")
        self.assertEqual(series(e, [5] * 20)["state"], "normal")
        self.assertEqual(series(e, [89] * 40)["state"], "warning")
        self.assertEqual(e.snapshot(e.last + 6)["state"], "measuring")
        e.record(e.last + 8, 89)
        self.assertFalse(e.alert)

    def test_burst_across_window_split_and_intermittent_outliers(self):
        for i in range(40):
            a = [34] * 40
            a[i] = 960
            self.assertNotEqual(series(Evidence(), a)["state"], "warning")
        self.assertNotEqual(
            series(Evidence(), [35] * 15 + [288] * 10 + [36] * 15)["state"], "warning"
        )
        self.assertEqual(
            series(
                Evidence(), [18] * 8 + [180, 18] + [18] * 9 + [460] + [18] * 19 + [350]
            )["state"],
            "normal",
        )
        self.assertEqual(series(Evidence(), [9, 9, 9, 300] * 10)["state"], "warning")

    def test_no_alert_for_missing_replies_or_insufficient_evidence(self):
        for v in (None, math.nan, -1, math.inf, False, 8930):
            e = Evidence()
            self.assertEqual(series(e, [v] * 60)["state"], "unknown")
            self.assertFalse(e.alert)
        self.assertEqual(
            series(Evidence(), [90, 90, 90, None] * 10)["state"], "unknown"
        )
        e = Evidence()
        self.assertEqual(series(e, [4, 85, 89, 90, None] * 8)["state"], "warning")
        self.assertEqual(series(e, [None] * 3)["state"], "unknown")
        self.assertEqual(series(e, [3] * 20)["state"], "normal")

    def test_report_values_and_window_boundary(self):
        e = Evidence()
        d = series(e, list(range(1, 21)))
        self.assertEqual((d["p95_ms"], d["median_ms"], d["attempts"]), (19, 10.5, 20))
        series(e, [750])
        self.assertEqual(e.snapshot(e.last)["median_ms"], 10.5)
        series(e, [750] * 19 + [750] * 19)
        self.assertEqual(e.state, "confirming")
        self.assertEqual(series(e, [750])["state"], "warning")

    def test_printed_rtt_only(self):
        self.assertEqual(
            read_reply(b"64 bytes from 192.168.0.3: icmp_seq=1 ttl=64 time=25.5 ms"),
            25.5,
        )
        self.assertEqual(
            read_reply(b"Reply from 192.168.0.3: bytes=32 time<1ms TTL=63"), 0.5
        )
        self.assertEqual(read_reply(b"64 bytes ttl=37 time=11,1 ms"), 11.1)
        self.assertIsNone(
            read_reply(
                b"1 packets transmitted, 0 received, 100% packet loss, time 900ms"
            )
        )
        self.assertIsNone(read_reply(b"Request timed out."))
        with patch("latency.ping_path", return_value="/usr/bin/ping"), patch(
            "latency.subprocess.run"
        ) as run:
            run.return_value = SimpleNamespace(
                returncode=0, stdout=b"1 bytes ttl=64 time=18.8 ms"
            )
            self.assertEqual(latency.echo("192.168.1.200"), 18.8)
            self.assertEqual(run.call_args.args[0][-1], "192.168.1.200")
            run.side_effect = PermissionError()
            self.assertIsNone(latency.echo("192.168.1.200"))
            self.assertIsNone(latency.echo("127.0.0.1"))
            self.assertRaises(ValueError, latency.echo, "203.0.113.1")
            self.assertEqual(run.call_count, 2)

    def test_existing_projects_migrate_without_overwriting_preferences(self):
        cfg = deepcopy(engine.BASE)
        del cfg["outputs"][0]["device"]["watch_latency"]
        self.assertTrue(
            validate_config(routing.migrate(cfg))["outputs"][0]["device"][
                "watch_latency"
            ]
        )
        cfg["outputs"][0]["device"]["watch_latency"] = False
        self.assertFalse(routing.migrate(cfg)["outputs"][0]["device"]["watch_latency"])
        cfg["outputs"][0]["device"]["watch_latency"] = 1
        self.assertRaises(ValueError, validate_config, cfg)


class Watcher(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.e = engine.Engine()
        self.o = fixture()
        self.e.update([self.o])
        self.m = Latency(self.e, probe=lambda _: 95.0)
        self.now = 100.0
        self.p = patch("latency.time", SimpleNamespace(monotonic=lambda: self.now))
        self.p.start()
        self.addCleanup(self.p.stop)

    async def advance(self, n, dt=1.8):
        for i in range(n):
            self.now += dt
            self.e.analyser.last = self.e.last_sound = self.now
            for room in self.e.rooms.values():
                room.health.last = self.now
            self.m.poll(self.now)
            await asyncio.gather(*(s["job"] for s in self.m.slots.values() if s["job"]))

    def state(self, k="main"):
        return self.m.status(self.e.rooms[k], self.now)["state"]

    async def test_warmup_release_silence_and_disable(self):
        self.assertEqual(self.state(), "idle")
        await self.advance(2)
        self.assertEqual(self.state(), "warming")
        await self.advance(45)
        self.assertEqual(self.state(), "warning")
        self.e.rooms["main"].health.release(self.now)
        self.assertEqual(self.state(), "idle")
        self.e.rooms["main"].health.released = False
        self.assertEqual(self.state(), "warming")
        await self.advance(48)
        self.assertEqual(self.state(), "warning")
        self.now += 1
        self.m.poll(self.now)
        self.assertFalse(self.m.slots)
        await self.advance(3)
        self.assertEqual(self.state(), "warming")
        for o, label in (
            (dict(self.o, enabled=False), "stopped"),
            (dict(self.o, device=dict(self.o["device"], watch_latency=False)), "off"),
        ):
            self.e.update([o])
            await self.advance(2)
            self.assertEqual(self.state(), label)
            self.assertFalse(self.m.slots)

    async def test_independent_controllers_and_address_change(self):
        self.m.probe = lambda h: 7.5 if h.endswith(".221") else 118.0
        aux = dict(self.o, id="aux", host="192.168.1.221")
        self.e.update([self.o, aux])
        await self.advance(46)
        self.assertEqual([self.state(), self.state("aux")], ["warning", "normal"])
        self.e.update([dict(self.o, host="192.168.1.220"), aux])
        await self.advance(2)
        self.assertEqual([self.state(), self.state("aux")], ["warming", "normal"])
        self.e.update([aux])
        await self.advance(1)
        self.assertNotIn("main", self.m.slots)

    async def test_drop_stale_result_after_switch_and_ignore_sender_interruptions(self):
        await self.advance(1)
        slot = self.m.slots["main"]
        room = self.e.rooms["main"]

        def stall(_):
            room.health.stalls += 1
            return 854

        self.m.probe = stall
        await self.m._one("main", slot, room)
        self.assertEqual(slot["evidence"].pending, [(self.now, None)])
        self.e.update([dict(self.o, host="192.168.1.221")])
        await self.m._one("main", slot, room)
        self.assertNotIn("main", self.m.slots)


class ClockControls(unittest.TestCase):
    def test_live_controls_keep_animation_and_sequence(self):
        eng = engine.Engine()
        o = fixture()
        eng.update([o])
        sink = Mock()
        a = eng.rooms["main"]
        t = 4.0
        a.tick(sink, dsp.reference(t, 0.02), t, False)
        frame = a.look
        for field, val in [
            ("brightness", 0.25),
            ("fps", 45),
            ("name", "Strip"),
            ("device", dict(o["device"], hold_ms=5000, watch_latency=False)),
        ]:
            old = frame.elapsed
            seq = a.seq
            o = dict(o, **{field: val})
            eng.update([o])
            t += 0.035
            a = eng.rooms["main"]
            a.tick(sink, dsp.reference(t, 0.02), t, False)
            self.assertIs(a.look, frame)
            self.assertGreater(frame.elapsed, old)
            self.assertEqual(sink.sendto.call_args.args[0][1], seq)
            self.assertLessEqual(a.previous.max(), 64)
        eng.update([dict(o, effect="spectrum")])
        self.assertIsNot(eng.rooms["main"].look, frame)
        self.assertEqual(eng.rooms["main"].seq, a.seq)

    def test_slow_draw_cannot_cause_a_catch_up_burst(self):
        o = engine.Output(fixture(fps=60))
        sink = Mock()
        with patch(
            # Before draw, after draw and after dispatch. Same 14 ms budget.
            "engine.time", SimpleNamespace(monotonic=Mock(side_effect=[20.0, 20.014, 20.014]))
        ):
            o.tick(sink, dsp.reference(1, 0.02), 20.0, False)
        self.assertGreaterEqual(o.next - 20.014, 0.01249)
        o.tick(sink, dsp.reference(2, 0.02), 20.017, False)
        self.assertEqual(sink.sendto.call_count, 1)

    def test_consistent_heavier_look_still_reaches_budget(self):
        out = engine.Output(fixture(fps=60))
        stamps = []
        now = 40.0

        def done(*args):
            nonlocal now
            now += 0.006
            stamps.append(now)

        with patch("engine.time", SimpleNamespace(monotonic=lambda: now)):
            for i in range(150):
                now = max(now, out.next)
                out.tick(
                    SimpleNamespace(sendto=done), dsp.reference(1, 0.016), now, False
                )
        self.assertLess(max(abs(g - 1 / 60) for g in np.diff(stamps[40:])), 0.0001)
        self.assertGreater(min(np.diff(stamps)), 0.012)

    def test_compact_dashboard_does_no_preview_rendering(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as d:
            a = SpinFX(Path(d))
            a.engine.update([engine.DEFAULT])
            ctx = dict(
                look=engine.Look(engine.DEFAULT), last=3, compact=True, demo=True
            )
            with patch.object(
                ctx["look"], "render", side_effect=AssertionError("unexpected preview")
            ):
                state = a.frame(ctx)
            self.assertTrue(state["compact"])
            self.assertEqual(state["pixels"], "")
            self.assertEqual(state["outputs"][0]["latency"]["state"], "stopped")
            self.assertEqual(state["outputs"][0]["sent_frames"], 0)


if __name__ == "__main__":
    unittest.main()
