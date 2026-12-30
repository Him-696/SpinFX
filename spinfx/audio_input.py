"""SpinFX local audio receiver. No sound output or recording.

All listeners and the playout scheduler run on a single asyncio loop. Callbacks
receive one contiguous mono float32 block plus the sample rate. No network
traffic occurs when all three inputs are disabled.
"""

from __future__ import annotations

import asyncio
import contextlib
import heapq
import importlib
import ipaddress
import itertools
import json
import logging
import os
import re
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
from yarl import URL

from music_timing import MusicTiming, StreamTiming

LOG = logging.getLogger(__name__)
PCM_PORT = 4972
RATE = 48000
HOP = RATE // 60
MDNS = "_sendspin-server._tcp.local."


def _mono(data: bytes, depth: int = 16, channels: int = 1) -> np.ndarray:
    """Signed little-endian interleaved PCM to contiguous normalized mono."""
    if depth not in (16, 24, 32) or channels not in (1, 2):
        raise ValueError("Unexpected audio format")
    if depth == 24:
        p = np.frombuffer(data, dtype="u1").reshape(-1, 3).astype(np.int32)
        packed = p[:, 0] | (p[:, 1] << 8) | (p[:, 2] << 16)
        a = (packed ^ 0x800000) - 0x800000
    else:
        a = np.frombuffer(data, dtype="<i2" if depth == 16 else "<i4")
    a = a.astype(np.float32) * (1.0 / (1 << (depth - 1)))
    if channels == 1:
        return a
    stereo = a.reshape(-1, 2)
    # A two-channel sum has the same float32 rounding as the row mean.
    # Avoid invoking a general reduction for each individual sample.
    mono = (stereo[:, 0] + stereo[:, 1]) * np.float32(0.5)
    # Opposite-phase channels cancel on summation. For this exceptional
    # case analyse one channel. Original stereo sent to speakers is untouched.
    if mono @ mono < 0.005 * (a @ a):
        return stereo[:, 0].copy()
    return mono


def _server_url(address: str) -> str:
    url = URL(address if "://" in address else "ws://" + address)
    if (
        url.scheme not in {"ws", "wss"}
        or not url.host
        or url.user is not None
        or url.password is not None
        or url.query_string
        or url.fragment
        or url.explicit_port == 0
    ):
        raise ValueError(
            "Use a Sendspin WebSocket address without credentials or query."
        )
    if url.explicit_port is None and url.scheme == "ws":
        url = url.with_port(8927)
    if url.path in ("/", ""):
        url = url.with_path("/sendspin")
    return str(url)


async def _discover() -> tuple[str, str | None]:
    """Connect only when exactly one Sendspin server replies."""
    from zeroconf import IPVersion
    from zeroconf.asyncio import AsyncServiceBrowser, AsyncServiceInfo, AsyncZeroconf

    try:
        zc = AsyncZeroconf(ip_version=IPVersion.V4Only)
    except PermissionError:
        from zeroconf import InterfaceChoice

        zc = AsyncZeroconf(
            interfaces=InterfaceChoice.Default, ip_version=IPVersion.V4Only
        )
    names = set()

    def changed(zeroconf, service_type, name, state_change):
        if state_change.name == "Removed":
            names.discard(name)
        elif len(names) < 16:
            names.add(name)

    try:
        browser = AsyncServiceBrowser(zc.zeroconf, MDNS, handlers=[changed])
        try:
            await asyncio.sleep(2.0)
        finally:
            await browser.async_cancel()
        if len(names) > 1:
            raise LookupError(
                "Multiple Sendspin servers found. Enter the address to use."
            )
        if not names:
            raise LookupError(
                "Waiting for Music Assistant. You can also enter its address."
            )
        name = next(iter(names))
        info = AsyncServiceInfo(MDNS, name)
        if not await info.async_request(zc.zeroconf, 2000):
            raise LookupError("Music Assistant did not answer discovery.")
        addresses = info.parsed_addresses(IPVersion.V4Only)
        if not addresses or not info.port:
            raise LookupError("No IPv4 service address. Enter the Sendspin URL.")
        path = (info.properties.get(b"path") or b"/sendspin").decode()
        url = URL.build(
            scheme="ws", host=addresses[0], port=info.port, path="/" + path.lstrip("/")
        )
        peer = name.removesuffix("." + MDNS)
        return _server_url(str(url)), (
            peer if re.fullmatch(r"[\w-]{43}", peer, re.ASCII) else None
        )
    finally:
        await zc.async_close()


def _identity(directory: Path):
    """Use a persistent identity per player profile, independent of its display name."""
    from aiosendspin.noise import Identity

    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / "identity"
    try:
        return Identity.from_private_bytes(path.read_bytes())
    except FileNotFoundError:
        pass
    new = Identity.generate()
    with os.fdopen(
        os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb"
    ) as handle:
        handle.write(new.private_bytes)
        handle.flush()
        os.fsync(handle.fileno())
    return new


class _PCMReceiver(asyncio.DatagramProtocol):
    def __init__(self, owner, address):
        self.owner = owner
        self.address = address

    def datagram_received(self, data, addr):
        # No network peer can turn the input on or change its format.
        if addr[0] == self.address and len(data) in range(2, 3841, 2):
            self.owner._receive_udp(data)


class AudioInput:
    """Sendspin first, optional unicast PCM second, room microphone last."""

    def __init__(self, callback, settings):
        self.callback = callback
        self.config = dict(settings)
        self.intervals = StreamTiming()
        self.timing = MusicTiming(bool(settings.get("visualizer")))
        self.name = str(settings.get("name") or "SpinFX")[:64]
        self.address = str(settings.get("server_url") or "").strip()
        player = str(settings.get("player_id") or "main")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,96}", player):
            raise ValueError(
                "Use a player profile with letters, numbers, hyphens or underscores."
            )
        self.directory = Path(settings.get("data_dir") or "/data") / "sendspin" / player
        self.offset_us = int(np.clip(settings.get("offset_ms", 0), -3000, 3000)) * 1000
        self._running = False
        self._jobs = []
        self._queue = []
        self._sequence = itertools.count()
        self._wake = asyncio.Event()
        self._client = self._udp = None
        self._last_primary = self._last_udp = self._last_delivery = float("-inf")
        self._last_rx = None
        self._mic_state = "off"
        self._last_source = "idle"
        self._last_datagram = float("-inf")
        self._stream_starts = self._stream_ends = self._stream_clears = 0
        self._disconnects = 0
        self._disconnect_at = self._event_at = None
        self._event = ""
        self._rate = self._blocks = self._drops = self._decode_errors = 0
        self._late_hops = self._peak_late_us = 0
        self._flush()
        self._title = self._artist = self._codec = self._server = self._id = ""
        self._group_id = self._group_name = ""
        self._error = self._local_error = ""
        self._remainder = b""

    async def start(self):
        if self._running:
            return
        self._running = True
        self._wake = asyncio.Event()
        self._error = self._local_error = ""
        if self.config.get("sendspin", True):
            self._jobs += [
                asyncio.create_task(self._playout()),
                asyncio.create_task(self._connect()),
            ]
        if self.config.get("udp", False):
            try:
                peer = ipaddress.IPv4Address(str(self.config.get("udp_peer", "")))
                if peer.is_unspecified or peer.is_multicast or int(peer) == 0xFFFFFFFF:
                    raise ValueError
                bind = "127.0.0.1" if peer.is_loopback else "0.0.0.0"
                (
                    self._udp,
                    _,
                ) = await asyncio.get_running_loop().create_datagram_endpoint(
                    lambda: _PCMReceiver(self, str(peer)), local_addr=(bind, PCM_PORT)
                )
            except ValueError:
                self._local_error = "Set a single IPv4 address for the UDP sender."
            except OSError:
                self._local_error = f"Unable to listen on UDP port {PCM_PORT}."
        if self.config.get("microphone", False):
            self._jobs.append(asyncio.create_task(self._microphone()))

    async def stop(self):
        self._running = False
        if self._udp is not None:
            self._udp.close()
            self._udp = None
        for task in self._jobs:
            task.cancel()
        await asyncio.gather(*self._jobs, return_exceptions=True)
        self._jobs.clear()
        self.intervals.reset()
        self.timing.end()
        self._flush()
        self._last_delivery = self._last_primary = self._last_udp = float("-inf")
        self._mic_state = "off"
        self._remainder = b""
        self._error = self._local_error = ""

    def status(self):
        client = self._client
        connected = bool(client and client.connected)
        now = time.monotonic()
        age = now - self._last_delivery
        return {
            "timing": self.timing.status(self._last_source == "sendspin" and age < 0.2),
            "delivery_age_s": None if age == float("inf") else round(age, 3),
            "stream_timing": self.intervals.results.copy(),
            "stream_starts": self._stream_starts,
            "stream_ends": self._stream_ends,
            "stream_clears": self._stream_clears,
            "stream_event": self._event,
            "event_age_s": (
                None if self._event_at is None else round(now - self._event_at, 3)
            ),
            "disconnects": self._disconnects,
            "disconnect_age_s": (
                None
                if self._disconnect_at is None
                else round(now - self._disconnect_at, 3)
            ),
            "source": self._last_source if age < 0.6 else "idle",
            "playing": age < 0.6,
            "connected": connected,
            "synced": connected and client.is_time_synchronized(),
            "server": self._server,
            "player_id": self._id,
            "group_name": self._group_name if connected else "",
            "title": self._title,
            "artist": self._artist,
            "codec": self._codec,
            "sample_rate": self._rate,
            "blocks": self._blocks,
            "drops": self._drops,
            "late_drops": self._late_hops,
            "queue_drops": self._drops - self._late_hops,
            "peak_playout_late_ms": round(self._peak_late_us / 1000, 2),
            "decode_errors": self._decode_errors,
            "queued": len(self._queue) + int(self._tail is not None),
            "mic_state": self._mic_state,
            "udp_listening": self._udp is not None,
            "error": " ".join(x for x in (self._error, self._local_error) if x),
        }

    def _emit(self, source, samples, rate):
        if not self._running:
            return
        if source == "sendspin":
            self._last_primary = time.monotonic()
            self._remainder = b""
        elif source == "udp":
            self._last_udp = time.monotonic()
        self._last_source = source
        self._last_delivery = time.monotonic()
        self._rate = rate
        self._blocks += 1
        try:
            self.callback(samples, rate)
        except Exception:
            if self._blocks % 60 == 1:
                LOG.exception("Audio analyser callback failed")

    def _receive_udp(self, data):
        now = time.monotonic()
        if not self._running or self._udp is None or now - self._last_primary < 1:
            return
        if now - self._last_datagram > 0.15:
            self._remainder = b""
        self._last_datagram = now
        self._remainder += data
        while len(self._remainder) >= 2 * HOP:
            block = self._remainder[: 2 * HOP]
            self._remainder = self._remainder[2 * HOP :]
            self._emit("udp", _mono(block), RATE)

    def _flush(self, from_us=None, *, clear_timing=True):
        if clear_timing:
            self.timing.clear(from_us)
        if from_us is None:
            self._queue.clear()
        else:
            # A Sendspin clear falls on a packet boundary, but our 60 Hz
            # analysis blocks can span that boundary. Keep just the prefix.
            if self._tail is not None:
                self._queue.append(self._tail)
            retained = []
            for ts, seq, rate, block in self._queue:
                count = round((from_us - ts) * rate / 1_000_000)
                if count > 0:
                    if count < len(block):
                        block = block[:count].copy()
                    retained.append((ts, seq, rate, block))
            self._queue[:] = retained
            heapq.heapify(self._queue)
        self._decoder = self._fmt = self._tail = self._last_rx = None
        self._wake.set()

    def _mark_stream(self, event):
        self._event = event
        self._event_at = time.monotonic()

    def _stream_start(self, msg):
        if getattr(getattr(msg, "payload", None), "player", None) is not None:
            self._stream_starts += 1
            self._mark_stream("Start")
            self.intervals.mark("Start", self._event_at)
            # Start can also update an active stream (Sendspin §12.4).
            # Already decoded samples still belong to the same timeline.
            self._decoder = self._fmt = None

        fmt = getattr(getattr(msg, "payload", None), "visualizer", None)
        if self.timing.enabled and fmt is not None:
            self.timing.start(fmt)

    def _stream_end(self, roles=None):
        if not roles or "visualizer" in {str(x).split("@")[0] for x in roles}:
            self.timing.end()
        if not roles or "player" in {str(x).split("@")[0] for x in roles}:
            self._stream_ends += 1
            self._mark_stream("End")
            self.intervals.mark("End", self._event_at)
            self._flush(clear_timing=False)

    def _stream_clear(self, msg):
        roles = {str(x).split("@")[0] for x in msg.payload.roles or ()}
        from_us = getattr(msg.payload, "from_timestamp", None)
        if not roles or "visualizer" in roles:
            self.timing.clear(from_us)
        if not roles or "player" in roles:
            self._stream_clears += 1
            self._mark_stream("Clear")
            self._flush(from_us, clear_timing=False)
            self.intervals.mark("Clear", self._event_at, self._queue)

    def _group(self, update):
        # The server can send partial updates. Keep the name on play/pause,
        # but never show a previous group's name after a move or reconnect.
        if update.group_id is not None and update.group_id != self._group_id:
            if self._group_id:
                self.timing.clear()
                self.intervals.reset()
            self._group_id = update.group_id
            self._group_name = ""
        if isinstance(update.group_name, str):
            self._group_name = " ".join(update.group_name.split())[:96]

    def _metadata(self, msg):
        metadata = getattr(msg, "metadata", None)
        if metadata is not None and not hasattr(metadata, "title"):
            return
        self._title = str(getattr(metadata, "title", None) or "")[:160]
        self._artist = str(getattr(metadata, "artist", None) or "")[:160]
        if getattr(getattr(metadata, "progress", None), "playback_speed", None) == 0:
            self._flush()

    def _packet(self, timestamp, data, fmt, send_ahead=0):
        """Decode negotiated FLAC or PCM. Timestamps stay in server time until playout."""
        from aiosendspin.audio.codecs import create_decoder

        if not self._running or self._client is None:
            return
        try:
            p = fmt.pcm_format
            if p.sample_rate not in (44100, 48000) or p.channels not in (1, 2):
                raise ValueError("Unsupported stream format")
            if self._fmt != fmt:
                # aiosendspin may signal an in-place format update only on
                # this packet. Replace the decoder, preserving buffered PCM.
                self._decoder = create_decoder(
                    fmt.codec.value,
                    sample_rate=p.sample_rate,
                    bit_depth=p.bit_depth,
                    channels=p.channels,
                    codec_header=fmt.codec_header,
                )
                self._fmt = fmt
                self._codec = fmt.codec.value.upper()
            self._last_rx = time.monotonic()
            raw = self._decoder.decode(data)
            if raw:
                if self.intervals.started is not None:
                    self.intervals.decoded(time.monotonic())
                self._buffer(
                    timestamp, _mono(raw, p.bit_depth, p.channels), p.sample_rate
                )
        except Exception:
            self._decode_errors += 1
            if self._decode_errors % 100 == 1:
                LOG.warning("Ignored malformed Sendspin audio block", exc_info=True)

    def _head(self):
        # A short final block can still be extended by a contiguous packet
        # until its own deadline. It must also play if no more packets arrive.
        if not self._queue:
            return self._tail
        if self._tail is not None and self._tail[0] < self._queue[0][0]:
            return self._tail
        return self._queue[0]

    def _buffer(self, stamp, mono, rate):
        head = self._head()
        hop = rate // 60
        first, carried = stamp, 0
        if self._tail is not None:
            prev_ts, _, prev_rate, tail = self._tail
            # Compare to the nearest sample to allow timestamp rounding.
            if prev_rate == rate and round((stamp - prev_ts) * rate / 1e6) == len(tail):
                first, carried = prev_ts, len(tail)
                mono = np.concatenate((tail, mono))
            else:
                heapq.heappush(self._queue, self._tail)
            self._tail = None
        for pos in range(0, len(mono), hop):
            if len(self._queue) >= 2160:
                self._drops += 1
                continue
            # Anchor each new hop to the current packet, avoiding cumulative
            # microsecond rounding drift over a long stream.
            ts = first if not pos else stamp + round((pos - carried) * 1e6 / rate)
            block = mono[pos : pos + hop]
            item = (ts, next(self._sequence), rate, block.copy())
            if len(block) < hop:
                self._tail = item
            else:
                heapq.heappush(self._queue, item)
        # Normal append-only traffic must not cancel the timer for an earlier
        # hop. A reordered packet can still bring the deadline forward.
        new_head = self._head()
        if new_head is not None and (head is None or new_head[0] != head[0]):
            self._wake.set()

    def _deliver_due(self):
        """Play only current PCM and return seconds to the next clock check."""
        while self._running and (head := self._head()) is not None:
            client = self._client
            if client is None or not client.is_time_synchronized():
                return 0.01
            ts, seq, rate, block = head
            remaining = client.compute_play_time(ts) + self.offset_us - client.now_us()
            if remaining > 0:
                return min(remaining / 1e6, 0.1)
            if head is self._tail:
                self._tail = None
            else:
                heapq.heappop(self._queue)
            self._peak_late_us = max(self._peak_late_us, -remaining)
            # The newest hop is still useful until its successor is due.
            if remaining <= -round(1e6 * len(block) / rate):
                self._drops += 1
                self._late_hops += 1
                continue
            if self.intervals.interrupted is not None:
                self.intervals.delivered(seq, time.monotonic())
            self.timing.play(ts)
            self._emit("sendspin", block, rate)

    async def _playout(self):
        # Dispatch from the deadline callback itself. Cancelling a timed
        # Event.wait used to require another trip through the loop before
        # delivering each block, behind any newly ready HTTP or codec work.
        loop = asyncio.get_running_loop()
        timer = None

        def pump():
            nonlocal timer
            timer = None
            delay = self._deliver_due()
            if delay is not None:
                timer = loop.call_later(delay, pump)

        try:
            while self._running:
                self._wake.clear()
                if timer is not None:
                    timer.cancel()
                pump()
                # A flush, offset edit or new queue head invalidates the timer.
                await self._wake.wait()
        finally:
            if timer is not None:
                timer.cancel()

    def _set_delay(self, ms):
        # Music Assistant's device delay is separate from the user's visual trim.
        path = self.directory / "delay"
        try:
            temp = path.with_suffix(".new")
            temp.write_text(str(float(ms)), encoding="ascii")
            os.replace(temp, path)
        except OSError:
            LOG.warning("Unable to save Sendspin output delay")

    async def _session(self):
        from aiosendspin.client import SendspinClient
        from aiosendspin.models import AudioCodec, Roles
        from aiosendspin.models.core import DeviceInfo
        from aiosendspin.models.player import (
            ClientHelloPlayerSupport,
            SupportedAudioFormat,
        )
        from aiosendspin.noise import FileClientPairingStore

        url, peer = (
            (_server_url(self.address), None) if self.address else await _discover()
        )
        self._server = URL(url).host
        identity = await asyncio.to_thread(_identity, self.directory)
        self._id = identity.peer_id
        store = await FileClientPairingStore.open(self.directory / "pairings.json")
        # Receive-only guest player on a trusted LAN. The microphone is local
        # to the analyser. SpinFX does not advertise a Sendspin source role.
        config = await store.get_pairing_config()
        if not config.unpaired_access_enabled:
            await store.store_pairing_config(
                replace(config, unpaired_access_enabled=True)
            )
        delay = 0.0
        with contextlib.suppress(FileNotFoundError, ValueError):
            delay = float((self.directory / "delay").read_text(encoding="ascii"))
        formats = [
            SupportedAudioFormat(
                codec=codec, channels=1, bit_depth=16, sample_rate=rate
            )
            for rate in (48000, 44100)
            for codec in (AudioCodec.FLAC, AudioCodec.PCM)
        ]
        player = ClientHelloPlayerSupport(
            supported_formats=formats, buffer_capacity=512000
        )
        roles = [Roles.PLAYER, Roles.METADATA]
        extra = {}
        if self.timing.enabled:
            from aiosendspin.models.visualizer import (
                ClientHelloVisualizerSupport, VisualizerStatePayload,
            )
            roles.append(Roles.VISUALIZER)
            extra = dict(
                visualizer_support=ClientHelloVisualizerSupport(buffer_capacity=200000),
                visualizer_state=VisualizerStatePayload(types=["beat", "peak"], rate_max=30),
            )
        client = SendspinClient(
            identity=identity,
            client_name=self.name,
            pairing_store=store,
            roles=roles,
            **extra,
            device_info=DeviceInfo(product_name="SpinFX", manufacturer="SpinFX"),
            output_delay_ms=delay,
            player_support=player,
        )
        ended = asyncio.Event()
        established = False
        self._client = client
        try:
            if self.timing.enabled:
                client.add_visualizer_listener(self.timing.receive)
            client.add_output_delay_listener(self._set_delay)
            client.add_audio_chunk_listener(self._packet)
            client.add_stream_start_listener(self._stream_start)
            client.add_stream_end_listener(self._stream_end)
            client.add_stream_clear_listener(self._stream_clear)
            client.add_metadata_listener(self._metadata)
            client.add_group_update_listener(self._group)
            client.add_disconnect_listener(ended.set)
            async with asyncio.timeout(15):
                await client.connect(url, expected_server_id=peer)
            established = True
            self._error = ""
            while self._running and not ended.is_set():
                with contextlib.suppress(TimeoutError):
                    async with asyncio.timeout(2):
                        await ended.wait()
                if (
                    self._last_rx
                    and time.monotonic() - self._last_rx > 20
                    and self._head() is None
                ):
                    raise TimeoutError("No audio arrived during playback")
                if (
                    self._queue
                    and not client.is_time_synchronized()
                    and len(self._queue) > 1200
                ):
                    raise TimeoutError("No timing sync during playback")
        finally:
            if established and self._running:
                self._disconnects += 1
                self._disconnect_at = time.monotonic()
            self.intervals.reset()
            self.timing.end()
            self._flush()
            self._client = None
            self._title = self._artist = self._codec = ""
            self._group_id = self._group_name = ""
            with contextlib.suppress(Exception):
                async with asyncio.timeout(3):
                    await client.disconnect()

    @staticmethod
    def _load_codecs():
        # Load model schemas and codec bindings off the lighting event loop.
        for module in (
            "aiosendspin.client",
            "aiosendspin.audio.codecs",
            "av",
            "zeroconf.asyncio",
        ):
            importlib.import_module(module)

    async def _connect(self):
        backoff = 1
        while self._running:
            try:
                await asyncio.to_thread(self._load_codecs)
                await self._session()
                backoff = 1
                self._error = "Sendspin disconnected. Reconnecting."
            except LookupError as exc:
                self._error = str(exc)[:180]
            except OSError:
                self._error = (
                    "Cannot reach the Sendspin server. Check its address and port."
                    if self.address or self._server
                    else "Discovery unavailable. Enter your Music Assistant host or Sendspin URL."
                )
            except (
                Exception
            ) as exc:  # noqa: BLE001 - recover from transport and codec failures
                self._error = f"Sendspin unavailable ({type(exc).__name__}). Retrying."
                LOG.warning("Sendspin session failed (%s)", type(exc).__name__)
            await asyncio.sleep(backoff)
            backoff = min(20, backoff * 2)

    def _room_needed(self):
        return time.monotonic() - max(self._last_primary, self._last_udp) >= 1

    async def _microphone(self):
        while self._running:
            if not self._room_needed():
                self._mic_state = "standby"
                await asyncio.sleep(0.2)
                continue
            process = None
            try:
                self._mic_state = "opening"
                device = await _room_device()
                if not self._room_needed():
                    continue
                process = await asyncio.create_subprocess_exec(
                    "parec",
                    "--raw",
                    "--format=s16le",
                    "--channels=1",
                    f"--rate={RATE}",
                    "--latency-msec=35",
                    "--process-time-msec=15",
                    f"--device={device}",
                    "--client-name=SpinFX",
                    "--stream-name=Room microphone",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.DEVNULL,
                    limit=8 * HOP,
                )
                while self._running and self._room_needed():
                    async with asyncio.timeout(2):
                        data = await process.stdout.readexactly(2 * HOP)
                    if self._room_needed():
                        self._emit("microphone", _mono(data), RATE)
                        self._mic_state = "listening"
            except (OSError, ValueError, EOFError, TimeoutError, RuntimeError):
                self._mic_state = "unavailable"
            finally:
                if process is not None:
                    await _end_child(process)
            if self._mic_state == "unavailable":
                await asyncio.sleep(3)


async def _end_child(process):
    if process.returncode is None:
        with contextlib.suppress(ProcessLookupError):
            process.terminate()
        try:
            async with asyncio.timeout(0.6):
                await process.wait()
        except TimeoutError:
            with contextlib.suppress(ProcessLookupError):
                process.kill()
            await process.communicate()


async def _pulse(*args):
    p = await asyncio.create_subprocess_exec(
        "pactl",
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    try:
        async with asyncio.timeout(2):
            data, _ = await p.communicate()
            if p.returncode:
                raise OSError("PulseAudio source selection failed")
            return data.decode().strip()
    finally:
        await _end_child(p)


async def _room_device():
    name = os.environ.get("PULSE_SOURCE")
    if not name:
        with contextlib.suppress(OSError):
            for line in Path("/etc/pulse/client.conf").read_text().splitlines():
                key, _, value = line.partition("=")
                if key.strip() == "default-source":
                    name = value.strip()
    if not name or name == "@DEFAULT_SOURCE@":
        name = await _pulse("get-default-source")
    for info in json.loads(await _pulse("--format=json", "list", "sources")):
        if (
            name == info.get("name")
            and not name.endswith(".monitor")
            and info.get("monitor_of_sink") in (None, "n/a", "", 4294967295)
        ):
            return name
    raise OSError("Select a physical input in Home Assistant")
