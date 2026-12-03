"""Narwal - Cloud integration."""
from __future__ import annotations

from homeassistant.const import Platform

from .coordinator import MaintenanceCoordinator
from .const import OPTION_LIVE_STATUS

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]


async def async_setup_entry(hass, entry):
    coordinator = MaintenanceCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    coordinator.live = None
    if entry.options.get(OPTION_LIVE_STATUS, False):
        from .live import LiveStatus
        coordinator.live = LiveStatus(hass, entry, coordinator)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    if coordinator.live:
        coordinator.live.start()
    return True


async def async_unload_entry(hass, entry):
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded and entry.runtime_data.live:
        await entry.runtime_data.live.stop()
    return unloaded


async def async_reload_entry(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)
