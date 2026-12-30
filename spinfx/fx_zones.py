"""Section choreography for SpinFX. Four independently routed roles.

Geometry lives in strip coordinates. Events are repeatable across a preset recall,
with local counters and short envelopes in place of wall clocks and random seeds.
"""

from math import exp, tau, sin
import numpy as np
from fx_ensemble import instrument, clip, wave, dist, fill, fract, fold, pick


def _voices(f, lead, decay, threshold):
    """Amplify changes against the local bed. Keep the four voices independent."""
    edge = f.accent
    # Each design gives its leading role a different weight. It changes the balance
    # and timing, while leaving all the other jobs individually visible.
    emphasis = np.array(lead)
    power = 0.74 * f.lanes + 0.20 * f.raw + 1.4 * edge
    body = clip(power * (0.60 + 1.44 * emphasis))
    # A moving patch may still carry the preceding note while a different
    # voice has already played the next. The independent followers preserve it.
    tails = 0.33 * decay + decay * emphasis
    body = f.s["tails"] = np.maximum(
        body, f.s.get("tails", body) * np.exp(-f.dt / tails)
    )
    f.dynamics(
        (0.88 * f.lanes + 1.47 * edge) @ emphasis
        + 0.23 * f.raw.max()
        + 0.25 * edge.max(),
        decay,
        threshold,
        0.84,
    )
    return body


def _ink(k, b, m, h, hues=(0.05, 0.335, 0.655, 0.97)):
    """Mix lit regions only. Overlaps share a colour and preserve their edges."""
    light = k + b + m + h
    tint = k * hues[0] + b * hues[1] + m * hues[2] + h * hues[3]
    return light, tint / (light + 0.00001)


def _noise(x):
    return fract(np.sin(x * 38.641 + 7.719) * 32203.179)


def _ticks(f, n, select):
    """Repeat a row of anti-aliased points along the strip."""
    return fill(dist(f.z * n), select, min(0.27, 0.45 * f.dx * n + 0.01))


@instrument(
    "Gold Rush",
    "Bass uncovers broken seams of gold. A kick shakes loose a fresh spray of glitter. Mids lift the ore and treble picks out tiny flecks.",
    "Glitter|Gold seams|Ore lift|Flecks",
    ("Seams", 4, 2, 10, "Split the strip into more, shorter veins of light."),
    (
        "Glitter size",
        2,
        1,
        6,
        "Group nearby sparks. Try 1 for fine glitter on a dense strip.",
    ),
)
def zone_gold(f):
    k, b, m, h = _voices(f, (0.33, 0.61, 0.02, 0.04), 0.084, 0.166)
    u = f.z
    shaft = u * f.width
    vein = fract(shaft) - 0.29 - 0.29 * _noise(np.floor(shaft))
    cell = np.floor(u * min(240, 1 / f.dx) / f.extra)
    drift = 1 - exp(-f.age[0] * 5.5)
    dust = _noise(cell + 13 * f.count[0])
    shower = fill(dust - 0.33 - 0.46 * drift, 0.016 + 0.089 * k, 0.026)
    ore = fill(vein, 0.010 + 0.117 * f.b, f.dx * f.width * 0.54)
    lip = fill(
        vein - 0.26 + 0.27 * f.m, 0.028 + 0.044 * m, 0.012 + 0.29 * f.dx * f.width
    )
    # Jitter one fleck per group so that a short panel row cannot miss
    # every highlight. Each treble attack chooses a different position.
    sites = min(220, round(1 / f.dx))
    ix = np.floor(sites * u)
    step = min(11, sites)
    mark = np.floor(step * _noise(np.floor(ix / step) + 7 * f.count[3]))
    glint = (ix % step == mark) * 1.0
    stars = glint * (0.63 + 0.52 * f.h)
    return _ink(
        k * shower * (0.68 + 0.74 * f.strike),
        b * ore * (0.75 + 0.5 * wave(vein * 3 + 0.7 * f.phase[1])),
        m * lip,
        h * stars,
        (0.99, 0.76, 0.17, 0.51),
    )


@instrument(
    "Curtain Call",
    "Pleats part on bass to reveal a midrange spotlight. Kicks light the footlights. Treble traces the curtain cords.",
    "Footlights|Pleats|Spotlight|Cords",
    ("Pleat count", 5, 2, 12, "Add narrow folds on either side of the stage."),
    ("Spot width", 18, 6, 34, "Set how much room the lead voice gets in the middle."),
)
def zone_curtain(f):
    k, b, m, h = _voices(f, (0.05, 0.04, 0.85, 0.06), 0.22, 0.142)
    r = f.rad
    edge = 0.16 + 0.55 * f.b
    fabric = clip((r - edge) * 18) * wave((r - edge) * f.width / (1.12 - edge)) ** 4
    lamp = fill(
        f.z - 0.5 - 0.12 * sin(f.phase[2] * 3.9) * m,
        0.005 * f.extra * (0.14 + 0.69 * f.m),
        f.dx,
    )
    fringe = fill(r - edge + 0.03 + 0.105 * f.h, 0.011 + 0.043 * h, f.dx)
    feet = _ticks(f, 12, 0.132) * fill(r - 0.68 + 0.19 * f.k, 0.11 + 0.18 * f.k, 0.04)
    return _ink(
        k * feet, b * fabric * 1.13, m * lamp, h * fringe, (0.78, 0.13, 0.96, 0.43)
    )


@instrument(
    "Newton’s Cradle",
    "Two end weights swing out in opposite directions. As they return, the inside weights pass a short glint along the chain.",
    "Left weight|Right weight|Inside pair|Contact marks",
    ("Swing arc", 24, 8, 28, "Set how far the two outside weights can swing."),
    (
        "Mass",
        9,
        4,
        18,
        "Heavier weights swing more slowly and hold their light longer.",
    ),
)
def zone_cradle(f):
    k, b, m, h = _voices(f, (0.87, 0.12, 0.01, 0.0), 0.12, 0.127)
    # Dissipative arcs contact the inside balls at their zero crossings.
    angle = f.age[:2] * tau * 4.7 / f.extra
    offset = (
        (np.abs(np.sin(angle)) * np.exp(-angle * 0.16) * 0.81 + 0.27 * f.lanes[:2])
        * 0.01
        * f.width
    )
    l = fill(f.z - 0.295 + offset[0], 0.017 + 0.034 * f.k, f.dx)
    r = fill(f.z - 0.705 - offset[1], 0.015 + 0.039 * f.b, f.dx)
    speed = 0.21 + 0.07 * f.m
    inside = fill(f.rad - 0.16 + 0.058 * f.m, 0.024 + 0.036 * f.m, f.dx)
    energy = f.history(0.08 + (f.z - 0.3) * speed, 0) + f.history(
        0.08 + (0.7 - f.z) * speed, 1
    )
    shimmer = fill(f.rad - 0.335 - 0.10 * f.h, 0.021 + 0.043 * f.h, f.dx)
    return _ink(
        k * l,
        b * r,
        inside * (m + 0.26 * energy),
        h * shimmer,
        (0.035, 0.94, 0.49, 0.74),
    )


@instrument(
    "Paw Prints",
    "Separate paws land in the snow. The two low bands stamp the pads. Higher notes leave toes and tiny claw marks.",
    "Front pad|Back pad|Toes|Claws",
    ("Footprints", 4, 2, 8, "Choose how many paw prints fit on the strip at once."),
    ("Stride", 7, 3, 12, "Increase the offset between the left and right paws."),
)
def zone_paws(f):
    k, b, m, h = _voices(f, (0.04, 0.13, 0.17, 0.66), 0.09, 0.162)
    x = f.z * f.width
    n = np.floor(x)
    side = n % 2
    x = fract(x) * (1 - 2 * side) + side
    # Paw pairs alternate their lead on successive steps.
    priority = 0.54 + 0.46 * ((n // 2 + f.count[0]) % 2)
    loc = 0.255 + (f.width % 2 - 0.5) * 0.035 + f.extra * 0.011 * (side - 0.45)
    toe = x - 0.60 - 0.055 * f.m
    claws = x - 0.83 - 0.059 * f.h
    pad = fill(
        x - loc,
        0.028 + 0.108 * (f.k * (1 - side) + side * f.b),
        0.035 + 0.36 * f.dx * f.width,
    )
    tips = fill(dist(toe * 10), 0.112 + 0.102 * f.m, 0.077) * fill(toe, 0.119, 0.023)
    scratch = fill(abs(claws) - 0.053, 0.011 + 0.017 * h, 0.017)
    return _ink(
        k * (1 - side) * pad * priority * 1.48,
        b * side * pad * (1.6 - priority) * 1.4,
        m * tips * (0.66 + 0.55 * priority),
        h * scratch * (0.48 + 0.53 * (1 - side)),
    )


@instrument(
    "Marimba",
    "Four mallets choose different wooden bars. Each strike spreads from the middle of its bar and leaves a short ringing edge.",
    "Low mallet|Second mallet|Third mallet|High mallet",
    (
        "Bars per octave",
        4,
        2,
        7,
        "Add more choices for each mallet, making the bars narrower.",
    ),
    (
        "Ring time",
        17,
        5,
        36,
        "Let the last note linger. Lower it for fast, separate hits.",
    ),
)
def zone_mallet(f):
    voice = _voices(f, (0.04, 0.22, 0.05, 0.69), 0.25, 0.135)
    lanes = np.arange(4)
    group = f.width
    bars = group * 4
    order = f.count * np.array([1, -1, 2, -2]) + np.floor(f.phase * 1.7)
    # Each octave owns one of every four interspersed bars.
    selected = 4 * (order % group) + lanes
    u = f.z * bars
    illum = []
    for j in range(4):
        d = abs(u - selected[j] - 0.5)
        body = fill(d, 0.132 + 0.36 * f.lanes[j], 0.03 + 0.41 * f.dx * bars)
        note = voice[j] * body * (0.77 + 0.46 * wave(d * 1.1))
        edge = fill(d - 0.38, 0.074, 0.064) * voice[j] * 0.85
        illum.append(np.maximum(note, f.trail(edge, 0.01 * f.extra, "key" + str(j))))
    return _ink(*illum)


@instrument(
    "Lip Sync",
    "Two bright lips separate as the midrange rises. Bass stretches the corners, kicks add a centre pulse and treble adds teeth.",
    "Centre pulse|Mouth corners|Lip opening|Teeth",
    (
        "Mouth width",
        74,
        42,
        96,
        "Limit how far the corners can stretch towards the ends.",
    ),
    ("Teeth", 11, 5, 22, "More teeth create finer highlights on crisp consonants."),
)
def zone_mouth(f):
    k, b, m, h = _voices(f, (0.09, 0.06, 0.82, 0.03), 0.137, 0.164)
    r = f.rad
    jaw = 0.095 + 0.40 * f.m
    lips = fill(r - jaw, 0.021 + 0.058 * f.m, f.dx)
    sides = fill(r - f.width * 0.01 * (0.66 + 0.34 * f.b), 0.03 + 0.061 * f.b, f.dx)
    teeth = fill(r - 0.37 - 0.15 * f.h, 0.109 + 0.128 * f.h, 0.02) * _ticks(
        f, f.extra, 0.134
    )
    dot = fill(r, 0.024 + 0.086 * f.k, f.dx) * (1 - 0.34 * r)
    return _ink(
        k * dot, b * sides, m * lips * 1.28, h * teeth, (0.29, 0.46, 0.06, 0.96)
    )


@instrument(
    "Rock Pools",
    "Drops stir two separate pools. A low note ripples outwards while a higher note draws smaller rings back towards the middle.",
    "Left drop|Right drop|Inner ripples|Outer ripples",
    ("Waterline", 47, 28, 72, "Give more of the strip to the left pool."),
    ("Ripple count", 4, 2, 9, "Add smaller rings. Keep this low on short strips."),
)
def zone_pool(f):
    k, b, m, h = _voices(f, (0.02, 0.91, 0.05, 0.02), 0.155, 0.123)
    edge = f.width * 0.01
    left = f.z < edge
    r = abs(np.where(left, f.z / edge, (f.z - edge) / (1 - edge)) * 2 - 1)
    radii = 1 - np.exp(-4.2 * f.age[:2])
    d = r - np.where(left, 0.57 * radii[0] + 0.23 * f.k, 0.71 * radii[1] + 0.22 * f.b)
    aa = 0.03 + f.dx
    drop = fill(d, 0.043 + 0.084 * np.where(left, f.k, f.b), aa)
    current = dist(r * f.extra + np.where(left, 1, -1) * (f.phase[2] * 0.56 + f.m))
    inner = fill(current, 0.031 + 0.084 * f.m, 0.047) * fill(r, 0.52, 0.035)
    outer = fill(
        dist(r * f.extra - f.phase[3] * 0.63 + f.h), 0.037 + 0.075 * f.h, 0.052
    ) * clip((r - 0.46) * 13)
    return _ink(k * left * drop, b * (~left) * drop * 1.5, m * inner * 0.74, h * outer)


@instrument(
    "Four Corners",
    "One section per band. The low pair grow from the ends. The high pair grow from the middle. A detached marker holds each peak.",
    "Left edge|Right edge|Centre left|Centre right",
    ("Gap", 12, 3, 28, "Leave space on either side of each section."),
    (
        "Peak fall",
        24,
        6,
        68,
        "Choose how long each peak takes to drop back to its bar.",
    ),
)
def zone_meter(f):
    voice = _voices(f, (0.49, 0.46, 0.04, 0.01), 0.084, 0.09)
    peaks = f.s["markers"] = np.maximum(
        f.lanes, f.s.get("markers", f.lanes) - f.delta * 100 / f.extra
    )
    u = f.z * 4
    role = pick(np.floor(u), 0, 2, 3, 1)
    x = fract(np.where(f.z >= 0.5, 4 - u, u))
    x = np.where(role >= 2, 1 - x, x)
    x = (x - 0.005 * f.width) / (1 - 0.01 * f.width)
    # Expanding area follows energy, with a thin peak on its own track.
    height = 0.55 * f.lanes[role] ** 2.4 + 0.22 * f.accent[role] + 0.046
    aa = 0.02 + 1.75 * f.dx
    size = fill(x - height * 0.5, height * 0.5, aa)
    pin = fill(x - 0.05 - 0.88 * peaks[role], 0.03, aa)
    return voice[role] * (size + pin * 0.91), clip(0.26 * role + 0.32 * x)


@instrument(
    "Covalent",
    "Two atoms drift together. The midrange draws a dotted bond between them. Treble shoots electrons into orbit.",
    "Left atom|Right atom|Bond|Electrons",
    ("Bond length", 57, 34, 80, "Change how far apart the two atoms rest."),
    ("Electron pairs", 2, 1, 5, "Give each atom more orbiting points."),
)
def zone_bond(f):
    k, b, m, h = _voices(f, (0.14, 0.13, 0.12, 0.61), 0.17, 0.144)
    r = f.rad
    left = f.z < 0.5
    spread = f.width * 0.01
    low = np.where(left, f.k, f.b)
    centre = spread * (1.15 - 0.59 * low)
    d = r - centre
    core = fill(d, 0.048 + 0.064 * low, f.dx)
    join = clip((centre - r - 0.08) * 21)
    bond = join * fill(dist(r * (3.0 + 6 * f.m)), 0.129 + 0.078 * m, 0.052)
    electron = 0
    # Some electrons hide behind the core when their orbits overlap.
    for j in range(int(f.extra)):
        theta = (f.phase[3] * 0.82 + j / f.extra) * tau
        offset = (
            0.28 * np.sin(np.where(left, theta, -theta + 0.53)) * (0.54 + 0.62 * f.h)
        )
        electron = np.maximum(electron, fill(d - offset, 0.021 + 0.022 * f.h, f.dx))
    return _ink(
        k * core * left,
        b * core * (~left),
        m * bond,
        h * electron,
        (0.23, 0.73, 0.04, 0.97),
    )


@instrument(
    "Domino Run",
    "Successive kicks start a chain from alternating ends. Bass starts a second run in reverse. Higher notes bring the pieces back upright.",
    "First fall|Reverse fall|Middle row|Top edges",
    ("Dominoes", 13, 5, 24, "Choose more pieces for a finer cascade."),
    ("Chain time", 39, 12, 85, "A higher number spreads the fall over a longer time."),
)
def zone_domino(f):
    k, b, m, h = _voices(f, (0.72, 0.11, 0.07, 0.1), 0.086, 0.126)
    u = f.z * f.width
    index = np.floor(u)
    x = fract(u)
    when = (index + 0.5) / f.width
    if f.count[0] % 2:
        when = 1 - when
    # A hit reaching each domino knocks it over, exposing its coloured face.
    rate = f.extra * 0.01
    prior = f.history(when * rate, 0)
    echo = f.history((1 - when) * rate, 1)
    left = clip(2.8 * (prior - f.history(when * rate + 0.055, 0)))
    right = clip(2.8 * (echo - f.history((1 - when) * rate + 0.055, 1)))
    tilt = 0.24 * (right - left) + 0.135 * (f.m - 0.3)
    aa = 0.03 + 0.42 * f.dx * f.width
    first = fill(x - 0.23 + 0.18 * left, 0.055 + 0.08 * left, aa)
    second = fill(x - 0.78 - 0.14 * right, 0.045 + 0.084 * right, aa)
    down = fill(x - 0.48 + tilt, 0.049 + 0.041 * f.m, aa)
    tips = fill(x - 0.61 + 0.46 * f.h, 0.041, aa)
    low = first * (0.98 * k * (index % 2) + left * 0.64)
    bass = second * (0.97 * b * (1 - index % 2) + right * 0.69)
    return _ink(low, bass, m * down, h * tips, (0.04, 0.55, 0.82, 0.98))


@instrument(
    "Skylift",
    "Two lifts carry blocks up from the ends. The middle pair drops down from the ceiling. A note leaves a short trail of lit floors.",
    "First lift|Second lift|Third lift|Fourth lift",
    ("Floors", 7, 4, 14, "Add smaller floors to each shaft."),
    ("Floor lights", 32, 6, 70, "Keep more of the recently visited floors glowing."),
)
def zone_stack(f):
    v = _voices(f, (0.02, 0.08, 0.58, 0.32), 0.075, 0.097)
    u = f.z * 4
    bank = np.floor(u).astype(int) % 4
    x = np.where((bank == 0) | (bank == 2), fract(u), 1 - fract(u)) * f.width
    target = f.lanes * (f.width - 1) + 0.5
    # Integrate a damped cable with stable steps at low and high output rates.
    cabin = f.s.get("cabin", np.full(4, 0.5))
    velocity = f.s.get("velocity", np.zeros(4))
    steps = 1 + int(f.delta / 0.014)
    dt = f.delta / steps
    for _ in range(steps):
        velocity = (velocity + (target - cabin) * dt * 950) * exp(-36 * dt)
        cabin = np.clip(cabin + velocity * dt, 0.25, f.width - 0.25)
    f.s.update(cabin=cabin, velocity=velocity)
    aa = 0.08 + 0.85 * f.dx * f.width
    car = fill(x - cabin[bank], 0.34 + 0.58 * f.lanes[bank], aa)
    track = fill(np.floor(x) + 0.5 - cabin[bank], 0.44, 0.21) * fill(
        dist(x - 0.5), 0.17, 0.083
    )
    light = f.trail(track * v[bank], 0.006 * f.extra)
    return v[bank] * car + 0.63 * light, clip(
        0.26 * bank + 0.23 * x / f.width - 0.115 * light
    )


@instrument(
    "Jacquard",
    "Kick and bass pull alternating threads. Mids weave a chevron through the cloth while treble stitches along its edge.",
    "Warp|Weft|Chevron|Stitches",
    ("Threads", 15, 6, 32, "More threads produce a tighter weave."),
    ("Repeat", 3, 2, 9, "Set the number of folds in each chevron."),
)
def zone_loom(f):
    k, b, m, h = _voices(f, (0.07, 0.21, 0.37, 0.35), 0.052, 0.165)
    u = f.z * f.width
    index = np.floor(u)
    x = fract(u)
    aa = 0.026 + 0.34 * f.width * f.dx
    weave = fold(index / f.extra + f.phase[2] * 0.58)
    filaments = fill(x - 0.64 + 0.43 * f.k, 0.047 + 0.065 * f.k, aa)
    across = fill(x - 0.28 - 0.43 * f.b, 0.036 + 0.071 * f.b, aa)
    pattern = fill(x - 0.12 - 0.75 * weave, 0.033 + 0.055 * f.m, aa)
    stitch = fill(dist(2 * x - 0.23 - f.h * 0.41), 0.096, 0.069)
    order = (index + f.count[0]) % 2
    return _ink(
        k * order * filaments,
        b * (1 - order) * across,
        m * pattern * (0.5 + 0.79 * weave),
        h * stitch * clip(2.52 * weave - 1.12),
        (0.06, 0.32, 0.9, 0.64),
    )


@instrument(
    "Trapeze",
    "Two acrobats swing in from opposite ends. The mids lift a catcher from the centre. Treble throws two handfuls of chalk.",
    "Left swing|Right swing|Catcher|Chalk",
    ("Reach", 41, 21, 54, "Increase the arcs until the two swings meet."),
    ("Flight", 36, 16, 68, "Larger values slow the crossing and return."),
)
def zone_swing(f):
    k, b, m, h = _voices(f, (0.15, 0.78, 0.07, 0.0), 0.22, 0.132)
    # One arch per strike with stored launch amplitude.
    heights = f.s["launch"] = np.where(f.hit, f.raw, f.s.get("launch", np.zeros(4)))
    arc = np.sin(np.pi * clip(f.age * 52 / f.extra)) * heights
    u = f.z
    x = 0.094 + 0.01 * f.width * (0.16 * f.k + 0.92 * arc[0])
    y = 0.91 - 0.01 * f.width * (0.21 * f.b + 0.89 * arc[1])
    a = fill(u - x, 0.019 + 0.029 * f.k, f.dx * 0.84)
    c = fill(u - y, 0.024 + 0.029 * f.b, f.dx * 0.84)
    left = f.trail(a * k, 0.052, "ribbonL")
    right = f.trail(c * b, 0.066, "ribbonR")
    catcher = fill(f.rad - 0.065 - 0.30 * f.m, 0.038 + 0.028 * f.m, f.dx)
    chalk = fill(abs(f.rad - 0.43) - 0.23 * arc[3], 0.071, 0.02) * _ticks(
        f, 26, 0.15 + 0.11 * f.h
    )
    return _ink(left, right, m * catcher, h * chalk, (0.01, 0.69, 0.38, 0.98))


@instrument(
    "Silver Screen",
    "A kick advances one frame of light. Bass opens the shutter. The midrange leaves a film negative behind and treble lights the sprocket holes.",
    "Film advance|Shutter|Negative|Sprockets",
    ("Frames", 5, 3, 12, "Fit more frames of film across the strip."),
    ("Exposure", 45, 22, 88, "Set how much of each film frame can glow."),
)
def zone_film(f):
    k, b, m, h = _voices(f, (0.85, 0.07, 0.07, 0.01), 0.063, 0.172)
    u = f.z * f.width
    first = (f.count[0] + np.floor(f.phase[0] * 1.55)) % f.width
    slide = 0.72 * exp(-f.age[0] * 19)
    x = fract(u + slide)
    frame = (np.floor(u + slide) - first) % f.width
    width = f.extra * 0.005
    aa = 0.014 + 0.38 * f.width * f.dx
    image = fill(x - 0.50, width, aa)
    light = fill(x - 0.5, width * f.b, aa)
    prev = frame == f.width - 1
    neg = fill(abs(x - 0.5) - (0.14 + 0.099 * f.m), 0.042 + 0.038 * f.m, aa)
    sprocket = fill(dist(x), 0.027 + 0.032 * f.h, aa)
    return _ink(
        k * image * (frame == 0),
        b * light * (frame == 1),
        m * neg * (prev + 0.46 * (frame == 2)),
        h * sprocket,
        (0.04, 0.42, 0.88, 0.66),
    )


@instrument(
    "Seed Bank",
    "A kick plants a seed. Bass raises a stem. Mids make the last notes flower, and treble unfolds a pair of petals.",
    "Seeds|Stems|Blossoms|Petals",
    ("Seed beds", 9, 4, 18, "Add more beds to grow smaller plants along the strip."),
    (
        "Bloom delay",
        15,
        6,
        36,
        "Delay the flowers by 10 milliseconds per step. Try 15 for a short echo.",
    ),
)
def zone_bloom(f):
    k, b, m, h = _voices(f, (0.05, 0.02, 0.20, 0.73), 0.114, 0.14)
    u = f.z * f.width
    n = np.floor(u)
    x = fract(u)
    aa = 0.011 + 0.31 * f.width * f.dx
    # Neighbouring beds grow in opposite directions. The time since a
    # planted note determines how far up the stalk a bud can sprout.
    x = np.where(n % 2, x, 1 - x)
    seeds = fill(x - 0.146, 0.025 + 0.054 * f.k, aa) * ((n + f.count[0]) % 2 == 0)
    length = 0.041 + 0.123 * f.b
    stem = fill(x - 0.24 - length * 0.5, length * 0.5, aa) * ((n + f.count[1]) % 3 != 1)
    delay = f.extra * 0.01 * (0.69 + 0.62 * _noise(n))
    age = f.history(delay, 0)
    strength = f.history(delay, 1)
    head = 0.59 + 0.044 * age + 0.023 * strength + 0.081 * f.m
    flower = fill(x - head, 0.021 + 0.044 * f.m, aa) * (0.64 + 0.46 * strength)
    petal = fill(abs(x - head) - 0.066 - 0.106 * f.h, 0.015 + 0.018 * f.h, aa)
    return _ink(k * seeds, b * stem, m * flower, h * petal, (0.71, 0.18, 0.93, 0.41))


@instrument(
    "Escapement",
    "Two meshing gear wheels tick in opposite directions. A midrange catch locks their teeth and glitter sparks where the gears meet.",
    "Drive wheel|Driven wheel|Catch|Sparks",
    ("Teeth", 7, 3, 14, "Add narrower teeth around the gear rims."),
    ("Wheel ratio", 14, 6, 22, "Increase the number of teeth on the smaller wheel."),
)
def zone_gear(f):
    k, b, m, h = _voices(f, (0.22, 0.32, 0.09, 0.37), 0.056, 0.135)
    u = f.z
    left = u < 0.57
    edge = np.where(left, u / 0.57, (1 - u) / 0.43)
    ratio = f.extra * 0.1
    spin = 0.77 * f.phase[0] + 0.51 * f.phase[1]
    turn = spin + 0.087 * sin(spin * tau) * f.m
    x = np.where(left, f.width * edge - turn, f.width * edge * ratio + turn)
    tooth = fill(
        dist(x), 0.039 + 0.089 * np.where(left, f.k, f.b), 0.033 + 0.74 * f.dx * f.width
    )
    catch = fill(abs(edge - 0.42) - 0.28 * f.m, 0.035, 0.022)
    steel = fill(u - 0.57, 0.029 + 0.103 * f.h, 0.013)
    spark = clip((_noise(np.floor(u * 160) + f.count[3] * 7) - 0.55) * 4)
    return _ink(
        k * left * tooth,
        b * (~left) * tooth,
        m * catch,
        h * spark * steel,
        (0.18, 0.76, 0.46, 1.0),
    )
