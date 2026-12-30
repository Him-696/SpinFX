"""One private ToothSpin Bluetooth input, shared by local lights and Sendspin.

No default recording device, speaker, host mixer changes, token or auto-pairing.
SpinFX owns the switch and the physical Bluetooth pairing window separately.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import re
import shutil
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np

from audio_input import _discover, _server_url
from bt_pulse import find_pulse, record_pulse
from toothspin.audio_stack import AudioStack
from toothspin.pipewire import CAPTURE_FORMAT as FORMAT, Source, parse_sources
from toothspin.source import SendspinSource

NAME = "SpinFX Bluetooth"
POLL = 1.0
CHUNK_US = 20_000
CHUNK_BYTES = FORMAT.frame_bytes * FORMAT.sample_rate * CHUNK_US // 1_000_000
MAX_DUMP = 4 * 1024 * 1024


def _inputs(graph: list[dict]) -> list[Source]:
    # The private WirePlumber profile enables A2DP sink only, SBC/AAC. Reject
    # headset/voice profiles, missing metadata, monitors and non-BlueZ nodes.
    return [
        node
        for node in parse_sources(graph)
        if node.codec in {"SBC", "AAC"}
        and re.fullmatch(r"bluez_input\.[A-Za-z0-9_.:-]{1,180}", str(node.node_name))
        and re.fullmatch(r"(?i)(?:[0-9a-f]{2}:){5}[0-9a-f]{2}", str(node.address))
    ]


@contextlib.asynccontextmanager
async def _read_process(*args):
    proc = await asyncio.create_subprocess_exec(
        *args,
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        limit=CHUNK_BYTES * 5,
    )
    try:
        yield proc
    finally:
        # Drain buffered output too. wait() can otherwise block on a full pipe.
        if proc.returncode is None:
            with contextlib.suppress(ProcessLookupError):
                proc.terminate()
        try:
            await asyncio.wait_for(proc.communicate(), 1.0)
        except TimeoutError:
            with contextlib.suppress(ProcessLookupError):
                proc.kill()
            await asyncio.wait_for(proc.communicate(), 1.0)


async def _graph() -> list[Source]:
    async with _read_process("pw-dump") as proc, asyncio.timeout(3):
        try:
            await proc.stdout.readexactly(MAX_DUMP)
        except asyncio.IncompleteReadError as eof:
            raw = eof.partial
        else:
            raise ValueError("Oversized PipeWire graph")
        if await proc.wait():
            raise OSError("Cannot read PipeWire graph")
        graph = json.loads(raw)
        if not isinstance(graph, list):
            raise ValueError("Invalid PipeWire graph")
        return _inputs(graph)


async def _pipe_pcm(node: Source):
    # Set an explicit target and forbid fallback even if that node disappears
    # between pw-dump and linking. Only complete frames leave this coroutine.
    async with _read_process(
        "pw-record",
        f"--target={node.node_name}",
        f"--rate={FORMAT.sample_rate}",
        f"--channels={FORMAT.channels}",
        "--format=s16",
        "--latency=20ms",
        "-P",
        "{ node.name = spinfx-toothspin node.dont-fallback = true node.dont-reconnect = true }",
        "-",  # Raw stdout on the Debian pw-record versions used here.
    ) as proc:
        while True:
            yield await proc.stdout.readexactly(CHUNK_BYTES)


class Feed:
    def __init__(
        self,
        data_dir: Path,
        url: str | None,
        on_pcm: Callable[[bytes, int, int], None],
    ):
        self._folder = Path(data_dir) / "toothspin-source"
        self._url = _server_url(url.strip()) if url and url.strip() else None
        self._on_pcm = on_pcm
        self._task: asyncio.Task | None = None
        self._source: SendspinSource | None = None
        self._device = self._fatal = self._capture_error = self._link_error = ""
        self._loud_until = 0.0
        self._queue = asyncio.Queue(maxsize=3)
        self._link_until = 0.0
        self._active_node = None

    async def start(self):
        if self._task and not self._task.done():
            return
        self._fatal = self._capture_error = self._link_error = ""
        if any(
            not shutil.which(x)
            for x in ("pipewire", "wireplumber", "pw-record", "pw-dump")
        ):
            self._fatal = "This build is missing the Bluetooth audio tools."
            raise RuntimeError(self._fatal)
        stack = AudioStack()
        try:
            await stack.start()
            if stack.exited.is_set():
                raise RuntimeError("Bluetooth audio service exited")
        except BaseException:
            self._fatal = "Could not start the private Bluetooth audio service."
            await stack.stop()
            raise
        self._shutdown = asyncio.Event()
        self._task = asyncio.create_task(self._run(stack), name="SpinFX ToothSpin")

    async def stop(self):
        if self._task:
            self._shutdown.set()
            await asyncio.shield(self._task)
            self._task = None
        self._fatal = self._capture_error = self._link_error = ""

    async def _run(self, stack):
        tasks = [
            asyncio.create_task(self._listen()),
            asyncio.create_task(self._relay()),
            asyncio.create_task(stack.exited.wait()),
            asyncio.create_task(self._shutdown.wait()),
        ]
        try:
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            if not self._shutdown.is_set():
                self._fatal = (
                    "Bluetooth audio stopped. Switch ToothSpin off and on to retry."
                )
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            self._source = None
            self._clear()
            await stack.stop()

    def _clear(self):
        self._device = ""
        self._loud_until = 0.0
        while not self._queue.empty():
            self._queue.get_nowait()
            self._queue.task_done()
        if self._source:
            self._source.set_signal(False)

    async def _listen(self):
        # A BlueZ node may exist in both audio services but only one owns
        # the transport. Probe the other path solely for the same sender.
        readers = {}
        idle = 0
        try:
            while True:
                targets, error = [], ""
                try:
                    nodes = await _graph()
                    if len(nodes) > 1:
                        raise RuntimeError("Multiple Bluetooth sources")
                    active = self._active_node
                    idle = idle + 1 if time.monotonic() >= self._loud_until else 0
                    if not nodes:
                        pulse = await find_pulse()
                        targets = [pulse] if pulse else []
                    else:
                        private = nodes[0]
                        targets = [private]
                        if idle >= 3 or isinstance(active, str):
                            pulse = await find_pulse()
                            expected = (
                                "bluez_source."
                                + private.address.replace(":", "_")
                                + ".a2dp_source"
                            )
                            if pulse and pulse.lower() == expected.lower():
                                if active == pulse and idle < 3:
                                    targets = [pulse]
                                elif idle >= 3:
                                    targets.append(pulse)
                except RuntimeError:
                    targets = []
                    error = "Disconnect all but one Bluetooth audio device."
                except (OSError, ValueError, AttributeError, TypeError):
                    error = "Cannot read the Bluetooth audio graph. Retrying."
                for target, task in list(readers.items()):
                    if task.done() or target not in targets:
                        if task.done() and target == self._active_node:
                            error = "Bluetooth audio interrupted. Retrying."
                        task.cancel()
                        await asyncio.gather(task, return_exceptions=True)
                        del readers[target]
                if self._active_node not in readers:
                    self._clear()
                    self._active_node = None
                    if targets:
                        self._select(targets[0])
                    if not targets:
                        idle = 0
                self._capture_error = error
                for target in targets:
                    if target not in readers:
                        readers[target] = asyncio.create_task(self._record(target))
                await asyncio.sleep(POLL)
        finally:
            for task in readers.values():
                task.cancel()
            await asyncio.gather(*readers.values(), return_exceptions=True)
            self._active_node = None

    def _select(self, node):
        self._active_node = node
        self._device = (
            "Bluetooth via Home Assistant"
            if isinstance(node, str) or node.description == node.address
            else str(node.description)[:96]
        )

    async def _record(self, node: Source | str):
        stream = record_pulse(node) if isinstance(node, str) else _pipe_pcm(node)
        async with contextlib.aclosing(stream):
            stamp = None
            async for pcm in stream:
                if len(pcm) != CHUNK_BYTES:
                    raise ValueError("Invalid Bluetooth PCM block length")
                # No await between checking and claiming the path. Only one
                # reader can deliver a block to either destination. A probe
                # sending digital silence cannot pre-empt the selected path.
                audible = bool(np.frombuffer(pcm, dtype="<i2").any())
                now = time.monotonic()
                if self._active_node != node:
                    if self._active_node is not None and (
                        not audible or now < self._loud_until
                    ):
                        continue
                    self._select(node)
                    stamp = None
                self._capture_error = ""
                # Leave the actual level threshold to the configured analyser.
                if audible:
                    self._loud_until = now + 1.0
                # Silent but connected senders must not hold the main
                # analyser indefinitely or make the meters report playback.
                if time.monotonic() < self._loud_until:
                    self._on_pcm(pcm, FORMAT.sample_rate, FORMAT.channels)
                # A slow or offline server must never stall local rendering.
                source = self._source
                if (
                    source is None
                    or not source.client.connected
                    or not source.status().paired
                ):
                    stamp = None
                    continue
                arrived = source.client.now_us() - CHUNK_US
                # As in ToothSpin capture, smooth burst arrivals on the client clock.
                if stamp is None or abs(arrived - stamp) > 200_000:
                    stamp = arrived
                else:
                    stamp += (arrived - stamp) // 64
                if self._queue.full():
                    self._queue.get_nowait()
                    self._queue.task_done()
                self._queue.put_nowait((pcm, stamp))
                stamp += CHUNK_US

    async def _relay(self):
        # An absent or ambiguous server must not stop direct lighting. Avoid
        # ToothSpin's first-server fallback when several servers advertise.
        while True:
            try:
                url = self._url or (await _discover())[0]
                self._folder.mkdir(mode=0o700, exist_ok=True, parents=True)
                source = SendspinSource(NAME, url, self._folder)
                await source.setup()
                self._source = source
                self._link_error = ""
                connection = asyncio.create_task(
                    source.run(rediscover=None if self._url else _discover)
                )
                try:
                    while not connection.done():
                        state = source.status()
                        paired = state.paired and state.connected
                        if self._link_until and (
                            (paired and not state.pin)
                            or time.monotonic() >= self._link_until
                        ):
                            self._link_until = 0.0
                            source.client.close_pairing_window()
                        source.set_signal(
                            paired and time.monotonic() < self._loud_until
                        )
                        try:
                            pcm, stamp = await asyncio.wait_for(self._queue.get(), 0.25)
                            self._queue.task_done()
                        except TimeoutError:
                            continue
                        if paired and source.client.now_us() - stamp < 250_000:
                            await source.push(pcm, FORMAT, stamp)
                    raise RuntimeError("Source stopped")
                finally:
                    self._source = None
                    self._link_until = 0.0
                    connection.cancel()
                    await asyncio.gather(connection, return_exceptions=True)
            except LookupError as exc:
                self._link_error = str(exc)[:110]
            except Exception:
                self._link_error = "Music Assistant input unavailable. Retrying."
            await asyncio.sleep(5)

    def open_link(self):
        if not self._source:
            raise RuntimeError(self._link_error or "Waiting for Music Assistant.")
        self._source.open_pairing_window()
        # Dynamic PIN requests can arrive before a gesture in aiosendspin.
        # Display codes only following local consent, even in that case.
        self._link_until = time.monotonic() + 120

    def status(self):
        state = self._source.status() if self._source else None
        window = state is not None and time.monotonic() < self._link_until
        error = self._fatal or self._capture_error or self._link_error
        if not error and state and state.incompatible:
            error = "The server uses an incompatible Sendspin version."
        return {
            "ready": bool(self._task and not self._task.done() and not self._fatal),
            "device": self._device,
            "capture": (
                ("PulseAudio" if isinstance(self._active_node, str) else "PipeWire")
                if self._active_node
                else ""
            ),
            "signal": time.monotonic() < self._loud_until,
            "connected": bool(state and state.connected),
            "paired": bool(state and state.paired),
            "requested": bool(state and state.requested),
            "streaming": bool(state and state.streaming),
            "link_open": window,
            "link_requested": bool(
                state and (state.pairing_requested or (state.pin and not window))
            ),
            "pin": state.pin if window else None,
            "error": error,
        }
