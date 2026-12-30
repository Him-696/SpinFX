"""Drive three local simulated controllers and compare receive timing to the clock."""

import os, threading, sys, time, socket
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
from engine import Engine, DEFAULT
import numpy as np

sinks = []
for i in range(3):
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    rx.bind((f"127.0.0.{i + 1}", 4048))
    rx.settimeout(0.1)
    sinks.append(rx)
stats = [dict(total=0, frames=0, bad=0, changed=0) for _ in sinks]
quit = threading.Event()
times = [[], [], []]
clock = []


def sample_clock():
    while not quit.is_set():
        clock.append(time.monotonic())
        time.sleep(0.005)


threading.Thread(target=sample_clock, daemon=True).start()


def recv(i):
    rx = sinks[i]
    pos = 0
    prev = None
    frame = b""
    while not quit.is_set():
        try:
            msg = rx.recv(2048)
        except TimeoutError:
            continue
        stats[i]["total"] += 1
        if int.from_bytes(msg[4:8], "big") != pos:
            stats[i]["bad"] += 1
        frame += msg[10:]
        pos += len(msg) - 10
        if msg[0] & 1:
            if pos != [600 * 3, 256 * 4, 450 * 3][i]:
                stats[i]["bad"] += 1
            times[i].append(time.monotonic())
            stats[i]["frames"] += 1
            stats[i]["changed"] += int(prev != frame)
            prev = frame
            frame = b""
            pos = 0


threads = [threading.Thread(target=recv, args=(i,), daemon=True) for i in range(3)]
for t in threads:
    t.start()
engine = Engine()
engine.update(
    [
        dict(
            DEFAULT,
            host=f"127.0.0.{k + 1}",
            id=str(k),
            enabled=True,
            pixels=n,
            mode=m,
            rows=r,
            effect=(
                ("mix_ricochet", "mix_glasshouse", "mix_antenna")[k]
                if os.getenv("SPINFX_TEST_ENSEMBLE")
                else e
            ),
            react_bands=(5, 10, 15)[k],
        )
        for k, (n, m, r, e) in enumerate(
            [
                (600, "rgb", 1, "line_negative"),
                (256, "rgbw", 16, "grid_plan"),
                (450, "white", 1, "line_ink"),
            ]
        )
    ]
)
engine.worker.start()
start = time.monotonic()
j = 0
rng = np.random.default_rng(9416)
while time.monotonic() - start < 12:
    av = 0.05 + 0.35 * np.exp(-0.16 * (j % 27))
    engine.analyser.accept(rng.uniform(-av, av, 800), 48000)
    j += 1
    time.sleep(max(0, start + j / 60 - time.monotonic()))
cutoff = time.monotonic()
sender = engine.status()
time.sleep(2)
engine.close()
quit.set()
for t in threads:
    t.join()
for rx in sinks:
    rx.close()
print("Loopback receiver counters incl. release", stats, flush=True)
assert all(e["frames"] > 500 and not e["bad"] for e in stats)
print("Measured sender window", sender, flush=True)
for name, stamps in zip(("RGB", "RGBW", "White", "Host timer"), times + [clock]):
    stamps = [t for t in stamps if t <= cutoff]
    delta = np.diff(stamps)
    print(
        name,
        len(stamps),
        "gaps ms p50, p95, p99, max",
        np.round(np.percentile(delta * 1000, [50, 95, 99, 100]), 2),
        "over 80 ms",
        [
            (round(float(stamps[j] - start), 2), round(float(delta[j] * 1000)))
            for j in np.where(delta > 0.08)[0][:12]
        ],
        flush=True,
    )
