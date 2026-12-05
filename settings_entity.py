"""Native settings entities discovered only after the device reports valid values."""
from homeassistant.const import EntityCategory
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN
from .settings_protocol import SPECS

class SettingMixin:
    _attr_has_entity_name=True
    _attr_should_poll=False
    _attr_entity_category=EntityCategory.CONFIG
    def __init__(self, coordinator, key):
        self.live=coordinator.live
        self.key=key
        _,_,name,group,icon,kind=SPECS[key]
        identifier=f'{coordinator.client.region}:{coordinator.device_id}'
        self._attr_unique_id=f'{identifier}:setting:{key}'
        self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,identifier)})
        self._attr_name=name
        self._attr_icon=icon
        self.group=group
        if isinstance(kind,dict): self._attr_options=list(kind.values())
    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.live.add_listener(self.async_write_ha_state))
    @property
    def available(self):
        return self.live.settings_available(self.key)
    @property
    def extra_state_attributes(self):
        return {'narwal_setting':self.key,'settings_group':self.group,'last_config_update':self.live.settings_updated,'write_ready':self.live.settings_write_ready(self.key)}
    @property
    def reported_value(self):
        return self.live.settings_values.get(self.key)

def discover_settings(entry, add, kind, factory):
    c=entry.runtime_data
    if not c.live or not c.live.settings_enabled: return
    known=set()
    def discover():
        keys=[key for key in SPECS if key in c.live.settings_seen and key not in known and (isinstance(SPECS[key][-1],dict) if kind=='select' else SPECS[key][-1] is kind) and c.live.setting_supported(key)]
        if keys:
            known.update(keys)
            add([factory(c,key) for key in keys])
    discover()
    entry.async_on_unload(c.live.add_listener(discover))
