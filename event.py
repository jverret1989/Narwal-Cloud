"""Native event entities, backed by the same observed event stream."""
from homeassistant.components.event import EventEntity
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from .automation_events import EVENT
from .const import DOMAIN

SPECS = (
    ('cleaning', 'Cleaning events', ('cleaning_started', 'cleaning_ended', 'cleaning_interruption_requested')),
    ('record', 'Cloud cleaning record events', ('cleaning_recorded','cleaning_record_error')),
    ('room', 'Room cleaning pass events', ('room_pass_ended','room_pass_sequence_ended')),
    ('error', 'Robot and dock error events', ('error_reported', 'error_cleared')),
    ('plan', 'Cleaning plan events', ('plan_result','plan_execution_result')),
)

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    if coordinator.live:
        async_add_entities([NarwalEvent(coordinator, *spec) for spec in SPECS if (spec[0] != 'plan' or coordinator.live.plans) and (spec[0] != 'record' or coordinator.live.native_history) and (spec[0] != 'room' or (coordinator.live.maps_enabled and coordinator.live.controls_enabled))])

class NarwalEvent(EventEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_icon = 'mdi:calendar-alert'

    def __init__(self, coordinator, key, name, types):
        self.live = coordinator.live
        self._attr_name = name
        self._attr_event_types = list(types)
        ident = f'{coordinator.client.region}:{coordinator.device_id}'
        self._attr_unique_id = f'{ident}:events:{key}'
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN,ident)})

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        @callback
        def handle(event):
            data = event.data
            kind = data.get('event_type')
            if data.get('entry_id') == self.live.entry.entry_id and kind in self._attr_event_types:
                self._trigger_event(kind, {k:v for k,v in data.items() if k not in ('entry_id','event_type')})
                self.async_write_ha_state()
        self.async_on_remove(self.hass.bus.async_listen(EVENT, handle))
