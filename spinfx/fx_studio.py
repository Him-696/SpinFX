"""SpinFX native Studio collection."""

import numpy as np

from details import DEFAULT as STOCK

EFFECTS = [
    {
        "id": "spectrum",
        "name": "Spectrum",
        "layout": "strip",
        "category": "Studio",
        "description": "A moving spectrum colours the strip using three audio response curves.",
    },
    {
        "id": "energy",
        "name": "Energy",
        "layout": "strip",
        "category": "Studio",
        "description": "Kick and bass share the low meter. Mids and treble each drive their own colour.",
    },
    {
        "id": "wavelength",
        "name": "Wavelength",
        "layout": "strip",
        "category": "Studio",
        "description": "Map the energy of the audio spectrum along a gradient.",
    },
    {
        "id": "equalizer2d",
        "name": "Equalizer",
        "layout": "matrix",
        "category": "Studio",
        "description": "Frequency bars rise across the panel with optional peak markers.",
    },
]


def sat(z):
    return np.clip(z, 0, 1)


def bell(d, w):
    return np.exp(-np.square(d / w))


def ring(x):
    return (x + 0.5) % 1 - 0.5


def lut(p, z):
    a = sat(z) * (len(p) - 1 - 0.000001)
    i = a.astype(int)
    return p[i] + (p[i + 1] - p[i]) * (a - i)[:, None]


def _matrix_bins(b, width, summary, state):
    """Interpolate the original bins or integrate over each displayed band."""
    if summary == "sample":
        return np.interp(np.linspace(0.0, 15.0, width), np.arange(16), b)
    # Cache a compact quadrature grid. At most 16 samples per display band
    # and one sample per source bin at minimum across the full width.
    samples = max(4, (16 + width - 1) // width)
    if "bin_grid" not in state:
        state["bin_grid"] = (np.arange(width * samples) + 0.5) * (
            16 / (width * samples)
        ) - 0.5
    grouped = np.interp(state["bin_grid"], np.arange(16), b).reshape(width, samples)
    if summary == "peak":
        return grouped.max(axis=1)
    if summary == "rms":
        return np.sqrt(np.mean(grouped**2, axis=1))
    return grouped.mean(axis=1)


def _hold_impulse(signal, state, milliseconds, dt):
    """Separate exponential release for the motion of one effect."""
    if not milliseconds:
        return signal
    held = np.maximum(
        signal, state.get("impulse", 0.0) * np.exp(-1000 * dt / milliseconds)
    )
    state["impulse"] = held
    return held


def _even_positions(gradient, state, position):
    """Invert the cumulative OKLab arc length, retaining the user's endpoints."""
    if "spacing" not in state or not np.array_equal(gradient, state["spacing"][0]):
        grid = np.linspace(0, 1, 129)
        rgb = sat(lut(gradient, grid))
        linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
        roots = np.cbrt(
            linear
            @ np.array(
                [
                    [0.41222147, 0.21190350, 0.08830246],
                    [0.53633254, 0.68069955, 0.28171884],
                    [0.05144599, 0.10739696, 0.62997870],
                ]
            )
        )
        lab = roots @ np.array(
            [
                [0.21045426, 1.97799850, 0.02590404],
                [0.79361779, -2.42859221, 0.78277177],
                [-0.00407205, 0.45059371, -0.80867577],
            ]
        )
        distances = np.linalg.norm(np.diff(lab, axis=0), axis=1)
        path = np.r_[0.0, np.cumsum(distances + 1e-8)]
        state["spacing"] = gradient.copy(), path / path[-1], grid
    _, path, grid = state["spacing"]
    return np.interp(position, path, grid)


def render(key, n, rows, t, dt, a, params, state):
    col = n // rows
    if "x" not in state:
        q = np.arange(n) + 0.5
        state.update(
            x=q / n,
            u=(q % col) / col,
            v=(np.floor(q / col) + 0.5) / rows,
            rng=np.random.default_rng(1768),
        )
    x, u, v, rng = map(state.get, ("x", "u", "v", "rng"))
    p = params["palette"]
    gradient = params.get("ramp", p)
    opt = params.get("details") or STOCK[key]

    def pct(name):
        return opt[name] / 100.0

    def direction(i, positions):
        origin = opt["origin" + str(i)]
        if origin == "left":
            return positions
        if origin == "right":
            return 1.0 - positions
        distance = np.abs(2 * positions - 1)
        return distance if origin == "centre" else 1.0 - distance

    def curve(z):
        return z if opt["curve"] == 1 else z ** opt["curve"]

    speed = 0.36 + params["speed"] * 1.65
    k = params["intensity"]
    s = t * speed
    bass, mid, high, kick, beat, level = [
        a[z] for z in ("bass", "mid", "high", "kick", "beat", "level")
    ]
    b = a["spectrum"]
    out = np.zeros((n, 3))

    def add(colour, mag):
        out[:] += colour * np.asarray(mag)[..., None]

    def hue(pos, mag):
        if opt.get("fix_hues", False):
            pos = _even_positions(gradient, state, pos)
        add(lut(gradient, pos), mag)

    if key == "spectrum":
        # Three views of the same spectrum follow different time scales.
        raw = np.interp(x * 15, np.arange(16), b)
        previous = state.get("smoothed", np.zeros(n))
        smooth = state["smoothed"] = previous + (raw - previous) * (
            -np.expm1(-dt * speed * 9.0 / pct("lag"))
        )
        transient = sat((raw - smooth) * 3.1)
        hold = state["hold"] = np.maximum(
            raw, state.get("hold", 0.0) * np.exp(-dt * speed * 3.6 / pct("tail"))
        )
        add(p[0], raw * (0.4 + 0.43 * k) * pct("raw"))
        add(p[2], smooth**1.7 * (0.36 + 0.65 * k) * pct("slow"))
        add(p[4], transient * 0.68 * pct("hit") + (hold - raw) * 0.74 * pct("hold"))
        if opt["rgb_mix"] != "RGB":
            out = out[:, ["RGB".index(c) for c in opt["rgb_mix"]]]
    elif key == "energy":
        target = curve(
            sat(
                np.array([np.hypot(0.60 * kick, 0.80 * bass), mid, high])
                # Independent band gain can otherwise pin all three meters
                # near maximum on a busy track. Leave room for real peaks.
                * (0.42 + 0.62 * level)
                * (0.53 + 0.80 * k)
                * pct("sensitivity")
            )
        )
        meters = state["bars"] = np.maximum(
            target, state.get("bars", 0.0) * np.exp(-dt * speed * 8.0 / pct("fall"))
        )
        weights = np.zeros((n, 1)) if opt["blend"] == "average" else None
        for i in range(3):
            distance = direction(i, x)
            fill = sat((meters[i] - distance) * n / opt["edge"] + 0.5)
            if opt["edge"] > 1:
                fill *= sat(meters[i] * n)
            light = (
                fill[:, None]
                * p[2 * i]
                * ((0.49 + 0.34 * meters[i]) if opt["dynamic"] else 1.0)
            )
            if weights is not None:
                out += light
                weights += fill[:, None]
            elif opt["blend"] == "screen":
                out += (1 - out) * light
            elif params.get("additive", True):
                out += light
            else:
                np.maximum(out, light, out=out)
        if weights is not None:
            out /= np.maximum(weights, 1)
    elif key == "wavelength":
        energy = np.interp(15 * x, np.arange(16), b)
        smooth = state.get("wave_smooth", energy)
        smooth = state["wave_smooth"] = smooth + (energy - smooth) * (
            -np.expm1(-dt * speed * 23.0 / pct("tail"))
        )
        hue(
            smooth if opt["by_level"] else x,
            sat(smooth * (0.55 + 0.9 * k)) ** (1.3 * pct("contrast")),
        )
    elif key == "equalizer2d":
        radial = opt["ring"]
        if rows == 1:
            width = min(n, int(opt["bands"]) or max(1, min(16, n // 6)))
            grid = x * width
            channel = grid.astype(int)
            height = grid - channel
            cells = n / width
            if radial:
                height = abs(height * 2 - 1)
                cells *= 0.5
        elif radial:
            width = min(n, int(opt["bands"]) or col)
            dx, dy = 2 * u - 1, 2 * v - 1
            angle = (np.arctan2(dy, dx) / (2 * np.pi) + 0.25) % 1
            channel = np.floor(angle * width).astype(int) % width
            height = np.hypot(dx, dy)
            cells = max(1, min(col, rows) / 2)
        else:
            width = min(col, int(opt["bands"]) or col)
            channel = np.arange(n) % width if width == col else (u * width).astype(int)
            height = 1.0 - v
            cells = rows
        if opt["center"]:
            height = abs(2 * height - 1)
            cells *= 0.5
        values = sat(_matrix_bins(b, width, opt["summary"], state) * (0.62 + 0.76 * k))
        values = curve(values[::-1] if opt["order"] else values)
        if opt["filter_ms"]:
            prior = state.get("filter", values)
            values = state["filter"] = prior + (values - prior) * (
                -np.expm1(-1000 * dt / opt["filter_ms"])
            )
        cap = state["caps"] = np.maximum(
            values, state.get("caps", 0.0) - dt * 0.65 * speed * pct("drop")
        )
        if opt["spin"]:
            drive = _hold_impulse(
                a[opt["frequency_range"]], state, opt["spin_decay"], dt
            )
            turn = state["turn"] = (
                state.get("turn", 0.0) + dt * drive * opt["spin_multiplier"] / 360
            ) % 1
            # Rotate spectral content and its matching peak at sub-column resolution.
            if radial and rows > 1:
                channel = np.floor((angle - turn) % 1 * width).astype(int) % width
            else:
                delta = turn * width
                shift = int(delta)
                f = delta - shift

                def scroll(z):
                    return np.roll(z, shift) * (1 - f) + np.roll(z, shift + 1) * f

                values, cap = scroll(values), scroll(cap)
        amplitude = values[channel]
        paint = opt["power_gradient"]
        colour = height
        if paint == "solid":
            colour = amplitude
        elif paint == "progressive":
            colour = (height + amplitude) * 0.5
        elif paint == "stretch":
            colour = height / np.maximum(amplitude, 0.00001)
        elif paint == "frequency":
            colour = channel / max(1, width - 1)
        hue(colour, sat((amplitude - height) * cells + 0.5))
        if params.get("peaks", True):
            depth = (height - cap[channel]) * cells + 0.5
            thickness = pct("peak_percent") * cells
            marker = sat(1.0 - np.maximum(depth, -depth - thickness)) * sat(
                cap[channel] * cells * 2.0
            )
            if opt["peak_color"].lower() == "#ffffff":
                add(np.ones(3), marker * pct("peak"))
            else:
                if "tip" not in state:
                    state["tip"] = (
                        np.array(list(bytes.fromhex(opt["peak_color"][1:]))) / 255
                    )
                mask = sat(marker * pct("peak"))
                out *= 1 - mask[:, None]
                add(state["tip"], marker * pct("peak"))
    else:
        raise KeyError(key)
    return sat(out)
