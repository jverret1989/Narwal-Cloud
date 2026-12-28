"""Read-only connection health, without exposing account or map information."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN


class ConnectionHealthSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_name = 'Connection health'
    _attr_icon = 'mdi:heart-pulse'
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _unrecorded_attributes = frozenset({'connection_uptime_seconds', 'next_poll_in_seconds', 'retry_in_seconds', 'status_request_pending', 'command_channel_busy', 'status_requests', 'last_status_response_ms', 'average_status_response_ms', 'last_successful_status', 'map_renders', 'map_render_cache_hits', 'base_age_seconds', 'working_age_seconds', 'live_position_age_seconds', 'working_status_messages', 'display_map_messages'})

    def __init__(self, coordinator):
        self.live = coordinator.live
        ident = f'{coordinator.client.region}:{coordinator.device_id}'
        self._attr_unique_id = f'{ident}:live:connection_health'
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, ident)})

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.live.add_listener(self.async_write_ha_state))

    @property
    def native_value(self):
        if not self.live.ready:
            return self.live.connection_state
        if not self.live.base_is_fresh():
            return 'Waiting for status'
        return 'Degraded' if self.live.consecutive_status_failures else 'Healthy'

    @property
    def extra_state_attributes(self):
        return self.live.connection_health()
