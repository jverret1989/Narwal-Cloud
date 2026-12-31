"""Read-only cloud client, based on the successful standalone API probe.
Protocol references: sjmotew/NarwalIntegration PR 65 and
nadavbau/narwal-integration's cloud client (MIT projects).
"""
from __future__ import annotations

import asyncio
import json
import re
from datetime import datetime, timezone
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import aiohttp

from .const import CONSUMABLES_PATH, DEVICES_PATH, LOGIN_PATH, REGIONS
from .reliability import transient_cloud_error


class CloudError(Exception):
    """Sanitized cloud error; never includes response bodies or credentials."""

    def __init__(self, stage: str, code: int | str = "unknown") -> None:
        self.code = code
        super().__init__(f"{stage}: {code}")


def field(item: dict, *keys: str) -> Any:
    return next((item[k] for k in keys if k in item and item[k] is not None), None)


def seconds(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        n = int(value)
        return n if n >= 0 else None
    except (ValueError, TypeError, OverflowError):
        return None


def consumable_type(value: Any) -> int | None:
    """Keep numeric metadata for diagnostics only. Never infer a reset ID."""
    if isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 10:
        value = int(value)
    return value if type(value) is int and 0 <= value <= 0xFFFFFFFF else None


# Diagnostic observations only. Do not turn any of these values into commands.
_PART_FIELDS = frozenset({
    "type", "itemtype", "recordtype", "consumabletype", "consumablestype",
    "maintaintype", "maintainitem", "maintainitems", "maintenanceitem",
    "replaceitem", "replaceitems", "resettype", "resetitem", "resetcode",
    "itemcode", "componenttype", "parttype", "cleaningtype",
})


def part_image(value):
    """Only expose public-looking Narwal image URLs. Keep other paths private."""
    if not isinstance(value, str) or not value:
        return None, "missing"
    if len(value) > 1024 or not re.fullmatch(r"https://[a-zA-Z0-9.-]+/[^\s\\]*", value):
        return None, "unsupported"
    url = urlsplit(value)
    host = url.hostname
    if not host or not host.endswith((".narwal.com", ".narwaltech.com")):
        return None, "external host"
    if "?" in value or "#" in value:
        return None, "parameters omitted"
    if not re.fullmatch(r"/[A-Za-z0-9_./-]+\.(png|jpe?g|webp|avif)", url.path, re.I) or ".." in url.path:
        return None, "unsupported path"
    return value, "eligible"


def _untimed_details(row: dict) -> dict:
    """Identify possible separate reminders without exposing arbitrary cloud text."""
    name = row.get("name")
    label = name.strip().casefold() if isinstance(name, str) else ""
    details = {}
    if label in {
        "mop self-cleaning scraper", "caster", "detergent", "carpet cleaning main brush cover",
        "wash ribs", "cleaning tray", "base station replaceable cleaning filter", "sensors",
    }:
        details["part"] = label
    for key, camel in (("progress_bar_switch", "progressBarSwitch"), ("reset_btn_switch", "resetBtnSwitch")):
        value = field(row, key, camel)
        if value in (True, False, "1", "0"):
            details[key] = value in (True, "1")
    for key, camel in (("usage_duration", "usageDuration"), ("total_duration", "totalDuration")):
        value = consumable_type(field(row, key, camel))
        if value is not None:
            details[key] = value
    return details


def consumable_inventory(envelope: list[str], rows: list, timed: dict) -> dict:
    """Describe the response without retaining arbitrary values, URLs or text."""
    paths = set()
    truncated = len(rows) > 32 or len(envelope) > 32
    budget = 2048

    def inspect(value, path, numbers, depth=0):
        nonlocal truncated, budget
        if not isinstance(value, (dict, list)):
            return
        if depth >= 5:
            truncated = True
            return
        entries = value.items() if isinstance(value, dict) else enumerate(value)
        for key, child in entries:
            if budget <= 0:
                truncated = True
                break
            budget -= 1
            if isinstance(key, int):
                inspect(child, path + "[]", numbers, depth + 1)
                continue
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,47}", key):
                truncated = True
                continue
            name = path + "." + key if path else key
            if len(name) > 96 or (len(paths) >= 96 and name not in paths):
                truncated = True
                continue
            paths.add(name)
            if key.replace("_", "").lower() in _PART_FIELDS:
                values = child if isinstance(child, list) else [child]
                if len(values) > 16:
                    truncated = True
                for raw in values[:16]:
                    number = consumable_type(raw)
                    if number is not None and number <= 65535:
                        found = numbers.setdefault(name, [])
                        if number not in found:
                            found.append(number)
            inspect(child, name, numbers, depth + 1)

    parts = []
    for row in rows[:32]:
        if not isinstance(row, dict):
            truncated = True
            continue
        code = field(row, "consumables_code", "consumablesCode")
        numbers = {}
        inspect(row, "", numbers)
        # Only repeat identifiers already exposed by the timed HA entities.
        timed_code = code if isinstance(code, str) and code in timed else None
        parts.append({"component_code": timed_code,
                      **(_untimed_details(row) if timed_code is None else {}),
                      "icon_status": part_image(row.get("icon"))[1],
                      "numbers": numbers})
    return {"response_fields": sorted(envelope[:32]), "row_count": len(rows),
            "row_fields": sorted(paths), "parts": parts, "truncated": truncated}


@dataclass(frozen=True)
class Consumable:
    code: str
    name: str
    used: int
    total: int
    reset_supported: bool
    cloud_type: int | None = None
    cloud_item_type: int | None = None
    part_image_url: str | None = None
    product_id: str | None = None

    @property
    def local_filter_reset(self) -> bool:
        return self.reset_supported and self.name.strip().casefold() == "base station replaceable cleaning filter"

    @property
    def sensor_reminder(self) -> bool:
        return (self.reset_supported and self.cloud_item_type == 1
                and self.name.strip().casefold() == "sensors")

    @property
    def local_reminder(self) -> bool:
        return self.local_filter_reset or self.sensor_reminder

    @property
    def remaining_hours(self) -> float:
        return round(max(self.total - self.used, 0) / 3600, 2)

    @property
    def remaining_percent(self) -> float:
        return round(max(self.total - self.used, 0) * 100 / self.total, 2)

    @property
    def used_hours(self) -> float:
        return round(self.used / 3600, 2)

    @property
    def total_hours(self) -> float:
        return round(self.total / 3600, 2)

    @property
    def overdue(self) -> bool:
        return self.used >= self.total


def parse_consumables(result: Any, product_id: str | None = None) -> dict[str, Consumable]:
    if not isinstance(result, list):
        raise CloudError("Consumables", "unexpected_format")
    items = {}
    for item in result:
        if not isinstance(item, dict):
            continue
        code = field(item, "consumables_code", "consumablesCode")
        name = item.get("name")
        used = seconds(field(item, "usage_duration", "usageDuration"))
        total = seconds(field(item, "total_duration", "totalDuration"))
        progress = field(item, "progress_bar_switch", "progressBarSwitch") in (True, 1, "1")
        if not (isinstance(code, str) and code and isinstance(name, str) and name and progress and used is not None and total is not None and total > 0):
            continue
        items[code] = Consumable(
            code, name, used, total,
            reset_supported=field(item, "reset_btn_switch", "resetBtnSwitch") in (True, 1, "1"),
            cloud_type=consumable_type(item.get("type")),
            cloud_item_type=consumable_type(field(item, "item_type", "itemType")),
            part_image_url=part_image(item.get("icon"))[0], product_id=product_id,
        )
    if result and not items:
        raise CloudError("Consumables", "no_valid_counters")
    return items


def care_parts(rows, items):
    """Show only recognized care entries, separate from counters and reset buttons."""
    names = {name.casefold(): name for name in (
        "Dust Bin Filter", "Cleaning Tray", "Caster", "Heavy Duty Detergent", "Wood Polish",
    )}
    seen = {part.name.strip().casefold() for part in items.values()}
    care = []
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("name"), str):
            continue
        key = row["name"].strip().casefold().replace("-", " ")
        if key in names and key not in seen:
            care.append({"name": names[key], "part_image_url": part_image(row.get("icon"))[0]})
            seen.add(key)
    return care


class CloudClient:
    def __init__(self, session: aiohttp.ClientSession, region: str, login_host: str, email: str, password: str) -> None:
        if region not in REGIONS or login_host not in ("idass", "app"):
            raise CloudError("Configuration", "invalid_region_or_host")
        self.session = session
        self.region = region
        self.login_host = login_host
        self.email = email
        self.password = password
        self.token: str | None = None
        self.user_uuid: str | None = None
        self._login_lock = asyncio.Lock()
        self.auth_generation = 0
        self.last_auth_at = None
        self.auth_failures = 0
        self.auth_state = "Not authenticated"
        self.read_retries = 0
        self.request_failures = 0
        self.last_request_error = None
        self.consumable_inventory = {}
        self.care_parts = []
        self._consumable_fields = []
        self._auth_retry_after = 0.0
        self._auth_error_code = "unknown"

    async def _request(self, host: str, path: str, stage: str, *, payload: dict | None = None, authenticated: bool = False, query: dict | None = None) -> Any:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if path == CONSUMABLES_PATH:
            headers["Cache-Control"] = "no-cache"
        if authenticated and self.token:
            headers["Auth-Token"] = self.token
        try:
            async with self.session.request("POST" if payload is not None else "GET", f"https://{host}{path}", json=payload, params=query, headers=headers, timeout=aiohttp.ClientTimeout(total=20), allow_redirects=False) as response:
                if response.status != 200:
                    raise CloudError(stage, response.status)
                data = await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError, UnicodeError):
            raise CloudError(stage, "connection_or_json_error") from None
        if not isinstance(data, dict):
            raise CloudError(stage, "unexpected_format")
        if not (data.get("code") == 0 or data.get("err_code") == 0 or data.get("success") is True):
            code = data.get("err_code", data.get("code", "unknown"))
            if data.get("msg") == "access token error":
                code = "token_error"
            raise CloudError(stage, code if isinstance(code, int) or code == "token_error" else "unknown")
        result = data.get("result")
        if path == CONSUMABLES_PATH and isinstance(result, list):
            # Only field names from the envelope, never authentication data.
            self._consumable_fields = [k for k in data if re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,47}", k)][:33]
        return result

    async def login(self, *, expected_generation=None) -> None:
        """Coalesce concurrent refreshes for the same expired credential."""
        if expected_generation is None:
            expected_generation = self.auth_generation
        async with self._login_lock:
            if self.auth_generation != expected_generation and self.token:
                return
            if asyncio.get_running_loop().time() < self._auth_retry_after:
                raise CloudError("Login cooldown", self._auth_error_code)
            self.auth_state = "Authenticating"
            try:
                result = await self._request(f"{self.region}-{self.login_host}.narwaltech.com", LOGIN_PATH, "Login", payload={"email": self.email, "password": self.password})
                token = result.get("token") if isinstance(result, dict) else None
                if not isinstance(token, str) or not token:
                    raise CloudError("Login", "missing_token")
                self.token = token
                # MQTT needs the account UUID; lack of it must not break maintenance.
                from .live_protocol import account_uuid, ProbeError
                try:
                    self.user_uuid = account_uuid(result, token)
                except ProbeError:
                    self.user_uuid = None
            except CloudError as err:
                self._auth_error_code = err.code
                self._auth_retry_after = asyncio.get_running_loop().time() + (60 if err.code == 429 else 5)
                self.auth_failures += 1
                self.auth_state = "Refresh failed"
                raise
            self._auth_retry_after = 0.0
            self.auth_generation += 1
            self.last_auth_at = datetime.now(timezone.utc).isoformat()
            self.auth_state = "Authenticated"

    async def _app(self, path: str, stage: str, payload: dict | None = None, *, query: dict | None = None) -> Any:
        if not self.token:
            await self.login()
        generation = self.auth_generation
        host = f"{self.region}-app.narwaltech.com"
        try:
            return await self._request(host, path, stage, payload=payload, authenticated=True, query=query)
        except CloudError as err:
            if err.code not in (401, 130105, 130109, "token_error"):
                raise
            await self.login(expected_generation=generation)
            return await self._request(host, path, stage, payload=payload, authenticated=True, query=query)

    async def _read(self, path, stage, payload=None, *, query=None):
        """Retry a transient failure once, only for explicitly read-only endpoints."""
        for attempt in range(2):
            try:
                result = await self._app(path, stage, payload, query=query)
            except CloudError as err:
                self.request_failures += 1
                self.last_request_error = str(err)
                if attempt or not transient_cloud_error(err.code):
                    raise
                self.read_retries += 1
                await asyncio.sleep(5 if self.auth_state == "Refresh failed" else 2)
            else:
                self.last_request_error = None
                return result

    async def devices(self) -> list[dict]:
        result = await self._read(DEVICES_PATH, "Device discovery")
        if not isinstance(result, dict):
            raise CloudError("Device discovery", "unexpected_format")
        devices = result.get("deviceInfoList") or []
        return [d for d in devices if isinstance(d, dict) and d.get("deviceId") and d.get("productId")]

    async def consumables(self, device_id: str, product_id: str) -> dict[str, Consumable]:
        result = await self._read(CONSUMABLES_PATH, "Consumables", {"deviceId": device_id, "productId": product_id})
        items = parse_consumables(result, product_id)
        self.consumable_inventory = consumable_inventory(self._consumable_fields, result, items)
        self.care_parts = care_parts(result, items)
        return items

    def inventory_for_sensor(self):
        """Leave oversized reports in downloadable diagnostics only."""
        if len(json.dumps(self.consumable_inventory)) > 8192:
            return {"see_downloaded_diagnostics": True}
        return self.consumable_inventory

    async def history_records(self, device_id, product_id):
        return await self._read('/sweeper-map-scheme-app-server/v2/work_record/all', 'History records', query={'deviceId':device_id,'productId':product_id,'pageNum':1,'pageSize':10})

    async def history_statistics(self, device_id, product_id):
        return await self._read('/clean-record-statistics-server/v2/robot-journey/getAllData', 'History statistics', query={'deviceId':device_id,'productId':product_id})
