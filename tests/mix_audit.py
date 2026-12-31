"""Optional pixel comparisons for Sound mix.

Run python tests/mix_audit.py for the whole catalogue or pass a subset such
as python tests/mix_audit.py solo mixed energy spectrum. The four modes are
solo, mixed, all and leak. Only synthetic analysis frames are used.

Each pair uses the same selection, effect, random seed and frame timing.
Changing one input upstream prevents an animation on a timer from passing
as a sound response. No player, network, files or device are needed.
"""

from functools import lru_cache
import math
import os
from pathlib import Path
import sys
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))

import numpy as np

import dsp
import engine
import music_signals


FEATURES = ("beat", "downbeat", "transient", "spectrum", "loudness")
NAMES = (*dsp.KEYS, *FEATURES)
MODES = ("solo", "mixed", "all", "leak")
ALL = 511
RAW = 15
DT = 1 / 40
BINS = np.arange(16)
EVENTS = (
    ("beat", 16, (4, 23)),
    ("bar", 32, (10, 30)),
    ("peak", 64, (7, 18, 26)),
)


@lru_cache(maxsize=100)
def track(active, profile="moving"):
    """Inject controlled Sendspin features into the scheduled cue tracker."""
    sequence = []
    rhythm = music_signals.Rhythm()
    for j in range(36):
        t = j * DT
        usec = round(t * 1e6)
        meters = [
            .22 + .065 * math.sin(.31 * j + 1.4 * i) if active & (1 << i) else 0.
            for i in range(4)
        ]
        # Use a quiet, unselected carrier for music-only tests. Real PCM
        # silence has zero RMS and should not trigger even a scheduled cue.
        if not active & RAW and profile != "silent":
            meters = [.05, .06, .045, .085]
        raw = np.repeat(meters, (2, 3, 6, 5))
        cues = dict(available=("beat", "bar", "peak", "spectrum", "loudness"),
                    epoch=7, playhead=usec)
        early = profile == "early"
        for wire, mask, steps in EVENTS:
            if active & mask and j in steps and (not early or j < 20):
                cues[wire] = (usec, .85 if wire == "peak" else 1.)
        bins = np.zeros(16)
        if active & 128 and 2 <= j < 31 and (not early or j < 20):
            centre = (j - 2) * .5
            if profile == "reverse":
                centre = 15 - centre
            envelope = .55 + .35 * math.cos(.42 * j)
            bins = envelope * (.13 + .87 * np.exp(-.25 * (BINS - centre)**2))
        volume = 0.
        # The second loudness rise starts at frame 17, before the next beat.
        if active & 256 and 2 <= j < 32 and (not early or j < 17):
            volume = .78 * math.sin((j - 2) * math.pi / 15)**2
        cues.update(loudness=(usec, volume), spectrum=(usec, bins.tolist()))
        data = dict(
            zip(dsp.KEYS, meters), beat=0., onset=False, level=max(meters),
            rms=max(meters) * .2, spectrum=raw, wave=np.zeros(128),
            markers=cues, pitch=0., attack_at=t,
        )
        sequence.append(rhythm.update(data, t))
    return sequence


def render(effect, mask, active, profile="moving", gain=None):
    matrix = effect["layout"] == "matrix"
    config = dict(engine.DEFAULT, effect=effect["id"], react_bands=mask,
                  pixels=256 if matrix else 180, rows=16 if matrix else 1,
                  mode="rgb", brightness=.8)
    if gain is not None:
        config["signal_gains"] = gain
    look = engine.Look(config)
    images = [look.render(frame, DT) for frame in track(active, profile)]
    return np.stack(images).astype(np.int16)


def deltas(on, off):
    """Return peak change, peak spatial mean and frames over a small threshold."""
    diff = np.max(np.abs(on - off), axis=-1)
    peak = diff.max(axis=1)
    return int(peak.max()), round(float(diff.mean(axis=1).max()), 3), int((peak >= 8).sum())


def audit(effect, modes):
    points = []

    def compare(name, key, main, control, expect="change"):
        points.append((name, key, effect["id"], expect, *deltas(main, control)))

    if "solo" in modes:
        for i, name in enumerate(FEATURES):
            bit = 16 << i
            single = render(effect, bit, bit)
            compare("solo", name, single, render(effect, bit, 0, "silent"))
            cut = 17 if bit == 256 else 20
            early = render(effect, bit, bit, "early")
            compare("second change", name, single[cut:], early[cut:])
            if bit == 128:
                compare("bin shape", name, single, render(effect, bit, bit, "reverse"))
    if "mixed" in modes:
        for i, name in enumerate(FEATURES):
            enabled = (16 << i) | RAW
            compare("four bands plus", name, render(effect, enabled, enabled),
                    render(effect, enabled, RAW))
    if "all" in modes:
        everything = render(effect, ALL, ALL)
        for i, name in enumerate(NAMES):
            compare("all nine less one", name, everything, render(effect, ALL, ALL ^ (1 << i)))
    if "leak" in modes:
        for i, name in enumerate(FEATURES):
            bit = 16 << i
            quiet = render(effect, bit, 0)
            compare("excluded", name, render(effect, bit, ALL ^ bit), quiet, "same")
            muted = render(effect, bit, ALL, gain=[0.] * 5)
            compare("zero gain", name, muted, quiet, "same")
    return points


def summary(results):
    groups = dict.fromkeys((row[0], row[1]) for row in results)
    failed, soft = [], []
    for mode, name in groups:
        items = [r for r in results if (r[0], r[1]) == (mode, name)]
        failures = [r for r in items if (r[4] == 0) != (r[3] == "same")]
        faint = [r for r in items if r[3] == "change" and r[4] > 0 and (r[4] < 8 or r[6] < 2)]
        failed.extend(failures)
        soft.extend(faint)
        floor = min(items, key=lambda r: r[4])
        median = np.median([r[4] for r in items])
        print(f"{mode:20} {name:10} {len(items)-len(failures)}/{len(items)} "
              f"min {floor[4]} ({floor[2]}) median {median:.0f}, very weak {len(faint)}")
    for row in failed[:32]:
        print("NO RESPONSE / LEAK", row)
    for row in soft[:16]:
        print("FAINT", row)
    print(f"{len(results)} comparisons, {len(failed)} failures, {len(soft)} faint differences")
    return len(failed)


def main(args):
    modes = [arg for arg in args if arg in MODES] or MODES
    wanted = set(args) - set(MODES)
    unknown = wanted - {e["id"] for e in engine.EFFECTS}
    if unknown:
        raise SystemExit("Unknown effects or modes " + ", ".join(sorted(unknown)))
    effects = [e for e in engine.EFFECTS if not wanted or e["id"] in wanted]
    cases = []
    stamp = time.monotonic()
    for i, effect in enumerate(effects, 1):
        cases.extend(audit(effect, modes))
        if i % 25 == 0:
            print(f"{i} effects in {time.monotonic()-stamp:.2f} s", flush=True)
    failed = summary(cases)
    print("Finished", len(effects), "effects in", round(time.monotonic()-stamp, 2), "s")
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
