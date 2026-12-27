"""Diagnostics support for Narwal - Cloud."""
from __future__ import annotations

from typing import Any


def _redact(value: str | None, keep: int = 0) -> str | None:
    if value is None:
        return None
    if keep <= 0:
        return "**REDACTED**"
    if len(value) <= keep:
        return "*" * len(value)
    return f"**REDACTED**{value[-keep:]}"


async def async_get_config_entry_diagnostics(hass, entry) -> dict[str, Any]:
    coordinator = entry.runtime_data
    data = coordinator.data or {}
    return {
        "entry": {
            "title": "**REDACTED**",
            "data": {
                "email": _redact(entry.data.get("email")),
                "password": "**REDACTED**" if entry.data.get("password") else None,
                "region": entry.data.get("region"),
                "login_host": entry.data.get("login_host"),
                "device_id": _redact(entry.data.get("device_id")),
                "product_id": entry.data.get("product_id"),
                "device_name": "**REDACTED**",
            },
            "options": {k: v for k, v in entry.options.items() if k != "room_name_overrides"},
        },
        "coordinator": {
            "refresh_interval_minutes": coordinator.refresh_minutes,
            "last_update_success": coordinator.last_update_success,
            "last_success_at": coordinator.last_success_at.isoformat() if coordinator.last_success_at else None,
            "last_error": coordinator.last_error,
            "consecutive_failures": coordinator.consecutive_failures,
            "failed_updates": coordinator.failed_updates,
            "effective_refresh_minutes": coordinator.update_interval.total_seconds() / 60,
            "cloud_read_retries": coordinator.client.read_retries,
            "cloud_request_failures": coordinator.client.request_failures,
            "last_cloud_request_error": coordinator.client.last_request_error,
            "timed_consumable_count": len(data),
        },
        "live_status": coordinator.live.diagnostics() if coordinator.live else {"enabled": False},
        "station_filter_diagnostics": coordinator.filter_probe,
        "consumable_reset_diagnostics": coordinator.live.reset_diagnostics if coordinator.live else None,
        "cloud_inventory": coordinator.client.consumable_inventory,
        "consumables": {
            code: {
                "name": item.name,
                "cloud_type": item.cloud_type,
                "cloud_item_type": item.cloud_item_type,
                "used_hours": item.used_hours,
                "total_hours": item.total_hours,
                "remaining_hours": item.remaining_hours,
                "remaining_percent": item.remaining_percent,
                "overdue": item.overdue,
                "reset_supported": item.reset_supported,
            }
            for code, item in data.items()
        },
    }
