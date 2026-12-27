"""Narwal - Cloud integration."""
from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.helpers import entity_registry

from .coordinator import MaintenanceCoordinator
from .const import DOMAIN, OPTION_LIVE_STATUS, OPTION_VACUUM_CONTROLS, OPTION_CLEANING_PREFERENCES, OPTION_MAP, OPTION_SETTINGS

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]


def platforms(entry):
    result = list(PLATFORMS)
    if entry.options.get(OPTION_LIVE_STATUS, False):
        result.append(Platform.EVENT)
        if entry.options.get(OPTION_VACUUM_CONTROLS, False):
            result.append(Platform.VACUUM)
        result.append(Platform.BUTTON)  # Read-only filter captures need no command permissions.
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
    # Retire the v0.28.11 trial even if live status or resets are now disabled.
    registry = entity_registry.async_get(hass)
    trial_uid = f"{coordinator.client.region}:{coordinator.device_id}:station:wash_ribs_trial"
    trial_id = registry.async_get_entity_id("button", DOMAIN, trial_uid)
    if trial_id:
        registered = registry.async_get(trial_id)
        if registered and registered.config_entry_id == entry.entry_id:
            registry.async_remove(trial_id)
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
    await Store(hass, 1, f'{DOMAIN}.{entry.entry_id}.filter_probe').async_remove()
