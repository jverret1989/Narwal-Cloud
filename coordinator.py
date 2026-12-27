"""Cloud polling isolated from the existing Narwal integration."""
from __future__ import annotations

from datetime import datetime, timedelta
from dataclasses import replace
import logging

from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .cloud import CloudClient, CloudError
from .reliability import maintenance_retry_minutes
from .const import DEFAULT_REFRESH_MINUTES, DOMAIN, OPTION_REFRESH_MINUTES


class MaintenanceCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        refresh_minutes = int(entry.options.get(OPTION_REFRESH_MINUTES, DEFAULT_REFRESH_MINUTES))
        super().__init__(
            hass,
            logging.getLogger(__name__),
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(minutes=refresh_minutes),
        )
        data = entry.data
        self.client = CloudClient(
            async_get_clientsession(hass),
            **{k: data[k] for k in ("email", "password", "region", "login_host")},
        )
        self.device_id = data["device_id"]
        self.product_id = data["product_id"]
        self.device_name = data["device_name"]
        self.refresh_minutes = refresh_minutes
        self.last_success_at: datetime | None = None
        self.last_error: str | None = None
        self.consecutive_failures = 0
        self.failed_updates = 0
        self.filter_store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.filter")
        self.filter_offsets = {}
        self.probe_store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.filter_probe")
        self.filter_probe = {}

    async def _async_setup(self):
        self.filter_offsets = await self.filter_store.async_load() or {}
        self.filter_probe = await self.probe_store.async_load() or {}

    def maintenance_item(self, code):
        item = (self.data or {}).get(code)
        if not item or not item.local_reminder:
            return item
        baseline = self.filter_offsets.get(code, 0)
        return replace(item, used=item.used - baseline) if 0 < baseline <= item.used else item

    async def async_reset_reminder(self, code):
        """Restart only the HA reminder. Never send an unverified MQTT target."""
        async with self.live.control_lock:
            previous = (self.data or {}).get(code)
            last_success = self.last_success_at
            await self.async_refresh()
            item = self.maintenance_item(code)
            if not (self.live.resets_enabled and self.last_update_success and item and previous
                    and self.last_success_at != last_success and item.local_reminder and item.used > 0):
                raise HomeAssistantError("No fresh maintenance usage to adjust.")
            if item.sensor_reminder and (previous.used != self.data[code].used or previous.total != item.total):
                raise HomeAssistantError("Narwal updated Sensors. Check the new reading before adjusting it.")
            offsets = {**self.filter_offsets, code: self.data[code].used}
            await self.filter_store.async_save(offsets)
            self.filter_offsets = offsets
            self.async_update_listeners()

    async def async_use_cloud_sensors(self, code):
        """Undo a local Sensors adjustment without changing any Narwal counters."""
        async with self.live.control_lock:
            item = (self.data or {}).get(code)
            if not (item and item.sensor_reminder and code in self.filter_offsets):
                return
            offsets = dict(self.filter_offsets)
            del offsets[code]
            await self.filter_store.async_save(offsets)
            self.filter_offsets = offsets
            self.async_update_listeners()

    async def _async_update_data(self):
        try:
            data = await self.client.consumables(self.device_id, self.product_id)
        except CloudError as err:
            self.last_error = str(err)
            self.consecutive_failures += 1
            self.failed_updates += 1
            minutes = maintenance_retry_minutes(self.refresh_minutes, self.consecutive_failures)
            self.update_interval = timedelta(minutes=max(minutes, 5) if err.code == 429 else minutes)
            raise UpdateFailed(str(err)) from None
        self.last_error = None
        self.consecutive_failures = 0
        self.update_interval = timedelta(minutes=self.refresh_minutes)
        self.last_success_at = dt_util.utcnow()
        await self.async_reconcile_reminders(data)
        return data

    async def async_reconcile_reminders(self, data):
        """Apply the same local reminder rules to polls and reset readbacks."""
        # A reset can be followed by more cleaning before the next poll.
        # A drop still invalidates the old baseline even if usage exceeds it.
        offsets = {}
        for code, baseline in self.filter_offsets.items():
            current = data.get(code)
            previous = (self.data or {}).get(code)
            if current is None:
                offsets[code] = baseline
            elif current.used >= baseline and not (
                current.local_reminder and previous and
                (current.used < previous.used or current.total != previous.total)
            ):
                offsets[code] = baseline
        if offsets != self.filter_offsets:
            await self.filter_store.async_save(offsets)
            self.filter_offsets = offsets
