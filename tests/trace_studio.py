"""Run the local closed-studio check with monotonic timing probes (test process only).
Optional positional argument is the directory of another SpinFX distribution.
"""

from pathlib import Path
import gc, sys, time, json, asyncio, tempfile, threading
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
if len(sys.argv) > 1:
    sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "spinfx"))
import app, engine, closed_studio
from send_health import SendHealth


def main():
    sent, draw, timer, arrived = [], [], [], []
    sent0, render0, arrive0 = (
        SendHealth.sent,
        engine.Look.render,
        closed_studio.Sink.datagram_received,
    )

    def log_sent(self, now, image, same, *parts):
        sent.append(now)
        return sent0(self, now, image, same, *parts)

    def log_render(self, a, dt, preview=False):
        if preview:
            return render0(self, a, dt, preview)
        t = time.monotonic()
        cpu = time.thread_time()
        y = render0(self, a, dt, preview)
        draw.append((time.monotonic(), time.monotonic() - t, time.thread_time() - cpu))
        return y

    def log_arrive(self, data, addr):
        arrived.append(time.monotonic())
        return arrive0(self, data, addr)

    def check_timer():
        while not stop.is_set():
            timer.append(time.monotonic())
            time.sleep(0.005)

    pauses = []

    def record_gc(phase, info):
        now = time.monotonic()
        if phase == "start":
            record_gc.start = now
        elif hasattr(record_gc, "start") and now - record_gc.start > 0.002:
            pauses.append(
                (
                    record_gc.start,
                    now,
                    info["generation"],
                    threading.current_thread().name,
                )
            )

    gc.callbacks.append(record_gc)
    stop = threading.Event()
    thread = threading.Thread(target=check_timer, daemon=True)
    SendHealth.sent = log_sent
    engine.Look.render = log_render
    closed_studio.Sink.datagram_received = log_arrive
    thread.start()
    try:
        with tempfile.TemporaryDirectory() as root:
            asyncio.run(closed_studio.run(Path(root)))
    finally:
        gc.callbacks.remove(record_gc)
        stop.set()
        thread.join()
        SendHealth.sent = sent0
        engine.Look.render = render0
        closed_studio.Sink.datagram_received = arrive0
    t0 = arrived[-1] - 31.9

    def gaps(a):
        return np.diff(np.array([t for t in a if t >= t0])) * 1.0e3

    def stats(a):
        return np.round(np.percentile(a, [50, 95, 99, 100]), 3).tolist()

    gap = gaps(arrived)
    end = arrived[int(np.argmax(gap)) - len(gap)]
    start = end - max(gap) * 0.001

    def overlaps(seq):
        return round(
            max(
                (b - a) * 1000 for a, b in zip(seq, seq[1:]) if a <= end and b >= start
            ),
            2,
        )

    print(
        json.dumps(
            dict(
                version=app.VERSION,
                frames=[len(sent), len(arrived)],
                collections_over_2ms=[
                    dict(
                        ms=round((b - a) * 1e3, 2),
                        gen=g,
                        thread=n,
                        in_longest_gap=bool(a <= end and b >= start),
                    )
                    for a, b, g, n in pauses
                    if a >= t0
                ],
                p50_p95_p99_max_ms=dict(
                    transmit=stats(gaps(sent)),
                    receive=stats(gap),
                    host=stats(gaps(timer)),
                    render=stats([dt * 1.0e3 for t, dt, cost in draw if t >= t0]),
                ),
                at_longest_receipt_gap=dict(
                    sender=overlaps(sent),
                    render_cpu_ms=max(
                        [
                            round(cost * 1.0e3, 3)
                            for t, dt, cost in draw
                            if start <= t <= end + 0.004
                        ]
                        or [None]
                    ),
                    host=overlaps(timer),
                    draw=max(
                        [
                            round(dt * 1.0e3, 2)
                            for t, dt, cost in draw
                            if start <= t <= end + 0.004
                        ]
                        or [None]
                    ),
                ),
            )
        )
    )


if __name__ == "__main__":
    main()
