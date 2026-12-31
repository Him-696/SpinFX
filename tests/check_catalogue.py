"""Read audio_review JSON lines and check each effect in both geometries.

Usage: python tests/check_catalogue.py sparse.jsonl dense.jsonl
The order of rows is immaterial. The review is an editorial filter for
prominent musical accents, not a model of human vision.
"""

import json, sys
from pathlib import Path


def rows(path):
    pairs = {}
    for line in Path(path).read_text().splitlines():
        if line.startswith("Event detector hits "):
            continue
        d = json.loads(line)
        key = d["key"], d["n"]
        if key in pairs:
            raise ValueError("Duplicate result")
        pairs[key] = d
    return pairs


def verdict(a, b):
    for result in (a, b):
        if max(result[k] for k in ("idle", "tail", "drift", "driftEnd")) > 0.10:
            return "idle"
    if a["pct"] < 0.75 or a["area"] < 0.075 or a["loud"] < 0.08:
        return "weak"
    if b["pct"] < 0.55 or b["area"] < 0.06:
        return "dense"
    if b["steady"] > b["area"] * 0.65:
        return "auto"
    if b["pace"] < 1.6:
        return "pace"
    return "keep"


def check(sparse, dense):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
    import engine

    a, b = rows(sparse), rows(dense)
    wanted = {(key, size) for key in engine.DRAW for size in (180, 512)}
    if set(a) != wanted or set(b) != wanted:
        raise ValueError("Review must include every registered effect in both layouts")
    failed = {
        key: verdict(a[key], b[key])
        for key in wanted
        if verdict(a[key], b[key]) != "keep"
    }
    if failed:
        raise AssertionError(failed)
    print(len(wanted), "layout checks passed")


if __name__ == "__main__":
    check(*sys.argv[1:])
