"""Low-rate, per-output round trip checks. Never block the audio or DDP clock."""

from __future__ import annotations

import asyncio
import ipaddress
import math
import os
import random
import re
import shutil
import statistics
import subprocess
import sys
import time
from collections import deque

from engine import local

SIZE = 20
WARMUP = 5.0
STALE = 5.0
# Time printed by the OS excludes child process launch and event-loop scheduling.
_RTT = re.compile(
    rb"(?:time|temps|zeit|tiempo|tempo|timp)\s*([=<])\s*(\d+(?:[.,]\d+)?)\s*ms\b", re.I
)


def read_reply(line):
    for row in line.splitlines():
        if b"ttl=" not in row.lower():
            continue
        match = _RTT.search(row)
        if match:
            value = float(match[2].replace(b",", b"."))
            if math.isfinite(value) and 0 <= value <= 1000:
                return value if match[1] == b"=" else value / 2
    return None


def ping_path():
    if sys.platform == "win32":
        path = os.path.join(
            os.environ.get("SystemRoot", r"C:\Windows"), "System32", "PING.EXE"
        )
        return path if os.path.isfile(path) else None
    return shutil.which("ping", path="/usr/bin:/bin:/usr/sbin:/sbin")


def echo(host):
    """One normal OS ping to a saved controller. No shell, raw socket or HTTP fallback."""
    binary = ping_path()
    if not binary:
        return None
    address = local(host)
    if ipaddress.ip_address(address).is_loopback:
        return None
    args = ["-n", "-c", "1", "-W", "1"]
    if sys.platform == "win32":
        args = ["-n", "1", "-w", "1000"]
    elif sys.platform == "darwin":
        args[-1] = "1000"
    try:
        result = subprocess.run(
            [binary, *args, address],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=1.6,
            env={**os.environ, "LC_ALL": "C"},
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return read_reply(result.stdout) if result.returncode == 0 else None


class Evidence:
    """Two independent windows to raise. No guessed delays for missing replies."""

    def __init__(self):
        self.pending = []
        self.recent = deque(maxlen=SIZE)
        self.last = None
        self.bad = 0
        self.alert = False
        self.state = "measuring"
        self.misses = 0
        self.completed = None

    def record(self, now, ms):
        if self.last is not None and (now - self.last > STALE or now < self.last):
            self.__init__()
        self.last = now
        if type(ms) not in (int, float) or not 0 <= ms <= 1000:
            ms = None
        self.misses = self.misses + 1 if ms is None else 0
        self.recent.append((now, ms))
        self.pending.append((now, ms))
        if self.misses >= 3 or sum(x is None for _, x in self.pending) > 4:
            self.bad = 0
            self.alert = False
            self.state = "unknown"
            self.completed = None
            self.pending.clear()
            return
        if len(self.pending) < SIZE:
            return
        batch, self.pending = self.pending, []
        replies = sorted(x for _, x in batch if x is not None)
        slow = [t for t, x in batch if x is not None and x > 100]
        median = statistics.median(replies)
        # A single short burst cannot qualify on the upper tail alone.
        spread = (
            len(slow) >= 2
            and slow[0] < batch[SIZE // 2][0] <= slow[-1]
            and slow[-1] - slow[0] >= 6
        )
        delayed = median >= 65 or (spread and (len(slow) >= 5 or median >= 30))
        self.completed = batch
        self.bad = min(2, self.bad + 1) if delayed else 0
        if self.bad == 2:
            self.alert = True
        elif not delayed:
            self.alert = False
        self.state = (
            "warning" if self.alert else ("confirming" if delayed else "normal")
        )

    def snapshot(self, now):
        if self.last is not None and now - self.last > STALE:
            return {"state": "measuring"}
        # Display the window which actually caused the decision, not a
        # partly refreshed set of numbers under an earlier warning.
        rows = self.completed if self.completed is not None else self.pending
        if self.state == "unknown":
            rows = self.recent
        values = sorted(v for _, v in rows if v is not None)
        return dict(
            state=self.state,
            replies=len(values),
            attempts=len(rows),
            slow=sum(v > 100 for v in values),
            median_ms=round(statistics.median(values), 1) if values else None,
            p95_ms=(
                round(values[math.ceil(0.95 * len(values)) - 1], 1) if values else None
            ),
            windows=self.bad,
            progress=len(self.pending),
            size=SIZE,
            age_s=round(max(0, now - rows[-1][0]), 1) if rows else None,
        )


class Latency:
    """One entry per live destination, shared by all viewers. Owned by the event loop."""

    def __init__(self, engine, probe=echo):
        self.engine = engine
        self.probe = probe
        self.slots = {}
        self.task = None

    @staticmethod
    def key(room):
        o = room.o
        return (room.health, o["host"], o["fps"], room.health.releases)

    def pause(self, room, now):
        o, health = room.o, room.health
        if o.get("protocol") == "govee" or not o["device"]["watch_latency"]:
            return "off"
        if not o["enabled"] or not o["host"]:
            return "stopped"
        if (
            health.released
            or health.last is None
            or room.err
            or now - health.last > 0.30
            or now - self.engine.last_sound > 0.75
            or now - max(self.engine.analyser.last, self.engine.tabstamp) > 0.35
        ):
            return "idle"
        if ipaddress.ip_address(o["host"]).is_loopback:
            return "local"
        return None

    def status(self, room, now):
        pause = self.pause(room, now)
        if pause:
            return {"state": pause}
        slot = self.slots.get(room.o["id"])
        if slot is None or slot["key"] != self.key(room) or now < slot["ready"]:
            return {"state": "warming"}
        return slot["evidence"].snapshot(now)

    async def _one(self, ident, slot, room):
        events = (room.health.stalls, room.health.errors)
        try:
            ms = await asyncio.to_thread(self.probe, room.o["host"])
        except Exception:
            ms = None
        now = time.monotonic()
        current = self.engine.rooms.get(ident)
        if self.slots.get(ident) is not slot or not current:
            return
        if slot["key"] != self.key(current) or self.pause(current, now):
            self.slots.pop(ident, None)
            return
        if events != (current.health.stalls, current.health.errors):
            ms = None
        slot["evidence"].record(now, ms)

    def poll(self, now):
        rooms = self.engine.rooms
        for ident, slot in list(self.slots.items()):
            room = rooms.get(ident)
            if not room or self.key(room) != slot["key"] or self.pause(room, now):
                if slot["job"] and not slot["job"].done():
                    slot["job"].cancel()
                self.slots.pop(ident, None)
        for ident, room in rooms.items():
            if self.pause(room, now):
                continue
            if ident not in self.slots:
                ready = now + WARMUP + random.uniform(0, 0.8)
                self.slots[ident] = dict(
                    key=self.key(room),
                    ready=ready,
                    due=ready,
                    job=None,
                    evidence=Evidence(),
                )
            slot = self.slots[ident]
            if now >= slot["due"] and (not slot["job"] or slot["job"].done()):
                slot["due"] = now + random.uniform(1.25, 1.65)
                slot["job"] = asyncio.create_task(self._one(ident, slot, room))

    async def run(self):
        try:
            while True:
                self.poll(time.monotonic())
                await asyncio.sleep(0.25)
        finally:
            jobs = [s["job"] for s in self.slots.values() if s["job"]]
            self.slots.clear()
            for task in jobs:
                task.cancel()
            await asyncio.gather(*jobs, return_exceptions=True)

    def start(self):
        self.task = asyncio.create_task(self.run())

    async def close(self):
        if self.task:
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
