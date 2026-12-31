"""Streaming analysis. No PCM is persisted or sent to the web UI."""

import math, time, threading
import numpy as np

KEYS = ("kick", "bass", "mid", "high")


def reference(t, dt):
    """A silent pattern generator exclusively for the preview."""
    phase = t * 1.92
    hit = math.exp(-6 * (phase % 1))
    hats = math.exp(-8 * ((phase * 2 + 0.4) % 1))
    j = np.arange(16)
    energy = (0.5 + 0.48 * np.sin(j * 1.72 + t * 6.4 + np.sin(t * 0.6 + j) * 1.75)) ** 2
    spectrum = np.clip(
        0.04 + 0.74 * energy + hit * np.exp(-j / 4) + hats * j / 24, 0, 1
    )
    return dict(
        pitch=0.0,
        level=0.36 + 0.52 * hit,
        kick=hit,
        bass=0.24 + 0.63 * hit,
        mid=0.25 + 0.62 * energy[7],
        high=0.19 + 0.77 * hats,
        beat=hit,
        onset=int(phase) > int(phase - dt * 1.92),
        spectrum=spectrum,
        wave=np.sin(jj * 5 + t * 6) * (0.16 + 0.63 * hit)
        + 0.17 * np.sin(jj * 19 + t * 3),
    )


jj = np.linspace(0, math.pi * 2, 128)


_EDGES = np.array(
    [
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
    ]
)
_DEFAULT = dict(
    fft="2048",
    bank="peak",
    resolution=24,
    isolation=0,
    threshold=0.0006,
    pitch_method="off",
    confidence=0.55,
)


def _check(settings):
    for key, choices in (
        ("fft", ("1024", "2048", "4096", "8192")),
        ("bank", ("peak", "rms", "mel", "log")),
        ("pitch_method", ("off", "peak", "period")),
    ):
        if type(settings[key]) is not str or settings[key] not in choices:
            raise ValueError(f"Invalid analyser setting {key}.")
    for key, minimum, maximum in (
        ("resolution", 12, 96),
        ("isolation", 0, 100),
        ("threshold", 0.0, 0.1),
        ("confidence", 0.0, 1.0),
    ):
        v = settings[key]
        types = (int,) if key in ("resolution", "isolation") else (float, int)
        if type(v) not in types or not minimum <= v <= maximum:
            raise ValueError(f"Check analyser setting {key}.")


class _Bank:
    """A short, cached projection from live FFT bins onto the 16 lighting bands."""

    def __init__(self, size, rate, bank, count):
        self.name = bank
        self.rate = rate
        # Retain the original nearest-bin convention for narrow low bands.
        edges = (_EDGES * size / rate).round().astype(int)
        self.edges = np.minimum(size // 2, np.maximum.accumulate(np.maximum(edges, 1)))
        self.starts = self.edges[:-1]
        self.ends = np.maximum(self.starts + 1, self.edges[1:])
        self.active = _EDGES[:-1] < rate / 2
        if bank in ("peak", "rms"):
            return
        # Mel and logarithmic triangles. Each FFT bin contributes its power
        # to at most two adjacent filters, avoiding a dense 96 x 4097 matrix.
        hz = np.arange(size // 2 + 1) * rate / size
        select = np.flatnonzero((hz >= 28) & (hz <= 16500))
        self.select = select
        upper = min(rate / 2, 16500)
        offset = 700 if bank == "mel" else 0
        scale = np.log(hz[select] + offset)
        centres = np.linspace(math.log(28 + offset), math.log(upper + offset), count)
        pos = np.interp(scale, centres, np.arange(count))
        self.left = np.minimum(pos.astype(int), count - 2)
        self.right = self.left + 1
        self.frac = pos - self.left
        self.count = count
        self.weights = self._project(np.ones(len(select)))
        # Filters with no supporting FFT bins (short windows) have no mass.
        self.weights[self.weights == 0] = 1.0

    def _project(self, p):
        return np.bincount(
            self.left, p * (1 - self.frac), minlength=self.count
        ) + np.bincount(self.right, p * self.frac, minlength=self.count)

    def read(self, freq):
        if self.name == "peak":
            # One reduction for all 16 bands. Coincident starts use a single
            # bin, exactly like the legacy slices on short FFT windows.
            return np.maximum.reduceat(freq[: self.ends[-1]], self.starts)
        power = freq**2
        if self.name != "rms":
            filters = self._project(power[self.select]) / self.weights
            # Reconstruct at the input frequencies before reducing to the same
            # fixed cut points used by EQ and all of the existing effects.
            power.fill(0)
            power[self.select] = (
                filters[self.left] * (1 - self.frac) + filters[self.right] * self.frac
            )
        total = np.empty(len(power) + 1)
        total[0] = 0
        np.cumsum(power, out=total[1:])
        result = np.sqrt(
            (total[self.ends] - total[self.starts]) / (self.ends - self.starts)
        )
        return result * self.active


def _parabolic(left, middle, right):
    curvature = left - 2 * middle + right
    if curvature >= 0:
        return 0.0
    return min(0.5, max(-0.5, 0.5 * (left - right) / curvature))


def _peak_pitch(freq, rate, confidence):
    """Interpolate the strongest partial on the log-magnitude scale."""
    size = 2 * (len(freq) - 1)
    peak = 1 + int(np.argmax(freq[1:]))
    if peak == len(freq) - 1:
        return 0.0
    power = freq**2
    around = power[max(1, peak - 1) : peak + 2].sum()
    if around <= 0 or around < confidence * power[1:].sum():
        return 0.0
    delta = _parabolic(*np.log(np.maximum(freq[peak - 1 : peak + 2], 1e-20)))
    hz = float((peak + delta) * rate / size)
    return hz if 28 <= hz <= 16500 else 0.0


def _period_pitch(data, rate, confidence):
    """Estimate a fundamental from the normalised autocorrelation of real PCM."""
    n = len(data)
    if rate < 12000:
        # Preserve sub-sample peaks even on low-rate input where a high
        # note can have fewer than six samples per period.
        bins = np.fft.rfft(data)
        bins[-1] *= 0.5
        data = np.fft.irfft(bins, n=2 * n) * 2
        n, rate = len(data), rate * 2
    end = min(n // 2, math.ceil(rate / 35))
    if rate / 2000 > end:
        return 0.0
    # Zero padding avoids circular overlap. The two energy terms correspond
    # exactly to the two overlapping windows at each lag.
    spectrum = np.fft.rfft(data, 2 * n)
    corr = np.fft.irfft(spectrum * spectrum.conj(), 2 * n)[: end + 2]
    energy = np.concatenate(([0.0], np.cumsum(data * data)))
    lag = np.arange(len(corr))
    denom = energy[n - lag] + (energy[n] - energy[lag])
    score = 2 * corr / np.maximum(denom, 1e-20)
    candidates = (
        np.flatnonzero((score[1:-1] > score[:-2]) & (score[1:-1] >= score[2:])) + 1
    )
    if not candidates.size:
        return 0.0
    # Prefer the shortest repeat that closely matches the best score. Longer
    # multiples also correlate well even for a single pure tone.
    # Evaluate the local quadratic at the sub-sample peak. Comparing only
    # integer lags can give a multiple of the actual period a higher score.
    centre = score[candidates]
    left, right = score[candidates - 1], score[candidates + 1]
    shifts = 0.5 * (right - left) / ((centre - left) + (centre - right))
    heights = np.minimum(1.0, centre + 0.25 * (right - left) * shifts)
    best = heights.max()
    if best <= 0 or best < confidence:
        return 0.0
    k = np.flatnonzero(heights >= max(confidence, 0.97 * best))[0]
    hz = float(rate / (candidates[k] + shifts[k]))
    return hz if 35 <= hz <= 2000 else 0.0


def _active_lanes(raw, step):
    """Count spectral peaks per lane before automatic gain lifts leakage.

    A single sharp attack can produce Hann sidelobes. On complex material
    allow quieter peaks through so the bass cannot bury a real treble part.
    """
    count = min(len(raw) - 1, 1 + int(16500 / step))
    centre = raw[1:count]
    peak = float(raw.max())
    candidates = (
        np.flatnonzero(
            (centre > raw[: count - 1])
            & (centre >= raw[2 : count + 1])
            & (centre > max(0.00025, 0.012 * peak))
        )
        + 1
    )
    strong = candidates[raw[candidates] > 0.085 * peak]
    peaks = strong if len(strong) < 2 else candidates
    if not len(peaks):
        return (0, 0, 0, 0)
    delta = (
        0.5
        * (raw[peaks - 1] - raw[peaks + 1])
        / np.minimum(-1.0e-12, raw[peaks - 1] - 2 * raw[peaks] + raw[peaks + 1])
    )
    hz = (peaks + delta) * step
    lanes = np.searchsorted([28, 100, 315, 2500, 16500], hz, side="right")
    return np.bincount(lanes, minlength=6)[1:5]


class _LaneCounts:
    """Do the spectral peak search only if an output selects specific bands."""

    __slots__ = ("_state",)

    def __init__(self, magnitude, step):
        self._state = (magnitude, step)

    def __getitem__(self, i):
        # Studio and the output worker can read this window concurrently.
        # Keep a local reference until publishing one complete replacement.
        magnitude, result = self._state
        if magnitude is not None:
            result = _active_lanes(magnitude, result)
            self._state = (None, result)
        return result[i]


class Analyser:
    def __init__(self):
        self.lock = threading.Lock()
        self.processing = threading.Lock()
        self.cfg = _DEFAULT.copy()
        self.bank = None
        self.samples = np.zeros(2048)
        self.window = np.hanning(2048) / 512
        self.rate = 0
        self.last = -1e10
        self.pending_seconds = 0.0
        self.hop_60 = None
        self.peaks = np.full(16, 0.004)
        self.smooth = np.zeros(16)
        self.env = self.flux = self.beat = 0.0
        self.before = np.zeros(16)
        self.last_onset = -1e10
        self.auto = 0.02

    def configure(self, cfg):
        """Commit a complete or partial set of recognised changes between frames."""
        if type(cfg) is not dict:
            raise ValueError("Invalid analyser settings.")
        with self.processing:
            next_cfg = {k: cfg.get(k, v) for k, v in self.cfg.items()}
            _check(next_cfg)
            if self.cfg == next_cfg:
                return
            if next_cfg["fft"] != self.cfg["fft"]:
                count = int(next_cfg["fft"])
                new = np.zeros(count)
                self.window = np.hanning(count) * (4 / count)
                with self.lock:
                    keep = min(count, len(self.samples))
                    new[-keep:] = self.samples[-keep:]
                    self.samples = new
            if any(next_cfg[k] != self.cfg[k] for k in ("fft", "bank", "resolution")):
                self.bank = None
                self.peaks.fill(0.004)
            self.cfg = next_cfg

    def accept(self, samples, rate):
        block = np.asarray(samples, dtype=float).reshape(-1)[-8192:]
        if not len(block) or not math.isfinite(rate) or rate < 8000:
            return
        if not np.isfinite(block).all():
            block = np.nan_to_num(block, nan=0.0, posinf=1.0, neginf=-1.0)
        with self.lock:
            block = block[-len(self.samples) :]
            if self.rate != rate:
                self.samples.fill(0.0)
                self.pending_seconds = 0.0
            self.pending_seconds = min(0.08, self.pending_seconds + len(block) / rate)
            self.rate = rate
            n = len(block)
            self.samples[:-n] = self.samples[n:]
            self.samples[-n:] = block
            self.last = time.monotonic()
            self.hop_60 = self.last if len(block) * 60 == rate else None

    def read(self, now, dt, *, clocked=False):
        # Receive callbacks can append fresh audio during analysis. Changing
        # the FFT window must wait only for the current feature frame.
        with self.processing:
            with self.lock:
                captured = self.last
                age = now - captured
                stamp = self.hop_60
                if clocked and age <= 0.12:
                    # Only advance the envelopes once per fresh set of samples.
                    # Sendspin delivers 735 or 800 samples per 60 Hz hop. A second
                    # output deadline must not overweight the previous hop.
                    if not self.pending_seconds:
                        return None
                    dt = self.pending_seconds
                self.pending_seconds = 0.0
                data = self.samples.copy() if age <= 0.12 else None
                rate = self.rate or 48000
            result = self._analyse(data, rate, now, dt)
            # A controller's selected bands can have a local attack even
            # when the full mix has none. Timestamp every clocked window.
            if clocked:
                result["attack_at"] = captured
            if clocked and stamp is not None and age <= 0.12:
                result["hop_time"] = stamp
            return result

    def _analyse(self, data, rate, now, dt):
        cfg = self.cfg
        # During a track gap keep decaying the envelopes, without copying
        # an expired window or reducing thousands of known zero samples.
        if data is None:
            rms = 0.0
        else:
            data -= data.mean()
            rms = math.sqrt(np.mean(data * data))
        audible = rms > cfg["threshold"]
        # Preserve the legacy waveform at the original floor. A raised
        # floor must also keep room noise out of the auto-gain history.
        if data is not None and not audible and cfg["threshold"] > _DEFAULT["threshold"]:
            rms = 0.0
            data.fill(0.0)
        self.auto = max(rms, 0.015, self.auto * math.exp(-dt * 0.65))
        level = min(1, rms / self.auto * 0.9) if audible else 0.0
        if self.bank is None or self.bank.rate != rate:
            self.bank = _Bank(len(self.window), rate, cfg["bank"], cfg["resolution"])
        # Silent streams and the hold between songs still need envelope
        # decay and output frames. A zero window has an exact zero FFT.
        if rms == 0:
            bands = np.zeros(16)
        else:
            freq = np.abs(np.fft.rfft(data * self.window))
            bands = self.bank.read(freq)
        pitch = 0.0
        if audible:
            if cfg["pitch_method"] == "peak":
                pitch = _peak_pitch(freq, rate, cfg["confidence"])
            elif cfg["pitch_method"] == "period":
                pitch = _period_pitch(data, rate, cfg["confidence"])
        self.peaks = np.maximum(
            np.maximum(self.peaks * np.exp(-dt * 0.48), bands),
            0.003 + self.auto * 0.035,
        )
        x = (
            np.clip((bands / self.peaks - 0.025) * 0.98, 0, 1) ** 0.62
            if audible
            else np.zeros(16)
        )
        if cfg["isolation"]:
            # Apply after adaptive gain. The automatic peak tracker would
            # otherwise undo the reduction on the next sustained note.
            peaks = np.maximum(bands, 1e-20)
            peaks[1:] = np.maximum(peaks[1:], bands[:-1])
            peaks[:-1] = np.maximum(peaks[:-1], bands[1:])
            x *= 1 + (bands / peaks - 1) * (cfg["isolation"] / 100)
        flux = float(
            np.maximum(x - self.before, 0).mean()
            + 0.24 * max(0, x[:3].mean() - self.before[:3].mean())
        )
        self.before = x
        on = bool(
            audible
            and flux > max(0.045, self.flux * 1.65)
            and now - self.last_onset > 0.175
        )
        self.flux += (flux - self.flux) * (1 - math.exp(-dt * 3))
        if on:
            self.last_onset = now
        self.beat = 1.0 if on else self.beat * math.exp(-dt * 6.7)
        self.smooth += (x - self.smooth) * (
            1 - np.exp(-dt / np.where(x > self.smooth, 0.014, 0.110))
        )
        self.env += (level - self.env) * (
            1 - math.exp(-dt / (0.016 if level > self.env else 0.115))
        )
        s = self.smooth.copy()
        return dict(
            spectrum=s,
            rms=float(rms) if audible else 0.0,
            focus_lanes=(
                _LaneCounts(freq, rate / len(data)) if audible else (0, 0, 0, 0)
            ),
            pitch=pitch,
            level=self.env,
            kick=float(s[:2].max()),
            bass=float(s[2:5].max()),
            mid=float(s[5:11].mean()),
            high=float(s[11:].mean()),
            beat=self.beat,
            onset=on,
            wave=np.zeros(128) if data is None else np.clip(data[-128:] / (2 * self.auto), -1, 1),
        )


def mix(a, gains):
    m = a.copy()
    for key, g in zip(KEYS, gains):
        m[key] = min(1, a[key] * g)
    m["spectrum"] = np.minimum(a["spectrum"] * np.repeat(gains, [2, 3, 6, 5]), 1)
    m["level"] = min(1, a["level"] * sum(gains) / 4)
    m["beat"] = min(1, a["beat"] * gains[0])
    m["onset"] = a["onset"] and gains[0] > 0.01
    return m
