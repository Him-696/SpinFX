"""Compare final LED frames after identical histories with and without individual sounds.

Run with Python and the SpinFX dependencies. The optional directory argument points
to a stock release root, for example a separate copy of 0.9.4. No socket, music
player or stored audio is used. Results go to stdout as newline-delimited JSON.
"""

from pathlib import Path
from copy import deepcopy
import argparse, sys, json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import math

RATE = 44100
FPS = 60
D = 1 / FPS
LANES = ("kick", "bass", "mid", "treble", "broad")
HOP = RATE // FPS
LABELS = [4, 0, 2, 1, 3, 4, 2, 0, 4, 1, 3, 4, 0, 1, 2, 3, 4, 4]
STEPS = [23, 19, 26, 21, 22, 20, 25, 19, 26, 21, 23, 20, 25, 19, 26, 22, 23, 21]
EDGE = np.cumsum([60] + STEPS[:-1]).tolist()
TOTAL = 60 + sum(STEPS) + 120
ENDS = TOTAL - 120
WINDOW = 10


def stimulus(seed, dense):
    """Unpitched test transients and test frequencies. Two different bed levels."""
    rng = np.random.default_rng(seed)
    bed = np.zeros(HOP * TOTAL)
    t = np.arange(ENDS * HOP - 42 * HOP) / RATE
    whole = 0
    for hz in [60, 132, 193, 296, 590, 945, 1560, 2376, 3508, 5790, 8680, 11773]:
        whole += np.sin(t * hz * 2 * np.pi + rng.random() * 6.28)
    q = np.where(t < (EDGE[11] - 42) / FPS, 0.0026, 0.013)
    if dense:
        # More constant energy under the same transients. The alternative
        # contains exactly the same interference as the original.
        q = 0.042 * (
            1 + 0.09 * np.sin(2 * np.pi * t * 0.7) + 0.08 * np.cos(2 * np.pi * t * 2.61)
        )
    bed[42 * HOP : ENDS * HOP] = q * (whole + rng.standard_normal(len(t)) * 0.44)
    full = bed.copy()

    for i, (kind, start) in enumerate(zip(LABELS, EDGE)):
        t = np.arange(16 * HOP) / RATE
        band = [
            (52, 62),
            (120, 174),
            (690, 1180),
            (5420, 8110),
            (60, 158, 707, 1330, 4750, 7750),
        ][kind]
        a = sum(
            np.sin(2 * np.pi * f * t + rng.random() * 6.28) for f in band
        ) / math.sqrt(len(band))
        if kind == 4:
            a = 0.68 * a + 0.30 * rng.standard_normal(len(t))
        wave = (
            (0.47 if i % 3 else 0.38)
            * a
            * np.exp(-t / 0.091)
            * np.minimum(1, t / 0.002)
        )
        full[start * HOP : start * HOP + len(t)] += wave

    return full, bed


def features(pcm, stop):
    ana = dsp.Analyser()
    ana.configure(engine.BASE["analysis"])
    result = []
    for i in range(stop):
        time_pt = 100 + i * D
        ana.accept(np.clip(pcm[i * HOP : (i + 1) * HOP], -1, 1), RATE)
        ana.last = ana.hop_60 = time_pt
        result.append(ana.read(time_pt, D, clocked=True))
    return result


def prepare(seed, dense):
    global FULL, OMIT
    raw, soft = stimulus(seed, dense)
    FULL = features(raw, TOTAL)
    OMIT = {}
    for j in EDGE:
        alt = raw[: (j + WINDOW) * HOP].copy()
        alt[j * HOP :] = soft[j * HOP : (j + WINDOW) * HOP]
        OMIT[j] = features(alt, j + WINDOW)[j:]
    return [sum(int(v["onset"]) for v in FULL[j : j + WINDOW]) for j in EDGE]


def view(frames):
    data = np.stack(frames).astype("float32")
    if data.shape[-1] == 4:
        data = np.minimum(255, data[:, :, :3] + data[:, :, 3:4])
    return data / 255


def delta(a, b):
    return np.abs(a - b).max(axis=-1)


def test(job):
    key, name, kind, N, R, mode, preset = job
    o = deepcopy(engine.DEFAULT)
    o.update(
        effect=key, pixels=N, rows=R, mode=mode, fps=FPS, brightness=1.0, details={}
    )
    if preset:
        o.update(deepcopy(preset))
    l = engine.Look(o)
    frames = []
    contrast = []
    for i, v in enumerate(FULL):
        if i in OMIT:
            shadow = deepcopy(l)
            omitted = view([shadow.render(u, D) for u in OMIT[i]])
            # A clone on the identical next input must not generate a difference.
            control = deepcopy(l).render(v, D)
        f = l.render(v, D)
        assert f.shape == (N, len(mode)) and f.dtype == np.uint8
        if i in OMIT:
            assert np.array_equal(f, control), key
        frames.append(f.copy())
        if i - WINDOW + 1 in OMIT:
            scored = view(frames[-WINDOW:])
            diff = delta(scored, omitted)
            scale = np.maximum(scored, omitted).max(axis=-1)
            peak = diff.mean(axis=1)
            j = int(peak.argmax())
            dif = diff[j]
            contrast.append(
                [
                    float(peak[j]),
                    float(dif.mean() / max(0.04, scale[j].mean())),
                    float((dif >= 0.10).mean()),
                    float(peak[:5].max()),
                    float((peak >= 0.025).sum()),
                    float(dif.max()),
                ]
            )
    frame = view(frames)
    levels = frame.max(axis=-1).mean(axis=-1)
    deltas = delta(frame[1:], frame[:-1]).mean(axis=1)
    dynamic = levels[60:ENDS]
    after = levels[-30:]
    idle = levels[:40]
    motion = deltas[60:ENDS]
    moving = np.mean([np.mean(deltas[j - 1 : j + 6]) for j in EDGE])
    rest = np.mean([np.mean(deltas[j - 8 : j - 1]) for j in EDGE])
    scale = max(0.005, dynamic.mean())
    rel = max(0.001, motion.mean())
    tests = np.array(contrast)
    avg = tests.mean(axis=0)
    rise = np.array([levels[j : j + 10].max() - levels[j - 4 : j].mean() for j in EDGE])
    steady = engine.Look(o)
    frozen = dict(FULL[EDGE[12] - 3], onset=False, beat=0.0)
    constant = view([steady.render(frozen, D) for _ in range(FPS * 3)])
    travel = float(delta(constant[65:], constant[60:-5]).mean())
    r = dict(
        steady=travel,
        key=key,
        name=name,
        layout=kind,
        n=N,
        area=avg[0],
        ratio=avg[1],
        spread=avg[2],
        early=avg[3],
        pct=np.mean((tests[:, 0] >= 0.03) & (tests[:, 2] >= 0.06)),
        loud=tests[-6:, 0].mean(),
        broad=tests[np.array(LABELS) == 4, 0].mean(),
        brilliance=float(np.quantile(dynamic, 0.9)),
        light=dynamic.mean(),
        swing=max(0, np.percentile(dynamic, 90) - np.percentile(dynamic, 10)),
        idle=idle.mean() / scale,
        tail=after.mean() / scale,
        drift=np.mean(deltas[:38]) / rel,
        driftEnd=np.mean(deltas[-30:]) / rel,
        move=rel,
        pace=moving / max(0.001, rest),
        rise=rise.mean(),
        peak=max(tests[:, 0]),
        hits=tests[:, 0].tolist(),
        bands=[tests[np.array(LABELS) == i, 0].mean() for i in range(5)],
    )
    return json.loads(json.dumps(r, default=float))


def main():
    global engine, dsp
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "release", type=Path, nargs="?", default=Path(__file__).resolve().parents[1]
    )
    p.add_argument("--seed", type=int, default=9500)
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--dense", action="store_true")
    p.add_argument("--starters", action="store_true")
    p.add_argument("--keys", nargs="*")
    args = p.parse_args()
    sys.path.insert(0, str(args.release.resolve() / "spinfx"))
    import engine, dsp

    print("Event detector hits", prepare(args.seed, args.dense), file=sys.stderr)
    entries = [(e["id"], e["name"], e["layout"], None) for e in engine.EFFECTS]
    if args.starters:
        import app

        entries = [
            (
                opts["effect"],
                name,
                next(e["layout"] for e in engine.EFFECTS if e["id"] == opts["effect"]),
                opts,
            )
            for name, opts in app.STARTERS.items()
        ]
    tasks = [
        (key, name, layout, n, rows, mode, preset)
        for key, name, layout, preset in entries
        if not args.keys or key in args.keys
        for n, rows, mode in [(180, 1, "rgbw"), (512, 16, "rgb")]
    ]
    if args.jobs > 1:
        import multiprocessing as mp

        with ProcessPoolExecutor(
            max_workers=args.jobs, mp_context=mp.get_context("fork")
        ) as pool:
            for r in pool.map(test, tasks):
                print(json.dumps(r, ensure_ascii=False), flush=True)
    else:
        for job in tasks:
            print(json.dumps(test(job), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
