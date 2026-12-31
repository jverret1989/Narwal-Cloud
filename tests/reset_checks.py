"""Offline regression checks. Run with python -I tests/reset_checks.py."""
import asyncio
from dataclasses import replace
from datetime import datetime
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, call, patch


class HAError(Exception):
    pass


def stub(name, **attrs):
    mod = ModuleType(name)
    vars(mod).update(attrs)
    sys.modules[name] = mod


# Standalone harness: no HA account, network, broker, or device needed.
stub("integration", __path__=[str(Path(__file__).resolve().parents[1])])
stub("homeassistant")
stub("homeassistant.helpers")
stub("homeassistant.helpers.storage", Store=Mock)
stub("homeassistant.helpers.aiohttp_client", async_get_clientsession=Mock)
stub("homeassistant.helpers.device_registry", DeviceInfo=dict)
stub("homeassistant.helpers.update_coordinator", DataUpdateCoordinator=object, UpdateFailed=HAError)
stub("homeassistant.exceptions", HomeAssistantError=HAError, ServiceValidationError=HAError)
stub("homeassistant.util", dt=datetime)
stub("homeassistant.components.sensor", SensorEntity=object, SensorDeviceClass=Mock(), SensorStateClass=Mock())
stub("homeassistant.const", EntityCategory=Mock(), PERCENTAGE="%", UnitOfTime=Mock(), UnitOfArea=Mock())
stub("paho")
stub("paho.mqtt")
stub("paho.mqtt.client")
stub("paho.mqtt.packettypes", PacketTypes=Mock())
stub("paho.mqtt.properties", Properties=Mock)
stub("paho.mqtt.subscribeoptions", SubscribeOptions=Mock)
stub("PIL", Image=Mock(), ImageDraw=Mock(), ImageFont=Mock())
stub("aiohttp")

from integration.advanced_protocol import RESET_TOPIC, reset_payload
from integration.cloud import CloudError, Consumable
from integration.coordinator import MaintenanceCoordinator
from integration.live import LiveStatus
from integration.live_sensor import LiveSensor, SPECS


def inventory(used=500, other=250, name="Side Brush"):
    return {"part": Consumable("part", name, used, 1000, True),
            "other": Consumable("other", "Station Bag", other, 1000, True)}


class ResetChecks(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.live = live = object.__new__(LiveStatus)
        live.coordinator = c = object.__new__(MaintenanceCoordinator)
        c.live = live
        c.device_id = c.product_id = c.device_name = "example"
        c.client = SimpleNamespace(region="us", consumables=AsyncMock())
        c.filter_offsets = {}
        c.data = inventory()
        c.async_set_updated_data = Mock()
        live._actions_in_flight = set()
        live.control_lock = asyncio.Lock()
        live.resets_enabled = True
        live.notify = Mock()
        live._fresh_idle = AsyncMock()
        live._exchange = AsyncMock()
        live.reset_diagnostics = {"status": "No attempt"}
        self.sensor = LiveSensor(c, *next(s for s in SPECS if s[0] == "consumable_reset_diagnostics"))
        self.read = c.client.consumables
        self.sleep = AsyncMock()
        self.enterContext(patch("integration.live.asyncio", SimpleNamespace(
            sleep=self.sleep, CancelledError=asyncio.CancelledError)))

    def test_z_parts(self):
        from integration.advanced_protocol import reset_item
        from integration.cleaning_profile import FREO_Z_ULTRA_PRODUCT_ID
        from integration.cloud import parse_consumables, care_parts
        rows = [dict(name=name,consumablesCode=str(i),usageDuration=30,totalDuration=100,
                     progressBarSwitch=i<5,resetBtnSwitch=True)
                for i,name in enumerate(["Zero-tangling floating brush","Base station disinfection dust bag",
                    "Silver Ion Mop","Replaceable insert bin","Dust Bin Filter","Cleaning Tray","Caster","Other"])]
        parts = parse_consumables(rows,FREO_Z_ULTRA_PRODUCT_ID)
        self.assertEqual([reset_item(item) for item in parts.values()],[None,20,None,None,None])
        self.assertEqual([reset_item(item) for item in parse_consumables(rows).values()],[None,None,None,None,1])
        self.assertIsNone(reset_item(replace(parts["0"],reset_supported=False)))
        self.assertIsNone(reset_item(replace(parts["0"], name="Roller Brush")))
        self.assertEqual(reset_item(replace(parts["0"], name="Roller Brush", product_id="other")), 5)
        self.assertEqual([row["name"] for row in care_parts(rows,parts)],["Cleaning Tray","Caster"])

    async def test_four_packed_targets(self):
        for name, code in [("Dust Bin Filter", 1), ("Side Brush", 3),
                           ("Roller Brush", 5), ("Station Bag", 20)]:
            with self.subTest(name=name):
                before = {"part": inventory(name=name)["part"]}
                after = {"part": replace(before["part"], used=0)}
                self.read.side_effect = [before, after, after]
                self.live._exchange.reset_mock()
                await self.live.async_reset("part", code)
                self.live._exchange.assert_awaited_once_with(RESET_TOPIC, bytes([10, 3, 18, 1, code]))
                self.assertEqual(self.sensor.native_value, "Cloud reset verified")
                self.assertEqual(self.sensor.extra_state_attributes["after"]["part"]["used_seconds"], 0)
        for bad in (True, 4, 0, 99):
            with self.assertRaises(ValueError):
                reset_payload(bad)

    async def test_timeout_delayed_zero_and_transient_failure(self):
        self.live._exchange.side_effect = HAError("timeout")
        self.read.side_effect = [inventory(), inventory(), CloudError("read", 503), inventory(0)]
        await self.live.async_reset("part", 3)
        self.assertEqual(self.sleep.await_args_list, [call(3), call(7), call(20)])
        self.assertEqual(self.live._exchange.await_count, 1)
        self.assertEqual(self.sensor.native_value, "Cloud reset verified")
        self.assertEqual(self.sensor.extra_state_attributes["reply"], "unconfirmed")
        self.assertEqual(self.sensor.extra_state_attributes["checks"][1]["result"], "read_failed")

    async def test_unverified(self):
        missing = inventory(0)
        del missing["other"]
        for result in [inventory(), inventory(499), missing, {}, CloudError("read", 502),
                       CloudError("read", 429)]:
            with self.subTest(result=result):
                self.read.side_effect = [inventory(), result, result, result]
                self.live._exchange.reset_mock()
                with self.assertRaises(HAError):
                    await self.live.async_reset("part", 3)
                self.assertEqual(self.live._exchange.await_count, 1)
                self.assertEqual(self.sensor.native_value, "Unconfirmed")
                expected = 1 if getattr(result, "code", None) == 429 else 3
                self.assertEqual(len(self.sensor.extra_state_attributes["checks"]), expected)

    async def test_collateral_change_stays_flagged(self):
        for reading in [inventory(0, 0), inventory(0, 251), inventory(0, name="Roller Brush")]:
            self.read.side_effect = [inventory(), reading, inventory(0)]
            with self.assertRaises(HAError):
                await self.live.async_reset("part", 3)
            self.assertEqual(self.sensor.native_value, "Unexpected changes")
            self.assertTrue(self.sensor.extra_state_attributes["checks"][0]["changed_codes"])

    async def test_guards(self):
        self.assertEqual(self.sensor.native_value, "No attempt")
        duplicate = inventory()
        duplicate["other"] = replace(duplicate["other"], name="Side Brush")
        for before in [duplicate, inventory(0), {}, inventory(name="Roller Brush"), CloudError("read", 503)]:
            self.read.side_effect = [before]
            with self.assertRaises(HAError):
                await self.live.async_reset("part", 3)
        self.live.resets_enabled = False
        with self.assertRaises(HAError):
            await self.live.async_reset("part", 3)
        self.live._exchange.assert_not_awaited()

    async def test_interrupted_check(self):
        self.read.side_effect = [inventory()]
        self.sleep.side_effect = asyncio.CancelledError
        with self.assertRaises(asyncio.CancelledError):
            await self.live.async_reset("part", 3)
        self.assertEqual(self.live._exchange.await_count, 1)
        self.assertEqual(self.sensor.native_value, "Interrupted")
        self.assertFalse(self.live._actions_in_flight)

    async def test_changed_lifespan_and_ambiguous_readback(self):
        for change in ({"total": 2000}, {"name": "Side Brush"}):
            current = inventory(0)
            key = "other" if "name" in change else "part"
            current[key] = replace(current[key], **change)
            self.read.side_effect = [inventory(), current, current, current]
            with self.assertRaises(HAError):
                await self.live.async_reset("part", 3)
            self.assertEqual(self.sensor.native_value, "Unexpected changes")

    async def test_timeout_without_zero(self):
        self.live._exchange.side_effect = TimeoutError
        self.read.side_effect = [inventory()] * 4
        with self.assertRaises(HAError):
            await self.live.async_reset("part", 3)
        self.assertEqual(self.live._exchange.await_count, 1)
        self.assertEqual(self.read.await_count, 4)
        self.assertEqual(self.sensor.native_value, "Unconfirmed")

    async def test_no_overlapping_replacements(self):
        async def during_wait(delay):
            self.assertFalse(self.live.control_lock.locked())
            with self.assertRaisesRegex(HAError, "already in progress"):
                await self.live.async_reset("other", 20)
        self.sleep.side_effect = during_wait
        self.read.side_effect = [inventory(), inventory(0), inventory(0)]
        await self.live.async_reset("part", 3)
        self.assertEqual(self.live._exchange.await_count, 1)

    async def test_local_offsets(self):
        c = self.live.coordinator
        c.filter_store = AsyncMock()
        for name in ("Base Station Replaceable Cleaning Filter", "Sensors"):
            old = Consumable("part", name, 5000, 54000, True, cloud_item_type=1)
            c.data = {"part": old}
            for used in [0, 999, 1000, 2000, 5000, 5500, 6000, None]:
                c.filter_offsets = {"part": 1000}
                current = replace(old, used=used, total=72000 if used == 6000 else old.total)
                await c.async_reconcile_reminders({} if used is None else {"part": current})
                self.assertEqual(bool(c.filter_offsets), used in (None, 5000, 5500))


if __name__ == "__main__":
    unittest.main()
