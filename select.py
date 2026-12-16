"""Optional live cleaning preference selectors; no optimistic state changes."""
from homeassistant.components.select import SelectEntity
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN
from .control_protocol import PREFERENCE_OPTIONS

SPECS = (
    ('set_fan_level', 'fan_level', 'Suction preference', 'mdi:fan'),
    ('set_mop_humidity', 'mop_humidity', 'Mop humidity preference', 'mdi:water-percent'),
)


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    discover_settings(entry,async_add_entities,'select',RobotSettingSelect)
    if coordinator.live and coordinator.live.preferences_enabled and coordinator.live.profile.cleaning()['configured_cleaning']:
        from homeassistant.helpers import entity_registry as er
        registry = er.async_get(hass)
        prefix = f'{coordinator.client.region}:{coordinator.device_id}:preference:'
        known = set()
        def discover_preferences():
            new = []
            for spec in SPECS:
                command, key = spec[:2]
                if command in known:
                    continue
                if not (registry.async_get_entity_id('select', DOMAIN, prefix + command)
                        or coordinator.live.profile.sensor_observed(key, coordinator.live.capability_flags)):
                    continue
                known.add(command)
                new.append(CleaningPreference(coordinator, *spec))
            if new:
                async_add_entities(new)
        discover_preferences()
        entry.async_on_unload(coordinator.live.add_listener(discover_preferences))


class CleaningPreference(SelectEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, coordinator, command, state_key, name, icon):
        self.live = coordinator.live
        self.command = command
        self.state_key = state_key
        identifier = f'{coordinator.client.region}:{coordinator.device_id}'
        self._attr_unique_id = f'{identifier}:preference:{command}'
        self._attr_name = name
        self._attr_icon = icon
        self._attr_options = list(PREFERENCE_OPTIONS[command])
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, identifier)})

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.live.add_listener(self.async_write_ha_state))

    @property
    def current_option(self):
        value = self.live.values().get(self.state_key)
        return value if value in self.options else None

    @property
    def available(self):
        return self.live.preference_available(self.command) and self.current_option is not None

    async def async_select_option(self, option):
        await self.live.async_control(self.command, option)

from .settings_entity import SettingMixin, discover_settings

class RobotSettingSelect(SettingMixin, SelectEntity):
    @property
    def current_option(self): return self.reported_value
    async def async_select_option(self,option): await self.live.async_set_setting(self.key,option)
