"""Two independent Sendspin destinations for one SpinFX analyser.

The server chooses what to send to each player. The second player is a
dedicated destination for a ToothSpin route, not a Bluetooth radio or a
track-name detector. Neither player requests control of other devices.
"""

from __future__ import annotations

import asyncio
import time

from audio_input import AudioInput, _mono

TOOTHSPIN_NAME = "SpinFX · ToothSpin"


def _profiles(settings):
    main = dict(settings)
    route = {
        "name": TOOTHSPIN_NAME,
        "player_id": "toothspin",
        "server_url": main.get("server_url", ""),
        "data_dir": main.get("data_dir", "/data"),
        "offset_ms": main.pop("toothspin_offset_ms", 0),
        "sendspin": main.pop("toothspin", False),
        "visualizer": main.get("visualizer", False),
        "udp": False,
        "microphone": False,
    }
    if main.get("player_id") == route["player_id"]:
        raise ValueError("The ToothSpin player needs a separate identity.")
    return main, route


class _Primary(AudioInput):
    """Extend the local-input guard to cover the dedicated player too."""

    last_route = float("-inf")

    def _room_needed(self):
        return time.monotonic() - self.last_route >= 1 and super()._room_needed()

    def _receive_udp(self, data):
        if time.monotonic() - self.last_route >= 1:
            super()._receive_udp(data)

    def from_route(self, samples, rate):
        # Run synchronously on the same event loop as AudioInput._emit. There
        # is no buffering or later replay of the losing player's samples.
        now = time.monotonic()
        if now - self._last_primary < 1:
            return
        self.last_route = now
        self._remainder = b""
        self.callback(samples, rate)


class Receivers:
    """Main Sendspin > dedicated Sendspin > local PCM > room microphone."""

    def __init__(self, callback, settings):
        main, route = _profiles(settings)
        self.main = _Primary(callback, main)
        self.toothspin = AudioInput(self._route, route)
        self._running = False

    def _route(self, samples, rate):
        self.main.from_route(samples, rate)

    def from_bluetooth(self, pcm, rate, channels):
        # The synchronised destinations take priority over raw A2DP.
        now = time.monotonic()
        if (
            self._running
            and now - self.main._last_primary >= 1
            and now - self.toothspin._last_delivery >= 1
        ):
            self.main.last_route = now
            self.main._remainder = b""
            self.main._emit("bluetooth", _mono(pcm, channels=channels), rate)

    async def start(self):
        if not self._running:
            self._running = True
            await self.main.start()
            await self.toothspin.start()

    async def stop(self):
        self._running = False
        await asyncio.gather(self.main.stop(), self.toothspin.stop())
        self.main.last_route = float("-inf")

    @staticmethod
    def _adjust(receiver, config):
        # The playout scheduler applies this offset at delivery, so a trim
        # needs no reconnect, renegotiation or change to the speaker group.
        if (receiver.config | {"offset_ms": 0}) != (config | {"offset_ms": 0}):
            return False
        if receiver.config != config:
            receiver.config = config
            receiver.offset_us = (
                max(-3000, min(3000, int(config.get("offset_ms", 0)))) * 1000
            )
            receiver._wake.set()
        return True

    async def reconfigure(self, settings):
        """Called serially by SpinFX.commit, with the complete audio settings."""
        main, route = _profiles(settings)
        change_main = not self._adjust(self.main, main)
        change_route = not self._adjust(self.toothspin, route)
        if change_route:
            await self.toothspin.stop()
            self.main.last_route = float("-inf")
            self.toothspin = AudioInput(self._route, route)
        if change_main:
            await self.main.stop()
            primary = _Primary(self.main.callback, main)
            primary.last_route = self.main.last_route
            self.main = primary
            if self._running:
                await self.main.start()
        if change_route and self._running:
            await self.toothspin.start()

    def markers(self, now):
        # Match the winning PCM source. A second player can be receiving
        # audio while the primary is still playing or holding priority.
        main = self.main
        route = main.last_route > main._last_delivery
        receiver = self.toothspin if route else main
        delivered = main.last_route if route else main._last_delivery
        if receiver._last_source == "sendspin" and now - delivered < 0.2:
            return receiver.timing.snapshot
        return None

    def status(self):
        main = self.main.status()
        route = self.toothspin.status()
        selected = (
            route["playing"]
            and time.monotonic() - self.main.last_route < 0.6
            and self.main.last_route > self.main._last_delivery
        )
        route.update(
            enabled=self.toothspin.config["sendspin"],
            name=TOOTHSPIN_NAME,
            selected=selected,
            offset_ms=self.toothspin.offset_us // 1000,
        )
        if selected:
            # These fields describe the analysed stream. Network, server and
            # identity fields on the top level always describe the main player.
            main.update(source="toothspin", playing=True)
            for field in (
                "stream_timing",
                "timing",
                "title",
                "artist",
                "codec",
                "sample_rate",
                "blocks",
                "drops",
                "late_drops",
                "queue_drops",
                "peak_playout_late_ms",
                "queued",
                "decode_errors",
            ):
                main[field] = route[field]
        if main["source"] == "bluetooth":
            main.update(title="", artist="", codec="Bluetooth PCM")
        main["toothspin"] = route
        return main
