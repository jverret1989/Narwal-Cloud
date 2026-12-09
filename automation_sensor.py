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

from homeassistant.components.sensor import SensorDeviceClass
from .automation_evidence import stamp

class CloudCleaningRecordSensor(LastCleaningResultSensor):
    _attr_name='Last cloud cleaning record'
    _attr_device_class=SensorDeviceClass.TIMESTAMP

    def __init__(self,coordinator):
        super().__init__(coordinator)
        self._attr_unique_id=self._attr_unique_id.replace(':last_result',':cloud_record')

    @property
    def native_value(self):
        return stamp((self.live.automation_evidence.last_cloud or {}).get('ended_at'))

    @property
    def extra_state_attributes(self):
        return dict(self.live.automation_evidence.last_cloud or {})

class RoomPassEndSensor(LastCleaningResultSensor):
    _attr_device_class=SensorDeviceClass.TIMESTAMP
    _attr_icon='mdi:clock-check-outline'

    def __init__(self,coordinator,map_id,room_id,name):
        super().__init__(coordinator)
        self.map_id=map_id;self.room_id=room_id
        self._attr_unique_id=self._attr_unique_id.replace(':last_result',f':room_pass:{map_id}:{room_id}')
        self._attr_name=f'{name} last pass sequence ended'

    def _room(self):
        if (self.live.map_snapshot or {}).get('map_id')!=self.map_id:return {}
        return self.live.automation_evidence.current_rooms().get(str(self.room_id),{})

    @property
    def native_value(self):return stamp(self._room().get('at'))

    @property
    def extra_state_attributes(self):return {**self._room(),'map_id':self.map_id,'room_id':self.room_id,'success_verified':False}
