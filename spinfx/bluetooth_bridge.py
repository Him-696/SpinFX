"""Opt-in ToothSpin lifecycle. Only the receiver switch survives a restart."""

import asyncio
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

_ACTIONS = {"on", "off", "retry", "pair", "close", "link", "approve", "reject"}
_DECISIONS = {"approve", "reject"}


def _action(payload):
    if type(payload) is not dict:
        raise ValueError("Expected a Bluetooth command.")
    action = payload.get("action")
    if type(action) is not str or action not in _ACTIONS:
        raise ValueError("Unknown Bluetooth command.")
    if action in _DECISIONS:
        token = payload.get("token")
        if (
            payload.keys() != {"action", "token"}
            or type(token) is not str
            or not 0 < len(token) <= 128
            or not token.isascii()
            or not token.isalnum()
        ):
            raise ValueError("Invalid Bluetooth pairing request.")
    elif payload.keys() != {"action"}:
        raise ValueError("Unexpected Bluetooth command fields.")
    return action


def _snapshot(driver):
    if driver is None:
        return {}
    try:
        return driver.status()
    except Exception:
        return {"error": "Cannot read Bluetooth status. Retry the receiver."}


class BluetoothBridge:
    def __init__(self, root: Path, on_pcm):
        self._path = Path(root) / "bluetooth.json"
        self._on_pcm = on_pcm
        self._url = self._agent = self._feed = None
        self._enabled = False
        self._error = ""
        self._lock = asyncio.Lock()

    def status(self):
        return dict(
            enabled=self._enabled,
            busy=self._lock.locked(),
            pairing=_snapshot(self._agent),
            audio=_snapshot(self._feed),
            error=self._error,
        )

    def _save(self, enabled):
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", dir=self._path.parent, delete=False) as tmp:
            try:
                json.dump({"enabled": enabled}, tmp)
                tmp.flush()
                os.fsync(tmp.fileno())
                tmp.close()
                os.replace(tmp.name, self._path)
            finally:
                Path(tmp.name).unlink(missing_ok=True)

    def _read(self):
        try:
            saved = json.loads(self._path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return False
        if (
            type(saved) is not dict
            or saved.keys() != {"enabled"}
            or type(saved["enabled"]) is not bool
        ):
            raise ValueError("Invalid Bluetooth preference.")
        return saved["enabled"]

    def _deliver(self, source, pcm, rate, channels):
        # Never feed the analyser twice. When Music Assistant asks for this
        # source it owns the timing, and the existing player returns the audio.
        if not self._enabled or source is not self._feed:
            return
        if _snapshot(source).get("requested") is False:
            self._on_pcm(pcm, rate, channels)

    async def _release(self):
        agent = self._agent
        previous = _snapshot(agent).get("error")
        drivers = [d for d in (agent, self._feed) if d is not None]
        self._agent = self._feed = None
        if not drivers:
            return True
        results = await asyncio.gather(
            *(d.stop() for d in drivers), return_exceptions=True
        )
        warning = _snapshot(agent).get("error")
        if warning and warning != previous:
            self._error = warning
            return False
        if any(isinstance(r, BaseException) for r in results):
            self._error = (
                "Bluetooth shutdown was incomplete. Check the adapter before retrying."
            )
            return False
        return True

    async def _restart(self):
        self._error = ""
        if not await self._release():
            return False
        try:
            # Keep the desktop build, ordinary Sendspin, and startup independent
            # of the Home Assistant Bluetooth stack until the user opts in.
            from bt_pair import Pairing
            from bt_feed import Feed

            self._agent = Pairing()
            await self._agent.start()
            feed = Feed(
                self._path.parent,
                self._url,
                lambda pcm, rate, channels: self._deliver(feed, pcm, rate, channels),
            )
            self._feed = feed
            await feed.start()
            if not feed.status().get("ready"):
                raise RuntimeError("Bluetooth audio is unavailable.")
            return True
        except asyncio.CancelledError:
            await self._release()
            raise
        except Exception:
            self._error = (
                _snapshot(self._agent).get("error")
                or _snapshot(self._feed).get("error")
                or "Cannot start ToothSpin. Check Bluetooth and the installed audio tools."
            )
            await self._release()
            return False

    async def resume(self, url):
        async with self._lock:
            self._url = (url or "").strip() or None
            self._error = ""
            try:
                self._enabled = await asyncio.to_thread(self._read)
            except Exception:
                self._error = "Cannot read the Bluetooth switch. Receiver left off."
                self._enabled = False
            if self._enabled:
                await self._restart()
            else:
                await self._release()

    async def change_server(self, url):
        async with self._lock:
            url = (url or "").strip() or None
            if url != self._url:
                self._url = url
                if self._enabled:
                    await self._restart()

    async def shutdown(self):
        async with self._lock:
            self._enabled = False
            await self._release()

    async def _switch(self, enable):
        if enable:
            if self._enabled and _snapshot(self._feed).get("ready"):
                return
            if not await self._restart():
                raise ValueError(self._error)
        else:
            self._enabled = False
            self._error = ""
            await self._release()
        try:
            await asyncio.to_thread(self._save, enable)
        except OSError:
            self._enabled = False
            await self._release()
            self._error = (
                "Bluetooth is off for this session. The switch could not be saved. "
                "Check storage before restarting."
            )
            raise ValueError(self._error) from None
        self._enabled = enable
        if self._error:
            raise ValueError(self._error)

    async def command(self, payload):
        action = _action(payload)
        async with self._lock:
            if action in {"on", "off"}:
                await self._switch(action == "on")
            elif not self._enabled:
                raise ValueError("Turn on ToothSpin first.")
            elif action == "retry":
                if not await self._restart():
                    raise ValueError(self._error)
            elif not self._agent or not self._feed:
                raise ValueError("Retry the Bluetooth receiver first.")
            else:
                try:
                    if action == "close":
                        await self._agent.close()
                    elif action == "reject":
                        await self._agent.confirm(False, payload["token"])
                    elif not _snapshot(self._feed).get("ready"):
                        raise RuntimeError("Retry the Bluetooth receiver first.")
                    elif action == "pair":
                        await self._agent.open()
                    elif action == "link":
                        self._feed.open_link()
                    else:
                        await self._agent.confirm(True, payload["token"])
                except RuntimeError as exc:
                    raise ValueError(str(exc)) from None
                except Exception:
                    raise ValueError(
                        "Could not complete the Bluetooth command."
                    ) from None
        return self.status()
