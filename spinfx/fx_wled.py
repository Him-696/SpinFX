"""Standalone SpinFX interpretations of the audio modes in WLED v16.1.0.

See docs/WLED.md for the source index, control mapping and geometry choices.
Only NumPy is needed. State belongs to a single output, including all particle
buffers and RNGs. The caller handles physical strip order and output gain.
"""

from math import exp, sin, cos, tau

import numpy as np

_MODES = (
    (
        132,
        "Gravimeter",
        "1v",
        "An edge-lit meter catches a falling peak above its textured fill.",
    ),
    (
        133,
        "Plasmoid",
        "01v",
        "Sound uncovers moving islands in two crossing plasma waves.",
    ),
    (
        135,
        "Midnoise",
        "1v",
        "An organic patch of noise expands from the middle as sound rises.",
    ),
    (
        136,
        "Noisemeter",
        "1v",
        "A one-sided bank of noise rises with raw peaks and leaves a soft tail.",
    ),
    (
        139,
        "GEQ",
        "2f",
        "Spectrum columns with separate peak caps, laid end to end on strips.",
    ),
    (
        143,
        "Noisefire",
        "01v",
        "Sound feeds a flickering flame and controls the reach of the embers.",
    ),
    (
        144,
        "Puddlepeak",
        "1v",
        "A strong attack opens one broad pool of light that dissolves slowly.",
    ),
    (
        156,
        "Gravcenter",
        "1v",
        "A centred level bar expands towards twin falling peak markers.",
    ),
    (
        157,
        "Gravcentric",
        "1v",
        "Swirling noise fills a symmetrical meter with coloured peak markers.",
    ),
    (
        158,
        "Gravfreq",
        "1f",
        "The strongest frequency colours a mirrored meter with fading edges.",
    ),
    (
        165,
        "Waverly",
        "2v",
        "Opposing ribbons of noise swell from the top and bottom edges.",
    ),
)
EFFECTS = [
    dict(
        id=f"wled-{number}",
        name=name,
        category="WLED",
        wled_id=number,
        layout="matrix" if flags.startswith("2") else "strip",
        description=description,
    )
    for number, name, flags, description in _MODES
]
_IDS = {entry["id"]: entry["wled_id"] for entry in EFFECTS}
_BINS = np.arange(16)
_F = np.float32


def _unit(x):
    return np.clip(x, 0.0, 1.0)


def _colour(pal, hue):
    """Linear palette interpolation. Map 1 exactly to the last swatch."""
    h = _unit(np.asarray(hue)) * (len(pal) - 1)
    i = np.minimum(h.astype(np.intp), len(pal) - 2)
    return pal[i] + (pal[i + 1] - pal[i]) * (h - i)[..., None]


def _lit(pal, hue, amount):
    return _colour(pal, hue) * np.asarray(amount)[..., None]


def _noise(x, phase):
    """Continuous three-scale moving field without a noise library."""
    return (
        0.5
        + 0.24 * np.sin(7 * x + phase)
        + 0.17 * np.sin(19 * x - phase * 0.71)
        + 0.09 * np.cos(47 * x + phase * 1.29)
    )


def _dot(x, pos, size):
    return _unit(1.0 - np.abs(x - pos) / size)


def _peaks(a, state, dt, speed):
    """A peak has its own accelerating release for each column."""
    old = state.get("tip", 0.0)
    v = state.get("fall", 0.0) + dt * (0.6 + 6 * speed)
    pos = old - v * dt
    state["fall"] = np.where(pos > a, v, 0.0)
    state["tip"] = np.maximum(pos, a)
    return state["tip"]


def _trail(s, output, dt, life):
    old = s.get("trail")
    if old is not None:
        np.maximum(old * exp(-dt / life), output, out=output)
    s["trail"] = output
    return output.copy()


def _gravity(num, x, s, dt, tm, speed, depth, level, freq, pal):
    d = x if num == 132 else np.abs(2 * x - 1)
    span = min(1.0, level**0.75 * (0.6 + 0.8 * depth))
    tip = _peaks(span, s, dt, speed)
    resolution = 1.0 / max(1, len(x) - 1)
    edge = _unit((span - d) / resolution + 1.0)
    fleck = _dot(d, tip, max(0.015, 2.5 * resolution)) * min(1.0, tip * 9.0)
    if num in (132, 157):
        grain = _noise(d * (1 + level), tm * 2.1)
        out = _lit(pal, grain, edge * (0.24 + 0.73 * grain) * min(1.0, 2 * level))
        return np.maximum(out, _lit(pal, (tm * 0.3) % 1.0, fleck))
    hue = freq if num == 158 else (0.6 * level + 0.16 * tm) % 1.0
    out = _lit(pal, hue, edge * (level**0.52))
    if num == 158:
        out = _trail(s, out, dt, 0.09)
    return np.maximum(out, fleck[:, None])


def _events(
    num, x, s, dt, tm, speed, depth, raw, freq, level, strongest, onset, spec, pal
):
    rng = s["rng"]
    n = len(x)
    out = np.zeros((n, 3), _F)
    life = 0.07 + 0.44 * (1.0 - speed)
    if num == 144:
        elapsed = s.get("elapsed", 1.0) + dt
        hit = onset
        size = (0.04 + level * 0.21) * (0.5 + depth)
        life *= 1.6
        if hit:
            elapsed = 0.0
            shape = _dot(x, rng.random(), max(size, 1.1 / n))
            out = _lit(
                pal, (0.34 * tm + level) % 1.0, shape**0.35 * max(raw, level) ** 0.48
            )
        s["elapsed"] = elapsed
    return _trail(s, out, dt, life)


def _matrix(num, n, rows, x, s, dt, tm, speed, depth, level, bass, spec, pal):
    strip = rows == 1
    width = n // rows
    if num == 139:
        if strip:
            # Pack short columns across the strip. Each column gets its own cap.
            width = min(16, max(1, n // 6))
            bands = np.arange(n) * width / n
            col = bands.astype(np.intp)
            h = bands - col
            height = n / width
        else:
            col = np.tile(np.arange(width), rows)
            h = np.repeat(np.arange(rows)[::-1] / rows, width)
            height = rows
        vals = np.interp(np.linspace(0.0, 15.0, width), _BINS, spec)
        bars = _unit(vals * (0.62 + 0.7 * depth))
        tip = _peaks(bars, s, dt, speed)
        shade = _unit((bars[col] - h) * height)
        cap = _dot(h, np.maximum(0, tip[col] - 1.0 / height), 1.1 / height)
        cap *= _unit(4.0 * tip[col])
        return np.maximum(_lit(pal, h, shade), cap[:, None])
    if num == 165 and strip:
        field = _noise(x * 2.0, tm * 2.7)
        return _lit(
            pal, x, (field + field[::-1] * 0.68) ** 2 * level * (0.45 + 0.8 * depth)
        )
    u = np.tile(np.linspace(0.0, 1.0, width) if width > 1 else [0.5], rows)
    v = np.repeat(np.linspace(0.0, 1.0, rows), width)
    if num == 165:
        swell = _noise(u * 2.0, tm * 2.7) * level * (0.7 + 1.4 * depth)
        shape = _unit((swell - v) * rows + 0.7) * _unit(level * 4.0)
        front = _lit(pal, 1.0 - v, shape)
        return _trail(s, np.maximum(front, front[::-1]), dt, 0.115)


def _render(num, n, rows, t, dt, a, params, s):
    pal = np.asarray(params.get("ramp", params["palette"]), dtype=_F)
    speed, depth = float(params["speed"]), float(params["intensity"])
    spec = np.asarray(a["spectrum"], dtype=_F)
    level, bass, mid = float(a["level"]), float(a["bass"]), float(a["mid"])
    beat = float(a["beat"])
    raw = max(float(a["kick"]), level, float(a["high"]), float(np.abs(a["wave"]).max()))
    # Also react to a large volume transient if the beat tracker has no lock.
    onset = bool(a["onset"]) or level - s.get("last_level", level) > 0.24
    s["last_level"] = level
    if "tm" not in s:
        s["rng"] = np.random.default_rng(397 + num)
        s["x"] = np.linspace(0, 1, n, dtype=_F) if n > 1 else np.array([0.5], _F)
        s["tm"] = t * (0.42 + speed * 1.28)
        onset = onset or max(level, raw) > 0.08
    else:
        s["tm"] += dt * (0.42 + speed * 1.28)
    x, tm = s["x"], s["tm"]
    strongest_band = int(np.argmax(spec))
    strongest = float(spec[strongest_band])
    freq = strongest_band / 15
    if num in (132, 156, 157, 158):
        return _gravity(num, x, s, dt, tm, speed, depth, level, freq, pal)
    if num == 144:
        return _events(
            num,
            x,
            s,
            dt,
            tm,
            speed,
            depth,
            raw,
            freq,
            level,
            strongest,
            onset,
            spec,
            pal,
        )
    if num in (139, 165):
        return _matrix(num, n, rows, x, s, dt, tm, speed, depth, level, bass, spec, pal)
    if num == 133:
        waves = (
            0.5 + 0.29 * np.sin(23 * x + tm * 2.6) + 0.21 * np.cos(39 * x - tm * 1.75)
        )
        gates = _unit((waves + level * (0.38 + 0.74 * depth) - 0.89) * 4)
        return _trail(s, _lit(pal, 1.0 - waves, gates * level**0.59), dt, 0.081)
    if num in (135, 136):
        grain = _noise(x * (2.0 + level), tm * 3.0)
        d = np.abs(2 * x - 1) if num == 135 else x
        scale = level if num == 135 else raw
        light = _unit(((scale**0.76) * (0.52 + 0.86 * depth) - d) * n + 0.45)
        out = _lit(pal, grain, light * (0.13 + 0.88 * grain) * scale**0.49)
        return _trail(s, out, dt, 0.1 + 0.26 * (1 - speed))
    if num == 143:
        grain = _noise(3.45 * x - tm * 0.54, tm * 1.6)
        heat = _unit((1.0 - x) * (0.49 + level) + 0.92 * grain - 0.63 + 0.27 * depth)
        # The flame goes from the first swatch to white-hot last swatch.
        return _lit(pal, heat, (heat**1.17) * level**0.57)
    raise KeyError(num)


def render(key, n, rows, t, dt, audio, params, state):
    """Render finite clipped linear RGB for one output in logical row-major order."""
    num = _IDS[key]
    layout = (num, n, rows)
    if layout != state.get("wled_geometry"):
        state["wled"] = {}
        state["wled_geometry"] = layout
    frame = _render(
        num, n, rows, t, max(0.0, min(dt, 0.1)), audio, params, state["wled"]
    )
    return _unit(frame).astype(_F, copy=False)
