"""Optional read-only live status entities with stable unique identifiers."""
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.const import EntityCategory, PERCENTAGE, UnitOfTime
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
    ('mqtt_connection','MQTT connection','mdi:cloud-check-outline',None,None,True),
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
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN,identifier)},manufacturer='Narwal',name=f'{coordinator.device_name} Maintenance',model='Cloud maintenance sensors',sw_version=VERSION)

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.live.add_listener(self.async_write_ha_state))

    @property
    def native_value(self):
        values = self.live.values()
        return values.get('station_bag_status' if self.key == 'station_bag_code' else self.key)

    @property
    def extra_state_attributes(self):
        if self.key != 'station_bag_code':
            return None
        code = self.live.values().get('station_bag_code')
        return {'raw_code': code, 'interpretation': 'Narwal protocol label; physical bag detection not verified on Flow 2'} if code is not None else None

    @property
    def available(self):
        return self.key == 'mqtt_connection' or self.native_value is not None
