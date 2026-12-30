"""Deterministic multi-rate integration test. All UDP writes go to a memory sink."""

import base64
from contextlib import ExitStack, nullcontext
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import app, engine, audio_input, dsp, composer
from receivers import Receivers


def test_scheduler():
    with TemporaryDirectory() as directory, ExitStack() as stack:
        now = 100.0
        timer = NS(monotonic=lambda: now)
        for mod in (app, engine, audio_input, dsp):
            stack.enter_context(patch.object(mod, "time", timer))
        writes = []
        sink = NS(setblocking=lambda flag: None, sendto=lambda data, addr: writes.append(data))
        sockets = NS(AF_INET=0, SOCK_DGRAM=0, socket=lambda *args: nullcontext(sink))
        stack.enter_context(patch.object(engine, "socket", sockets))
        studio = app.SpinFX(Path(directory))
        renderer = studio.engine
        studio.audio = Receivers(renderer.analyser.accept, dict(visualizer=True))
        renderer.markers = studio.audio.markers
        src = studio.audio.main
        src._running = True
        timing = src.timing
        timing.start(NS(types=("beat","peak"), tracks_downbeats=True))
        cues = []
        for i in range(9):
            t = 240000 + i * 245000
            cues.append(NS(timestamp_us=t, is_downbeat=i%4 == 0))
            cues.append(NS(timestamp_us=t+50000, is_downbeat=None, peak_strength=219))
        timing.receive(cues * 2)
        layers = [dict(composer.describe()["layer"], source="all", trigger=key+"_strict", threshold=2)
                  for key in ("beat", "bar", "peak")]
        composition = dict(name="Test",layout="strip",layers=layers)
        config = dict(engine.DEFAULT, composition=composition, enabled=True, host="192.168.1.1")
        renderer.rooms = {hz: engine.Output(dict(config, fps=hz)) for hz in (15, 30, 60, 100)}
        monitors = {hz: dict(look=engine.Look(config),last=now, onset=0) for hz in (6, 15, 22, 30)}
        preview = {hz: False for hz in monitors}
        rng = np.random.default_rng(42)
        hop, cleared = 0, False

        def advance(delay):
            nonlocal hop, now, cleared
            if not cleared and now >= 101.69:
                # Cancel the final three beats before their deadlines.
                src._stream_clear(NS(payload=NS(roles=["player", "visualizer"])))
                cleared = True
                # A late old beat must be rejected even if it arrives after clear.
                timing.receive([NS(timestamp_us=1650000, is_downbeat=False)])
            if now >= 100 + hop/60:
                timing.play(round(hop * 1e6 / 60))
                src._emit("sendspin", rng.normal(0, .3, 800), 48000)
                hop += 1
            for hz, ctx in monitors.items():
                if now >= ctx["last"] + 1/hz:
                    frame = studio.frame(ctx)
                    preview[hz] |= any(base64.b64decode(frame["pixels"]))
            now += min(.0025, max(.0001, delay))

        renderer.finish = NS(is_set=lambda: now >= 102.8, wait=advance)
        renderer.loop()
        assert writes and all(preview.values())
        assert timing.totals["late"] == 1
        for label, looks in [
            ("Output", {hz: room.look for hz, room in renderer.rooms.items()}),
            ("Monitor", {hz: ctx["look"] for hz, ctx in monitors.items()}),
        ]:
            for hz, look in looks.items():
                hits = [l.hits for l in look.state["composer"][-1]]
                print(label, hz, "fps", hits)
                assert hits == [6, 2, 6], (label, hz, hits)
                assert not any(l.events for l in look.state["composer"][-1])


if __name__ == "__main__":
    test_scheduler()
