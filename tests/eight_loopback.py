"""Exercise all eight SpinFX outputs together on a local machine.

Run from the release root with `python tests/eight_loopback.py`. Four WLED
receivers listen on 127.0.0.120–123:4048 and four Govee receivers on
127.0.0.124–127:4003. Each group listens for kick, bass, mids and treble
on separate outputs. Generated PCM drives the regular engine. No app data,
controller discovery or external devices are used.
"""

from contextlib import ExitStack
from copy import deepcopy
import ipaddress
from pathlib import Path
import selectors
import socket
import struct
import sys
import threading
import time

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import app, engine, govee
from test_govee import decode


def project():
    cfg = deepcopy(engine.BASE)
    cfg["outputs"] = []
    for i in range(8):
        o = deepcopy(engine.DEFAULT)
        o.update(
            id=f"room{i}",
            name=f"Room {i + 1}",
            enabled=True,
            host=f"127.0.0.{120 + i}",
            protocol="govee" if i >= 4 else "wled",
            mode=("rgbw", "rgb", "white", "rgb")[i % 4],
            # The matrix needs two DDP packets per frame.
            pixels=512 if i == 1 else 180,
            rows=16 if i == 1 else 1,
            effect="mix_zone_gold",
            react_bands=1 << (i % 4),
            brightness=0.79,
        )
        o["device"].update(hold_ms=500, watch_latency=False)
        cfg["outputs"].append(o)
    return app.validate_config(cfg)


def capture(cfg):
    outputs = cfg["outputs"]
    packets = [[] for _ in outputs]
    done = threading.Event()
    system = engine.Engine()
    with ExitStack() as stack:
        selector = stack.enter_context(selectors.DefaultSelector())
        for i, o in enumerate(outputs):
            if not ipaddress.IPv4Address(o["host"]).is_loopback:
                raise ValueError("This test permits only loopback addresses.")
            rx = stack.enter_context(socket.socket(socket.AF_INET, socket.SOCK_DGRAM))
            rx.bind((o["host"], govee.PORT if o["protocol"] == "govee" else 4048))
            rx.setblocking(False)
            selector.register(rx, selectors.EVENT_READ, i)

        def collect():
            while not done.is_set():
                for key, _ in selector.select(0.05):
                    packets[key.data].append(key.fileobj.recv(2048))

        receiver = threading.Thread(target=collect, daemon=True)
        system.update(outputs, cfg["analysis"])
        receiver.start()
        stack.callback(receiver.join)
        stack.callback(done.set)
        system.worker.start()
        stack.callback(system.close)
        start = time.monotonic()
        rng = np.random.default_rng(111)
        for n in range(300):
            level = 0.025 + 0.32 * np.exp(-0.15 * (n % 27))
            system.analyser.accept(rng.uniform(-level, level, 800), 48000)
            time.sleep(max(0, start + (n + 1) / 60 - time.monotonic()))
        elapsed = time.monotonic() - start
        time.sleep(2)
        counts = [len(stream) for stream in packets]
        time.sleep(0.5)
        assert counts == [len(stream) for stream in packets], "Traffic after silence"
        assert receiver.is_alive() and system.worker.is_alive()
        status = system.status()
    return packets, status, elapsed


def count_ddp(o, stream):
    channels = 4 if o["mode"] == "rgbw" else 3
    size = o["pixels"] * channels
    frames = offset = 0
    seq = 1
    for payload in stream:
        flags, number, kind, dest, pos, length = struct.unpack("!BBBBIH", payload[:10])
        assert number == seq and kind == (27 if channels == 4 else 11) and dest == 1
        assert pos == offset and len(payload) == 10 + length and 0 < length <= 1440
        seq = seq % 15 + 1
        offset += length
        assert flags == (65 if offset == size else 64)
        if flags == 65:
            frames += 1
            offset = 0
    assert offset == 0 and frames > 80, o["id"]
    return frames


def main():
    cfg = project()
    packets, status, elapsed = capture(cfg)
    for o, stream, row in zip(cfg["outputs"], packets, status, strict=True):
        assert row["id"] == o["id"] and not row["error"] and not row["send_errors"]
        assert row["releases"] == 1 and row["send_state"] == "Released after silence"
        if o["protocol"] == "govee":
            # decode checks that only the documented whole-light RGB command arrived.
            colours = [decode(payload) for payload in stream]
            assert len(set(colours)) > 2
            assert len(colours) <= 1 + (elapsed + 0.7) * govee.MAX_HZ
            frames = len(colours)
        else:
            frames = count_ddp(o, stream)
        assert frames == row["sent_frames"], (o["id"], frames, row)
        print(o["id"], o["protocol"], "mask", o["react_bands"], "received", frames)


if __name__ == "__main__":
    main()
