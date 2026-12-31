"""Shared entity with stable cloud component identifiers."""
from __future__ import annotations

from homeassistant.const import EntityCategory
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, VERSION
from .part_icons import part_icon


class MaintenanceEntity(CoordinatorEntity):
    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, item, suffix, label):
        super().__init__(coordinator)
        self.code = item.code
        identifier = f"{coordinator.client.region}:{coordinator.device_id}"
        self._attr_unique_id = f"{identifier}:{item.code}:{suffix}"
        self._attr_name = f"{item.name} {label}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, identifier)},
            manufacturer="Narwal",
            name=f"{coordinator.device_name} Maintenance",
            model=coordinator.product_id,
            sw_version=VERSION,
        )

    @property
    def item(self):
        return self.coordinator.maintenance_item(self.code)

    @property
    def available(self):
        return super().available and self.item is not None

    @property
    def extra_state_attributes(self):
        item = self.item
        if item is None:
            return None
        raw = self.coordinator.data[self.code]
        adjusted = item.used != raw.used
        return {
            "component_code": item.code,
            "component_name": item.name,
            "cloud_type": item.cloud_type,
            "cloud_item_type": item.cloud_item_type,
            "part_icon": part_icon(item.code, item.name),
            "part_image_url": item.part_image_url,
            "used_hours": item.used_hours,
            "total_hours": item.total_hours,
            "remaining_hours": item.remaining_hours,
            "remaining_percent": item.remaining_percent,
            "reset_supported": item.reset_supported,
            "source": "Home Assistant reminder" if adjusted else "Narwal cloud",
            "cloud_used_seconds": raw.used,
            "cloud_total_seconds": raw.total,
            "cloud_remaining_percent": raw.remaining_percent,
            "sensor_reminder": item.sensor_reminder,
            "local_adjustment": adjusted,
            "local_filter_reset": item.local_filter_reset,
            "refresh_interval_minutes": self.coordinator.refresh_minutes,
            "last_success_at": self.coordinator.last_success_at.isoformat() if self.coordinator.last_success_at else None,
            "last_error": self.coordinator.last_error,
        }


def add_dynamic_entities(entry, coordinator, async_add_entities, factory):
    """Discover any new timed parts on subsequent polls, without duplicating entities."""
    known = set()

    def discover():
        new = [item for code, item in (coordinator.data or {}).items() if code not in known]
        if new:
            known.update(item.code for item in new)
            async_add_entities([entity for item in new for entity in factory(item)])

    discover()
    entry.async_on_unload(coordinator.async_add_listener(discover))
