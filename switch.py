from homeassistant.components.switch import SwitchEntity
from .settings_entity import SettingMixin, discover_settings

async def async_setup_entry(hass, entry, async_add_entities):
    discover_settings(entry,async_add_entities,bool,RobotSettingSwitch)

class RobotSettingSwitch(SettingMixin, SwitchEntity):
    @property
    def is_on(self): return self.reported_value
    async def async_turn_on(self, **kwargs): await self.live.async_set_setting(self.key,True)
    async def async_turn_off(self, **kwargs): await self.live.async_set_setting(self.key,False)
