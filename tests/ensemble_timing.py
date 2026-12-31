"""Time the new effects in-process, excluding audio analysis, network and browser."""

import sys, time, json
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import engine, dsp, fx_ensemble


def main():
    signals = [dsp.reference(i / 60, 1 / 60) for i in range(152)]
    report = []
    for e in fx_ensemble.EFFECTS:
        for n, r, mode in [(180, 1, "rgbw"), (512, 16, "rgb")]:
            look = engine.Look(
                dict(engine.DEFAULT, effect=e["id"], pixels=n, rows=r, mode=mode)
            )
            ts = []
            for item in signals:
                start = time.perf_counter_ns()
                frame = look.render(item, 1 / 60)
                ts.append((time.perf_counter_ns() - start) / 1.0e6)
            t = np.asarray(ts[8:])
            record = dict(
                effect=e["id"],
                pixels=n,
                median=float(np.median(t)),
                p95=float(np.percentile(t, 95)),
                worst=float(max(t)),
                over=int(sum(t >= 1000 / 60)),
            )
            report.append(record)
    print(json.dumps(report, indent=2))
    for size in [180, 512]:
        rows = [r for r in report if r["pixels"] == size]
        print(
            size,
            max(rows, key=lambda r: r["p95"]),
            sum(r["over"] for r in rows),
            "over budget",
            file=sys.stderr,
        )


if __name__ == "__main__":
    main()
