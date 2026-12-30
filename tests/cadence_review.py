"""Compare deterministic dispatches and timed renders in a checked-out SpinFX release."""

import sys, json, time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from copy import deepcopy
import numpy as np

sys.path.insert(
    0,
    str(
        Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1])
        / "spinfx"
    ),
)
import engine, dsp
from app import VERSION
from engine import DEFAULT, EFFECTS, Look, Engine
from dsp import reference


def replay(ms):
    o = deepcopy(DEFAULT)
    o.update(pixels=180, mode="rgbw", effect="energy", enabled=True, host="127.0.0.1")
    e = Engine()
    e.update([o])
    room = e.rooms["main"]
    t = 10.0
    arrivals = []

    def deliver(*_):
        nonlocal t
        t += ms[len(arrivals) % len(ms)] / 1000
        arrivals.append(t)

    with patch.object(engine, "time", SimpleNamespace(monotonic=lambda: t)):
        for i in range(200):
            t = max(t, room.next)
            room.tick(SimpleNamespace(sendto=deliver), reference(t, 0.016), t, False)
    gaps = np.diff(arrivals) * 1000
    return [
        round(float(x), 3) for x in [np.min(gaps), np.max(gaps), 1000 / np.mean(gaps)]
    ]


def live_edit():
    o = deepcopy(DEFAULT)
    o.update(pixels=180, mode="rgbw", effect="energy", enabled=True, host="127.0.0.1")
    e = Engine()
    e.update([o])
    a = e.rooms["main"]
    a.tick(SimpleNamespace(sendto=lambda *_: None), reference(0, 0.016), 10, False)
    e.update([dict(o, brightness=0.31)])
    b = e.rooms["main"]
    return {
        "kept_clock": b.next == a.next,
        "kept_state": b.look is a.look,
        "kept_sequence": b.seq == a.seq,
    }


def render():
    runs = {}
    for n, r, profile in [(180, 1, "rgbw"), (512, 16, "rgb")]:
        samples = []
        keys = set()
        for effect in EFFECTS:
            o = deepcopy(DEFAULT)
            o.update(pixels=n, rows=r, mode=profile, effect=effect["id"])
            look = Look(o)
            for i in range(18):
                data = reference(i / 60, 1 / 60)
                start = time.perf_counter()
                out = look.render(data, 1 / 60)
                finish = time.perf_counter()
                assert out.shape == (n, len(profile)) and out.dtype == np.uint8
                if i > 1:
                    samples.append((finish - start) * 1000)
                keys.add(o["effect"])
        runs[str(n)] = {
            "effects": len(keys),
            "frames": 18 * len(keys),
            "median_p95_p99_max_ms": np.percentile(samples, [50, 95, 99, 100])
            .round(3)
            .tolist(),
        }
    return runs


if __name__ == "__main__":
    print(
        json.dumps(
            {
                "version": VERSION,
                "edits": live_edit(),
                "regular": replay([0.8]),
                "occasional14ms": replay([0.8] * 19 + [14]),
                "regular6ms": replay([6]),
                "render": render(),
            },
            indent=2,
        )
    )
