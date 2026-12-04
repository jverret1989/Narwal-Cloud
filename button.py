"""Opt-in physical station commands; never send automatically."""
from homeassistant.components.button import ButtonEntity
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN

SPECS = (
    ('wash_mop', 'Wash mop', 'mdi:waves'),
    ('dry_mop', 'Dry mop', 'mdi:weather-windy'),
    ('wash_and_dry_mop', 'Wash and dry mop', 'mdi:water-sync'),
    ('empty_dustbin', 'Empty dustbin', 'mdi:delete-outline'),
)

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    if coordinator.live and coordinator.live.station_controls_enabled:
        async_add_entities([StationButton(coordinator, *spec) for spec in SPECS])

class StationButton(ButtonEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, coordinator, command, name, icon):
        self.live = coordinator.live
        self.command = command
        identifier = f'{coordinator.client.region}:{coordinator.device_id}'
        self._attr_unique_id = f'{identifier}:station:{command}'
        self._attr_name = name
        self._attr_icon = icon
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN,identifier)})

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.live.add_listener(self.async_write_ha_state))

    @property
    def available(self):
        topic = self.live.enabled_commands.get(self.command)
        return bool(self.live.ready and topic and topic + '/response' in self.live.control_subscriptions)

    async def async_press(self):
        await self.live.async_control(self.command)
