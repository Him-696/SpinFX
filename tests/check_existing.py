"""Compare original frames against a separate clean SpinFX 1.3.0 tree.

Usage from release root: python tests/check_existing.py /path/to/extracted-1.3.0
Each run uses a separate interpreter, no network and no project settings.
"""

from pathlib import Path
import sys, json, subprocess, hashlib


def signatures(root):
    sys.path.insert(0, str(root / "spinfx"))
    import dsp, engine, app

    result = {}
    for e in engine.EFFECTS:
        for n, r, mode, mask in (
            (180, 1, "rgbw", 15),
            (512, 16, "rgb", 5),
            (180, 1, "white", 10),
        ):
            look = engine.Look(
                dict(
                    engine.DEFAULT,
                    pixels=n,
                    rows=r,
                    mode=mode,
                    effect=e["id"],
                    react_bands=mask,
                )
            )
            frames = hashlib.sha256()
            for i in range(64):
                frames.update(
                    look.render(dsp.reference(i / 60, 1 / 60), 1 / 60).tobytes()
                )
            result[e["id"] + "-" + mode] = frames.hexdigest()
    for preset in app.STARTERS.values():
        preset.pop("composition", None)
    print(json.dumps([app.VERSION, result, app.STARTERS]))


def read(root):
    return json.loads(
        subprocess.check_output([sys.executable, "-B", __file__, "--record", str(root)])
    )


if __name__ == "__main__":
    if sys.argv[1] == "--record":
        signatures(Path(sys.argv[2]).resolve())
    else:
        base = read(Path(sys.argv[1]).resolve())
        current = read(Path(__file__).resolve().parents[1])
        assert base[0] == "1.3.0" and current[0] == "1.5.0-beta.1"
        assert base[1:] == current[1:] and len(current[1]) == 300
        print(
            "19200 frames agree across 100 effects, three profiles and two geometries. All 10 starter looks are unchanged."
        )
