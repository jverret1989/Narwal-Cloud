from homeassistant.components.number import NumberEntity, NumberMode
from .settings_entity import SettingMixin, discover_settings

async def async_setup_entry(hass, entry, async_add_entities):
    discover_settings(entry,async_add_entities,int,RobotSettingNumber)

class RobotSettingNumber(SettingMixin, NumberEntity):
    _attr_native_min_value=0
    _attr_native_max_value=100
    _attr_native_step=1
    _attr_native_unit_of_measurement='%'
    _attr_mode=NumberMode.SLIDER
    @property
    def native_value(self): return self.reported_value
    async def async_set_native_value(self,value):
        if not 0<=value<=100 or int(value)!=value: raise ValueError('Expected whole percent')
        await self.live.async_set_setting(self.key,int(value))
