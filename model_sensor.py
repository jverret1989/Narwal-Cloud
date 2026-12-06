"""Product identity and coverage, including robots without timed counters."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN, VERSION

class ModelSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_name = 'Product ID'
    _attr_icon = 'mdi:robot-vacuum'
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator):
        super().__init__(coordinator)
        identifier = f'{coordinator.client.region}:{coordinator.device_id}'
        self._attr_unique_id = f'{identifier}:product_id'
        self._attr_native_value = coordinator.product_id
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, identifier)}, manufacturer='Narwal',
            name=f'{coordinator.device_name} Maintenance', model=coordinator.product_id, sw_version=VERSION)

    @property
    def extra_state_attributes(self):
        return {'timed_consumable_count': len(self.coordinator.data or {}),
                'maintenance_data_available': self.coordinator.last_update_success,
                'source': 'Narwal device discovery'}
