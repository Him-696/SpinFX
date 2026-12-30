"""Thread CPU cost for eight independent 120-pixel RGBW ranges.

Run with python tests/strip_cpu.py. This simulates ten seconds at 60 Hz.
It measures drawing and DDP packet construction only. It does not simulate
network transit, driver scheduling or the controller's physical refresh.
"""

from time import thread_time_ns

import numpy as np

from test_strips import STEP, dsp, engine, mixed_eight


def main():
    look = engine.Look(mixed_eight())
    costs = []
    active = np.zeros(8, dtype=bool)
    for i in range(600):
        a = dsp.reference(i * STEP, STEP)
        start = thread_time_ns()
        pixels = look.render(a, STEP)
        packets = list(engine.packets(pixels, 1))
        costs.append((thread_time_ns() - start) / 1e6)
        active |= pixels.reshape(8, 120, 4).any(axis=(1, 2))
        assert len(packets) == 3 and [p[0] for p in packets] == [64, 64, 65]
        assert b"".join(p[10:] for p in packets) == pixels.tobytes()
    assert active.all()
    budget = STEP * 1000
    print("Eight 120-pixel RGBW runs, 600 synthetic frames, 1,800 DDP packets.")
    print("Thread CPU ms per frame p50/p95/p99/max", np.round(np.percentile(costs, [50, 95, 99, 100]), 3))
    print(f"Mean CPU {np.mean(costs):.3f} ms, {np.mean(costs)/budget:.1%} of one core at 60 fps.")
    print("Frames over one 60 Hz interval in thread CPU time", int((np.array(costs) > budget).sum()))


if __name__ == "__main__":
    main()
