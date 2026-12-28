"""Optional read-only live status entities with stable unique identifiers."""
from datetime import datetime
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.const import EntityCategory, PERCENTAGE, UnitOfTime, UnitOfArea
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN, VERSION

# key, human-readable label, icon, device class, unit, diagnostic
SPECS = (
    ('battery_percentage','Battery','mdi:battery',SensorDeviceClass.BATTERY,PERCENTAGE,False),
    ('activity','Robot activity','mdi:robot-vacuum',None,None,False),
    ('station_contact','Station contact','mdi:home-map-marker',None,None,False),
    ('charging_status','Charging status','mdi:battery-charging',None,None,False),
    ('clean_water_tank','Clean water tank','mdi:water',None,None,False),
    ('dirty_water_tank','Dirty water tank','mdi:water-alert',None,None,False),
    ('fan_level','Suction level','mdi:fan',None,None,False),
    ('mop_humidity','Mop humidity','mdi:water-percent',None,None,False),
    ('dust_box_state','Dust box status','mdi:delete-outline',None,None,True),
    ('station_bag_code','Station bag status','mdi:delete-variant',None,None,True),
    ('drying_elapsed','Mop drying elapsed','mdi:timer-outline',SensorDeviceClass.DURATION,UnitOfTime.SECONDS,False),
    ('drying_total','Mop drying total','mdi:timer-outline',SensorDeviceClass.DURATION,UnitOfTime.SECONDS,False),
    ('drying_remaining','Mop drying remaining','mdi:timer-sand',SensorDeviceClass.DURATION,UnitOfTime.SECONDS,False),
    ('drying_progress','Mop drying progress','mdi:percent',None,PERCENTAGE,False),
    ('station_activity','Station activity','mdi:robot-vacuum-variant',None,None,False),
    ('detergent','Detergent status','mdi:bottle-tonic-outline',None,None,False),
    ('heavy_detergent','Heavy detergent status','mdi:bottle-tonic',None,None,True),
    ('heavy_detergent_remaining','Heavy detergent remaining','mdi:bottle-tonic-outline',None,PERCENTAGE,False),
    ('reported_error_codes','Reported robot and station error codes','mdi:alert-circle-outline',None,None,True),
    ('cleaning_area','Current cleaning area','mdi:texture-box',SensorDeviceClass.AREA,UnitOfArea.SQUARE_METERS,False),
    ('cleaning_elapsed','Current cleaning elapsed','mdi:timer-outline',SensorDeviceClass.DURATION,UnitOfTime.SECONDS,False),
    ('cleaning_remaining','Current cleaning remaining','mdi:timer-sand',SensorDeviceClass.DURATION,UnitOfTime.SECONDS,False),
    ('cleaning_progress','Current cleaning progress','mdi:percent',None,PERCENTAGE,False),
    ('data_freshness','Data freshness','mdi:clock-check-outline',None,None,True),
    ('last_status_update','Last status update','mdi:clock-outline',SensorDeviceClass.TIMESTAMP,None,True),
    ('mqtt_reconnects','MQTT reconnect attempts','mdi:reload',None,None,True),
    ('mqtt_connection','MQTT connection','mdi:cloud-check-outline',None,None,True),
    ('capabilities','Detected capabilities','mdi:list-status',None,None,True),
    ('filter_probe','Station filter diagnostics','mdi:clipboard-search-outline',None,None,True),
    ('reset_observation','Reset observation','mdi:timer-outline',None,None,True),
    ('consumable_reset_diagnostics','Consumable reset diagnostics','mdi:clipboard-check-outline',None,None,True),
)

class LiveSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, coordinator, key, label, icon, device_class, unit, diagnostic):
        self.live = coordinator.live
        self.key = key
        identifier = f'{coordinator.client.region}:{coordinator.device_id}'
        self._attr_unique_id = f'{identifier}:live:{key}'
        self._attr_name = label
        self._attr_icon = icon
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = unit
        if diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        if device_class == SensorDeviceClass.DURATION:
            self._attr_suggested_unit_of_measurement = UnitOfTime.MINUTES
            self._attr_suggested_display_precision = 1
        if key == 'battery_percentage':
            self._attr_state_class = SensorStateClass.MEASUREMENT
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN,identifier)},manufacturer='Narwal',name=f'{coordinator.device_name} Maintenance',model=coordinator.product_id,sw_version=VERSION)

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.live.add_listener(self.async_write_ha_state))
        if self.key == "filter_probe":
            self.async_on_remove(self.live.coordinator.async_add_listener(self.async_write_ha_state))

    @property
    def native_value(self):
        if self.key == "consumable_reset_diagnostics":
            return self.live.reset_diagnostics["status"]
        if self.key == "reset_observation":
            return self.live.reset_observation["status"]
        if self.key == "filter_probe":
            return self.live.coordinator.filter_probe.get("status", "Not captured")
        if self.key == "capabilities":
            return self.live.capability_info()["status"]
        values = self.live.values()
        value = values.get('station_bag_status' if self.key == 'station_bag_code' else self.key)
        if self.key == 'last_status_update' and value:
            return datetime.fromisoformat(value)
        return value

    @property
    def extra_state_attributes(self):
        if self.key == "consumable_reset_diagnostics":
            return dict(self.live.reset_diagnostics)
        if self.key == "reset_observation":
            return dict(self.live.reset_observation)
        if self.key == "filter_probe":
            return {**self.live.coordinator.filter_probe,
                    "cloud_inventory": self.live.coordinator.client.inventory_for_sensor()}
        if self.key == "capabilities":
            return self.live.capability_info()
        values = self.live.values()
        if self.key in ('mqtt_connection','data_freshness','last_status_update','mqtt_reconnects'):
            return None
        attrs = {'data_freshness':values['data_freshness'], 'last_status_update':values['last_status_update']}
        if self.key in ('cleaning_area', 'cleaning_elapsed', 'cleaning_progress'):
            attrs['last_known'] = self.key in values.get('last_known_cleaning_fields', ())
            if attrs['last_known']:
                attrs['data_freshness'] = 'Last known'
        if self.key == 'station_bag_code':
            attrs.update(raw_code=values.get('station_bag_code'), interpretation='Narwal protocol label; physical bag detection not verified on Flow 2')
        elif self.key in ('fan_level','mop_humidity'):
            code=self.live.base.get(self.key+'_code') if self.native_value is not None else None
            profile=self.live.profile.cleaning(self.live.capability_flags)
            labels=dict(profile['fan' if self.key=='fan_level' else 'humidity'])
            if self.key=='fan_level': labels.update({v:f'Legacy level {v}' for v in profile['legacy_fan_codes']})
            attrs.update(raw_code=code, app_label=labels.get(code))
            if profile['name']=='Flow 2': attrs['flow_2_app_label']=labels.get(code)
        elif self.key == 'reported_error_codes' and self.native_value is not None:
            attrs['reported_codes'] = self.live.base.get('error_codes', [])
            attrs['undecoded_count'] = max(0, self.live.base.get('error_entries', 0) - len(attrs['reported_codes']))
        elif self.key == 'cleaning_progress' and self.native_value is not None:
            attrs['raw_progress'] = self.live.working.get('working_progress_raw') if self.live.base_is_fresh() and self.native_value else None
        return attrs

    @property
    def available(self):
        return self.key == 'mqtt_connection' or self.native_value is not None
