"""Timed maintenance due indicators (based on usage, not physical bag fullness)."""
from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from .entity import MaintenanceEntity, add_dynamic_entities


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    add_dynamic_entities(entry, coordinator, async_add_entities, lambda item: [MaintenanceDue(coordinator, item)])


class MaintenanceDue(MaintenanceEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator, item):
        super().__init__(coordinator, item, "due", "scheduled maintenance due")

    @property
    def is_on(self):
        return self.item.overdue if self.item is not None else None
