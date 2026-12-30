"""Explicit, short-lived BlueZ pairing for the built-in ToothSpin receiver.

No scan, alias change, device trust, power cycling or permanent pairing agent.
BlueZ has one default agent per host. Only become that agent during an explicit
pairing window, and only on systems with one powered adapter.
"""

import asyncio
import contextlib
import math
import re
import secrets
import time
import unicodedata

from dbus_fast import BusType, DBusError, Message, MessageType, Variant
from dbus_fast.aio import MessageBus
from dbus_fast.service import ServiceInterface, method

from toothspin import dbus

ADAPTER = "org.bluez.Adapter1"
DEVICE = "org.bluez.Device1"
MANAGER = "org.bluez.AgentManager1"
AGENT = "/org/spinfx/pair"
WINDOW = 120
# Audio Source, Audio Sink, A2DP, and AVRCP target / remote / controller.
MEDIA = {
    f"0000{short}-0000-1000-8000-00805f9b34fb"
    for short in ("110a", "110b", "110d", "110c", "110e", "110f")
}
AUDIO_SOURCE = "0000110a-0000-1000-8000-00805f9b34fb"


def _name(props):
    text = props.get("Alias") or props.get("Name") or props.get("Address") or ""
    return "".join(c for c in text if unicodedata.category(c)[0] != "C").strip()[:90]


def _deny():
    raise DBusError("org.bluez.Error.Rejected", "Bluetooth request not approved")


class _Window(ServiceInterface):
    def __init__(self, parent):
        super().__init__("org.bluez.Agent1")
        self.parent = parent
        self.bus = None
        self.registered = False
        self.previous = {}
        self.deadline = 0.0
        self.timer = None
        self.approved = None
        self.answer = None
        self.prompt = None
        self.cancelled = False

    def remaining(self):
        return max(0, math.ceil(self.deadline - time.monotonic()))

    def _arm(self, seconds):
        if self.timer:
            self.timer.cancel()
        self.deadline = time.monotonic() + seconds
        self.timer = asyncio.get_running_loop().call_later(
            seconds, self.parent._expire, self
        )

    async def inspect_adapter(self):
        self.bus = MessageBus(bus_type=BusType.SYSTEM)
        await self.bus.connect()
        reply = await dbus.call(
            self.bus,
            "org.freedesktop.DBus",
            "/org/freedesktop/DBus",
            "org.freedesktop.DBus",
            "GetNameOwner",
            "s",
            ["org.bluez"],
        )
        self.owner = reply.body[0]
        objects = await dbus.managed_objects(self.bus, self.owner, "/")
        active = [
            (path, data[ADAPTER])
            for path, data in objects.items()
            if data.get(ADAPTER, {}).get("Powered")
        ]
        if len(active) != 1:
            raise RuntimeError("ToothSpin needs one powered Bluetooth adapter.")
        self.path, self.props = active[0]
        self.alias = _name(self.props)
        self.paired = {
            p
            for p, data in objects.items()
            if self._local(p) and data.get(DEVICE, {}).get("Paired")
        }

    def _local(self, path):
        return bool(
            re.fullmatch(
                re.escape(self.path) + r"/dev_(?:[a-fA-F0-9]{2}_){5}[a-fA-F0-9]{2}",
                path,
            )
        )

    def _filter(self, msg):
        if (
            msg.message_type == MessageType.METHOD_CALL
            and msg.path == AGENT
            and msg.sender != self.owner
        ):
            return Message.new_error(
                msg, "org.freedesktop.DBus.Error.AccessDenied", "BlueZ only"
            )
        return False

    def _unsupported(self, device):
        if (
            self.remaining()
            and self._local(device)
            and not self.approved
            and not self.answer
        ):
            self.parent.error = "This device did not offer a matching Bluetooth number. Try Sendspin instead."
        _deny()

    async def _manage(self, method_name, signature="o", *args):
        await dbus.call(
            self.bus,
            self.owner,
            "/org/bluez",
            MANAGER,
            method_name,
            signature,
            [AGENT, *args],
        )

    async def _get(self, path, iface):
        reply = await dbus.call(
            self.bus, self.owner, path, dbus.PROPERTIES, "GetAll", "s", [iface]
        )
        return dbus.unwrap(reply.body[0])

    async def _set(self, key, value):
        await dbus.set_property(
            self.bus,
            self.owner,
            self.path,
            ADAPTER,
            key,
            Variant("b" if type(value) is bool else "u", value),
        )

    async def _change(self, key, value):
        if self.props[key] != value:
            # Record intent first, in case the write succeeds but a reply is lost.
            self.previous[key] = (self.props[key], value)
            await self._set(key, value)

    async def begin(self):
        if self.props["Discoverable"]:
            raise RuntimeError(
                "Bluetooth is already discoverable. Close the other pairing window first."
            )
        self.bus.add_message_handler(self._filter)
        self.bus.export(AGENT, self)
        await self._manage("RegisterAgent", "os", "DisplayYesNo")
        self.registered = True
        await self._manage("RequestDefaultAgent")
        # Set daemon-side timeouts before changing either flag. Leave any
        # pre-existing Pairable mode (including its timer) untouched.
        if not self.props["Pairable"]:
            await self._change("PairableTimeout", WINDOW)
            await self._change("Pairable", True)
        await self._change("DiscoverableTimeout", WINDOW)
        await self._change("Discoverable", True)
        self._arm(WINDOW)

    async def shutdown(self):
        if self.timer:
            self.timer.cancel()
        self.deadline = 0
        self.Cancel()
        try:
            # Never reset a timeout until its flag is down. A failed write or
            # someone else's change must not leave an unlimited open window.
            for key, (old, requested) in reversed(self.previous.items()):
                try:
                    async with asyncio.timeout(1.5):
                        now = await self._get(self.path, ADAPTER)
                        if now.get(key) != requested:
                            continue
                        if key.endswith("Timeout") and now.get(key[:-7], True):
                            continue
                        await self._set(key, old)
                except Exception:
                    self.parent.error = "Could not confirm Bluetooth settings were restored. Check the adapter."
            if self.registered:
                with contextlib.suppress(Exception):
                    async with asyncio.timeout(2):
                        await self._manage("UnregisterAgent")
        finally:
            # A dedicated connection ensures BlueZ also releases the agent
            # when UnregisterAgent fails or the app stops mid-window.
            if self.bus:
                self.bus.disconnect()

    @method()
    def Release(self):
        self.registered = False
        self.deadline = 0
        self.Cancel()
        self.parent._expire(self)

    @method()
    def Cancel(self):
        self.cancelled = True
        if self.answer and not self.answer.done():
            self.answer.set_result(False)
        self.prompt = None

    @method()
    async def RequestConfirmation(self, device: "o", passkey: "u"):
        if (
            not self.remaining()
            or not self._local(device)
            or self.approved
            or self.answer is not None
            or not 0 <= passkey <= 999999
        ):
            _deny()
        self.answer = asyncio.get_running_loop().create_future()
        self.cancelled = False
        try:
            async with asyncio.timeout(min(25, self.deadline - time.monotonic())):
                props = await self._get(device, DEVICE)
                name = _name(props)
                if props.get("Adapter") != self.path or not name or self.cancelled:
                    _deny()
                # A2DP is often discovered only after pairing. Where a complete
                # service list is already available, refuse non-audio devices.
                if (
                    props.get("ServicesResolved")
                    and props.get("UUIDs")
                    and AUDIO_SOURCE not in {u.lower() for u in props["UUIDs"]}
                ):
                    self.parent.error = (
                        "The device does not advertise Bluetooth media output."
                    )
                    _deny()
                self.parent.error = ""
                self.prompt = dict(
                    name=name, code=f"{passkey:06d}", token=secrets.token_hex(16)
                )
                if not await self.answer or not self.remaining() or self.cancelled:
                    _deny()
                self.approved = device
                # Give BlueZ time to establish A2DP. Reject further pairings.
                if self.remaining() > 12:
                    self._arm(12)
        except TimeoutError:
            if self.remaining():
                self.parent.error = (
                    "The Bluetooth number expired. Select this receiver again."
                )
            _deny()
        except Exception:
            _deny()
        finally:
            self.prompt = self.answer = None

    @method()
    def AuthorizeService(self, device: "o", uuid: "s"):
        if (
            not self.remaining()
            or uuid.lower() not in MEDIA
            or (device != self.approved and device not in self.paired)
        ):
            _deny()

    @method()
    def RequestAuthorization(self, device: "o"):
        self._unsupported(device)

    @method()
    def RequestPasskey(self, device: "o") -> "u":
        self._unsupported(device)

    @method()
    def RequestPinCode(self, device: "o") -> "s":
        self._unsupported(device)

    @method()
    def DisplayPinCode(self, device: "o", pincode: "s"):
        self._unsupported(device)

    @method()
    def DisplayPasskey(self, device: "o", passkey: "u", entered: "q"):
        self._unsupported(device)


class Pairing:
    def __init__(self):
        self.alias = self.error = ""
        self._window = None
        self._lock = asyncio.Lock()
        self._ready = False
        self._tasks = set()

    def status(self):
        window = self._window
        remaining = window.remaining() if window else 0
        prompt = dict(window.prompt) if remaining and window.prompt else None
        return dict(
            alias=self.alias, remaining=remaining, prompt=prompt, error=self.error
        )

    async def start(self):
        async with self._lock:
            if self._ready:
                return
            probe = _Window(self)
            try:
                async with asyncio.timeout(5):
                    await probe.inspect_adapter()
                self.alias, self.error, self._ready = probe.alias, "", True
            except Exception as exc:
                self.error = (
                    str(exc)
                    if type(exc) is RuntimeError
                    else "BlueZ unavailable. Check host D-Bus access."
                )
                raise RuntimeError(self.error) from None
            finally:
                await probe.shutdown()

    async def open(self):
        async with self._lock:
            if not self._ready:
                raise RuntimeError("Turn on the Bluetooth receiver first.")
            if self._window:
                raise RuntimeError("A pairing window is already open.")
            self.error = ""
            window = _Window(self)
            try:
                async with asyncio.timeout(8):
                    await window.inspect_adapter()
                    self.alias = window.alias
                    await window.begin()
                self._window = window
            except BaseException as exc:
                await window.shutdown()
                if not isinstance(exc, Exception):
                    raise
                self.error = self.error or (
                    str(exc)
                    if type(exc) is RuntimeError
                    else "Cannot start Bluetooth pairing. Check BlueZ permissions."
                )
                raise RuntimeError(self.error) from None

    async def confirm(self, accept: bool, token: str):
        window = self._window
        if (
            type(accept) is not bool
            or not isinstance(token, str)
            or not token.isascii()
            or not window
            or not window.remaining()
            or not window.prompt
            or window.answer.done()
            or not secrets.compare_digest(token, window.prompt["token"])
        ):
            raise RuntimeError("This pairing request is no longer active.")
        window.prompt = None
        window.answer.set_result(accept)

    def _expire(self, window):
        task = asyncio.create_task(self._close(window))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _close(self, expected=None, *, stopping=False):
        async with self._lock:
            if stopping:
                self._ready = False
                self.alias = ""
            if self._window and (expected is None or expected is self._window):
                window, self._window = self._window, None
                await window.shutdown()

    async def close(self):
        await self._close()

    async def stop(self):
        await self._close(stopping=True)
