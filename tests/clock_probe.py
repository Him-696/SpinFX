"""A separate interpreter samples monotonic time, independent of the app's GIL.

No packet, deadline or pass limit is adjusted. A long simultaneous interval
can point to scheduling pressure, but does not identify its cause.
"""

import asyncio
from contextlib import asynccontextmanager
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time


def compare(clock, arrivals):
    """Compare full probe intervals with the window and its worst receipt gap."""
    if len(arrivals) < 2:
        return None
    if not clock or clock[0] > arrivals[0] or clock[-1] < arrivals[-1]:
        raise RuntimeError("Independent clock did not cover all measured arrivals")
    start, end = max(zip(arrivals, arrivals[1:]), key=lambda pair: pair[1] - pair[0])
    peak = during = overlap = 0.0
    for a, b in zip(clock, clock[1:]):
        if b <= arrivals[0] or a >= arrivals[-1]:
            continue
        peak = max(peak, b - a)
        shared = min(b, end) - max(a, start)
        if shared > 0:
            during = max(during, b - a)
            overlap = max(overlap, shared)
    return dict(
        target_ms=5,
        max_interval_ms=round(1000 * peak, 3),
        max_interval_at_worst_receive_ms=round(1000 * during, 3),
        max_overlap_ms=round(1000 * overlap, 3),
    )


def sample(folder):
    stop = folder / "stop"
    clock = [time.monotonic()]
    (folder / "ready").touch()
    while True:
        for _ in range(10):
            time.sleep(0.005)
            clock.append(time.monotonic())
        if stop.exists():
            break
        if clock[-1] - clock[0] > 180:
            raise TimeoutError("Independent clock outlived its test")
    clock.append(time.monotonic())
    (folder / "clock.json").write_text(json.dumps(clock), encoding="ascii")


@asynccontextmanager
async def clock_probe():
    # A private file written once at shutdown avoids a pipe filling during
    # playback. Start before the fixture and collect after snapshotting receipt.
    with TemporaryDirectory() as name:
        folder = Path(name)
        child = subprocess.Popen(
            [sys.executable, "-ISB", str(Path(__file__).resolve()), name],
            stdin=subprocess.DEVNULL,
        )
        try:
            deadline = time.monotonic() + 10
            while not (folder / "ready").exists():
                if child.poll() is not None or time.monotonic() >= deadline:
                    raise RuntimeError("Independent clock failed to start")
                await asyncio.sleep(0.01)

            async def report(arrivals):
                (folder / "stop").touch()
                if await asyncio.to_thread(child.wait, timeout=10):
                    raise RuntimeError("Independent clock failed to finish")
                samples = json.loads((folder / "clock.json").read_text(encoding="ascii"))
                return compare(samples, arrivals)

            yield report
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)


if __name__ == "__main__":
    sample(Path(sys.argv[1]))
