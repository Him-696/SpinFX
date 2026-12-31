"""Exercise the BlueZ agent and D-Bus messages without a Bluetooth adapter."""

import asyncio
import inspect
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spinfx"))

from dbus_fast import DBusError, MessageType, Variant
import bt_pair as bt

PATH = "/org/bluez/hci0"
PHONE = PATH + "/dev_02_AB_CD_EF_00_00"
OLD = PATH + "/dev_02_AB_CD_EF_11_11"
AUDIO = "0000110a-0000-1000-8000-00805f9b34fb"


class SimulatedBlueZ:
    def __init__(self):
        self.adapter = dict(
            Powered=True,
            Alias="House Audio",
            Pairable=False,
            PairableTimeout=0,
            Discoverable=False,
            DiscoverableTimeout=180,
        )
        self.buses = []
        self.changes = []
        self.fail = None
        self.extra = False
        self.metadata = {}

    def connect(self, bus_type):
        assert bus_type == bt.BusType.SYSTEM
        bus = FakeBus(self)
        self.buses.append(bus)
        return bus


class FakeBus:
    def __init__(self, host):
        self.host = host
        self.closed = False

    async def connect(self):
        return self

    def disconnect(self):
        self.closed = True

    def export(self, path, obj):
        assert path == bt.AGENT and obj.name == "org.bluez.Agent1"
        self.agent = obj

    def add_message_handler(self, handler):
        self.handler = handler

    async def call(self, msg):
        assert not self.closed
        adapter = self.host.adapter
        if msg.member == "GetNameOwner":
            assert msg.body == ["org.bluez"]
            result = [":1.2"]
        elif msg.member == "GetManagedObjects":
            objects = {
                PATH: {bt.ADAPTER: adapter.copy()},
                OLD: {bt.DEVICE: {"Paired": True}},
            }
            if self.host.extra:
                objects["/org/bluez/hci1"] = {bt.ADAPTER: adapter.copy()}
            result = [objects]
        elif msg.member == "GetAll":
            if msg.path == PATH:
                result = [adapter.copy()]
            else:
                assert msg.path == PHONE
                result = [
                    {
                        "Adapter": PATH,
                        "Alias": Variant("s", "Tablet\n"),
                        **self.host.metadata,
                    }
                ]
        elif msg.member == "Set":
            iface, key, value = msg.body
            assert msg.path == PATH and iface == bt.ADAPTER
            assert key in (
                "PairableTimeout",
                "Pairable",
                "DiscoverableTimeout",
                "Discoverable",
            )
            adapter[key] = value.value
            self.host.changes.append((key, value.value))
            if self.host.fail == (key, value.value):
                raise OSError("Lost reply")
            result = []
        else:
            assert msg.interface == bt.MANAGER
            assert msg.member in {
                "RegisterAgent",
                "UnregisterAgent",
                "RequestDefaultAgent",
            }
            self.host.changes.append(msg.member)
            result = []
        return SimpleNamespace(message_type=MessageType.METHOD_RETURN, body=result)


class PairingTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.host = SimulatedBlueZ()
        self.original = self.host.adapter.copy()
        self.enterContext(patch.object(bt, "MessageBus", self.host.connect))
        self.pair = bt.Pairing()
        self.addAsyncCleanup(self.pair.stop)
        await self.pair.start()

    async def window(self):
        await self.pair.open()
        self.agent = self.host.buses[-1].agent
        # dbus-fast dispatches the underlying coroutine, not its decorator.
        self.ask = inspect.unwrap(type(self.agent).RequestConfirmation)

    async def prompt(self):
        task = asyncio.create_task(self.ask(self.agent, PHONE, 523))
        await asyncio.sleep(0)
        return task, self.pair.status()["prompt"]

    async def test_off_and_read_only_probe(self):
        self.assertFalse(self.host.changes)
        self.assertTrue(self.host.buses[0].closed)
        self.assertEqual(
            self.pair.status(),
            dict(alias="House Audio", remaining=0, prompt=None, error=""),
        )
        await self.pair.stop()
        with self.assertRaises(RuntimeError):
            await self.pair.open()
        self.assertFalse(self.host.changes)

    async def test_limited_window_restores_flags_and_releases_agent(self):
        await self.window()
        self.assertEqual(self.pair.status()["remaining"], 120)
        self.assertIn("RequestDefaultAgent", self.host.changes)
        self.assertEqual(
            self.host.adapter,
            dict(
                self.original,
                PairableTimeout=120,
                DiscoverableTimeout=120,
                Pairable=True,
                Discoverable=True,
            ),
        )
        with self.assertRaises(RuntimeError):
            await self.pair.open()
        await self.pair.close()
        self.assertEqual(self.host.changes[-1], "UnregisterAgent")
        self.assertEqual(self.host.adapter, self.original)
        self.assertTrue(all(bus.closed for bus in self.host.buses))

    async def test_existing_pairable_preserved_and_competing_timeout_untouched(self):
        self.host.adapter["Pairable"] = True
        await self.window()
        self.host.adapter["DiscoverableTimeout"] = 70
        await self.pair.close()
        self.assertEqual(
            self.host.adapter,
            dict(self.original, Pairable=True, DiscoverableTimeout=70),
        )
        self.assertNotIn(("Pairable", True), self.host.changes)
        self.assertNotIn(("PairableTimeout", 120), self.host.changes)

    async def test_busy_or_ambiguous_adapter_refused(self):
        self.host.adapter["Discoverable"] = True
        with self.assertRaisesRegex(RuntimeError, "already discoverable"):
            await self.pair.open()
        self.host.adapter["Discoverable"] = False
        self.host.extra = True
        with self.assertRaisesRegex(RuntimeError, "one powered"):
            await self.pair.open()
        self.assertFalse(self.host.changes)

    async def test_partial_open_restores_on_lost_reply(self):
        self.host.fail = ("Discoverable", True)
        with self.assertRaises(RuntimeError):
            await self.pair.open()
        self.assertEqual(self.host.adapter, self.original)
        self.assertTrue(self.host.buses[-1].closed)

    async def test_numeric_confirmation_required_single_approval(self):
        await self.window()
        task, prompt = await self.prompt()
        self.assertEqual((prompt["name"], prompt["code"]), ("Tablet", "000523"))
        self.assertFalse(task.done())
        with self.assertRaises(RuntimeError):
            await self.pair.confirm(True, "stale")
        with self.assertRaises(RuntimeError):
            await self.pair.confirm("true", prompt["token"])
        self.assertFalse(task.done())
        with self.assertRaises(DBusError):
            await self.ask(self.agent, PHONE, 321)
        await self.pair.confirm(True, prompt["token"])
        await task
        with self.assertRaises(RuntimeError):
            await self.pair.confirm(True, prompt["token"])
        self.assertIsNone(self.pair.status()["prompt"])
        self.assertLessEqual(self.pair.status()["remaining"], 12)
        self.agent.AuthorizeService(PHONE, AUDIO)
        with self.assertRaises(DBusError):
            await self.ask(self.agent, PHONE, 555)

    async def test_denied_or_canceled_request_cannot_be_reused(self):
        await self.window()
        task, prompt = await self.prompt()
        await self.pair.confirm(False, prompt["token"])
        with self.assertRaises(DBusError):
            await task
        task, next_prompt = await self.prompt()
        self.assertNotEqual(prompt["token"], next_prompt["token"])
        self.agent.Cancel()
        with self.assertRaises(DBusError):
            await task
        self.assertIsNone(self.pair.status()["prompt"])
        task, _ = await self.prompt()
        await self.pair.stop()
        with self.assertRaises(DBusError):
            await task
        self.assertEqual(self.host.adapter, self.original)

    async def test_audio_only_no_legacy_or_unconfirmed_devices(self):
        await self.window()
        self.agent.AuthorizeService(OLD, AUDIO)
        for method, args in [
            (
                self.agent.AuthorizeService,
                (OLD, "0000111e-0000-1000-8000-00805f9b34fb"),
            ),
            (self.agent.AuthorizeService, (PHONE, AUDIO)),
            (self.agent.RequestPinCode, (PHONE,)),
            (self.agent.RequestAuthorization, (PHONE,)),
            (self.agent.RequestPasskey, (PHONE,)),
        ]:
            with self.assertRaises(DBusError):
                method(*args)
        with self.assertRaises(DBusError):
            await self.ask(self.agent, PHONE.replace("hci0", "hci1"), 123)

    async def test_non_audio_and_wrong_sender_refused(self):
        self.host.metadata = dict(ServicesResolved=True, UUIDs=["other"])
        await self.window()
        with self.assertRaises(DBusError):
            await self.ask(self.agent, PHONE, 345)
        self.assertIn("media output", self.pair.status()["error"])
        self.assertIsNone(self.pair.status()["prompt"])
        request = bt.Message(path=bt.AGENT, member="Cancel", sender=":1.7", serial=7)
        self.assertEqual(
            self.agent.bus.handler(request).message_type, MessageType.ERROR
        )
        request = bt.Message(path=bt.AGENT, member="Cancel", sender=":1.2", serial=8)
        self.assertFalse(self.agent.bus.handler(request))

    async def test_expiry_and_timer_from_old_window(self):
        await self.window()
        old = self.agent
        old._arm(0.01)
        await asyncio.sleep(0.05)
        self.assertEqual(self.host.adapter, self.original)
        self.assertEqual(self.pair.status()["remaining"], 0)
        await self.window()
        self.pair._expire(old)
        await asyncio.sleep(0)
        self.assertGreater(self.pair.status()["remaining"], 0)
