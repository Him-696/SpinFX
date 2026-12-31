"""Playout-aligned, optional Sendspin visualizer markers for Effect Creator.

Only the receiving event loop mutates the clock. The render thread reads a
single published snapshot containing tuples. Each layer consumes each unique
marker once, including when a slow output renders the same audio twice.
"""
from __future__ import annotations

from heapq import heapify, heappop, heappush
from itertools import count
from collections import Counter

_EPOCHS = count(1)
_MAX_PENDING = 2048
_LATE_US = 100_000
# The slowest Creator monitor is 6 Hz. Let each layer observe a cue
# for slightly longer than one monitor interval, deduplicated by timestamp.
_VISIBLE_US = 200_000
_PERIODIC = ("spectrum", "loudness")
_EXPIRY_US = {"beat": 2_500_000, "bar": 12_000_000, "peak": 5_000_000,
              "spectrum": 155_000, "loudness": 155_000}


def visualizer_request():
    # Kept lazy so a desktop installation without the optional receiver
    # continues to support local audio. The v1 downbeat is a flag on a beat.
    from aiosendspin.models.visualizer import VisualizerSpectrum, VisualizerStatePayload

    return VisualizerStatePayload(
        types=["beat", "peak", "spectrum", "loudness"], rate_max=30,
        spectrum=VisualizerSpectrum(n_disp_bins=16, scale="log", f_min=28, f_max=16500),
    )


class MusicTiming:
    def __init__(self, enabled=False):
        self.enabled = enabled
        self.pending = []
        self.totals = dict(beats=0, bars=0, peaks=0, late=0, dropped=0)
        self.end()

    def end(self):
        self.types = ()
        self.playhead = None
        self.clear()

    def clear(self, from_us=None):
        """Discard future cues on a seek, keeping any valid audio prefix."""
        self.epoch = next(_EPOCHS)
        # A late pre-seek packet must not fire in the next epoch even if it
        # falls inside the normal network jitter allowance.
        self.cutoff = self.playhead
        self.pending = [p for p in self.pending if from_us is not None and p[0] < from_us]
        heapify(self.pending)
        self.queued = {p[:2] for p in self.pending}
        self.pending_types = Counter(p[1] for p in self.pending)
        self.last = {}
        self.snapshot = None

    def start(self, fmt):
        # New types govern incoming messages only. Cues decoded under
        # the previous format still belong to the playout timeline.
        types = [k for k in ("peak", "beat") if k in fmt.types]
        if "beat" in types and getattr(fmt, "tracks_downbeats", False):
            types.append("bar")
        types.extend(k for k in _PERIODIC if k in fmt.types)
        self.types = tuple(types)

    def receive(self, frames):
        for frame in frames:
            if getattr(frame, "is_downbeat", None) is not None:
                self._put(frame.timestamp_us, "beat", 1.0)
                if frame.is_downbeat:
                    self._put(frame.timestamp_us, "bar", 1.0)
            elif getattr(frame, "peak_strength", None) is not None:
                self._put(frame.timestamp_us, "peak", frame.peak_strength / 255.0)
            elif getattr(frame, "loudness", None) is not None:
                self._put(frame.timestamp_us, "loudness", frame.loudness / 65535.0)
            elif getattr(frame, "spectrum", None) is not None and len(frame.spectrum) == 16:
                # Same uint16 dB scale as loudness. Never use malformed or
                # differently sized bins as if they were SpinFX's 16 bands.
                self._put(frame.timestamp_us, "spectrum",
                          tuple(v / 65535.0 for v in frame.spectrum))

    def _put(self, stamp, kind, strength):
        key = (stamp, kind)
        if kind not in self.types or key in self.queued:
            return
        if self.cutoff is not None and stamp <= self.cutoff:
            self.totals["late"] += 1
            return
        if kind in self.last and stamp <= self.last[kind][0]:
            return
        if len(self.pending) >= _MAX_PENDING:
            self.totals["dropped"] += 1
            return
        self.queued.add(key)
        self.pending_types[kind] += 1
        heappush(self.pending, (stamp, kind, strength))

    def play(self, timestamp):
        """Advance only on a delivered PCM hop, using its server timestamp.

        Both streams share this clock, including sync corrections, output
        trim and changes in arrival order. Never fire on packet receipt.
        """
        if not self.enabled:
            return
        self.playhead = timestamp
        while self.pending and self.pending[0][0] <= timestamp:
            stamp, kind, strength = heappop(self.pending)
            self.queued.remove((stamp, kind))
            self.pending_types[kind] -= 1
            if timestamp - stamp > _LATE_US:
                self.totals["late"] += 1
                continue
            self.last[kind] = (stamp, strength)
            if kind not in _PERIODIC:
                self.totals[kind + "s"] += 1
        # A capability announcement is not evidence of a schedule. A server
        # may advertise bars and send only regular beats for this recording.
        # Keep a little longer between first beats of a bar or transients.
        def observed(kind):
            ttl = _EXPIRY_US[kind]
            if kind not in self.types:
                ttl = min(ttl, _VISIBLE_US)
            return ((kind in self.last and 0 <= timestamp - self.last[kind][0] <= ttl)
                    or (kind not in _PERIODIC and self.pending_types[kind] > 0))

        available = tuple(k for k in ("peak", "beat", "bar", *_PERIODIC) if observed(k))
        if "bar" in available and "beat" not in available:
            available = tuple(k for k in available if k != "bar")
        self.snapshot = dict(
            epoch=self.epoch,
            playhead=timestamp,
            available=available,
            **{k: v for k, v in self.last.items()
               if k in available and 0 <= timestamp - v[0] <= _VISIBLE_US},
        )

    def status(self, active):
        available = list((self.snapshot or {}).get("available", ())) if active else []
        if not self.enabled:
            mode = "Off"
        elif not active:
            mode = "Waiting for Sendspin"
        elif not available:
            mode = "No markers · local hits only"
        else:
            labels = {"beat": "Beats", "bar": "Bar starts", "peak": "Peaks",
                      "spectrum": "Spectrum", "loudness": "Loudness"}
            mode = " + ".join(labels[k] for k in available)
        return dict(enabled=self.enabled, mode=mode, available=available, **self.totals)


class StreamTiming:
    """Two local stopwatch readings. Neither one measures a user's skip command."""

    def __init__(self):
        self.results = dict(start_decode_ms=None, start_decode_count=0,
                            resume_ms=None, resume_count=0, resume_event="")
        self.reset()

    def reset(self):
        self.started = self.interrupted = None

    def mark(self, event, now, retained=()):
        if event == "Start":
            self.started = now
        else:
            self.started = None
            # A timestamped clear preserves a prefix of the previous track.
            # It is still played, but cannot count as resumed audio.
            last_old = max((item[1] for item in retained), default=-1)
            self.interrupted = (event, now, last_old)

    def decoded(self, now):
        if self.started is not None:
            self.results["start_decode_ms"] = round((now - self.started) * 1000, 1)
            self.results["start_decode_count"] += 1
            self.started = None

    def delivered(self, sequence, now):
        if self.interrupted is not None:
            event, start, last_old = self.interrupted
            if sequence > last_old:
                self.results["resume_ms"] = round((now - start) * 1000, 1)
                self.results["resume_event"] = event
                self.results["resume_count"] += 1
                self.interrupted = None
