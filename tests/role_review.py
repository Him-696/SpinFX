"""Look for spatial change when only one band's envelope moves.

Keep overall level, beat and the other three envelopes fixed. Remove each
frame's peak from the comparison by normalising the monochrome profile.
Also compare pairs of single-band profiles to catch duplicate visual jobs.
"""

from copy import deepcopy
from itertools import combinations
from pathlib import Path
import sys, numpy as np, json

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import dsp, engine, fx_ensemble as fx


def values(v):
    a = dict(
        dsp.reference(0, 1 / 60),
        level=0.56,
        beat=0.0,
        onset=False,
        spectrum=np.repeat(v, (2, 3, 6, 5)),
    )
    a.update(dict(zip(dsp.KEYS, v)))
    return a


def profile(look, inputs):
    out = np.stack([engine.view(look.render(a, 1 / 60)) for a in inputs]).astype(float)
    light = out.max(axis=2)
    return light / np.maximum(1, light.max(axis=1, keepdims=True))


def compare(effect, n, rows):
    l = engine.Look(
        dict(
            engine.DEFAULT,
            effect=effect["id"],
            pixels=n,
            rows=rows,
            brightness=1.0,
            palette=["#ffffff"] * 5,
        )
    )
    base = [0.28, 0.42, 0.36, 0.32]
    baseline = values(base)
    for _ in range(48):
        l.render(baseline, 1 / 60)
    fixed = profile(deepcopy(l), [baseline] * 18)
    responses = []
    for j in range(4):
        trial = []
        for t in range(18):
            a = base.copy()
            a[j] = 0.88 if t < 9 else 0.24
            trial.append(values(a))
        responses.append(profile(deepcopy(l), trial))
    scores = [np.abs(s - fixed).mean(axis=1).max() for s in responses]
    pairs = [np.abs(s - v).mean(axis=1).max() for s, v in combinations(responses, 2)]
    return dict(
        effect=effect["id"],
        pixels=n,
        scores=[round(float(x), 5) for x in scores],
        closest=round(float(min(pairs)), 5),
    )


if __name__ == "__main__":
    records = [
        compare(e, n, rows) for e in fx.EFFECTS for n, rows in ((180, 1), (512, 16))
    ]
    print(json.dumps(records, indent=2))
    failures = [x for x in records if min(x["scores"]) < 0.018 or x["closest"] < 0.016]
    print(
        f"{len(records)*4} band comparisons, {len(records)*6} pair comparisons, {len(failures)} flagged layouts",
        file=sys.stderr,
    )
    sys.exit(int(bool(failures)))
