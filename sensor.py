"""Remaining life, remaining hours, and used hours for timed consumables."""
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.const import PERCENTAGE, UnitOfTime
from .entity import MaintenanceEntity, add_dynamic_entities
from .part_icons import part_icon


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    if coordinator.live is not None:
        from .live_sensor import LiveSensor, SPECS
        async_add_entities([LiveSensor(coordinator, *spec) for spec in SPECS])
        from .automation_sensor import LastCleaningResultSensor
        async_add_entities([LastCleaningResultSensor(coordinator)])
        if coordinator.live.history_enabled:
            from .history_sensor import HistorySensor, SPECS as HISTORY_SPECS
            async_add_entities([HistorySensor(coordinator, *spec) for spec in HISTORY_SPECS])
    add_dynamic_entities(entry, coordinator, async_add_entities, lambda item: [MaintenanceSensor(coordinator, item, metric, label) for metric, label in (("remaining_percent", "remaining life"), ("remaining_hours", "remaining hours"), ("used_hours", "used hours"))])


class MaintenanceSensor(MaintenanceEntity, SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, item, metric, label):
        super().__init__(coordinator, item, metric, label)
        self.metric = metric
        if metric == "remaining_percent":
            self._attr_native_unit_of_measurement = PERCENTAGE
            self._attr_icon = part_icon(item.code, item.name)
        else:
            self._attr_native_unit_of_measurement = UnitOfTime.HOURS
            self._attr_device_class = SensorDeviceClass.DURATION

    @property
    def native_value(self):
        return getattr(self.item, self.metric) if self.item is not None else None
