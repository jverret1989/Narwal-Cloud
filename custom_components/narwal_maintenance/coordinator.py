"""Cloud polling isolated from the existing Narwal integration."""
from datetime import timedelta
import logging

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .cloud import CloudClient, CloudError
from .const import DOMAIN


class MaintenanceCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(hass, logging.getLogger(__name__), config_entry=entry, name=DOMAIN, update_interval=timedelta(hours=6))
        data = entry.data
        self.client = CloudClient(async_get_clientsession(hass), **{k: data[k] for k in ("email", "password", "region", "login_host")})
        self.device_id = data["device_id"]
        self.product_id = data["product_id"]
        self.device_name = data["device_name"]

    async def _async_update_data(self):
        try:
            return await self.client.consumables(self.device_id, self.product_id)
        except CloudError as err:
            raise UpdateFailed(str(err)) from None
