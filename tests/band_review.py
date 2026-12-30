"""End-to-end routing checks with one audible lane, plus all zeroes as a control."""

import numpy as np
from pathlib import Path
import sys, json, copy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import engine, dsp, sound


def isolated(i):
    frame = dict(
        dsp.reference(0, 0.016),
        beat=1.0,
        onset=True,
        level=0.85,
        pitch=180.0,
        wave=np.ones(128),
        spectrum=np.zeros(16),
    )
    frame["spectrum"][sound.LANES[i]] = 0.85
    frame.update({k: 0.85 if j == i else 0.0 for j, k in enumerate(dsp.KEYS)})
    return frame


def check(effect):
    found = []
    for n, r, mode in [(180, 1, "rgbw"), (512, 16, "rgb")]:
        for mask in range(1, 16):
            out = dict(
                engine.DEFAULT,
                effect=effect,
                pixels=n,
                rows=r,
                brightness=1.0,
                mode=mode,
                react_bands=mask,
            )
            original = engine.Look(out)
            quiet = sound._quiet(isolated(0))
            blank = copy.deepcopy(original)
            control = np.stack([blank.render(quiet, 1 / 60) for _ in range(10)])
            for i in range(4):
                contender = copy.deepcopy(original)
                frames = np.stack(
                    [
                        contender.render(dict(isolated(i), onset=(j == 0)), 1 / 60)
                        for j in range(10)
                    ]
                )
                change = np.abs(frames.astype(float) - control).max(axis=2) / 255.0
                peak = change.mean(axis=1).max()
                included = bool(mask & (1 << i))
                if (
                    included
                    and (peak < 0.01 or change.max() < 0.10)
                    or not included
                    and change.max() > 0
                ):
                    found.append(
                        [effect, n, mask, i, round(peak, 5), round(change.max(), 5)]
                    )
    return found


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(max_workers=4) as pool:
        failures = sum(list(pool.map(check, list(engine.DRAW))), [])
    print(json.dumps(failures))
    print(
        len(engine.DRAW) * 2 * 15 * 4,
        "cases,",
        len(failures),
        "failures",
        file=sys.stderr,
    )
    sys.exit(int(bool(failures)))
