"""Bounded sender diagnostics. Store counters and monotonic times, never pixels."""

from collections import deque
from threading import Lock
import numpy as np


def all_red(frame):
    """All wire pixels visibly red-dominant, including the RGBW white contribution."""
    if not frame.size:
        return False
    rgbw = frame.shape[1] == 4
    for i in (0, len(frame) // 2, -1):
        r, g, b = map(int, frame[i, :3])
        w = int(frame[i, 3]) if rgbw else 0
        if r < 12 or 3 * max(g, b) + 2 * w > r:
            return False
    red = frame[:, 0]
    if red.min() < 12:
        return False
    other = np.maximum(frame[:, 1], frame[:, 2])
    if rgbw:
        return bool(np.all(3 * other.astype(int) + 2 * frame[:, 3].astype(int) <= red))
    return bool(np.all(other <= red // 3))


class SendHealth:
    """One continuous run of an enabled destination, across look changes."""

    def __init__(self, event_driven=False):
        self.event_driven = event_driven
        self.lock = Lock()
        self.recent = deque(maxlen=512)
        self.last = self.red_at = self.stall_at = self.release_at = self.failure_at = (
            None
        )
        self.total = self.red = self.stalls = self.releases = self.errors = 0
        self.stall_ms = None
        self.stall_parts = None
        self.prior_errors = 0
        self.released = False
        self.dark = False

    def release(self, now):
        if self.released:
            return
        with self.lock:
            self.released = True
            if self.last is not None:
                self.releases += 1
                self.release_at = now
            # Keep a deliberate stop out of the active cadence.
            self.recent.clear()

    def failed(self, now):
        with self.lock:
            self.errors += 1
            self.failure_at = now

    def sent(self, now, image, same, started=None, rendered=None):
        red = all_red(image)
        dark = not image.any()
        with self.lock:
            if not self.event_driven and self.last is not None and not self.released:
                gap = now - self.last
                if gap >= 0.100:
                    self.stalls += 1
                    self.stall_at = now
                    self.stall_ms = round(gap * 1000, 2)
                    # Split a gap at two monotonic timestamps on the same
                    # thread. These are elapsed intervals, not CPU or Wi-Fi
                    # measurements. A failed attempt precedes the final try.
                    self.stall_parts = None
                    if (started is not None and rendered is not None
                            and self.last <= started <= rendered <= now):
                        self.stall_parts = dict(
                            before_ms=round((started - self.last) * 1000, 2),
                            render_ms=round((rendered - started) * 1000, 2),
                            dispatch_ms=round((now - rendered) * 1000, 2),
                            errors=self.errors - self.prior_errors,
                        )
            self.prior_errors = self.errors
            self.recent.append((now, same and not self.released))
            self.released = False
            self.last = now
            self.dark = dark
            self.total += 1
            if red:
                self.red += 1
                self.red_at = now

    def snapshot(self, now, enabled):
        def age(when):
            return None if when is None else round(max(0.0, now - when), 3)

        with self.lock:
            data = self.recent.copy()
            latest = age(self.last)
            state = (
                "Stopped"
                if not enabled
                else (
                    "Released after silence"
                    if self.released and self.last is not None
                    else (
                        "Waiting for audio"
                        if self.last is None
                        else (
                            ("Holding colour" if self.event_driven else "Send overdue")
                            if latest >= 0.3
                            else "Sending black" if self.dark else "Sending colour"
                        )
                    )
                )
            )
            result = dict(
                send_state=state,
                last_frame_age_s=latest,
                sent_frames=self.total,
                red_frames=self.red,
                last_red_s=age(self.red_at),
                stalls=self.stalls,
                last_stall_ms=self.stall_ms,
                last_stall_s=age(self.stall_at),
                last_stall_parts=self.stall_parts.copy() if self.stall_parts else None,
                releases=self.releases,
                last_release_s=age(self.release_at),
                send_errors=self.errors,
                last_error_s=age(self.failure_at),
            )
        window = [entry for entry in data if now - entry[0] < 5]
        stamps = [entry[0] for entry in window]
        gaps = [1000 * (b - a) for a, b in zip(stamps, stamps[1:])]
        span = stamps[-1] - stamps[0] if stamps else 0
        hz = len(gaps) / span if span > 0 and latest is not None and latest < 0.3 else 0
        result.update(
            frames_per_second=round(hz, 1),
            frames=len(stamps),
            repeats=sum(v for _, v in window),
            min_gap_ms=round(min(gaps, default=0), 2),
            max_gap_ms=round(max(gaps, default=0), 2),
        )
        return result
