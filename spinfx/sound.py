"""Per-look audio response. No shared DSP mutation or playback gain."""

from collections import deque
import math
import numpy as np
from dsp import KEYS

EDGES = (
    28,
    65,
    100,
    145,
    215,
    315,
    445,
    635,
    910,
    1270,
    1800,
    2500,
    3550,
    4950,
    6950,
    9800,
    16500,
)
LANES = (slice(0, 2), slice(2, 5), slice(5, 11), slice(11, 16))
# Preserve the original four low bits, including 15 for every pre-1.5.0b2 mix.
SIGNALS = ("beat", "downbeat", "transient", "spectrum", "loudness")
ALL_SOURCES = (1 << (len(KEYS) + len(SIGNALS))) - 1
# Event envelopes are scalar. Map their actual strengths into the 16 visual
# bins so meter, particle, four-role and spectral designs can all use them.
# A beat leads in the low range, a bar is broad and an attack leads at the top.
# These are lighting weights, never synthetic audio or a second rhythm clock.
_EVENT_SHAPES = (
    np.array([1, .96, .91, .83, .75, .64, .58, .53, .48, .44, .40, .36, .32, .28, .25, .23]),
    np.array([.79, .84, .90, .96, 1, .98, .94, .90, .86, .84, .82, .81, .82, .87, .93, 1]),
    np.array([.21, .23, .26, .30, .35, .41, .47, .54, .64, .71, .78, .85, .92, 1, .95, .88]),
)

DEFAULT = {}
SCHEMA = []


def _range(group, key, label, default, lo, hi, step, unit, tip):
    DEFAULT[key] = default
    SCHEMA.append(
        dict(
            key=key,
            label=label,
            group=group,
            min=lo,
            max=hi,
            step=step,
            unit=unit,
            help=tip,
        )
    )


_range(
    "Input",
    "gain_db",
    "Response gain",
    0,
    -24,
    24,
    0.5,
    "dB",
    "Change how strongly the lights react. Speaker volume stays the same.",
)
_range(
    "Input",
    "gate",
    "Noise gate",
    0,
    0,
    95,
    1,
    "%",
    "Ignore sound below this input level. Start just above the room noise. Zero disables the gate.",
)
_range(
    "Input",
    "hold_ms",
    "Gate hold",
    60,
    0,
    600,
    5,
    "ms",
    "Keep the gate open across short gaps. It closes at 75% of the opening threshold.",
)
_range(
    "Input",
    "delay_ms",
    "Extra visual delay",
    0,
    0,
    5000,
    5,
    "ms",
    "Delay this look after the Audio offset. Use when this strip leads the music.",
)

_range(
    "Equaliser",
    "low_cut",
    "Lowest frequency",
    28,
    28,
    9800,
    1,
    "Hz",
    "Remove energy below this point. A cut inside a spectrum band attenuates that band.",
)
_range(
    "Equaliser",
    "high_cut",
    "Highest frequency",
    16500,
    65,
    16500,
    1,
    "Hz",
    "Remove energy above this point. Set higher than the lowest frequency.",
)
for _i, (_key, _name) in enumerate(
    zip(("sub", "bass", "mid", "high"), ("Sub", "Bass", "Mid", "Treble"))
):
    _range(
        "Equaliser",
        _key + "_db",
        _name + " gain",
        0,
        -24,
        12,
        0.5,
        "dB",
        "Shape the spectrum before Sound mix. The crossovers set the limits of this EQ band.",
    )
    if _i < 3:
        _default, _lo, _hi = ((100, 45, 165), (315, 170, 900), (2500, 950, 9800))[_i]
        _range(
            "Equaliser",
            _key + "_split",
            _name + " crossover",
            _default,
            _lo,
            _hi,
            5,
            "Hz",
            "Set the boundary with the next EQ band. Different adjacent gains reveal the change.",
        )

_range(
    "Dynamics",
    "attack_ms",
    "Extra attack",
    0,
    0,
    500,
    5,
    "ms",
    "Slow the rise of level and frequency meters. Zero follows the source.",
)
_range(
    "Dynamics",
    "release_ms",
    "Extra release",
    0,
    0,
    1000,
    5,
    "ms",
    "Smooth falling levels. Longer times leave a softer tail after hits.",
)
_range(
    "Dynamics",
    "curve",
    "Response curve",
    1,
    0.25,
    3,
    0.05,
    "×",
    "Below one lifts quiet details. Above one favours louder peaks.",
)
_range(
    "Dynamics",
    "compress",
    "Compression",
    0,
    0,
    100,
    1,
    "%",
    "Bring softer passages closer to peaks while keeping the maximum level fixed.",
)

DEFAULT["detector"] = "auto"
SCHEMA.append(
    dict(
        group="Beats",
        key="detector",
        label="Beat detector",
        options={
            "auto": "Automatic",
            "flux": "Spectrum rise",
            "low": "Kick and bass",
            "high": "Treble",
            "level": "Volume rise",
        },
        help="Automatic keeps the input detector at neutral settings. Other modes listen for rises in the selected range.",
    )
)
_range(
    "Beats",
    "sensitivity",
    "Beat sensitivity",
    1,
    0.25,
    4,
    0.05,
    "×",
    "Higher values catch gentler attacks. Lower values reject small changes.",
)
_range(
    "Beats",
    "retrigger_ms",
    "Minimum beat gap",
    175,
    50,
    800,
    5,
    "ms",
    "Increase the gap to reject double triggers. Shorter gaps follow faster rhythms.",
)
_range(
    "Beats",
    "decay_ms",
    "Beat decay",
    150,
    20,
    1500,
    5,
    "ms",
    "Time for a detected accent to fall to about 37% of its peak. Independent of meter release.",
)

for _i, (_a, _b) in enumerate(zip(EDGES, EDGES[1:])):
    _range(
        "Fine EQ",
        f"eq{_i}",
        f"{_a}–{_b} Hz",
        0,
        -36,
        12,
        0.5,
        "dB",
        "Trim this analysis band in addition to the broad EQ. Zero leaves its gain unchanged.",
    )


def validate(settings):
    if type(settings) is not dict or settings.keys() != DEFAULT.keys():
        raise ValueError("Check the sound controls in this look.")
    for spec in SCHEMA:
        v = settings[spec["key"]]
        if "options" in spec:
            ok = type(v) is str and v in spec["options"]
        else:
            ok = type(v) in (int, float) and spec["min"] <= v <= spec["max"]
        if not ok:
            raise ValueError("Check " + spec["label"] + ".")
    if settings["low_cut"] >= settings["high_cut"]:
        raise ValueError("The lowest frequency must be below the highest frequency.")
    return settings


def _weights(s):
    # Log-width overlap avoids discontinuities as a boundary crosses a bin.
    edges = np.log(EDGES)
    start = np.maximum(edges[:-1], math.log(s["low_cut"]))
    end = np.minimum(edges[1:], math.log(s["high_cut"]))
    boundaries = np.log(
        [EDGES[0], s["sub_split"], s["bass_split"], s["mid_split"], EDGES[-1]]
    )
    w = np.zeros(16)
    for i, key in enumerate(("sub_db", "bass_db", "mid_db", "high_db")):
        overlap = np.minimum(end, boundaries[i + 1]) - np.maximum(start, boundaries[i])
        w += np.maximum(overlap, 0) * 10 ** (s[key] / 20)
    fine = np.array([s[f"eq{i}"] for i in range(16)])
    return w / np.diff(edges) * np.power(10.0, fine / 20)


def _quiet(a):
    out = dict(
        a,
        level=0.0,
        onset=False,
        beat=0.0,
        kick=0.0,
        bass=0.0,
        mid=0.0,
        high=0.0,
        spectrum=np.zeros(16),
        wave=np.zeros_like(a["wave"]),
    )
    for k in ("pitch", "pitch_hz", "confidence", "pitch_confidence"):
        if k in out:
            out[k] = 0.0
    return out


class Response:
    """One state per Look. Audio feature snapshots are read-only on input."""

    def __init__(self, settings, mask=15, gains=(1, 1, 1, 1), signal_gains=(1,) * 5):
        self.s = s = validate(settings).copy()
        extra = [g if mask & (16 << i) else 0. for i, g in enumerate(signal_gains)]
        self.signals = any(extra)
        if self.signals:
            self.events = tuple((key, shape * gain) for key, shape, gain in
                                zip(SIGNALS, _EVENT_SHAPES, extra) if gain)
            self.spectrum_gain, self.loudness_gain = extra[3:]
            self.event_ids = {}
            # Leave space for the next attack when sustained sources overlap.
            sources = sum(bool(g) for g in extra) + bool(mask & 15 and any(
                g and mask & (1 << i) for i, g in enumerate(gains)))
            self.headroom = 1 / (1 + 0.38 * (sources - 1))
        else:
            mask &= 15

        self.focused = mask != 15 or min(gains) == 0
        self.bypass = not self.focused and s == DEFAULT
        if self.focused:
            self.selection = np.repeat(
                [gain if mask & (1 << i) else 0.0 for i, gain in enumerate(gains)],
                (2, 3, 6, 5),
            )
            self.count = max(1, np.count_nonzero(self.selection))
            self.selected = [i for i, g in enumerate(gains) if g and mask & (1 << i)]
            self.measure = range(4) if self.signals else self.selected
            if self.signals:
                self.count = 16

        self.delay = s["delay_ms"] / 1000
        self.clock = 0.0
        self.buffer = deque(maxlen=1024)
        self.last = None
        self.eq = None
        if any(
            s[f["key"]] != DEFAULT[f["key"]]
            for f in SCHEMA
            if f["group"] in ("Equaliser", "Fine EQ")
        ):
            weights = _weights(s)
            if not np.allclose(weights, 1, rtol=0, atol=1e-12):
                self.eq = weights
        self.gain = 10 ** (s["gain_db"] / 20)
        self.gate = s["gate"] / 100
        self.hold_until = -1.0
        self.open = not self.gate
        self.env = np.zeros(21)
        self.before = np.zeros(21)
        self.floor = 0.0
        self.last_hit = self.accent = -1e10
        self.detect = (
            self.focused
            or s["detector"] != "auto"
            or s["sensitivity"] != 1
            or s["retrigger_ms"] < 175
            or self.eq is not None
        )
        self.native = (
            not self.detect
            and s["decay_ms"] == 150
            and s["retrigger_ms"] == 175
            and not self.gate
        )

    def _beat(self, v, dt, a):
        s = self.s
        if self.native:
            return a["onset"], a["beat"]
        if not self.open:
            self.before.fill(0)
            self.floor = 0.0
            self.accent = -1e10
            return False, 0.0
        if self.detect:
            change = np.maximum(v - self.before, 0)
            self.before = v
            source = s["detector"]
            if source == "low":
                rise = float(change[:5].max())
            elif source == "high":
                rise = float(change[11:16].max())
            elif source == "level":
                rise = float(change[20])
            else:
                rise = (
                    float(change[:16].sum() / self.count)
                    if self.focused
                    else float(change[:16].mean())
                )
                if source == "auto":
                    rise += 0.24 * float(change[:3].mean())
            rise *= min(3.0, max(1.0, 0.025 / dt))
            # Update the baseline even after a stall, but never turn an old
            # spectrum into a new hit. Intentional visual delay comes later.
            hit = not a.get("attack_expired") and (
                rise > max(0.045, self.floor * 1.65) / s["sensitivity"]
            )
            self.floor += (rise - self.floor) * (1 - math.exp(-3 * dt))
        else:
            hit = a["onset"]
        if self.signals and s["detector"] == "auto" and v[20] > 0:
            # A selected timing event can coincide with sustained energy.
            # Consume its counter once even if the analyser frame is reused.
            hit = hit or a.get("mix_event", False)
        onset = bool(
            hit and self.clock - self.last_hit + 1e-9 >= s["retrigger_ms"] / 1000
        )
        if onset:
            self.last_hit = self.accent = self.clock
        return onset, math.exp(-(self.clock - self.accent) * 1000 / s["decay_ms"])

    def _add_signals(self, bins, a):
        music = a.get("music")
        fresh = False
        if music and not a.get("attack_expired") and a.get("rms") != 0:
            counts = music.get("counts") or {}
            for key, weight in self.events:
                strength = music.get(key, 0.)
                count = counts.get(key)
                if count is not None:
                    if count and count != self.event_ids.get(key) and strength > .04:
                        fresh = True
                    self.event_ids[key] = count
                if strength:
                    bins += weight * strength
            if self.spectrum_gain and "spectrum" in music:
                bins += np.asarray(music["spectrum"]) * self.spectrum_gain
            if self.loudness_gain:
                bins += self.loudness_gain * music.get("loudness", 0.)
        bins *= self.headroom
        # A gentle shoulder keeps coincident hits distinct instead of clipping
        # every lit pixel to the same value. Values below 0.70 are unchanged.
        excess = np.maximum(bins - .70, 0.)
        bins -= excess * excess / (.30 + excess)
        return fresh

    def _focus(self, a):
        # Rebuild all five envelopes locally. Never reuse a broadband
        # waveform, pitch, gate, beat, onset or RMS on a selected mix.
        bins = a["spectrum"] * self.selection
        present = a.get("focus_lanes")
        if present is not None:
            for i in self.selected:
                if not present[i]:
                    bins[LANES[i]] = 0.0
        event = self.signals and self._add_signals(bins, a)
        if self.eq is not None:
            bins *= self.eq
        local = _quiet(a)
        if event:
            local["mix_event"] = True
        local.pop("focus_lanes", None)
        local["spectrum"] = bins
        strength = 0.0
        for i in self.measure:
            part = bins[LANES[i]]
            # Scale sparse instruments up within their own lane. Keep room
            # for extra sources when several lanes light up together.
            amount = float(
                part.max() if i < 2 else 0.60 * part.max() + 0.40 * part.mean()
            )
            local[KEYS[i]] = amount
            strength += amount * amount
        local["level"] = math.sqrt(strength / (4 if self.signals else max(1, len(self.selected)) ** .6))
        return local

    def _process(self, a, dt):
        if self.focused:
            a = self._focus(a)

        s = self.s
        if self.gate:
            threshold = self.gate * (0.75 if self.open else 1.0)
            if a["level"] >= threshold:
                self.open = True
                self.hold_until = self.clock + s["hold_ms"] / 1000
            elif self.clock >= self.hold_until:
                self.open = False
        v = np.zeros(21)
        scale = self.gain if self.open else 0.0
        if self.open:
            raw = a["spectrum"]
            v[:16] = raw
            v[16:] = [a[k] for k in KEYS] + [a["level"]]
            if not self.focused and self.eq is not None:
                v[:16] *= self.eq
                # Keep source and reference envelopes. Estimate each channel's
                # relative gain using the PCM analyser's peak/mean convention.
                for i, lane in enumerate(LANES):
                    measure = np.max if i < 2 else np.mean
                    before = float(measure(raw[lane]))
                    ratio = float(measure(v[lane])) / before if before else 0.0
                    v[16 + i] *= ratio
                total = float(raw @ raw)
                ratio = math.sqrt(float(v[:16] @ v[:16]) / total) if total else 0.0
                v[20] *= ratio
                scale *= ratio
            v *= self.gain
            np.minimum(v, 1.0, out=v)
        onset, beat = self._beat(v, dt, a)
        if s["curve"] != 1:
            v = v ** s["curve"]
        if s["compress"]:
            c = 0.04 * s["compress"]
            v = v * (1 + c) / (1 + c * v)
        if s["attack_ms"] or s["release_ms"]:
            times = np.where(v > self.env, s["attack_ms"], s["release_ms"])
            self.env += (v - self.env) * (
                1 - np.exp(-1000 * dt / np.maximum(times, 0.0001))
            )
            v = self.env.copy()
        out = dict(
            a if self.open else _quiet(a),
            spectrum=v[:16],
            level=float(v[20]),
            beat=beat,
            onset=onset,
            wave=np.clip(a["wave"] * scale, -1, 1),
        )
        for i, key in enumerate(KEYS):
            out[key] = float(v[16 + i])
        return out

    def skip(self, seconds):
        """Advance past a missed interval without replaying expired attacks."""
        if self.bypass:
            return
        self.clock += seconds
        if self.delay:
            self.last = None
            while self.buffer and self.buffer[0][0] <= self.clock + 1e-9:
                self.buffer.popleft()

    def apply(self, a, dt):
        if self.bypass:
            return a
        dt = max(dt, 1e-6)
        self.clock += dt
        frame = self._process(a, dt)
        if not self.delay:
            return frame
        # Preserve short attacks across render jitter. A held frame must not
        # fire its onset twice when the next sample has not arrived yet.
        # Focus is already resolved. Don't retain unused full spectra for
        # several seconds on outputs configured with a visual delay.
        frame.pop("focus_lanes", None)
        self.buffer.append((self.clock + self.delay, frame))
        hit = False
        while self.buffer and self.buffer[0][0] <= self.clock + 1e-9:
            _, self.last = self.buffer.popleft()
            hit |= bool(self.last["onset"])
        if self.last is None:
            silent = _quiet(a)
            # No cue has reached the front of the delay queue yet. Sending
            # upcoming IDs on a silent frame consumes the first real hit.
            silent.pop("markers", None)
            silent.pop("music", None)
            silent.pop("local_cues", None)
            return silent
        delayed = dict(self.last, onset=hit)
        # Never replay a previous source or seek's marker from the delay.
        markers = delayed.get("markers")
        if markers and markers["epoch"] != (a.get("markers") or {}).get("epoch"):
            delayed.pop("markers")
            delayed.pop("music", None)
            delayed.pop("local_cues", None)
        return delayed
