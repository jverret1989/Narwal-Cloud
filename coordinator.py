"""Cloud polling isolated from the existing Narwal integration."""
from __future__ import annotations

from datetime import datetime, timedelta
import logging

from homeassistant.helpers.aiohttp_client import async_get_clientsession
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
        return data
