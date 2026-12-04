"""Native vacuum entity; opt-in, experimental, no automatic cleaning."""
from homeassistant.components.vacuum import StateVacuumEntity, VacuumActivity, VacuumEntityFeature
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN
from .control_protocol import activity_name


async def async_setup_entry(hass, entry, async_add_entities):
    if entry.runtime_data.live and entry.runtime_data.live.controls_enabled:
        async_add_entities([NarwalCloudVacuum(entry.runtime_data)])


class NarwalCloudVacuum(StateVacuumEntity):
    _attr_has_entity_name = True
    _attr_name = 'Cloud vacuum'
    _attr_should_poll = False
    _attr_supported_features = (VacuumEntityFeature.STATE | VacuumEntityFeature.START |
                                VacuumEntityFeature.PAUSE | VacuumEntityFeature.STOP |
                                VacuumEntityFeature.RETURN_HOME | VacuumEntityFeature.LOCATE)

    def __init__(self, coordinator):
        self.live = coordinator.live
        identifier = f'{coordinator.client.region}:{coordinator.device_id}'
        self._attr_unique_id = f'{identifier}:cloud_vacuum'
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN,identifier)})

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.live.add_listener(self.async_write_ha_state))

    @property
    def available(self):
        return self.live.base_is_fresh() and self.activity is not None

    @property
    def activity(self):
        if 'activity' not in self.live.values():
            return None
        value = activity_name(self.live.base)
        return VacuumActivity(value) if value else None

    @property
    def extra_state_attributes(self):
        v = self.live.values()
        return {'robot_activity':v.get('activity'), 'battery_percentage':v.get('battery_percentage'),
                'suction_level':v.get('fan_level'), 'mop_humidity':v.get('mop_humidity'),
                'start_behavior':'Resume paused cleaning only'}

    async def async_start(self):
        await self.live.async_control('resume')

    async def async_pause(self):
        await self.live.async_control('pause')

    async def async_stop(self, **kwargs):
        await self.live.async_control('stop')

    async def async_return_to_base(self, **kwargs):
        await self.live.async_control('dock')

    async def async_locate(self, **kwargs):
        await self.live.async_control('locate')
