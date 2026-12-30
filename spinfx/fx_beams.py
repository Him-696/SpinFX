"""Short flights and particles. Spatial coordinates are fractions of the strip.

State is private to an output. An attack can launch a light but an unchanging
signal cannot keep generating new particles. No global clock or RNG is used.
"""

from math import cos, exp, sin, tau
import numpy as np
from fx_ensemble import instrument, bell, clip, dist, fill, fold, fract, wave


def _grain(x):
    """One deterministic random value per cell, stable while a particle moves."""
    a = fract(x * 0.1031 + 0.17)
    a = a * (a + 33.33)
    return fract(2 * a * a)


def _blend(f, *parts):
    """Mix four lights in palette space, leaving dark pixels fully off."""
    if f.dx > 1 / 24:
        # On a tiny strip some fine structures can fall completely between
        # pixels. Preserve those attacks as one short glint per missing role.
        glints = []
        for i, field in enumerate(parts):
            gap = 0.85 * f.lanes[i] - np.max(field)
            if gap > 0:
                marker = int((i + 0.5) / (4 * f.dx))
                field = field + gap * (np.floor(f.u / f.dx) == marker)
            glints.append(field)
        parts = glints
    a, b, c, d = parts
    energy = a + b + c + d
    return energy, (0.035 * a + 0.32 * b + 0.63 * c + 0.95 * d) / (energy + 0.0001)


def _shot(f, fade=0.17):
    # A fast attack may fit inside a longer, sustained note. Detect the new
    # leading edge there as well. Keep a short refractory period per band.
    s = f.s
    rise = f.raw - s.get("last_ray", np.zeros(4))
    s["last_ray"] = f.raw
    time = s.get("ray_time", np.full(4, 9.0))
    age = s.get("ray_age", np.full(4, 9.0)) + f.dt
    hit = (f.hit | (rise > 0.105)) & (age > 0.093)
    age = s["ray_age"] = np.where(hit, 0.0, np.minimum(age, 9.0))
    t = s["ray_time"] = np.where(hit, 0.0, np.minimum(time + f.delta, 9.0))
    count = s["ray_count"] = s.get("ray_count", np.zeros(4)) + hit
    # Attacks momentarily widen the illuminated area, as if an emitter
    # opened. Sustained energy keeps just the much narrower core.
    pulse = np.exp(-age / 0.085)
    impact = clip(pulse + 0.94 * f.accent)
    power = 0.12 * f.lanes + 0.28 * f.lanes**2 + 1.01 * impact
    power += np.minimum(1.0, f.lanes * 3.2) * f.strike * 0.28
    f.dynamics(max(f.strike, float(impact.max())), fade, 0.127, 1.04)
    return t, count, power, impact


def _dot(x, size, f):
    return bell(x, max(0.45 * f.dx, size * 0.53))


def _dart(x, radius, length, f):
    """A bright rounded tip at zero followed by a tapered tail at negative x."""
    return np.maximum(
        _dot(x, radius, f),
        clip(1 + x / (0.54 * length)) ** 1.7 * clip(0.5 - x / (2 * f.aa)),
    )


def _spark(f, x, scale, salt, speed=0.0):
    """Distant specks with separate phases and no frame-to-frame noise."""
    # Avoid a row of 32 cells sampling the gaps of a 64-point glitter layer.
    scale = min(scale, 1.0 / f.dx)
    cell = np.floor(x * scale)
    origin = _grain(cell + salt)
    if f.dx > 1 / 17:
        # Sparse random sampling can miss every emitter on small lights.
        # Keep a rotating pattern of at most one glint per three pixels.
        return np.where((cell + salt) % 3 == 0, 0.85 + 0.15 * wave(origin + speed), 0.0)
    return (
        (origin > 0.66)
        * (0.56 + 0.44 * wave(origin * 5 + speed))
        * fill(fract(x * scale) - 0.5, 0.245, 0.07)
    )


@instrument(
    "Crossfire",
    "Kick sends a beam end to end. Bass fires back. Mids and treble split into thin lasers and light the crossing.",
    "Outbound beam|Return beam|Split lasers|Spark trails",
    (
        "Flight time",
        345,
        140,
        680,
        "Time in milliseconds for a beam to cross the strip at normal speed.",
    ),
    ("Spark count", 38, 8, 80, "Add more points of light around the laser tips."),
)
def ray_crossfire(f):
    t, counts, q, a = _shot(f, 0.22)
    # Keep the last three launches per origin. A quick double kick should
    # send two independent full-length bolts, not rewind the first halfway.
    x = f.z
    low = []
    flight = f.width * 0.001
    for lane, u in enumerate((x, 1 - x)):
        queue = [
            (age + f.delta, energy)
            for age, energy in f.s.get(("bolt", lane), ())
            if age + f.delta < flight * 1.2
        ]
        if t[lane] == 0:
            queue.append((0.0, 0.77 + 0.34 * f.raw[lane]))
        f.s[("bolt", lane)] = queue = queue[-3:]
        beam = 0 * x
        for age, power in queue:
            dx = u - age / flight - 0.018
            beam += power * _dart(
                dx,
                0.018 + (0.039 if lane else 0.024) * exp(-age / 0.12),
                0.26 if lane else 0.20,
                f,
            )
        if queue and f.s["ray_age"][lane] < 0.78:
            keep = clip((0.78 - f.s["ray_age"][lane]) / 0.24)
            f.gain = max(f.gain, 0.68 * keep)
        low.append(beam + q[lane] * _dot(u - 0.03, 0.025 + 0.05 * a[lane], f))
    u = 2 * abs(x - 0.5)
    head = clip(t[2] * 4.6)
    laser = _dart(u - head, 0.016 + 0.012 * a[2], 0.31, f)
    laser += 0.66 * _dot(u - 0.05 - 0.28 * f.m, 0.048, f)
    prism = abs(u - (1 - clip(t[3] * 5.3)))
    sparks = _spark(f, x, f.extra * 1.76, counts[3] * 31, t[3] * 2.4)
    glints = sparks * (0.91 + 0.51 * q[0] + 0.58 * q[1]) * clip(1 - prism * 2.25)
    # The leading edges throw a handful of sparks where they meet, even
    # if only the kick and bass are open. No filler between the two shots.
    contact = np.minimum(low[0], low[1])
    chips = f.trail(contact, 0.084, "crossing") * (0.63 + 0.72 * sparks)
    return _blend(
        f,
        *low,
        laser * (q[2] + 0.53 * exp(-t[2] * 4)),
        chips + q[3] * (glints + 0.88 * _dot(prism, 0.035, f))
    )


@instrument(
    "Stardust",
    "A bass current carries a pocket of glitter. Each kick flings grains clear. Mids pull a second pocket upstream and treble catches the glints.",
    "Ejected grains|Drifting pocket|Countercurrent|Glints",
    ("Grain count", 42, 16, 82, "Fewer grains give larger, easier-to-follow sparks."),
    ("Throw", 63, 12, 100, "How far the kick flings the loose grains."),
)
def ray_pan(f):
    t, c, q, a = _shot(f)
    x = f.z
    stream = fold(0.19 + f.phase[1] * 0.39)
    alt = fold(0.78 - f.phase[2] * 0.32)
    grains = np.floor(x * f.width)
    phase = _grain(grains + 31 * c[0])
    radius = f.extra * 0.007 * (1 - exp(-t[0] * 5.9))
    dust = fill(phase - 0.5, 0.155, 0.06) * _dot(
        abs(x - stream) - radius * (phase + 0.45), 0.13, f
    )
    lode = fill(x - stream, 0.027 + 0.041 * f.b, f.aa) * (
        0.74 + 0.46 * wave(x * f.width * 0.55 - f.phase[1])
    )
    other = _dot(x - alt, 0.075, f) * (
        0.6 + 0.56 * wave(x * f.width * 0.31 + f.phase[2])
    )
    spark = _spark(f, x, f.width + 9, c[3] * 23, f.phase[3]) * (
        0.42 + 0.7 * wave(x * 1.6 + f.phase[3])
    )
    return _blend(f, q[0] * dust * 1.42, q[1] * lode, q[2] * other, 1.68 * q[3] * spark)


@instrument(
    "Gravity Well",
    "Four accelerating streaks fall into a dark well. Closer streaks stretch out, then disappear as a bright rim forms.",
    "Left fall|Right fall|Inner orbit|Rim flare",
    ("Pull", 55, 15, 95, "Raise to pull the streaks inward sooner."),
    ("Well size", 9, 3, 17, "Widen the central dark gap."),
)
def ray_gravity(f):
    t, c, q, a = _shot(f, 0.20)
    hole = 0.48 + 0.12 * (f.b - f.k)
    x = f.z - hole
    r = f.extra * 0.01
    fall = clip(t * (1.81 + 0.032 * f.width)) ** 2
    length = 0.105 + 0.20 * fall
    lights = []
    for i, u in enumerate((-x, x)):
        # The entry point stays inside the strip even when the other
        # lane is quiet and the well moves far to one side.
        start = (hole if i == 0 else 1 - hole) - 0.04
        d = start - (start - r + 0.01) * fall[i]
        lights.append(q[i] * _dart(d - u, 0.034 + 0.024 * f.lanes[i], length[i], f))
    near = abs(x) - r
    orbit = near - 0.23 * (1 - fall[2])
    crescents = _dot(orbit, 0.049, f) * (0.76 + 0.46 * wave(orbit * 12 + f.phase[2]))
    rim = _dot(near, 0.032 + 0.02 * a[3], f) * (1 + 0.65 * (fall[:2].max()))
    energy, colour = _blend(f, *lights, q[2] * crescents, q[3] * rim)
    return energy * (clip(0.58 + near / (2 * f.aa)) if f.dx < 0.25 else 1.0), colour


@instrument(
    "Matchstick",
    "A moving match catches a row of short wicks. Bass spreads the flame, mids reveal the hot trail and treble lifts loose embers.",
    "Match head|Flame width|Hot wicks|Embers",
    ("Wicks", 13, 5, 27, "Number of match heads along the strip."),
    ("Burn time", 36, 12, 75, "Raise to keep the glowing tips alive for longer."),
)
def ray_match(f):
    t, c, q, a = _shot(f)
    x = f.z if c[0] % 2 else 1 - f.z
    head = 0.055 + 0.93 * clip(t[0] * 2.9)
    d = x - head
    gap = dist((x + 0.009) * f.width)
    wicks = fill(gap, 0.135, f.aa * f.width)
    flame = fill(x - (0.43 + 0.19 * f.b), 0.051 + 0.13 * f.b, f.aa) * wicks
    scar = f.trail(_dot(d, 0.046, f) * q[0], f.extra * 0.008)
    ash = _dot(x - 0.86 + 0.36 * f.m, 0.18, f) * wicks
    sparks = _spark(f, x, 62, 7 * c[3], f.phase[3]) * (
        0.37 + 0.78 * fill(d, 0.34, 0.14)
    )
    return _blend(
        f,
        q[0] * _dart(d, 0.04, 0.16, f),
        q[1] * flame + scar * wicks * 0.69,
        q[2] * ash * 1.19,
        q[3] * sparks * 2,
    )


@instrument(
    "Portals",
    "A pulse dives into the first portal and jumps across a black gap. Two shifting rings mark the gates. Treble leaves fragments at each exit.",
    "Traveller|Entry ring|Exit ring|Fragments",
    ("Separation", 37, 18, 64, "Set the dark distance the pulse skips."),
    ("Ring size", 39, 13, 71, "Expand the pair of rims at each gate."),
)
def ray_portal(f):
    t, c, q, a = _shot(f, 0.23)
    x = f.z
    origin = 0.5 - f.width * 0.005 + 0.046 * (f.b - 0.5)
    destination = origin + f.width * 0.01 + 0.045 * (f.m - 0.5)
    p = clip(t[0] * 3.07)
    forward = origin * min(1, 2 * p)
    onward = destination + (1 - destination) * max(0, 2 * p - 1)
    left = _dart(x - forward, 0.042, 0.19, f) * clip(6 - 10 * p)
    right = _dart(x - onward, 0.04, 0.20, f) * clip(10 * p - 4)
    size = f.extra * 0.001
    entry = _dot(abs(x - origin) - size * (0.57 + f.b), 0.024, f)
    leave = _dot(abs(x - destination) - size * (0.5 + f.m), 0.024, f)
    y = np.minimum(abs(x - origin), abs(x - destination))
    burst = _dot(y - 0.16 * (1 - exp(-t[3] * 9)), 0.057, f) * wave(19 * y + f.phase[3])
    return _blend(
        f, q[0] * (left + right), q[1] * entry, q[2] * leave, q[3] * burst * 1.4
    )


@instrument(
    "Volley",
    "Bass and kick bat a ball between two paddles. Mids draw its curved flight as little dots. Treble flashes where it lands.",
    "Serve|Return|Flight marks|Landing sparks",
    ("Spin", 48, 0, 90, "Curve the ball’s speed through the middle of a rally."),
    ("Paddle travel", 31, 8, 75, "How far the two paddles move in from the ends."),
)
def ray_volley(f):
    t, c, q, a = _shot(f, 0.18)
    x = f.z
    left = 0.052 + 0.003 * f.extra * f.k
    right = 0.955 - 0.003 * f.extra * f.b
    serve = t[0] < t[1] or t[0] == t[1] and c[0] % 2
    u = min(1.0, min(t[:2]) * 2.78)
    spin = u + (0.5 - cos(tau * u) * 0.5) * f.width * 0.003
    p = left + (right - left) * (spin if serve else 1 - spin)
    ball = _dot(x - p, 0.024 + f.dx * 0.42, f) * exp(-u * 0.53)
    dots = wave(x * 12 + f.phase[2]) ** 2 * _dot(x - (0.28 + 0.48 * f.m), 0.20, f)
    splash = _dot(
        np.minimum(abs(x - left), abs(x - right)) - 0.13 * (1 - exp(-8 * t[3])),
        0.034,
        f,
    )
    return _blend(
        f,
        q[0] * fill(x - left, 0.018 + 0.025 * a[0], f.aa)
        + ball * (serve and min(t[:2]) < 0.46),
        q[1] * fill(x - right, 0.023 + 0.019 * a[1], f.aa)
        + ball * (not serve and min(t[:2]) < 0.46),
        1.27 * q[2] * dots,
        q[3] * splash,
    )


@instrument(
    "Catherine Wheel",
    "A spinning wheel seen edge-on. Each band lights a different spoke. The tips coast past each other, leaving short arcs of sparks.",
    "Long spoke|Counterweight|Inner spoke|Silver rim",
    ("Flywheel", 62, 12, 100, "Keep the wheel spinning for longer after a hit."),
    ("Spoke length", 87, 30, 100, "Set the widest span of the bright tips."),
)
def ray_fountain(f):
    t, c, q, a = _shot(f, 0.14)
    inertia = exp(-f.delta / (0.0017 * f.width + 0.032))
    speed = f.s["speed"] = min(
        2.0, f.s.get("speed", 0) * inertia + np.sum(t == 0) * 0.46
    )
    angle = f.s["angle"] = (f.s.get("angle", 0.07) + speed * f.delta) % 1.0
    lights = []
    for i, span in enumerate([0.50, 0.44, 0.31, 0.48]):
        centre = 0.5 + span * f.extra * 0.01 * cos(tau * (angle + 0.25 * i))
        d = f.z - centre
        light = _dot(d, 0.023 + 0.030 * a[i], f) * q[i]
        lights.append(f.trail(light, 0.04 + 0.008 * i, ("spoke", i)))
    return _blend(f, *lights)


@instrument(
    "Candle Smoke",
    "A small flame leans into the bass. Kick pushes its base along the strip. Mids release curls of smoke and treble shakes sparks out of them.",
    "Wick|Flame|Smoke curl|Rising sparks",
    ("Draught", 45, 10, 95, "Raise to make smoke run further before it disappears."),
    ("Curls", 4, 2, 9, "How many wisps form above the flame."),
)
def ray_wick(f):
    t, c, q, a = _shot(f, 0.18)
    wick = 0.085 + 0.24 * f.k
    d = f.z - wick
    fire = d - 0.06 - 0.14 * f.b
    cloud = f.z - 0.39 - 0.31 * f.m - 0.003 * f.width * clip(3 * t[2])
    curls = wave(cloud * f.extra * 2 + f.phase[2]) ** 1.6
    dust = _spark(f, f.z, 43, c[3] * 4, f.phase[3]) * _dot(f.z - 0.79, 0.18, f)
    return _blend(
        f,
        q[0] * fill(d, 0.033 + 0.012 * f.k, f.aa),
        q[1] * _dart(fire, 0.046, 0.16, f),
        q[2] * _dot(cloud, 0.168, f) * curls * 1.4,
        2.2 * q[3] * dust,
    )


@instrument(
    "Archer",
    "Bass pulls a bowstring tight. The kick releases an arrow. Mids slide the target along the strip and treble splits the shaft into shining barbs.",
    "Arrow|Bowstring|Target|Barbs",
    ("Arrow length", 14, 7, 28, "Set the length of the shaft behind each point."),
    ("Range", 76, 15, 100, "Move the target further from the bow."),
)
def ray_arrows(f):
    t, c, q, a = _shot(f, 0.23)
    x = f.z
    draw = 0.23 - 0.15 * f.b
    target = 0.50 + 0.0048 * f.extra - 0.23 * f.m
    p = clip(3.84 * t[0])
    d = x - draw - (target - draw) * p
    size = 0.01 * f.width
    tip = fill(d, 0.023, f.aa)
    shaft = fill(d + size * 0.5, size * 0.46, f.aa)
    stripes = 0.25 + 0.74 * wave(d * 3 / size)
    bow = _dot(x - 0.255, 0.049, f) + _dot(x - draw, 0.061, f)
    mark = _dot(abs(x - target) - 0.052, 0.039, f) + 0.84 * _dot(x - target, 0.018, f)
    teeth = wave((d + 0.06) * 17 + f.phase[3] * 0.24) ** 1.7
    barbs = teeth * _dot(d + 0.04, 0.173, f)
    return _blend(
        f,
        (q[0] + 0.58 * exp(-t[0] * 3)) * (tip + shaft * stripes),
        q[1] * bow,
        q[2] * mark,
        1.35 * q[3] * barbs,
    )


@instrument(
    "Sonar Buoys",
    "A short ping scans for two buoys. Bass and mids move their markers. On a high note a bright copy of the ping travels back.",
    "Ping|Near buoy|Far buoy|Return ping",
    ("Scan time", 39, 14, 84, "Slow the scan so you can see each contact."),
    ("Echoes", 3, 2, 6, "Change the number of small echoes behind the markers."),
)
def ray_sonar(f):
    t, c, q, a = _shot(f)
    x = f.z
    edge = 0.03 + 0.93 * clip(t[0] * 100 / f.width)
    ping = _dot(x - edge, 0.059, f)

    def buoy(pos, sign):
        d = x - pos
        lit = 1 + 1.6 * exp(-abs(edge - pos) * 22)
        rings = wave(d * (10 + f.extra * 3)) ** 1.7
        return (
            _dot(d, 0.061, f) * lit + rings * fill(d - sign * 0.085, 0.077, f.aa) * 0.87
        )

    near = buoy(0.12 + 0.23 * f.b, 1)
    far = buoy(0.68 + 0.23 * f.m, -1)
    d = x - 0.55 + 0.54 * clip(t[3] * 4.32)
    back = _dart(-d, 0.054, 0.25, f)
    return _blend(
        f, (q[0] + 0.61 * exp(-t[0] * 3.1)) * ping, q[1] * near, q[2] * far, q[3] * back
    )


@instrument(
    "Loom",
    "A kick throws the shuttle across the strip. It leaves a short woven thread, with alternating loops of bass and mids. High notes pick out the knots.",
    "Shuttle|Lower loop|Upper loop|Knots",
    ("Warp threads", 22, 8, 47, "Change the spacing of the threads."),
    ("Silk length", 25, 10, 58, "Increase to leave a longer woven tail."),
)
def ray_shuttle(f):
    t, c, q, a = _shot(f, 0.21)
    x = f.z if c[0] % 2 else 1 - f.z
    head = 0.04 + 0.92 * clip(t[0] * 3.15)
    u = x * f.width
    blocks = np.floor(u)
    over = fill(fract(u) - 0.5, 0.29, f.aa * f.width)
    tail = (
        clip(1 + (x - head) * 100 / f.extra)
        * clip(0.5 + (head - x) / (2 * f.aa))
        * over
    )
    left = fill(x - 0.25 - 0.24 * f.b, 0.123, f.aa) * over
    right = fill(x - 0.75 + 0.135 * f.m, 0.148, f.aa) * (1 - over)
    knots = fill(
        dist(u / 3 + f.phase[3] * 0.22), 0.063, max(0.012, 0.048 * f.dx * f.width)
    ) * (0.79 + 0.34 * wave(blocks / 7))
    if f.dx > 1 / 17:
        knots = _dot(x - 0.48 - 0.26 * f.h, f.dx, f)
    return _blend(
        f,
        (q[0] + 0.67 * exp(-t[0] * 4)) * (_dot(x - head, 0.05, f) + tail),
        q[1] * left,
        q[2] * right,
        q[3] * knots,
    )


@instrument(
    "Glider",
    "A bright nose banks across the strip on the kick. Bass and mids stretch opposite wings. Two thin vapour streaks follow the tips on high notes.",
    "Nose|Left wing|Right wing|Wing trails",
    ("Wingspan", 54, 18, 85, "Widen the gap between the two wing tips."),
    ("Trail length", 33, 5, 72, "Leave the wing tips visible for longer after a turn."),
)
def ray_glider(f):
    t, c, q, a = _shot(f)
    x = f.z
    # Use a damped second-order system so a short strike banks the glider
    # and the wings follow smoothly, even at low output frame rates.
    target = 0.5 + 0.34 * (f.k - 0.28) * (1 if c[0] % 2 else -1) + 0.12 * (f.m - f.b)
    position, velocity = f.s.get("bank", (0.5, 0.0))
    for i in range(3):
        dt = min(0.024, f.delta / 3)
        velocity += (148 * (target - position) - 17 * velocity) * dt
        position += dt * velocity
    f.s["bank"] = (position, velocity)
    u = x - position
    span = f.width * 0.005
    left = u + span * (0.45 + 0.65 * f.b)
    right = u - span * (0.45 + 0.65 * f.m)
    vapour = f.trail(
        _dot(np.minimum(abs(left + 0.065), abs(right - 0.065)), 0.038, f) * q[3],
        f.extra * 0.004,
    )
    return _blend(
        f,
        _dot(u, 0.073, f) * q[0],
        _dart(-left, 0.035, 0.21, f) * q[1],
        _dart(right, 0.035, 0.21, f) * q[2],
        vapour,
    )


@instrument(
    "Frost Trails",
    "A cold spark jumps to a new spot on each kick. Bass grows branches towards it. Mids extend the smaller forks, then treble lights their tips.",
    "Seed|Branches|Forks|Ice tips",
    ("Crystals", 7, 3, 14, "Increase the number of small branches across the strip."),
    ("Reach", 65, 12, 90, "Set the distance each crystal can grow."),
)
def ray_frost(f):
    t, c, q, a = _shot(f, 0.14)
    x = f.z
    seed = 0.15 + 0.7 * fract(c[0] * 0.618 + 0.77)
    d = x - seed
    cells = f.width * x
    index = np.floor(cells)
    direction = np.sign(seed - x)
    h = _grain(index + 0.2)
    y = fract(cells) - 0.5
    length = 0.05 + f.extra * 0.0021 * (0.15 + 0.85 * f.b)
    branch = fill(y - direction * (length - 0.14), length, f.aa * f.width)
    spread = fill(d, 0.19 + 0.28 * clip(4 * t[1]), 0.052)
    fork = fill(abs(y) - 0.25 * f.m, 0.045, f.aa * f.width) * (0.35 + 0.7 * h)
    tips = fill(y + 0.34 * direction, 0.048, f.aa * f.width) * (
        0.48 + 0.55 * wave(h * 4 + f.phase[3])
    )
    return _blend(
        f,
        q[0] * _dot(d, 0.084, f),
        q[1] * branch * spread * 0.87,
        q[2] * fork * (1 - spread * 0.53),
        1.38 * q[3] * tips,
    )


@instrument(
    "Telegraph",
    "Hits write a moving message into the strip. Kick and bass send dashes of different lengths. Mids stamp paired dots, treble adds single dots.",
    "Long dash|Short dash|Dot pair|Single dot",
    ("Letter space", 19, 8, 29, "Set the gap between the four writing heads."),
    ("Paper speed", 71, 20, 100, "Move the message towards the far end more quickly."),
)
def ray_morse(f):
    t, c, q, a = _shot(f, 0.22)
    x = f.z
    # Short edge-detected glyphs persist in the paper frame as it scrolls.
    advance = f.extra * 0.009
    marks = []
    for i in range(4):
        origin = 0.016 + f.width * 0.01 * i
        d = x - origin
        queue = [
            y + f.delta * advance for y in f.s.get(("marks", i), ()) if origin + y < 1.0
        ]
        if t[i] == 0:
            queue.append(0.0)
        f.s[("marks", i)] = queue = queue[-5:]
        width = (0.037, 0.024, 0.012, 0.016)[i]

        def glyph(z):
            return fill(abs(z) - 0.04 if i == 2 else z, width, f.aa)

        ink = glyph(d - 0.06) * q[i]
        for offset in queue:
            ink += glyph(d - 0.06 - offset) * 0.73 * exp(-offset * 2.45)
        marks.append(ink)
    return _blend(f, *marks)


@instrument(
    "Undertow",
    "A crest rolls in from the right on the kick. Bass pulls the water back. Mids rock a boat just offshore. High notes trace scattered foam.",
    "Breaking crest|Backwash|Boat|Foam",
    ("Shoreline", 15, 7, 33, "Move the point where the wave breaks."),
    ("Foam limit", 47, 12, 84, "How far broken bubbles can spread from a crest."),
)
def ray_tide(f):
    t, c, q, a = _shot(f, 0.18)
    x = f.z
    shore = f.width * 0.01
    p = clip(t[0] * 2.84)
    crest = shore + (0.97 - shore) * (1 - p) ** 1.65
    under = shore + 0.37 * (1 - exp(-5 * t[1]))
    boat = 0.79 - 0.26 * f.m + 0.06 * sin(f.phase[2] * 5)
    foam = _spark(f, x, 49, c[3] * 12, t[3] * 2.9) * fill(
        x - crest, f.extra * 0.007, 0.095
    )
    wavelet = _dot(x - under, 0.143, f) * (0.37 + 0.78 * wave(17 * (x - under)))
    sail = fill(x - boat, 0.039 + 0.025 * a[2], f.aa) * (
        0.75 + 0.25 * wave(10 * (x - boat))
    )
    return _blend(
        f,
        (q[0] + 0.53 * exp(-t[0] * 3.7)) * _dart(crest - x, 0.066, 0.23, f),
        q[1] * wavelet,
        q[2] * sail,
        1.71 * q[3] * foam,
    )


@instrument(
    "Firework",
    "Each kick launches a rocket. Bass sets off a pair of stars, mids scatter the petals, and treble leaves a sparkling cloud.",
    "Rocket|Starburst|Petals|Twinkle",
    ("Burst height", 66, 33, 88, "Choose the usual point where rockets open."),
    ("Petals", 8, 4, 15, "Split a burst into more individual lines of light."),
)
def ray_firework(f):
    t, c, q, a = _shot(f, 0.24)
    x = f.z
    target = f.width * 0.01 + 0.121 * sin(c[0] * 4.37)
    flight = clip(t[0] * 6.3)
    d = abs(x - target)
    rocket = _dart(x - 0.02 - target * (2 * flight - flight**2), 0.044, 0.22, f) * (
        1 - flight**4
    )
    burst = max(0.0, t[0] - 0.134)
    flare = exp(-burst * 9.8) if t[0] >= 0.134 else 0.0
    stars = _dot(d - 0.32 * (1 - exp(-t[1] * 6.1)), 0.055, f)
    petals = wave(d * f.extra * 2.6 - 0.8 * clip(t[2] * 6.1)) ** 2 * fill(
        d, 0.14 + 0.18 * f.m, 0.05
    )
    cloud = _spark(f, x, 64, c[3] * 11, f.phase[3]) * fill(d, 0.37, 0.06)
    primary = _dot(d - 0.42 * (1 - exp(-burst * 7)), 0.066, f) * flare
    return _blend(
        f,
        q[0] * (rocket + primary) + 0.6 * primary,
        q[1] * stars,
        1.34 * q[2] * petals,
        (1.64 * q[3] + 0.77 * flare) * cloud,
    )
