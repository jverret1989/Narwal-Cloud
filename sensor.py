"""Remaining life, remaining hours, and used hours for timed consumables."""
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.const import PERCENTAGE, UnitOfTime
from .entity import MaintenanceEntity, add_dynamic_entities
from .part_icons import part_icon


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    if coordinator.live is not None:
        from .live_sensor import LiveSensor, SPECS
        from .model_profile import OPTIONAL_SENSORS, DRYING_SENSORS
        from .const import DOMAIN
        from homeassistant.helpers import entity_registry as er
        registry = er.async_get(hass)
        prefix = f'{coordinator.client.region}:{coordinator.device_id}:live:'
        known = set()
        def discover_live():
            new = []
            for spec in SPECS:
                key = spec[0]
                if key in known:
                    continue
                if (key in OPTIONAL_SENSORS or key in DRYING_SENSORS) and not (
                    registry.async_get_entity_id('sensor', DOMAIN, prefix + key)
                    or coordinator.live.profile.sensor_observed(key, coordinator.live.capability_flags)
                ):
                    continue
                known.add(key)
                new.append(LiveSensor(coordinator, *spec))
            if new:
                async_add_entities(new)
        discover_live()
        entry.async_on_unload(coordinator.live.add_listener(discover_live))
        from .automation_sensor import LastCleaningResultSensor
        from .health_sensor import ConnectionHealthSensor
        async_add_entities([LastCleaningResultSensor(coordinator), ConnectionHealthSensor(coordinator)])
        if coordinator.live.history_enabled:
            from .automation_sensor import CloudCleaningRecordSensor, RoomPassEndSensor
            async_add_entities([CloudCleaningRecordSensor(coordinator)])
            from .automation_evidence import map_revision
            known_rooms=set()
            def discover_rooms():
                m=coordinator.live.map_snapshot or {}
                if not m.get('map_id') or not map_revision(m):return
                new=[]
                for rid,name in m.get('rooms',{}).items():
                    key=(m['map_id'],rid)
                    if key in known_rooms:continue
                    known_rooms.add(key)
                    new.append(RoomPassEndSensor(coordinator,m['map_id'],rid,name))
                if new:async_add_entities(new)
            if coordinator.live.maps_enabled:
                discover_rooms()
                entry.async_on_unload(coordinator.live.add_listener(discover_rooms))
            from .history_sensor import HistorySensor, SPECS as HISTORY_SPECS
            async_add_entities([HistorySensor(coordinator, *spec) for spec in HISTORY_SPECS])
    from .model_sensor import ModelSensor
    async_add_entities([ModelSensor(coordinator)])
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
