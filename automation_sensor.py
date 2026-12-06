"""Last observed cleaning result (not official task completion)."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN

class LastCleaningResultSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_name = 'Last observed cleaning result'
    _attr_icon = 'mdi:clipboard-check-outline'

    def __init__(self, coordinator):
        self.live = coordinator.live
        ident = f'{coordinator.client.region}:{coordinator.device_id}'
        self._attr_unique_id = f'{ident}:automation:last_result'
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN,ident)})

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.live.add_listener(self.async_write_ha_state))

    def _result(self):
        result = self.live.automation_events.last_result
        if result is None and self.live.history_enabled and self.live.history.records:
            last = self.live.history.records[-1]
            result = {'outcome':'ended_unverified','ended_at':last['ended_at'],'partial':last['partial']}
        return result or {}

    @property
    def native_value(self):
        return self._result().get('outcome')

    @property
    def extra_state_attributes(self):
        return {k:v for k,v in self._result().items() if k!='outcome'}
