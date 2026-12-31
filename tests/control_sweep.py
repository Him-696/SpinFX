"""Exercise the renderer with each schema field changed independently.

Run with `python tests/control_sweep.py`. Every enum choice, both boolean
values, two test colours and numeric endpoints are checked on a strip and
a panel. This is a compatibility and stability check. A valid render can
be black, e.g. if the tested field is mute, a gate or a long visual delay.
Band isolation, visual differences and temporal response have separate tests.
The script never starts an output thread or opens network sockets.
"""

from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))
import app, composer, dsp, engine, routing


DT = 1 / 60
LAYOUTS = ((180, 1, "rgbw"), (512, 16, "rgb"))


def values(spec):
    if "options" in spec:
        return tuple(spec["options"])
    if "min" in spec:
        return spec["min"], spec["max"]
    if spec.get("type") == "color":
        return "#000000", "#f75a32"
    if "type" in spec:
        raise ValueError(f"Unsupported control type {spec['type']}")
    return False, True


def cases(schema, editor):
    for group in ("analysis", "device", "sound", "finish", "style", "focus", "motion"):
        for spec in schema[group]:
            yield group, "energy", spec["key"], values(spec)
    for effect, specs in schema["details"].items():
        for spec in specs:
            yield "details", effect, spec["key"], values(spec)

    layer = {
        **{k: tuple(opts) for k, opts in editor["options"].items()},
        **{k: (spec[0], spec[1]) for k, spec in editor["ranges"].items()},
        "mute": (False, True),
        "hex": ("#000000", "#f75a32"),
    }
    assert layer.keys() == editor["layer"].keys()
    for key, options in layer.items():
        yield "layer", "energy", key, options


def project(group, effect, key, value, layout, schema, editor):
    cfg = deepcopy(engine.BASE)
    cfg["audio"]["sendspin"] = False
    out = cfg["outputs"][0]
    pixels, rows, mode = layout
    out.update(effect=effect, pixels=pixels, rows=rows, mode=mode)
    if group == "analysis":
        cfg["analysis"][key] = value
    elif group == "layer":
        layer = dict(editor["layer"])
        if key == "hex":
            layer["colour"] = "fixed"
        layer[key] = value
        out["composition"] = dict(
            name="Sweep", layout="strip" if rows == 1 else "matrix", layers=[layer]
        )
    else:
        if group == "details":
            out["details"] = dict(schema["detail_defaults"][effect])
        if group == "device" and key == "mapping" and rows == 1:
            out["device"]["segments"] = "1-80,180-101"
        out[group][key] = value
    cfg["presets"]["Sweep"] = {k: out[k] for k in app.PRESET_KEYS}
    restored = app.validate_config(json.loads(json.dumps(cfg, allow_nan=False)))
    assert restored == cfg
    return restored


def analyse(options):
    analyser = dsp.Analyser()
    analyser.configure(options)
    t = np.arange(8192) / 48000
    analyser.accept(0.32 * np.sin(2 * np.pi * 440 * t), 48000)
    result = analyser.read(analyser.last, DT)
    assert result["spectrum"].shape == (16,)
    assert np.isfinite(result["spectrum"]).all()
    assert np.isfinite(result["level"]) and np.isfinite(result["pitch"])
    return result


def render(cfg, signals):
    o = cfg["outputs"][0]
    look = engine.Look(o)
    look.master = cfg["analysis"]["master"] / 100
    ceiling = int(255 * o["device"]["limit"] / 100 * look.master + 0.5)
    for signal in signals:
        image = look.render(signal, DT)
        assert image.shape == (o["pixels"], 4 if o["mode"] == "rgbw" else 3)
        assert image.dtype == np.uint8 and int(image.max()) <= ceiling
        if look.master == 0 or o["device"]["limit"] == 0:
            assert not image.any()


def profiles():
    """Compare the seven wire profiles after rendering identical input histories."""
    balance = {
        "warm": (1.0, 0.22, 0.02),
        "neutral": (0.08, 1.0, 0.08),
        "cool": (0.03, 0.24, 1.0),
    }
    checked = 0
    signals = [dict(dsp.reference(i * DT, DT), onset=i == 0) for i in range(6)]
    for key in engine.DRAW:
        for pixels, rows, _ in LAYOUTS:
            frames = {}
            for mode in engine.PROFILES:
                out = dict(
                    engine.DEFAULT,
                    effect=key,
                    pixels=pixels,
                    rows=rows,
                    mode=mode,
                    serpentine=rows > 1,
                    brightness=0.79,
                )
                look = engine.Look(out)
                data = np.stack([look.render(a, DT) for a in deepcopy(signals)])
                channels = 4 if mode in ("rgbw", "w") else 3
                assert data.shape == (len(signals), pixels, channels)
                assert data.dtype == np.uint8
                frames[mode] = data.astype(int)
                checked += 1
            rgb = frames["rgb"]
            rgbw = frames["rgbw"]
            rebuilt = rgbw[..., :3] + rgbw[..., 3:]
            # Independent rounding on the wire permits a one-step difference.
            assert np.abs(rebuilt - rgb).max() <= 1, (key, pixels, "rgbw")
            assert np.all(rgbw[..., :3].min(axis=-1) == 0)
            white = frames["white"][..., :1]
            assert (frames["white"] == white).all()
            assert not frames["w"][..., :3].any()
            assert (frames["w"][..., 3:] == white).all()
            for mode, weights in balance.items():
                error = np.abs(frames[mode] - white * weights)
                assert error.max() <= 1, (key, pixels, mode)
    print("Colour profile and layout cases", checked)


def main():
    schema, editor = routing.describe(), composer.describe()
    fields, counts = Counter(), Counter()
    signals = [
        dict(dsp.reference(i * DT, DT), onset=i == 0, pitch=440.0)
        for i in range(4)
    ]
    for group, effect, key, options in cases(schema, editor):
        fields[group] += 1
        for value in options:
            for layout in LAYOUTS:
                try:
                    cfg = project(group, effect, key, value, layout, schema, editor)
                    data = (
                        [analyse(cfg["analysis"])]
                        if group == "analysis"
                        else deepcopy(signals)
                    )
                    with np.errstate(divide="raise", invalid="raise", over="raise"):
                        render(cfg, data)
                    counts[group] += 1
                except Exception as exc:
                    raise AssertionError((group, effect, key, value, layout)) from exc
    print("Fields", dict(fields), sum(fields.values()))
    print("Settings and layout cases", dict(counts), sum(counts.values()))
    profiles()


if __name__ == "__main__":
    main()
