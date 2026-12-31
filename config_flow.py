"""Set up Narwal - Cloud with a read-only account connection."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .advanced_protocol import parse_room_overrides
from .cleaning_profile import FREO_X_PLUS_PRODUCT_ID, FREO_X_ULTRA_PRODUCT_ID, FREO_Z_ULTRA_PRODUCT_ID, ROOM_TRIAL_PRODUCT_IDS
from .cloud import CloudClient, CloudError
from .const import (
    DEFAULT_REFRESH_MINUTES,
    DOMAIN,
    MAX_REFRESH_MINUTES,
    MIN_REFRESH_MINUTES,
    OPTION_REFRESH_MINUTES,
    OPTION_LIVE_STATUS,
    OPTION_VACUUM_CONTROLS,
    OPTION_STATION_CONTROLS,
    OPTION_CLEANING_PREFERENCES,
    OPTION_Z_ULTRA_TRIAL, OPTION_X_PLUS_TRIAL,
    OPTION_X_ULTRA_ROOMS, OPTION_Z_ULTRA_AREAS,
    OPTION_RESET, OPTION_MAP, OPTION_HISTORY, OPTION_MAP_AUTO, OPTION_MAP_CACHE, OPTION_ROOM_OVERRIDES,
    OPTION_SETTINGS, OPTION_PLANS, REGIONS,
)


class NarwalMaintenanceConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self._credentials = {}
        self._devices = {}
        self._client = None

    @staticmethod
    def async_get_options_flow(config_entry):
        return NarwalMaintenanceOptionsFlow()

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            self._credentials = user_input
            self._client = CloudClient(async_get_clientsession(self.hass), **user_input)
            try:
                devices = await self._client.devices()
            except CloudError as err:
                errors["base"] = "cannot_connect" if not str(err).startswith("Login:") else "login_failed"
            else:
                self._devices = {str(d["deviceId"]): d for d in devices}
                if not self._devices:
                    errors["base"] = "no_devices"
                elif len(self._devices) == 1:
                    try:
                        return await self._finish(next(iter(self._devices)))
                    except CloudError:
                        errors["base"] = "no_counters"
                else:
                    return await self.async_step_device()
        schema = vol.Schema(
            {
                vol.Required("email"): str,
                vol.Required(
                    "password"
                ): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Required("region", default="us"): vol.In(REGIONS),
                vol.Required("login_host", default="idass"): vol.In(("idass", "app")),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_device(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                return await self._finish(user_input["device_id"])
            except CloudError:
                errors["base"] = "no_counters"
        labels = {
            key: f'{d.get("robotName") or "Narwal robot"} ({d["productId"]}, …{key[-6:]})'
            for key, d in self._devices.items()
        }
        return self.async_show_form(
            step_id="device",
            data_schema=vol.Schema({vol.Required("device_id"): vol.In(labels)}),
            errors=errors,
        )

    async def _finish(self, device_id):
        device = self._devices[device_id]
        product_id = str(device["productId"])
        await self.async_set_unique_id(f'{self._credentials["region"]}:{device_id}')
        self._abort_if_unique_id_configured()
        counters = await self._client.consumables(device_id, product_id)
        title = str(device.get("robotName") or "Narwal robot")
        return self.async_create_entry(
            title=f"{title} Narwal - Cloud",
            data={
                **self._credentials,
                "device_id": device_id,
                "product_id": product_id,
                "device_name": title,
            },
            options={OPTION_REFRESH_MINUTES: DEFAULT_REFRESH_MINUTES,
                     OPTION_LIVE_STATUS: not counters and self._credentials["region"] in ("us", "eu", "il", "cn")},
        )


class NarwalMaintenanceOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        product = self.config_entry.data.get("product_id")
        room_options = [OPTION_Z_ULTRA_TRIAL] if product in ROOM_TRIAL_PRODUCT_IDS else []
        if product == FREO_X_PLUS_PRODUCT_ID:
            room_options.append(OPTION_X_PLUS_TRIAL)
        if product == FREO_X_ULTRA_PRODUCT_ID:
            room_options.append(OPTION_X_ULTRA_ROOMS)
        elif product == FREO_Z_ULTRA_PRODUCT_ID:
            room_options.append(OPTION_Z_ULTRA_AREAS)
        errors = {}
        if user_input is not None:
            if not all(user_input.get(k) for k in (OPTION_LIVE_STATUS, OPTION_VACUUM_CONTROLS, OPTION_MAP)):
                for key in room_options:
                    if user_input.get(key) is True:
                        errors[key] = "trial_dependencies"
            try:
                parse_room_overrides(user_input.get(OPTION_ROOM_OVERRIDES, "{}"))
            except ValueError:
                errors[OPTION_ROOM_OVERRIDES] = "invalid_room_overrides"
        if user_input is not None and not errors:
            refresh_minutes = int(user_input[OPTION_REFRESH_MINUTES])
            live = user_input[OPTION_LIVE_STATUS]
            rooms_enabled = live and user_input[OPTION_MAP] and user_input[OPTION_VACUUM_CONTROLS]
            options = {
                **self.config_entry.options,
                OPTION_ROOM_OVERRIDES: user_input.get(OPTION_ROOM_OVERRIDES, "{}"),
                OPTION_REFRESH_MINUTES: refresh_minutes,
                OPTION_LIVE_STATUS: live,
                **{key: bool(live and user_input[key]) for key in (
                    OPTION_VACUUM_CONTROLS, OPTION_STATION_CONTROLS, OPTION_CLEANING_PREFERENCES,
                    OPTION_RESET, OPTION_MAP, OPTION_HISTORY, OPTION_SETTINGS,
                )},
                **{key: bool(live and user_input[OPTION_MAP] and user_input[key])
                   for key in (OPTION_MAP_AUTO, OPTION_MAP_CACHE)},
                OPTION_PLANS: bool(rooms_enabled and user_input[OPTION_PLANS]),
            }
            for room_option in room_options:
                options[room_option] = bool(rooms_enabled and user_input.get(room_option) is True)
            return self.async_create_entry(title="", data=options)

        schema = vol.Schema(
            {
                vol.Required(
                    OPTION_REFRESH_MINUTES,
                    default=int(
                        self.config_entry.options.get(
                            OPTION_REFRESH_MINUTES, DEFAULT_REFRESH_MINUTES
                        )
                    ),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=MIN_REFRESH_MINUTES,
                        max=MAX_REFRESH_MINUTES,
                        step=15,
                        mode=selector.NumberSelectorMode.BOX,
                        unit_of_measurement="minutes",
                    )
                ),
                vol.Required(OPTION_LIVE_STATUS, default=self.config_entry.options.get(OPTION_LIVE_STATUS, False)): bool,
                vol.Required(OPTION_VACUUM_CONTROLS, default=self.config_entry.options.get(OPTION_VACUUM_CONTROLS, False)): bool,
                vol.Required(OPTION_STATION_CONTROLS, default=self.config_entry.options.get(OPTION_STATION_CONTROLS, False)): bool,
                vol.Required(OPTION_CLEANING_PREFERENCES, default=self.config_entry.options.get(OPTION_CLEANING_PREFERENCES, False)): bool,
                **{vol.Required(key, default=self.config_entry.options.get(key, False)): bool for key in room_options},
                **{vol.Required(key, default=self.config_entry.options.get(key, key == OPTION_MAP_AUTO)): bool for key in (OPTION_RESET, OPTION_MAP, OPTION_HISTORY, OPTION_MAP_AUTO, OPTION_MAP_CACHE, OPTION_SETTINGS, OPTION_PLANS)},
                vol.Optional(OPTION_ROOM_OVERRIDES, default=(user_input or {}).get(OPTION_ROOM_OVERRIDES, self.config_entry.options.get(OPTION_ROOM_OVERRIDES, "{}"))): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
            }
        )
        if errors:
            schema = self.add_suggested_values_to_schema(schema, user_input)
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
