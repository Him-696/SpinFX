"""Merge Sendspin playout features with live, local audio estimates.

One tracker per engine, never per controller, effect or open browser tab.
Event counters are monotonic so a slow consumer never needs a shared reset.
No audio is stored here. The only history is the previous spectrum and up to
eight inter-beat intervals.
"""

from collections import deque
from math import exp, log10
from statistics import median

import numpy as np

_EVENTS = {"beat": "beat", "downbeat": "bar", "transient": "peak"}
_TAIL = {"beat": .135, "downbeat": .215, "transient": .070}
_NEG = -1e10


class Rhythm:
    def __init__(self):
        self.counts = dict.fromkeys(_EVENTS, 0)
        self.epoch = None
        self.last = self.sounding = _NEG
        self.reset()

    def reset(self):
        self.stamps = {}
        self.cues = {}
        self.power = dict.fromkeys(_EVENTS, 0.)
        self.when = dict.fromkeys(_EVENTS, _NEG)
        self.previous = np.zeros(16)
        self.level = self.floor = 0.
        self.last_low = _NEG
        self.intervals = deque(maxlen=8)
        self.period = self.confidence = 0.
        self.index = 0
        self.phase = None
        self.strong = [0.] * 4
        self.last_time = None

    def _pulse(self, stamp, weight):
        """Estimate pulse regularity from actual hits. Never invent missed beats."""
        interval = stamp - self.last_time if self.last_time is not None else None
        self.last_time = stamp
        if interval is not None and .23 < interval < 1.55:
            self.intervals.append(interval)
            self.index = (self.index + 1) % 4
        else:
            self.intervals.clear()
            self.strong = [0.] * 4
            self.index = 0
            self.phase = None
        self.strong[self.index] = .55 * self.strong[self.index] + weight
        if len(self.intervals) < 3:
            self.period = self.confidence = 0.
            return False
        period = median(self.intervals)
        fit = sum(abs(delta - period) <= max(.045, .12 * period)
                  for delta in self.intervals) / len(self.intervals)
        self.confidence = fit * min(1., len(self.intervals) / 4)
        if fit < .75 or abs(interval - period) > max(.055, .17 * period):
            self.phase = None
            self.period = 0.
            return False
        self.period = period
        # Pick an accent phase once, then keep it stable. A genuine bar marker
        # can re-anchor this estimate. Without one this is strictly a 4/4 guess.
        if self.phase is None:
            self.phase = self.strong.index(max(self.strong))
        return self.phase == self.index

    def _remote(self, markers, key):
        event = markers.get(key)
        if event is None or self.stamps.get(key) == event[0]:
            return None
        self.stamps[key] = event[0]
        if markers.get("playhead", event[0]) - event[0] > 80_000:
            return None
        return event

    def _emit(self, kind, now, value):
        self.when[kind] = now
        self.counts[kind] += 1
        self.power[kind] = float(value)
        self.cues[_EVENTS[kind]] = (self.counts[kind], float(value))

    def update(self, frame, now, *, tab=False):
        markers = frame.get("markers") or {}
        epoch = (tab, markers.get("epoch"))
        dt = now - self.last
        if self.epoch != epoch or dt > .25 or dt < 0:
            self.reset()
            self.sounding = _NEG
            self.epoch = epoch
        self.last = now
        available = markers.get("available", ())
        spec = frame["spectrum"]
        level = frame["level"]
        rms = frame.get("rms")
        live = now - frame.get("attack_at", now) <= .08
        active = live and (level > .012 if rms is None else rms > 0)
        if active:
            self.sounding = now
        if self.sounding != _NEG and now - self.sounding > 1.65:
            # Forget one previous song only once, even on a long silent bed.
            # A remote marker inside the boundary remains consumed.
            stamps = self.stamps
            self.reset()
            self.stamps = stamps
            self.sounding = _NEG
        # Attack strength uses spectral flux AND an independent RMS rise.
        # A steady tone has no local clock, even if its level is high.
        rise = np.maximum(0, spec - self.previous)
        self.previous = spec
        low = float(rise[:5].max())
        change = float(rise.mean() + .22 * rise.max() + .24 * max(0, level - self.level))
        self.level = level
        edge = active and change > max(.047, self.floor * 2.25)
        self.floor += (change - self.floor) * (1 - exp(-min(.08, max(0, dt)) * 3.5))
        if edge and low > .105:
            self.last_low = now

        # Frequent treble attacks can disappear in the broadband average
        # under a loud bass note. Keep the transient lane sensitive to them.
        high = float(rise[11:].max())
        fast_edge = edge or (active and high > max(.11, self.floor * 2.25))
        if "peak" in available:
            event = self._remote(markers, "peak")
            if event and live and event[1] > 0:
                self._emit("transient", now, event[1])
        elif fast_edge and now - self.when["transient"] >= .065:
            self._emit("transient", now, min(1., max(high, 3.4 * change)))

        beat = None
        if "beat" in available:
            event = self._remote(markers, "beat")
            if event and live:
                beat = event[0] * 1e-6
        elif edge and (low > .105 or now - self.last_low > 1.1):
            gap = now - self.when["beat"]
            if gap >= max(.265, self.period * .72):
                beat = now
        if beat is not None:
            self._emit("beat", now, 1.)
            bar = self._pulse(beat, float(low + .5 * level + (rms or 0)))
            if bar and "bar" not in available:
                self._emit("downbeat", now, 1.)
        if "bar" in available and self._remote(markers, "bar") and live:
            self._emit("downbeat", now, 1.)
            self.phase = self.index

        # Evidence for a tempo expires even if a sustained note is still playing.
        if self.period and now - self.when["beat"] > max(1.25, 2.25 * self.period):
            self.period = self.confidence = 0.
            self.phase = None
            self.intervals.clear()
            self.last_time = None
        recent = now - self.sounding <= .2
        labels = {k: ("Sendspin" if wire in available else "Local" if recent else "Waiting")
                  for k, wire in _EVENTS.items()}
        if "bar" not in available:
            labels["downbeat"] = "Estimated 4/4" if self.period else "Waiting"
        # The local meter displays unweighted RMS on a -60 to 0 dBFS scale.
        # Sendspin already supplies a logarithmic 16-bit loudness measurement.
        loudness = (float(level) if rms is None else
                    min(1., max(0., 1 + log10(max(rms, .001)) / 3)))
        bins = spec
        for kind in ("loudness", "spectrum"):
            event = markers.get(kind)
            if kind in available and event and live:
                labels[kind] = "Sendspin"
                if kind == "loudness":
                    loudness = event[1]
                else:
                    bins = event[1]
            else:
                labels[kind] = "Local" if recent else "Waiting"
        out = dict(
            spectrum=[round(float(v), 4) for v in bins] if live else [0.] * 16,
            loudness=round(loudness, 4) if live else 0.,
            bpm=round(60 / self.period, 1) if self.period else 0.,
            confidence=round(self.confidence, 3) if self.period else 0.,
            source=labels, counts=self.counts.copy(),
        )
        # Immutable event IDs and strengths are used by the Creator, independent
        # of animation or browser refresh rate. A strict layer ignores them.
        local = {}
        for kind, wire in _EVENTS.items():
            age = now - self.when[kind]
            out[kind] = round(self.power[kind] * exp(-age / _TAIL[kind]), 4) if live else 0.
            if live and wire not in available and age <= .2 and wire in self.cues:
                local[wire] = self.cues[wire]
        return dict(frame, music=out, local_cues=local)


def modulate(m, restricted):
    """Expose independent sources without reintroducing muted bands to a look."""
    music = m.get("music")
    if not music:
        # Legacy fixtures / previews do not use the live analyser.
        return dict(m, pulse=m["beat"], transient=float(m["onset"]), downbeat=0.,
                    spectral=centre(m["spectrum"]), loudness=m["level"])
    active = m["level"] > .001 and not m.get("attack_expired", False)
    bins = m["spectrum"] if restricted else music["spectrum"]
    loudness = m["level"] if restricted else music["loudness"]
    return dict(m, pulse=music["beat"] if active else 0.,
                downbeat=music["downbeat"] if active else 0.,
                transient=music["transient"] if active else 0.,
                colour_spectrum=bins if active else [0.] * 16,
                spectral=centre(bins) if active else 0.,
                loudness=loudness if active else 0.)


def centre(bins):
    """Brightness of the sound, from a low rumble to the top band."""
    total = sum(bins)
    return float(sum(i * v for i, v in enumerate(bins)) / (15 * total)) if total > 1e-5 else 0.
