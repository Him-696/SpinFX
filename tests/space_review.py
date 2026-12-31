"""Review the space between notes on the 32 new strips. No device or music required.

Run from the release root with the development dependencies:
    python tests/space_review.py > space.json
"""

import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "spinfx"), str(ROOT / "tools")]
import engine, sound
from audition import INPUTS, RATE
from band_review import isolated

PIXELS = 180
OPTIONS = dict(
    engine.DEFAULT, pixels=PIXELS, rows=1, fps=RATE, mode="rgbw", brightness=1.0
)


def render(key, inputs):
    look = engine.Look(dict(OPTIONS, effect=key))
    return np.stack([engine.view(look.render(a, 1 / RATE)).max(axis=1) for a in inputs])


def longest_gap(frame):
    # Each adjacent pair of nonblack pixels bounds a run. Include both strip ends.
    return int(np.diff(np.flatnonzero(np.r_[True, frame > 0, True])).max() - 1)


def metrics(x):
    active = x[x.max(axis=1) > 8]
    assert len(active) > 1
    delta = np.abs(np.diff(x.astype(float), axis=0))
    return {
        "active_frames": len(active),
        "black_fraction": float(np.mean(active == 0)),
        "dim_only_fraction": float(np.mean((active > 0) & (active <= 12))),
        "median_black_fraction": float(np.median((active == 0).mean(axis=1))),
        "median_under_5pct": float(np.median((active <= 12).mean(axis=1))),
        "median_longest_black_run": float(np.median([longest_gap(a) for a in active])),
        "peak_lit_pixels": int((active > 8).sum(axis=1).max()),
        "mean_change_per_frame": float(delta.mean() / 255),
        "frames_changed": int((delta.max(axis=1) > 0).sum()),
    }


def pairs(data, keys):
    corr = np.corrcoef(data.reshape(len(keys), -1))
    i, j = np.triu_indices(len(keys), 1)
    r = corr[i, j]
    assert len(r) == 496 and np.isfinite(r).all()
    best = int(r.argmax())
    return dict(
        count=len(r),
        median=float(np.median(r)),
        p90=float(np.percentile(r, 90)),
        maximum=float(r[best]),
        closest=[keys[i[best]], keys[j[best]]],
    )


def single(lane):
    hit = isolated(lane)
    x = render("mix_ray_crossfire", [hit] + [sound._quiet(hit)] * (RATE - 1))
    lit = x > 8
    return dict(
        peak_lit_pixels=int(lit.sum(axis=1).max()),
        covered_pixels=int(lit.any(axis=0).sum()),
        last_lit_frame=int(np.flatnonzero(lit.any(axis=1))[-1]),
    )


if __name__ == "__main__":
    keys = [k for k in engine.DRAW if k.startswith(("mix_ray_", "mix_zone_"))]
    assert len(keys) == 32 and RATE == 60
    frames = np.stack([render(key, INPUTS) for key in keys])
    details = {key: metrics(row) for key, row in zip(keys, frames)}
    means = frames.mean(axis=2)
    report = dict(
        setup=dict(
            pixels=PIXELS,
            mode="rgbw",
            fps=RATE,
            frames=len(INPUTS),
            palette=OPTIONS["palette"],
            brightness=1,
            source="tools/audition.py INPUTS",
        ),
        definitions=[
            "Intensity is the highest RGB channel after white recombination, from 0 to 255.",
            "Black is exactly 0. Dim only is 1 to 12. Under 5% combines the two. Lit means over 8.",
            "Gap metrics use frames with at least one lit pixel. A run is a contiguous line of black pixels, without wrapping.",
            "Mean change is the absolute intensity step averaged across all pixels and consecutive frames, divided by 255.",
            "Pairs use Pearson correlation over all frames, with one sample per pixel and time, or one mean per frame.",
            "Crossfire uses one 0.85 isolated hit then 59 silent frames. Frame numbers start at zero.",
        ],
        effects=details,
        medians_across_effects={
            k: float(np.median([v[k] for v in details.values()]))
            for k in next(iter(details.values()))
        },
        pixel_pairs=pairs(frames, keys),
        mean_brightness_pairs=pairs(means, keys),
        spatial_pairs_after_subtracting_frame_means=pairs(
            frames - means[:, :, None], keys
        ),
        crossfire={"kick": single(0), "bass": single(1)},
    )
    print(json.dumps(report, indent=2, allow_nan=False))
