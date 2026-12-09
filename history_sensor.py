"""Persisted observed-session summaries, not Narwal cloud history."""
from datetime import datetime
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass
from homeassistant.const import UnitOfArea, UnitOfTime
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN

SPECS=(('observed_sessions','Observed cleaning sessions',None,None),
       ('observed_area','Observed cleaning area',SensorDeviceClass.AREA,UnitOfArea.SQUARE_METERS),
       ('observed_duration','Observed cleaning duration',SensorDeviceClass.DURATION,UnitOfTime.SECONDS),
       ('last_session','Last observed cleaning end',SensorDeviceClass.TIMESTAMP,None))

class HistorySensor(SensorEntity):
    _attr_has_entity_name=True
    _attr_should_poll=False
    _unrecorded_attributes=frozenset({'chart_sessions','native_records','native_daily','native_totals','native_records_at','native_stats_at','native_records_error','native_stats_error','observed_maps','room_pass_history'})
    def __init__(self,c,key,name,device_class,unit):
        self.live=c.live
        self.key=key
        ident=f'{c.client.region}:{c.device_id}'
        self._attr_unique_id=f'{ident}:history:{key}'
        self._attr_name=name
        self._attr_device_class=device_class
        self._attr_native_unit_of_measurement=unit
        self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,ident)})
        if device_class==SensorDeviceClass.DURATION:
            self._attr_suggested_unit_of_measurement=UnitOfTime.MINUTES
            self._attr_suggested_display_precision=1
    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.live.add_listener(self.async_write_ha_state))
    @property
    def native_value(self):
        value=self.live.history.values()[self.key]
        return datetime.fromisoformat(value) if self.key=='last_session' and value else value
    @property
    def extra_state_attributes(self):
        records=self.live.history.records
        attrs={'source':'Locally observed sessions; no historical import','retention':100,
               'partial_sessions':sum(bool(r['partial']) for r in records),
               'sessions_with_area':sum(r['area_m2'] is not None for r in records),
               'sessions_with_duration':sum(r['elapsed_seconds'] is not None for r in records)}
        if self.key=='observed_sessions':
            attrs['recent_sessions']=[{k:v for k,v in r.items() if k!='map_archive'} for r in records[-10:]]
            attrs['observed_maps']=[{'ended_at':r['ended_at'],'partial':bool(r.get('partial')), 'map':r['map_archive']} for r in records if 'map_archive' in r] if self.live.map_cache else []
            attrs['observed_maps_enabled']=self.live.map_cache
            # Compact transport preserves all retained records for calendar charts.
            attrs['chart_sessions']=[[r.get('ended_at'),r.get('started_at'),r.get('area_m2'),r.get('elapsed_seconds'),bool(r.get('partial'))] for r in records]
            attrs['chart_schema']=1
            attrs['room_pass_history']=self.live.automation_evidence.current_rooms()
            if self.live.native_history:attrs.update(self.live.native_history.attributes())
        return attrs
