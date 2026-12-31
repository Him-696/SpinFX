"""Optional WLED Audio Sync V2 over unicast, one saved receiver per session.

This sends analysed sound, never audio samples or an effect. WLED draws pixels.
The packet layout follows WLED v16.0.1, usermods/audioreactive/audio_reactive.cpp
(audioSyncPacket). Unlike the usual multicast sender this targets only the saved
IPv4 address. Some receivers/networks only accept multicast.
"""

import ipaddress
import math
import struct
import threading

import numpy as np

from dsp import _EDGES

PORT = 11988
INTERVAL = 1 / 30
# Six-byte signature, raw and smooth levels, one peak flag, 16 FFT bytes,
# magnitude, dominant frequency. The three unused fields are always zero.
_V2 = struct.Struct("<6s2xffBx16s2xff")
_SILENCE = _V2.pack(b"00002", 0, 0, 0, bytes(16), 0, 1)
_LOCAL = np.log(np.sqrt(_EDGES[:-1] * _EDGES[1:]))
_SERVER = np.log(28) + (np.arange(16) + .5) * math.log(16500 / 28) / 16
# Approximate the standard 22.05 kHz WLED FFT bands rather than passing
# SpinFX's different band cutoffs through at the wrong frequency.
_WLED = np.log(np.array([61,105,167,255,360,491,677,957,1261,1641,
                         2138,2697,3342,4073,5641,8111]))


def _normal(value):
    value = float(value)
    return max(0., min(1., value)) if math.isfinite(value) else 0.


def _spectrum(audio, music):
    if music.get("source", {}).get("spectrum") == "Sendspin":
        try:
            data = np.asarray(music.get("spectrum"), dtype=float)
            if data.shape == (16,) and np.isfinite(data).all():
                return data, _SERVER, "Sendspin"
        except (TypeError, ValueError):
            pass
    return np.asarray(audio["spectrum"], dtype=float), _LOCAL, "Local"


def packet(audio, music, level, smooth, peak):
    values, centres, source = _spectrum(audio, music)
    if values.shape != (16,) or not np.isfinite(values).all():
        raise ValueError("No valid spectrum.")
    values = np.clip(values, 0, 1)
    bands = np.interp(_WLED, centres, values)
    # Fold the edges into their nearest channels. Keep even narrow notes
    # visible if their centre falls between the target bins.
    bands[0] = max(bands[0], values[0])
    bands[-1] = max(bands[-1], values[-1])
    strength = float(values.max())
    freq = float(audio.get("pitch") or 0)
    if source == "Sendspin" or not 40 <= freq <= 11025:
        freq = min(11025., math.exp(centres[values.argmax()])) if strength else 1.
    data = _V2.pack(b"00002", level * 255, smooth * 255, int(peak),
                    np.rint(bands * 255).astype(np.uint8).tobytes(),
                    strength * 4096, freq)
    return data, source


class Sender:
    """Render-thread sender, guarded against a concurrent stop or remap."""

    def __init__(self):
        self.lock = threading.Lock()
        self.host = None
        self.error = self.source = ""
        self.errors = self.packets = self.tail = 0

    def start(self, host):
        # The caller has already validated a single saved RFC1918/loopback
        # address. Local testing addresses are never real WLED receivers.
        ip = ipaddress.IPv4Address(host)
        if not ip.is_private or ip.is_loopback or ip.is_link_local or host.endswith((".0", ".255")):
            raise ValueError("Save the WLED controller’s own LAN address first.")
        with self.lock:
            if self.host == host:
                return
            self.host = host
            self.due = self.smooth = self.retry = 0.
            self.pending = self.transient = None
            self.errors = self.packets = self.tail = 0
            self.error = self.source = ""

    def stop(self):
        with self.lock:
            self.host = None
            self.error = self.source = ""
            self.tail = 0

    def status(self):
        with self.lock:
            state = ("Off" if not self.host else "Error" if self.error else
                     "Sending" if self.source else "Waiting for sound")
            return dict(active=bool(self.host), port=PORT, packets=self.packets,
                        errors=self.errors, error=self.error, state=state, source=self.source)

    def tick(self, sock, audio, now):
        if not self.host:
            return
        with self.lock:
            if not self.host:
                return
            try:
                self._tick(sock, audio, now)
            except Exception as exc:
                # Drop, never replay. A congested receiver must not block DDP.
                self.error = str(exc)[:120] or "Audio Sync failed"
                self.errors += 1
                self.retry = min(2., max(.1, 2 * self.retry))
                self.due = now + self.retry
                self.pending = None

    def _tick(self, sock, audio, now):
        music = audio.get("music") or {}
        sources = music.get("source", {})
        stamp = audio.get("attack_at", now)
        if sources.get("transient") == "Sendspin":
            cue = music.get("counts", {}).get("transient")
            if cue != self.transient and music.get("transient", 0) > 0:
                self.pending = stamp
            self.transient = cue
        elif audio.get("onset"):
            self.pending = stamp
        if now < self.due:
            return
        self.due = now + INTERVAL
        peak = self.pending is not None and 0 <= now - self.pending <= .080
        self.pending = None
        level = _normal(music.get("loudness", 0) if sources.get("loudness") == "Sendspin"
                        else audio["level"])
        if level <= .012 or now - stamp > .20:
            self.smooth = 0.
            self.source = ""
            if not self.tail:
                return
            # Clear the previous note, tolerating some UDP loss, then idle.
            data, source = _SILENCE, ""
        else:
            self.smooth += (.68 if level > self.smooth else .28) * (level - self.smooth)
            data, source = packet(audio, music, level, self.smooth, peak)
        if sock.sendto(data, (self.host, PORT)) != len(data):
            raise OSError("Incomplete Audio Sync packet")
        self.tail = 3 if source else self.tail - 1
        self.packets += 1
        self.source = source
        self.error = ""
        self.retry = 0.
