"""Narwal - Cloud integration."""
from __future__ import annotations

from homeassistant.const import Platform

from .coordinator import MaintenanceCoordinator
from .const import OPTION_LIVE_STATUS, OPTION_VACUUM_CONTROLS, OPTION_STATION_CONTROLS, OPTION_CLEANING_PREFERENCES, OPTION_RESET, OPTION_MAP, OPTION_HISTORY, OPTION_SETTINGS, OPTION_PLANS

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]


def platforms(entry):
    result = list(PLATFORMS)
    if entry.options.get(OPTION_LIVE_STATUS, False):
        result.append(Platform.EVENT)
        if entry.options.get(OPTION_VACUUM_CONTROLS, False):
            result.append(Platform.VACUUM)
        if any(entry.options.get(k, False) for k in (OPTION_STATION_CONTROLS, OPTION_RESET, OPTION_MAP, OPTION_SETTINGS, OPTION_PLANS)):
            result.append(Platform.BUTTON)
        if entry.options.get(OPTION_MAP, False):
            result.append(Platform.IMAGE)
        if entry.options.get(OPTION_SETTINGS, False):
            result.extend([Platform.SWITCH, Platform.NUMBER])
        if entry.options.get(OPTION_CLEANING_PREFERENCES, False) or entry.options.get(OPTION_SETTINGS, False):
            result.append(Platform.SELECT)
    return result


async def async_setup(hass, config):
    from .frontend import async_register_card
    import logging
    try:
        await async_register_card(hass)
    except (RuntimeError, OSError, AttributeError, ValueError):
        logging.getLogger(__name__).exception("Unable to register bundled Narwal card; backend remains available")
    return True


async def async_setup_entry(hass, entry):
    coordinator = MaintenanceCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    coordinator.live = None
    if entry.options.get(OPTION_LIVE_STATUS, False):
        from .live import LiveStatus
        coordinator.live = LiveStatus(hass, entry, coordinator)
        await coordinator.live.async_load_history()
        await coordinator.live.async_load_map()
        if coordinator.live.plans:
            await coordinator.live.plans.load()
    else:
        from homeassistant.helpers.storage import Store
        from .const import DOMAIN
        await Store(hass, 1, f'{DOMAIN}.{entry.entry_id}.map').async_remove()
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    coordinator.platforms = platforms(entry)
    await hass.config_entries.async_forward_entry_setups(entry, coordinator.platforms)
    if coordinator.live:
        coordinator.live.start()
    return True


async def async_unload_entry(hass, entry):
    live = entry.runtime_data.live
    if live and live.plans:
        live.plans.stopping = True
    unloaded = await hass.config_entries.async_unload_platforms(entry, entry.runtime_data.platforms)
    if unloaded and live:
        await live.stop()
    elif live and live.plans:
        live.plans.stopping = False
        if live.plans.task and live.plans.task.done():
            live.plans.start()
    return unloaded


async def async_reload_entry(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_remove_entry(hass, entry):
    """Remove locally stored cleaning history with the config entry."""
    from homeassistant.helpers.storage import Store
    from .const import DOMAIN
    await Store(hass, 1, f'{DOMAIN}.{entry.entry_id}.history').async_remove()
    await Store(hass, 1, f'{DOMAIN}.{entry.entry_id}.native_history').async_remove()
    await Store(hass, 1, f'{DOMAIN}.{entry.entry_id}.map').async_remove()
    await Store(hass, 1, f'{DOMAIN}.{entry.entry_id}.plans').async_remove()
    await Store(hass, 1, f'{DOMAIN}.{entry.entry_id}.automation').async_remove()
    await Store(hass, 1, f'{DOMAIN}.{entry.entry_id}.filter').async_remove()
