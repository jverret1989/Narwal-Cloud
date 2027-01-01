"""Optional MQTT status client and explicitly enabled vacuum controls."""
from __future__ import annotations

import asyncio
import base64
import logging
import random
import ssl
import time
import uuid
from contextlib import suppress
from functools import wraps
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from paho.mqtt.packettypes import PacketTypes
from paho.mqtt.properties import Properties
from paho.mqtt.subscribeoptions import SubscribeOptions

from .live_protocol import TOPICS, auth_frame, base_values, decode_response, decode_status, drying_values, cleaning_values, pb_int, pb_string
from .const import OPTION_VACUUM_CONTROLS, OPTION_STATION_CONTROLS, OPTION_CLEANING_PREFERENCES, OPTION_RESET, OPTION_MAP, OPTION_HISTORY, DOMAIN, OPTION_MAP_AUTO, OPTION_MAP_CACHE
from .advanced_protocol import MAP_TOPIC, START_TOPIC, RESET_TOPIC, CURRENT_TASK_TOPIC, decode_current_task, decode_map, render_png, start_payload, z_custom_payload, reset_payload, reset_item
from .history_tracker import HistoryTracker
from . import reset_verification as reset_check
from .filter_probe import INFO_TOPIC, compare, decode_attention, reply_shape, snapshot
from .capabilities import FEATURE_TOPIC, decode_features, command_supported, capability_state
from .model_profile import ModelProfile
from .cleaning_profile import ROOM_TRIAL_PRODUCT_IDS, z_ultra_settings_allowed, validate_cleaning
from .cleaning_profile import STREAM_PRODUCT_IDS, FREO_X_PLUS_PRODUCT_ID, FREO_X_ULTRA_PRODUCT_ID, FREO_Z_ULTRA_PRODUCT_ID, X_ULTRA_ROOM_MODES
from .advanced_protocol import WASH_RIBS, blob
from .polling import polling_policy, poll_due
from .reliability import reconnect_delay, recover_silent_connection
from .map_renderer import render, normalized, ACTIVE_TASKS
from .map_layers import SAVED_MAP_TOPIC, decode_saved_maps
from .display_map import DISPLAY_TOPIC, decode_display, project
from .native_trajectory import NativeTrail
from .native_timeline import TIMELINE_TOPIC, task_passes, decode_pass_timeline
from .map_history import capture_map, prune_maps
from .zone_protocol import zone_start_payload, zone_rectangles
from .live_protocol import task_code
from .settings_protocol import GET_CONFIG, SET_CONFIG, SPECS, FEATURE_GATES, decode_config, encode_setting
from .const import OPTION_X_PLUS_TRIAL, OPTION_SETTINGS, OPTION_PLANS, OPTION_Z_ULTRA_TRIAL, OPTION_X_ULTRA_ROOMS, OPTION_Z_ULTRA_AREAS
from homeassistant.helpers.storage import Store
from .control_protocol import CLEANING, COMMANDS, VACUUM_COMMANDS, STATION_COMMANDS, command_allowed, decode_command_result, PREFERENCE_COMMANDS, PREFERENCE_OPTIONS, PREFERENCE_FIELDS, command_payload, clean_start_block, CleanStartDeferred
from .control_protocol import paused_at_dock, PAUSED_DOCK_MESSAGE
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

_LOGGER = logging.getLogger(__name__)
BROKERS = {'us':'us-01.mqtt.narwaltech.com','eu':'eu-01.mqtt.narwaltech.com','il':'us-01.mqtt.narwaltech.com','cn':'cn-mqtt.narwaltech.com'}
REQUEST = 'status/get_device_base_status'
RESPONSE = REQUEST + '/response'
POLL_SECONDS = 300
BASE_MAX_AGE = 720
WORK_MAX_AGE = 120
PUBLISH_TOPIC = "common/active_robot_publish"
METRIC_FIELDS = ("elapsed_seconds", "cleaned_area_m2", "working_progress_raw")
BASE_CACHE_MAX_AGE = 1800


def single_flight(key):
    """Reject overlapping duplicate physical actions, including queued ones.

    Different commands still share the existing serialization lock and are
    revalidated against fresh robot status. No automatic action replay.
    """
    def decorate(fn):
        @wraps(fn)
        async def guarded(self, *args, **kwargs):
            action = key(fn.__name__, args, kwargs)
            if action in self._actions_in_flight:
                raise ServiceValidationError('A matching Narwal action is already in progress.')
            self._actions_in_flight.add(action)
            try:
                return await fn(self, *args, **kwargs)
            finally:
                self._actions_in_flight.discard(action)
        return guarded
    return decorate


def action_key(name, args, kwargs):
    # Starts share one guard. Resets share another to isolate cloud comparisons.
    if name in ('async_control', 'async_set_setting'):
        field = {'async_control':'command', 'async_set_setting':'key'}[name]
        value = args[0] if args else kwargs.get(field)
        return (name, str(value))
    return (name,)


class LiveStatus:
    """Run MQTT independently of the maintenance coordinator.

    All state mutation and entity notification happen on the HA event loop;
    blocking socket operations run in an executor and paho owns its network thread.
    """
    def __init__(self, hass, entry, coordinator):
        self.hass = hass
        self.entry = entry
        self.coordinator = coordinator
        self.cloud = coordinator.client
        self.prefix = f'/{coordinator.product_id}/{coordinator.device_id}/'
        self.loop = asyncio.get_running_loop()
        self.stop_event = asyncio.Event()
        self.changed = asyncio.Event()
        self.task = None
        self.client = None
        self.listeners = set()
        self.map_listeners = set()
        self._actions_in_flight = set()
        self.connected = False
        self.ready = False
        self.setup_failed = False
        self.connection_failures = 0
        self.disconnects = 0
        self.subscription_failures = 0
        self.rejected_retained_messages = 0
        self._trail_projection = None
        self._base_value_cache = None
        self.connection_state = 'Starting'
        self.last_error = None
        self.last_message = None
        self.last_base_update = None
        self.base_confirmed = False
        self.base = {}
        self.working = {}
        self._dock_values = {}
        self._dock_room = None
        self._work_seen = {}
        self._stream_started = None
        self._stream_request_at = None
        self._stream_misses = 0
        self._stream_requests = 0
        self._stream_result = "Not requested"
        self._stream_check = "Waiting for status"
        self._work_field_numbers = []
        self.base_at = self.work_at = 0.0
        self.pending = None
        self.subscriptions = set()
        self.message_counts = {topic:0 for topic in (*TOPICS, RESPONSE)}
        self.decode_errors = 0
        self.reconnects = 0
        self.status_requests = 0
        self.last_request = -POLL_SECONDS
        self.refresh_auth = False
        self.mqtt_auth_generation = None
        self.connected_at = None
        self.retry_at = None
        self.status_failures = 0
        self.consecutive_status_failures = 0
        self.last_status_rtt_ms = None
        self.average_status_rtt_ms = None
        self.silent_recovery_attempted = False
        self.silent_recoveries = 0
        self.map_render_hits = 0
        self.map_renders = 0
        self._render_cache = None
        self.controls_enabled = bool(entry.options.get(OPTION_VACUUM_CONTROLS, False))
        self.station_controls_enabled = bool(entry.options.get(OPTION_STATION_CONTROLS, False))
        self.preferences_enabled = bool(entry.options.get(OPTION_CLEANING_PREFERENCES, False))
        self.enabled_commands = {**(VACUUM_COMMANDS if self.controls_enabled else {}),
                                 **(STATION_COMMANDS if self.station_controls_enabled else {}),
                                 **(PREFERENCE_COMMANDS if self.preferences_enabled else {})}
        self.resets_enabled = bool(entry.options.get(OPTION_RESET, False))
        self.maps_enabled = bool(entry.options.get(OPTION_MAP, False))
        self.history_enabled = bool(entry.options.get(OPTION_HISTORY, False))
        from .advanced_protocol import parse_room_overrides
        self.room_overrides = parse_room_overrides(entry.options.get("room_name_overrides", "{}"))
        self.map_snapshot = None
        self.map_png = None
        self.map_updated = None
        self.map_auto = self.maps_enabled and bool(entry.options.get(OPTION_MAP_AUTO, True))
        self.map_cache = self.maps_enabled and bool(entry.options.get(OPTION_MAP_CACHE, False))
        self.map_store = Store(hass, 1, f'{DOMAIN}.{entry.entry_id}.map')
        self.map_task = None
        self.map_last_attempt = 0.0
        self.map_trail = []
        self.map_trail_key = None
        self.map_cached = False
        self.map_error = None
        self.display_grid = None
        self.display_key = None
        self.display_position = None
        self.display_trail = []
        self.native_trail = NativeTrail()
        self._native_advanced_at = 0.0
        self.display_at = 0.0
        self.display_stamp = None
        self.display_room = None
        self.display_count = 0
        self.display_trajectory_bytes = 0
        self.display_subscribed = False
        self.map_field_summary = {}
        self.last_map_format = None
        self.saved_maps = []
        self.saved_maps_error = None
        self.saved_maps_loaded = False
        self.saved_maps_last_attempt = 0.0
        self.saved_maps_active_id = None
        self.history = HistoryTracker()
        self._consumables_task = None
        self._last_post_clean_read = float("-inf")
        self._history_map_pending = None
        from .native_history import NativeHistory
        self.native_history = NativeHistory(self) if self.history_enabled else None
        from .automation_events import AutomationEvents
        self.automation_events = AutomationEvents(self)
        from .automation_evidence import AutomationEvidence
        self.automation_evidence = AutomationEvidence(self)
        self.history_store = Store(hass, 1, f'{DOMAIN}.{entry.entry_id}.history') if self.history_enabled else None
        self.profile = ModelProfile(coordinator.product_id)
        self.x_plus_trial_enabled = (
            coordinator.product_id == FREO_X_PLUS_PRODUCT_ID
            and self.maps_enabled and self.controls_enabled
            and entry.options.get(OPTION_X_PLUS_TRIAL) is True
        )
        self.x_ultra_rooms_enabled = (
            coordinator.product_id == FREO_X_ULTRA_PRODUCT_ID
            and self.maps_enabled and self.controls_enabled
            and entry.options.get(OPTION_X_ULTRA_ROOMS) is True
        )
        self.z_ultra_areas_enabled = (
            coordinator.product_id == FREO_Z_ULTRA_PRODUCT_ID
            and self.maps_enabled and self.controls_enabled
            and entry.options.get(OPTION_Z_ULTRA_AREAS) is True
        )
        self.area_rooms_enabled = self.x_ultra_rooms_enabled or self.z_ultra_areas_enabled
        self.z_ultra_trial_enabled = (
            coordinator.product_id in ROOM_TRIAL_PRODUCT_IDS
            and self.maps_enabled and self.controls_enabled
            and entry.options.get(OPTION_Z_ULTRA_TRIAL) is True
        )
        self.capability_flags = {}
        self.capability_fields = []
        self.capability_updated = None
        self.capability_error = None
        self.capability_task = None
        self.plans = None
        if self.maps_enabled and self.controls_enabled and entry.options.get(OPTION_PLANS, False):
            from .local_plans import LocalPlans
            self.plans = LocalPlans(self)
        self.settings_enabled = bool(entry.options.get(OPTION_SETTINGS, False))
        self.settings_values = {}
        self.settings_seen = set()
        self.settings_fields = []
        self.settings_updated = None
        self.settings_at = 0.0
        self.settings_error = None
        self.settings_task = None
        self.control_responses = {topic + "/response" for topic in self.enabled_commands.values()}
        self.control_responses.add(FEATURE_TOPIC + '/response')
        self.control_responses.add(INFO_TOPIC + '/response')
        if self.settings_enabled:
            self.control_responses.update({GET_CONFIG+'/response', SET_CONFIG+'/response'})
        if self.maps_enabled:
            self.control_responses.update({MAP_TOPIC+'/response', START_TOPIC+'/response', SAVED_MAP_TOPIC+'/response', CURRENT_TASK_TOPIC+'/response', TIMELINE_TOPIC+'/response'})
        if self.resets_enabled:
            self.control_responses.add(RESET_TOPIC+'/response')
        self.control_subscriptions = set()
        self.control_lock = asyncio.Lock()
        self.filter_capture_lock = asyncio.Lock()
        self.filter_unmatched_replies = 0
        self.reset_diagnostics = {"status": "No attempt"}
        self.reset_observation = {"status": "Inactive"}
        self._watch_mid = None
        self._watch_timer = None
        self.control_pending = None
        self.control_last_result = None
        self._active_job = None
        self._active_job_at = 0.0
        self._active_job_seen = False
        self.current_task_reader = None
        self._robot_job = None
        self._room_pass_timeline = None
        self._room_pass_at = 0.0
        self._job_epoch = 0
        self._job_context = None

    async def async_load_history(self):
        await self.automation_evidence.load()
        if self.history_store:
            data = await self.history_store.async_load()
            if isinstance(data, dict) and isinstance(data.get('records'), list):
                self.history = HistoryTracker(data['records'])
                prune_maps(self.history.records, self.map_cache)
                if not self.map_cache:
                    await self.history_store.async_save({'records':self.history.records})

        if self.native_history:
            await self.native_history.load()

    async def async_load_map(self):
        if not self.map_cache:
            await self.map_store.async_remove()
            return
        try:
            data = await self.map_store.async_load()
            if not isinstance(data, dict): return
            png = base64.b64decode(data['png'], validate=True)
            m = data['snapshot']
            if len(png)>8_000_000 or not png.startswith(b'\x89PNG\r\n\x1a\n') or not isinstance(m,dict): return
            m['rooms'] = {int(k):v for k,v in m['rooms'].items()}
            if not isinstance(m['map_id'],int) or m['map_id']<=0: return
            self.map_snapshot, self.map_png = m,png
            self.map_updated = datetime.fromisoformat(data['updated'])
            self.map_cached = True
        except (ValueError, TypeError, KeyError, OSError):
            _LOGGER.debug('Could not restore saved Narwal map')

    def _save_map(self):
        if self.map_cache and self.map_png:
            self.map_store.async_delay_save(lambda: {'png':base64.b64encode(self.map_png).decode('ascii'), 'snapshot':self.map_snapshot, 'updated':self.map_updated.isoformat()}, 3)

    async def _auto_map(self):
        while not self.stop_event.is_set():
            await asyncio.sleep(10)
            now = time.monotonic()
            if not self.ready or not self.base_is_fresh() or self.control_lock.locked():
                continue
            active_id = self.base.get('map_id')
            task = task_code(self.base,1)
            if task_code(self.base,2)==1 or task not in (1,*ACTIVE_TASKS,10):
                continue
            mismatch = not self.map_snapshot or self.map_cached or self.map_snapshot.get('map_id') != active_id
            interval = 30 if mismatch or task in (*ACTIVE_TASKS,10) else 900
            if active_id and (not self.map_last_attempt or now-self.map_last_attempt>=interval):
                try:
                    await self.async_fetch_map()
                except HomeAssistantError:
                    self.map_error = 'Automatic map refresh failed; last map retained'
                    self.notify()
            # Saved maps are much less volatile; fetch initially, after a floor change,
            # or every 30 minutes while idle. Back off failures for five minutes.
            if task != 1 or not self.base_is_fresh() or self.control_lock.locked():
                continue
            active_id = self.base.get('map_id')
            due = not self.saved_maps_loaded or self.saved_maps_active_id != active_id
            if active_id and self.capability_flags.get('multi_map') is not False and (not self.saved_maps_last_attempt or time.monotonic()-self.saved_maps_last_attempt >= (300 if due else 1800)):
                try:
                    await self.async_fetch_saved_maps()
                except HomeAssistantError:
                    pass  # retain last successful saved list

    def _clear_working(self):
        self._dock_values.clear()
        self._dock_room = None
        self._stream_request_at = None
        self._stream_misses = 0
        self.working.clear()
        self._work_seen.clear()
        self.work_at = 0.0
        self._stream_started = None
        self._work_field_numbers = []

    def _fresh_working(self, now):
        # Each field expires independently. Room-only messages must not renew
        # the age of an earlier area, timer or progress sample.
        return {key: value for key, value in self.working.items()
                if now - self._work_seen[key] <= WORK_MAX_AGE}

    def _cleaning_at_station(self):
        return (self.profile.product_id in STREAM_PRODUCT_IDS
                and task_code(self.base, 1) in ACTIVE_TASKS
                and self.base.get("station_contact_code") in (2, 3))

    def _remember_dock_readings(self):
        # Presentation only. Never renew timestamps, history or pass evidence.
        if not self.base.get("map_id") or not self._cleaning_at_station():
            return
        readings = cleaning_values(self.base, self.working)
        for key in ("cleaning_area", "cleaning_elapsed", "cleaning_progress"):
            if key in readings:
                self._dock_values[key] = readings[key]
        if self.map_snapshot and self.base["map_id"] == self.map_snapshot["map_id"]:
            room = self.working.get("cleaning_zone_id")
            if room in self.map_snapshot["rooms"]:
                self._dock_room = room
            elif self.display_at and self.display_room in self.map_snapshot["rooms"]:
                self._dock_room = self.display_room

    def _history_observe(self):
        if not self.history_enabled or not self.base_is_fresh():
            return
        # Do not interpret a previous task's working telemetry as a new session.
        working = self._fresh_working(time.monotonic())
        if self.history.observe(self.base, working, datetime.now(timezone.utc)):
            last = self.history.records[-1]
            if self.map_cache and self._history_map_pending and self._history_map_pending[0] == last['started_at']:
                last['map_archive'] = self._history_map_pending[1]
            self._history_map_pending = None
            prune_maps(self.history.records, self.map_cache)
            self.history_store.async_delay_save(lambda: {'records':self.history.records}, 2)
            if self.native_history:self.native_history.request_after_clean()
            if self._consumables_task is None or self._consumables_task.done():
                self._consumables_task = self.entry.async_create_background_task(
                    self.hass, self._refresh_after_clean(), "Narwal post-clean consumables")

    async def _refresh_after_clean(self):
        """Allow cloud accounting to settle and respect existing failure backoff."""
        await asyncio.sleep(120)
        if self.stop_event.is_set() or not self.coordinator.last_update_success:
            return
        now = time.monotonic()
        if now - self._last_post_clean_read < 900:
            return
        self._last_post_clean_read = now
        await self.coordinator.async_request_refresh()

    def supports_command(self, command):
        return (command not in PREFERENCE_COMMANDS or self.profile.cleaning(self.capability_flags)['configured_cleaning']) and command_supported(command, self.capability_flags)

    def capability_info(self):
        return {'status': capability_state(self.capability_flags, self.capability_updated),
                'flags': dict(self.capability_flags), 'response_fields': list(self.capability_fields),
                'last_success': self.capability_updated, 'last_error': self.capability_error,
                'model_profile': self.profile.info(self.capability_flags)}

    async def _discover_capabilities(self):
        # Read-only, no wake, no command retry; share the existing command lock.
        next_attempt = 0.0
        while not self.stop_event.is_set():
            if (time.monotonic() >= next_attempt and self.base_is_fresh()
                    and not self.control_lock.locked()):
                next_attempt = time.monotonic() + 900
                if FEATURE_TOPIC + '/response' not in self.control_subscriptions:
                    self.capability_error = 'Feature response subscription unavailable'
                else:
                    try:
                        async with self.control_lock:
                            result = await self._exchange(FEATURE_TOPIC)
                        self.capability_flags = result['flags']
                        self.capability_fields = result['response_fields']
                        self.capability_updated = datetime.now(timezone.utc).isoformat()
                        self.capability_error = None
                        next_attempt = time.monotonic() + 21600
                    except HomeAssistantError:
                        self.capability_error = 'No valid feature reply; previous flags retained'
                self.notify()
            with suppress(asyncio.TimeoutError):
                await asyncio.wait_for(self.stop_event.wait(), 10)

    def setting_supported(self,key):
        gate = FEATURE_GATES.get(key)
        return key in SPECS and (not gate or self.capability_flags.get(gate) is not False)

    def settings_available(self,key):
        return bool(self.settings_enabled and self.ready and self.settings_at
                    and time.monotonic()-self.settings_at <= 1200
                    and key in self.settings_seen and self.setting_supported(key))

    def settings_write_ready(self,key):
        return bool(self.settings_available(key) and SET_CONFIG+'/response' in self.control_subscriptions
                    and self.base_is_fresh() and task_code(self.base,1)==1
                    and task_code(self.base,2)!=1 and self.base.get('station_contact_code') in (2,3)
                    and not self.base.get('parallel_task_unknown')
                    and not any(t!=1 for t in self.base.get('parallel_tasks',[])))

    async def _read_settings_locked(self):
        try:
            result = await self._exchange(GET_CONFIG)
        except HomeAssistantError:
            self.settings_error = 'No valid configuration reply'
            self.notify()
            raise
        self.settings_values = result['values']
        self.settings_seen.update(self.settings_values)
        self.settings_fields = result['fields']
        self.settings_updated = datetime.now(timezone.utc).isoformat()
        self.settings_at = time.monotonic()
        self.settings_error = None
        self.notify()
        return self.settings_values

    async def async_refresh_settings(self):
        if not self.settings_enabled:
            raise ServiceValidationError('Robot settings are not enabled.')
        async with self.control_lock:
            return await self._read_settings_locked()

    async def _poll_settings(self):
        next_attempt=0.0
        while not self.stop_event.is_set():
            if (self.base_is_fresh() and not self.control_lock.locked()
                    and time.monotonic() >= next_attempt
                    and (not self.settings_at or time.monotonic()-self.settings_at>=900)
                    and GET_CONFIG+'/response' in self.control_subscriptions):
                next_attempt=time.monotonic()+120
                try:
                    await self.async_refresh_settings()
                except HomeAssistantError:
                    pass
            with suppress(asyncio.TimeoutError):
                await asyncio.wait_for(self.stop_event.wait(),10)

    @single_flight(action_key)
    async def async_set_setting(self,key,value):
        if not self.settings_enabled or not self.setting_supported(key) or key not in self.settings_seen:
            raise ServiceValidationError('Setting not enabled or not yet reported by this device.')
        try:
            payload=encode_setting(key,value)
        except ValueError as err:
            raise ServiceValidationError(str(err)) from None
        async with self.control_lock:
            before=await self._read_settings_locked()
            if not self.setting_supported(key):
                raise ServiceValidationError('Setting explicitly unsupported.')
            # A previously reported bool or zero-valued volume may disappear on the wire.
            # Do not assume a default; permit an explicit write only to a known setting.
            if before.get(key) == value and key in before:
                return
            await self._fresh_idle()
            self.control_last_result={'command':'set_config','setting':key,'outcome':'pending'}
            try:
                reply=await self._exchange(SET_CONFIG,payload)
            except HomeAssistantError:
                self.settings_at=0.0
                self.control_last_result['outcome']='unconfirmed'
                self.notify()
                raise
            if reply.get('result_code')!=1:
                self.control_last_result['outcome']='rejected'
                self.notify()
                raise HomeAssistantError('Narwal rejected setting change.')
            self.settings_at=0.0
            self.control_last_result['outcome']='acknowledged_not_verified'
            self.notify()
            await asyncio.sleep(2)
            after=await self._read_settings_locked()
            if key not in after or after[key]!=value:
                raise HomeAssistantError('Narwal acknowledged the change, but read-back did not explicitly confirm it. Check the app before retrying.')
            self.control_last_result['outcome']='confirmed'
            self.notify()

    def start(self):
        if self.native_history:self.native_history.start()
        self.task = self.entry.async_create_background_task(self.hass, self._run(), 'narwal MQTT status')
        self.capability_task = self.entry.async_create_background_task(self.hass, self._discover_capabilities(), 'narwal feature discovery')
        if self.settings_enabled:
            self.settings_task = self.entry.async_create_background_task(self.hass,self._poll_settings(),'narwal config discovery')
        if self.plans:
            self.plans.start()
        if self.maps_enabled and self.controls_enabled:
            self.current_task_reader = self.entry.async_create_background_task(self.hass, self._poll_current_task(), 'narwal current cleaning task')
        if self.map_auto:
            self.map_task = self.entry.async_create_background_task(self.hass, self._auto_map(), 'narwal map refresh')

    async def stop(self):
        if self._consumables_task:
            self._consumables_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._consumables_task
        if self.native_history:await self.native_history.stop()
        if self.plans:
            await self.plans.stop()
        self.stop_event.set()
        self.changed.set()
        if self.settings_task:
            self.settings_task.cancel()
            with suppress(asyncio.CancelledError):
                await self.settings_task
        if self.capability_task:
            self.capability_task.cancel()
            with suppress(asyncio.CancelledError):
                await self.capability_task
        if self.current_task_reader:
            self.current_task_reader.cancel()
            with suppress(asyncio.CancelledError):
                await self.current_task_reader
        if self.map_task:
            self.map_task.cancel()
            with suppress(asyncio.CancelledError):
                await self.map_task
        if self.task:
            with suppress(asyncio.CancelledError):
                await self.task
        if self.automation_evidence.store:
            await self.automation_evidence.store.async_save(self.automation_evidence.snapshot())
        if self.history_store:
            await self.history_store.async_save({"records":self.history.records})
        if self.map_cache and self.map_png:
            await self.map_store.async_save({"png":base64.b64encode(self.map_png).decode("ascii"), "snapshot":self.map_snapshot, "updated":self.map_updated.isoformat()})

    def add_listener(self, listener):
        self.listeners.add(listener)
        return lambda: self.listeners.discard(listener)

    def add_map_listener(self, listener):
        self.map_listeners.add(listener)
        return lambda: self.map_listeners.discard(listener)

    def _notify_map(self):
        for listener in tuple(self.map_listeners):
            listener()

    def notify(self):
        for listener in tuple(self.listeners):
            listener()
        self._notify_map()

    def _dispatch(self, callback, *args):
        with suppress(RuntimeError):
            self.loop.call_soon_threadsafe(callback, *args)

    def _connection(self, client, success, auth_failure):
        if client is not self.client or self.stop_event.is_set():
            return
        if not success and self.connected:
            self.disconnects += 1
        self.connected = success
        self.setup_failed = not success
        self._clear_working()
        self._active_job = None  # Task identity cannot be confirmed across a reconnect.
        self._clear_robot_job()
        self.connected_at = None
        self.pending = None
        self.ready = False
        self.base_confirmed = False
        self.settings_at = 0.0
        self.subscriptions.clear()
        self.control_subscriptions.clear()
        self.display_subscribed = False
        self.display_at = 0.0
        self.display_stamp = None
        self.display_trail = []
        self.native_trail.clear()
        self._cancel_control()
        self.connection_state = 'Subscribing' if success else 'Disconnected'
        if not success:
            self.automation_events.disconnected()
            self.last_error = 'MQTT connection rejected or lost'
            self.refresh_auth |= auth_failure
        self.changed.set()
        self.notify()

    def _subscribed(self, client, topic, success):
        if client is not self.client or not self.connected:
            return
        if not success:
            self.subscription_failures += 1
        if topic == DISPLAY_TOPIC:
            self.display_subscribed = success
            return
        if topic in self.control_responses:
            if success:
                self.control_subscriptions.add(topic)
            self.changed.set()
            self.notify()
            return
        if success:
            self.subscriptions.add(topic)
        else:
            self.last_error = 'MQTT subscription rejected'
            self.setup_failed = True
            self.connected = False
            self.changed.set()
            return
        if self.subscriptions == set((*TOPICS, RESPONSE)):
            self.ready = True
            self.connection_state = 'Connected'
            self.connected_at = time.monotonic()
            self.last_error = None
        self.changed.set()
        self.notify()

    def _message(self, client, topic, payload, corr):
        if client is not self.client or not self.connected or self.stop_event.is_set():
            return
        if topic == DISPLAY_TOPIC:
            self._display_message(payload)
            return
        if self.control_pending is not None:
            expected_topic, expected_corr, future = self.control_pending
            if topic == expected_topic == INFO_TOPIC + "/response" and corr != expected_corr:
                self.filter_unmatched_replies += 1
            if topic == expected_topic and corr == expected_corr and not future.done():
                if topic == INFO_TOPIC + '/response':
                    future.set_result(payload)
                    return
                try:
                    decoded = (payload if topic in (MAP_TOPIC + "/response", SAVED_MAP_TOPIC + "/response", CURRENT_TASK_TOPIC + "/response", TIMELINE_TOPIC + "/response") else decode_features(payload) if topic == FEATURE_TOPIC + "/response" else decode_config(payload) if topic == GET_CONFIG + "/response" else decode_response(payload) if topic == RESPONSE else decode_command_result(payload))
                    if topic == RESPONSE and decoded.get("result_code") == 1 and decoded.get("base_status"):
                        self._store_base(decoded["base_status"])
                    future.set_result(decoded)
                except (ValueError, TypeError, OverflowError, IndexError):
                    future.set_result(None)
                return
        if topic in self.control_responses:
            return
        if topic == RESPONSE and (self.pending is None or corr != self.pending):
            return
        self.message_counts[topic] += 1
        try:
            if topic == RESPONSE:
                self.pending = None
                decoded = decode_response(payload)
                if decoded.get('result_code') != 1 or not decoded.get('base_status'):
                    self._status_failed('Status request rejected or empty')
                    self.notify()
                    return
                data = decoded['base_status']
                self._record_status_rtt()
            else:
                data = decode_status(topic, payload)
            now = time.monotonic()
            if topic == TOPICS[1]:
                self._work_field_numbers = data.get("field_numbers", [])[:32]
                if not any(key != 'field_numbers' for key in data):
                    return
                if task_code(self.base, 1) not in ACTIVE_TASKS:
                    self._clear_working()
                for key, value in data.items():
                    if key != "field_numbers":
                        self.working[key] = value
                        self._work_seen[key] = now
                self.work_at = now
                if self._cleaning_at_station():
                    self._remember_dock_readings()
                else:
                    for key in cleaning_values(self.base, data):
                        self._dock_values.pop(key, None)
                    if data.get("cleaning_zone_id"):
                        self._dock_room = None
                if any(key in data for key in METRIC_FIELDS):
                    self._stream_misses = 0
                    if self._stream_request_at is not None:
                        self._stream_result = "Metrics received"
            else:
                if not any(key in data for key in ('battery_percentage','robot_task_status_fields','station_contact_code','clean_water_tank_code','dirty_water_tank_code','charging_status_code','fan_level_code','mop_humidity_code')):
                    return
                self._store_base(data)
                # A pending poll can block the periodic check. Recheck once
                # its matching reply has supplied a fresh task and contact state.
                if topic == RESPONSE:
                    self._recover_cleaning_stream(time.monotonic())
                return  # _store_base already observes and notifies
            self._history_observe()
            self.last_message = datetime.now(timezone.utc).isoformat()
            self.last_error = None
            self.notify()
        except (ValueError, TypeError, OverflowError, IndexError):
            self.decode_errors += 1
            if topic == RESPONSE:
                self._status_failed('Invalid status response')
                self.notify()

    def _display_message(self, payload):
        # DisplayMap does not include a map id; accept only against a recent
        # matching base-status map and an actual current static map snapshot.
        try:
            data=decode_display(payload)
            self.display_count+=1
            self.display_trajectory_bytes=max(self.display_trajectory_bytes,data['trajectory_bytes'])
            now=time.monotonic()
            if (not self.map_auto or not self.base_is_fresh() or now-self.base_at>30
                or self.map_cached or not self.map_snapshot or not self.display_grid
                or self.base.get('map_id')!=self.map_snapshot['map_id']
                or task_code(self.base,1) not in (*ACTIVE_TASKS,10)
                or data['map_type'] not in (None,0,2) or now-self.display_at<1): return
            if data['timestamp'] and self.display_stamp and data['timestamp']<=self.display_stamp: return
            pos=project(data['position'], self.display_grid, self.map_snapshot.get('vector_map'))
            if pos is None: return
            self.display_position=pos
            previous = self.native_trail.points
            self.native_trail.update(data['trajectory'])
            if self.native_trail.points and (not previous or self.native_trail.points[-1] != previous[-1]):
                self._native_advanced_at = now
            if self.display_at and now-self.display_at>10 and self.display_trail and self.display_trail[-1] is not None: self.display_trail.append(None)
            if not self.display_trail or pos!=self.display_trail[-1]: self.display_trail=(self.display_trail+[pos])[-600:]
            self.display_room=data['room'] if data['room'] in self.map_snapshot['rooms'] else None
            if self.display_room is not None and not self._cleaning_at_station():
                self._dock_room = None
            self.display_at=now
            self.display_stamp=data['timestamp']
            self._notify_map()
        except (ValueError, TypeError, OverflowError, IndexError, KeyError):
            self.decode_errors+=1

    def display_overlay(self):
        if (not self.base_is_fresh() or self.map_cached or not self.map_snapshot
                or self.base.get('map_id')!=self.map_snapshot['map_id']
                or task_code(self.base,1) not in (*ACTIVE_TASKS,10)):
            return None
        fresh = self.display_at and time.monotonic()-self.display_at<=15
        native = self.native_trail.points
        if not fresh and not native and len(self.display_trail) < 2:
            return None
        # A stalled native window must not hide continuing position updates.
        # Keep the original path for recovery. Never join the two data sources.
        if (native and not self._cleaning_at_station() and len(self.display_trail) >= 2
                and self.display_at - self._native_advanced_at > 15):
            native = []
        if native:
            vector = self.map_snapshot.get('vector_map')
            cached = self._trail_projection
            if cached is None or cached[0] is not native or cached[1] is not self.display_grid or cached[2] is not vector:
                projected = [project(p,self.display_grid,vector) for p in native]
                drawable = any(a and b and a != b for a, b in zip(projected, projected[1:]))
                cached = (native, self.display_grid, vector, projected, drawable)
                self._trail_projection = cached
            trail = cached[3]
            if not cached[4] and len(self.display_trail) >= 2:
                native = []
                trail = self.display_trail
        else:
            self._trail_projection = None
            trail = self.display_trail
        return {'position':self.display_position if fresh else None, 'trail':trail,
                'room':self.display_room if fresh and not self._cleaning_at_station() else None,
                'trajectory_source':'native' if native else 'observed',
                'trajectory_recovered':bool(native and self.native_trail.recovered)}

    def _store_base(self, data):
        task = task_code(data, 1)
        if self.base and (
            task != task_code(self.base, 1) or data.get('map_id') != self.base.get('map_id')
            or (task not in ACTIVE_TASKS and task_code(data, 12) != task_code(self.base, 12))
        ):
            self._clear_working()
        if (self.history_enabled and self.map_cache and self.history.active and self.base_is_fresh()
                and not self.map_cached and self.map_snapshot and self.base.get('map_id') == self.map_snapshot['map_id']
                and task_code(self.base, 1) in (*ACTIVE_TASKS, 10)
                and (task_code(data, 1) not in (*ACTIVE_TASKS, 10) or data.get('map_id') != self.base.get('map_id'))):
            archive = capture_map(self.map_snapshot, self.display_grid, self.native_trail.points, self.native_trail.recovered)
            if archive:
                self._history_map_pending = (self.history.active['started_at'], archive)
        if (data.get("map_id") != (self.base or {}).get("map_id") or
                (task_code(data,1) in (*ACTIVE_TASKS,10)) != (task_code(self.base,1) in (*ACTIVE_TASKS,10))):
            self.map_trail = []
            self.map_trail_key = None
            self.display_trail = []
            self.native_trail.clear()
            self.display_at = 0.0
            self.display_stamp = None
        self._observe_active_job(data)
        self.base, self.base_at = data, time.monotonic()
        self._remember_dock_readings()
        self.base_confirmed = True
        self.consecutive_status_failures = 0
        self.silent_recovery_attempted = False
        self.last_error = None
        self.last_base_update = datetime.now(timezone.utc).isoformat()
        self.last_message = self.last_base_update
        if self.base_is_fresh():
            self.profile.observe(data)
            now = datetime.now(timezone.utc)
            self.automation_events.observe(data, now)
            self.automation_evidence.tick(now)
            tracked=self.automation_evidence.pending
            if tracked and tracked['status']=='assignment_observed' and data.get('map_id') and data['map_id']!=tracked['map_id']:
                self.automation_evidence.finish_plan('assignment_mismatch')
        self._history_observe()
        self.notify()

    def _cancel_control(self):
        if self.control_pending is not None:
            _, _, future = self.control_pending
            if not future.done():
                future.set_result(None)

    def _make_client(self, account, token):
        client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
                             client_id=f'app_{account}_{uuid.uuid4()}', protocol=mqtt.MQTTv5,
                             reconnect_on_failure=False)
        client.username_pw_set(account, token)
        client.tls_set_context(ssl.create_default_context())
        client.connect_timeout = 10
        pending_subs = {}
        prefix = self.prefix
        def on_connect(c, userdata, flags, reason, props):
            success = not reason.is_failure
            self._dispatch(self._connection, c, success, reason.value in (134,135))
            if success:
                for topic in (*TOPICS, RESPONSE, *sorted(self.control_responses), *((DISPLAY_TOPIC,) if self.map_auto else ())):
                    rc, mid = c.subscribe(prefix + topic, qos=1)
                    if rc == mqtt.MQTT_ERR_SUCCESS:
                        pending_subs[mid] = topic
                    else:
                        self._dispatch(self._subscribed, c, topic, False)
        def on_subscribe(c, userdata, mid, reasons, props):
            topic = pending_subs.pop(mid, None)
            if topic:
                self._dispatch(self._subscribed, c, topic, bool(reasons) and all(not r.is_failure for r in reasons))
            else:
                self._dispatch(self._watch_ack, c, mid, bool(reasons) and all(not r.is_failure for r in reasons))
        def on_message(c, userdata, msg):
            if msg.topic.startswith(prefix):
                topic = msg.topic[len(prefix):]
                if topic == RESET_TOPIC:
                    if not msg.retain and self._watch_timer is not None and len(msg.payload) <= 2048:
                        # Discard framing on the MQTT thread. Only numeric lists cross to HA.
                        try:
                            ids = decode_attention(msg.payload)
                        except ValueError:
                            ids = None
                        self._dispatch(self._watch_received, c, ids)
                    return
                if len(msg.payload) > (2_000_000 if topic == MAP_TOPIC+"/response" else 65536):
                    return
                if topic in (*TOPICS, RESPONSE, *self.control_responses) or (self.map_auto and topic==DISPLAY_TOPIC):
                    # Retained pushes may predate this MQTT session; never use them as fresh evidence.
                    if msg.retain:
                        self._dispatch(self._retained_message, c)
                        return
                    corr = getattr(msg.properties,'CorrelationData',None)
                    self._dispatch(self._message,c,topic,bytes(msg.payload),bytes(corr) if corr is not None else None)
        def on_disconnect(c, userdata, flags, reason, props):
            self._dispatch(self._connection,c,False,reason.value in (134,135))
        client.on_connect = on_connect
        client.on_subscribe = on_subscribe
        client.on_message = on_message
        client.on_disconnect = on_disconnect
        return client

    def _retained_message(self, client):
        if client is self.client:
            self.rejected_retained_messages += 1

    @staticmethod
    def _open(client, broker):
        result = client.connect(broker,8883,keepalive=30)
        if result != mqtt.MQTT_ERR_SUCCESS:
            raise ConnectionError("MQTT socket setup failed")
        client.loop_start()

    @staticmethod
    def _close(client):
        try:
            client.disconnect()
        finally:
            client.loop_stop()

    def _status_failed(self, reason):
        self.status_failures += 1
        # A valid newer push proves the robot is responding even if the
        # correlated poll did not return. Count the miss but don't degrade.
        if self.base_confirmed and self.base_at > self.last_request:
            return
        self.consecutive_status_failures += 1
        self.last_error = reason

    def _record_status_rtt(self):
        elapsed = max(0, (time.monotonic()-self.last_request)*1000)
        self.last_status_rtt_ms = round(elapsed)
        avg = self.average_status_rtt_ms
        self.average_status_rtt_ms = round(elapsed if avg is None else avg*.8+elapsed*.2)

    def connection_health(self):
        now = time.monotonic()
        mode, interval = polling_policy(self.base, self.consecutive_status_failures)
        if not self.ready:
            mode = 'Disconnected'
        due = max(self.last_request, self.base_at) + interval
        return {'mqtt_connection': self.connection_state,
                'cloud_authentication': self.cloud.auth_state,
                'last_authentication': self.cloud.last_auth_at,
                'authentication_failures': self.cloud.auth_failures,
                'last_successful_status': self.last_base_update,
                'last_status_response_ms': self.last_status_rtt_ms,
                'average_status_response_ms': self.average_status_rtt_ms,
                'connection_uptime_seconds': int(max(0, now-self.connected_at)) if self.connected_at is not None and self.ready else None,
                'reconnect_attempts': self.reconnects, 'silent_recoveries': self.silent_recoveries,
                'connection_failures': self.connection_failures, 'disconnects': self.disconnects, 'subscription_failures': self.subscription_failures,
                'retained_messages_ignored': self.rejected_retained_messages,
                'base_age_seconds': int(max(0, now-self.base_at)) if self.base_at else None,
                'working_status_messages': self.message_counts[TOPICS[1]],
                'working_age_seconds': int(now-self.work_at) if self.work_at else None,
                'working_fields': sorted(self._fresh_working(now)),
                'working_field_numbers': self._work_field_numbers,
                'stream_requests': self._stream_requests,
                'stream_result': self._stream_result,
                'stream_last_check': self._stream_check,
                'robot_task_code': task_code(self.base, 1),
                'station_contact_code': self.base.get('station_contact_code'),
                'charging_status_code': self.base.get('charging_status_code'),
                'map_image_available': bool(self.map_png),
                'map_error': self.map_error,
                'display_map_subscribed': self.display_subscribed,
                'display_map_messages': self.display_count,
                'live_position_age_seconds': int(now-self.display_at) if self.display_at else None,
                'native_trail_points': len(self.native_trail.points),
                'observed_trail_points': len(self.display_trail),
                'decode_errors': self.decode_errors,
                'cloud_read_retries': self.cloud.read_retries,
                'status_requests': self.status_requests, 'failed_status_requests': self.status_failures,
                'consecutive_status_failures': self.consecutive_status_failures,
                'polling_mode': mode, 'poll_interval_seconds': interval if self.ready else None,
                'next_poll_in_seconds': max(0, int(due-now)) if self.ready and not self.pending and not self.control_lock.locked() else None,
                'retry_in_seconds': max(0, int(self.retry_at-now)) if self.retry_at is not None else None,
                'status_request_pending': self.pending is not None,
                'command_channel_busy': self.control_lock.locked(), 'actions_in_flight':len(self._actions_in_flight),
                'map_renders': self.map_renders, 'map_render_cache_hits': self.map_render_hits}

    def _recover_cleaning_stream(self, now):
        """Ask only a supported robot already cleaning for a short telemetry stream."""
        reason = None
        if self.profile.product_id not in STREAM_PRODUCT_IDS:
            reason = "Outside supported stream profiles"
        elif not self.connected or not self.client or self.stop_event.is_set():
            reason = "Connection unavailable"
        elif not self.base_is_fresh() or now - self.base_at > 15:
            reason = "Waiting for fresh status"
        elif task_code(self.base, 1) not in ACTIVE_TASKS:
            reason = "Outside cleaning task"
        elif task_code(self.base, 2) == 1:
            reason = "Paused"
        elif self.base.get("station_contact_code") in (2, 3):
            reason = "Station contact"
        if reason:
            self._stream_check = reason
            self._stream_started = None
            return
        if self._stream_started is None:
            self._stream_started = now
        # Room-only messages must not renew the metric timer.
        latest = max([self._stream_started] + [self._work_seen.get(k, 0) for k in METRIC_FIELDS])
        # Only renew a stream we requested and saw respond during this clean.
        renew = (self._stream_request_at is not None
                 and self._stream_request_at >= self._stream_started
                 and 45 <= now - self._stream_request_at < 60
                 and self._stream_result == "Metrics received")
        if now - latest < 15 and not renew:
            self._stream_check = "Recent metrics" if latest > self._stream_started else "Waiting 15 seconds"
            return
        if self.control_lock.locked() or self.control_pending is not None or self.pending is not None:
            self._stream_check = "Request in progress"
            return
        backoff = min(300, 25 * 2 ** max(0, self._stream_misses - 1))
        if self._stream_request_at is not None and now - self._stream_request_at < backoff:
            self._stream_check = "Retry delay"
            return
        self._stream_check = "Renewal attempted" if renew else "Send attempted"
        self._stream_request_at = now
        self._stream_misses = min(5, self._stream_misses + 1)
        self._stream_requests += 1
        # MQTT ActiveRobotPublish_Request durations in ms (nadavbau/narwal-integration).
        durations = pb_int(1, 2000) + pb_int(3, 2000)
        if self.map_auto and self.display_subscribed:
            durations += pb_int(2, 2000)
        body = blob(1, durations) + pb_int(2, 60000)
        try:
            props = Properties(PacketTypes.PUBLISH)
            props.ResponseTopic = self.prefix + PUBLISH_TOPIC + "/response"
            props.CorrelationData = pb_string(1, str(uuid.uuid4())) + pb_int(3, 0) + pb_int(4, int(time.time()*1000))
            result = self.client.publish(self.prefix + PUBLISH_TOPIC,
                                         auth_frame(self.cloud.user_uuid) + body, qos=0, properties=props)
            self._stream_result = "Requested" if result.rc == mqtt.MQTT_ERR_SUCCESS else "Send failed"
        except (ValueError, TypeError, OSError, RuntimeError):
            self._stream_result = "Send failed"

    def _request(self):
        correlation = pb_string(1,str(uuid.uuid4())) + pb_int(3,0) + pb_int(4,int(time.time()*1000))
        props = Properties(PacketTypes.PUBLISH)
        props.ResponseTopic = self.prefix + RESPONSE
        props.CorrelationData = correlation
        self.pending = correlation
        self.last_request = time.monotonic()
        self.status_requests += 1
        result = self.client.publish(self.prefix+REQUEST, auth_frame(self.cloud.user_uuid), qos=0, properties=props)
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            self.pending = None
            self._status_failed('Status request could not be sent')

    async def _exchange(self, topic, request=b''):
        """Send one request; require an exact response topic and correlation."""
        if not self.ready or self.client is None or self.stop_event.is_set():
            raise HomeAssistantError('Narwal MQTT is not connected.')
        if self.control_pending is not None:
            raise HomeAssistantError('Another Narwal request is already in progress.')
        response = topic + '/response'
        if response != RESPONSE and response not in self.control_subscriptions:
            raise HomeAssistantError('Narwal command response subscription is not ready.')
        correlation = pb_string(1,str(uuid.uuid4())) + pb_int(3,0) + pb_int(4,int(time.time()*1000))
        props = Properties(PacketTypes.PUBLISH)
        props.ResponseTopic = self.prefix + response
        props.CorrelationData = correlation
        future = self.loop.create_future()
        self.control_pending = (response, correlation, future)
        try:
            result = self.client.publish(self.prefix+topic, auth_frame(self.cloud.user_uuid) + request, qos=0, properties=props)
            if result.rc != mqtt.MQTT_ERR_SUCCESS:
                raise HomeAssistantError('Narwal request could not be sent.')
            try:
                decoded = await asyncio.wait_for(future, 5 if topic in (CURRENT_TASK_TOPIC,TIMELINE_TOPIC) else 30 if topic in (MAP_TOPIC, GET_CONFIG, SAVED_MAP_TOPIC) else 20)
            except asyncio.TimeoutError:
                decoded = None
            if decoded is None:
                raise HomeAssistantError('No matching Narwal reply. Outcome unknown; check the robot before retrying.')
            return decoded
        finally:
            self.control_pending = None

    def preference_available(self, command):
        topic = self.enabled_commands.get(command)
        return bool(self.preferences_enabled and self.supports_command(command) and topic and topic + '/response' in self.control_subscriptions
                    and self.base_is_fresh() and command_allowed(command, self.base)[0])

    @single_flight(action_key)
    async def async_control(self, command, value=None, *, return_to_dock=False, clear_paused=False):
        if clear_paused and (command != 'stop' or return_to_dock):
            raise ServiceValidationError('Clearing a paused job requires stop only.')
        if return_to_dock and (command != "stop" or not self.supports_command("dock") or "dock" not in self.enabled_commands):
            raise ServiceValidationError("Stop and dock is unavailable on this robot.")
        if command not in self.enabled_commands or not self.supports_command(command):
            raise ServiceValidationError('This Narwal control is not enabled or is explicitly unsupported.')
        try:
            payload = command_payload(command, value)
        except ValueError as err:
            raise ServiceValidationError(str(err)) from None
        async with self.control_lock:
            if not self.supports_command(command):
                raise ServiceValidationError('This Narwal control is explicitly unsupported.')
            # Avoid using cached state to authorize actions. No wake or retry.
            self.pending = None
            before = await self._exchange(REQUEST)
            base = before.get('base_status')
            if before.get('result_code') != 1 or not base:
                raise HomeAssistantError('Could not verify fresh robot status. No control command sent.')
            if clear_paused and not paused_at_dock(base):
                raise ServiceValidationError('Robot is no longer paused at the dock. No stop sent.')
            allowed, reason = command_allowed(command, base)
            if not allowed:
                raise ServiceValidationError(reason)
            if command in PREFERENCE_COMMANDS and base.get(PREFERENCE_FIELDS[command]) == PREFERENCE_OPTIONS[command][value]:
                self.control_last_result = {'command': command, 'requested_value': value, 'outcome': 'already_set'}
                self.notify()
                return
            self.control_last_result = {'command': command, 'outcome': 'pending', **({'requested_value': value} if value is not None else {})}
            try:
                reply = await self._exchange(COMMANDS[command], payload)
            except HomeAssistantError:
                self.control_last_result = {'command': command, 'outcome': 'unconfirmed', **({'requested_value': value} if value is not None else {})}
                raise
            self.control_last_result = {'command': command, **reply, **({'requested_value': value} if value is not None else {})}
            if reply.get('result_code') != 1:
                # Narwal ServiceResult.STATION_BAG_UNINSTALL (issue #4).
                if command == 'empty_dustbin' and reply.get('result_code') == 27:
                    raise HomeAssistantError(
                        "Narwal rejected dust collection (result 27). The dock reports that the "
                        "station dust bag is missing. Check that the bag is installed and seated correctly."
                    )
                raise HomeAssistantError(f"Narwal rejected {command} (result {reply.get('result_code')}).")
            if command in ('stop', 'dock') and task_code(base,1) in CLEANING:
                self.automation_events.interrupt(command)
            # Re-read state once, but never resend a physical action.
            await asyncio.sleep(2)
            after = None
            if self.ready and not self.stop_event.is_set():
                try:
                    after = await self._exchange(REQUEST)
                except HomeAssistantError:
                    self.last_error = 'Command acknowledged; status refresh failed'
            if clear_paused:
                current = (after or {}).get('base_status') or {}
                verified = bool(after and after.get('result_code') == 1 and task_code(current, 1) == 1
                                and task_code(current, 2) != 1)
                self.control_last_result['outcome'] = 'confirmed' if verified else 'acknowledged_not_verified'
                self.notify()
                if not verified:
                    raise HomeAssistantError('Stop acknowledged, but Idle is not confirmed. Check the Narwal app before retrying.')
                return
            if return_to_dock:
                await self._dock_after_stop(after)
                return
            if command in PREFERENCE_COMMANDS:
                # Never set an optimistic value: require a successful readback.
                verified = bool(after and after.get('result_code') == 1 and
                    (after.get('base_status') or {}).get(PREFERENCE_FIELDS[command]) == PREFERENCE_OPTIONS[command][value])
                self.control_last_result['outcome'] = 'confirmed' if verified else 'acknowledged_not_verified'
                self.notify()
                if not verified:
                    raise HomeAssistantError('Narwal acknowledged the preference but its new value was not verified. Check the app before retrying.')
            self.notify()

    async def _dock_after_stop(self, after):
        """Called under the control lock after acknowledged force_end.

        Never recall a robot still cleaning or send a second stop/recall.
        """
        self.control_last_result = {'command': 'stop_and_dock', 'outcome': 'stop_acknowledged'}
        try:
            for attempt in range(3):
                if not self.ready or self.stop_event.is_set():
                    break
                base = (after or {}).get('base_status') if (after or {}).get('result_code') == 1 else None
                if base:
                    task = task_code(base, 1)
                    if base.get('station_contact_code') in (2, 3) or task in (8, 10) or (task == 14 and task_code(base, 12) in (1, 2)):
                        self.control_last_result['outcome'] = 'already_docked_or_returning'
                        return
                    if task == 1 and task_code(base, 2) != 1 and command_allowed('dock', base)[0]:
                        if not self.supports_command('dock') or base.get('parallel_task_unknown') or any(t != 1 for t in base.get('parallel_tasks', [])):
                            break
                        self.control_last_result['outcome'] = 'dock_pending'
                        reply = await self._exchange(COMMANDS['dock'], command_payload('dock'))
                        self.control_last_result.update(reply)
                        if reply.get('result_code') != 1:
                            self.control_last_result['outcome'] = 'dock_rejected'
                            raise HomeAssistantError('Cleaning stopped, but Narwal rejected docking. Check the robot.')
                        self.control_last_result['outcome'] = 'dock_acknowledged'
                        return
                    if task not in CLEANING | {1}:
                        break
                if attempt < 2:
                    await asyncio.sleep(2)
                    after = await self._exchange(REQUEST)
            self.control_last_result['outcome'] = 'dock_not_sent'
            raise HomeAssistantError('Stop was acknowledged, but safe docking status could not be confirmed. Check the robot and use Dock if needed.')
        except HomeAssistantError:
            if self.control_last_result['outcome'] == 'dock_pending':
                self.control_last_result['outcome'] = 'dock_unconfirmed'
                raise HomeAssistantError('Cleaning stopped; docking outcome unknown. Check the robot before retrying.') from None
            if self.control_last_result['outcome'] == 'stop_acknowledged':
                self.control_last_result['outcome'] = 'dock_not_sent'
                raise HomeAssistantError('Cleaning stopped; fresh docking status unavailable. Check the robot.') from None
            raise
        finally:
            self.notify()

    def _clear_robot_job(self):
        self._job_epoch += 1
        self._job_context = None
        self._robot_job = None
        self._room_pass_timeline = None
        self._room_pass_at = 0.0

    def _observe_active_job(self, base):
        task = task_code(base, 1)
        # Pause/resume does not change task identity. Never reuse a readback
        # across an idle boundary, map change, or MQTT reconnect.
        context = (base.get('map_id'), task) if task in CLEANING and base.get('map_id') else None
        if context != self._job_context:
            self._clear_robot_job()
            self._job_context = context
        job = self._active_job
        if not job:
            return
        task = task_code(base,1)
        if base.get('map_id') != job['map_id']:
            self._active_job = None
        elif not self._active_job_seen and time.monotonic()-self._active_job_at>90:
            self._active_job = None
        elif task in CLEANING:
            self._active_job_seen = True
        elif self._active_job_seen and task not in (8,10):
            # Cannot correlate a later task without a robot-reported task ID.
            self._active_job = None

    async def _poll_current_task(self):
        """Bounded, correlated read-only query, never a cleaning command."""
        next_attempt = 0.0
        last_epoch = -1
        while not self.stop_event.is_set():
            now = time.monotonic()
            if (self.base_is_fresh() and now-self.base_at<=30 and self._job_context is not None
                    and CURRENT_TASK_TOPIC+'/response' in self.control_subscriptions
                    and not self.control_lock.locked() and self.control_pending is None
                    and self.pending is None and (last_epoch != self._job_epoch or now >= next_attempt)):
                epoch, context = self._job_epoch, self._job_context
                last_epoch = epoch
                next_attempt = now + 120
                try:
                    async with self.control_lock:
                        raw = await self._exchange(CURRENT_TASK_TOPIC)
                    job = decode_current_task(raw, include_settings=self.profile.product_id == FREO_Z_ULTRA_PRODUCT_ID)
                    if (epoch == self._job_epoch and context == self._job_context and self.base_is_fresh()):
                        snapshot = self.map_snapshot
                        if (job and snapshot and job['map_id'] == context[0] == snapshot['map_id']
                                and all(r in snapshot['rooms'] for r in job['rooms'])):
                            self._robot_job = job
                            self.automation_evidence.observe_assignment(job)
                            self._room_pass_timeline = None
                            next_attempt = now + 30
                            passes = task_passes(raw)
                            if (passes and job['rooms'] and TIMELINE_TOPIC+'/response' in self.control_subscriptions
                                    and not self.control_lock.locked() and self.control_pending is None and self.pending is None):
                                try:
                                    async with self.control_lock:
                                        timeline = await self._exchange(TIMELINE_TOPIC)
                                    progress = decode_pass_timeline(timeline, passes, job['rooms'])
                                    if epoch == self._job_epoch and context == self._job_context and self.base_is_fresh():
                                        self._room_pass_timeline = progress
                                        self._room_pass_at = time.monotonic()
                                        self.automation_evidence.observe_timeline(epoch, job, progress)
                                except (HomeAssistantError, ValueError, TypeError, OverflowError, IndexError):
                                    pass
                        elif job or not self._cleaning_at_station():
                            self._robot_job = None
                        self.notify()
                except (HomeAssistantError, ValueError, TypeError, OverflowError, IndexError):
                    if epoch == self._job_epoch and not self._cleaning_at_station():
                        self._robot_job = None
                        self.notify()
            with suppress(asyncio.TimeoutError):
                await asyncio.wait_for(self.stop_event.wait(), 5)

    def current_job_room(self, *, allow_last_known=True):
        if (not self.base_is_fresh() or task_code(self.base,1) not in CLEANING
                or not self.map_snapshot or self.base.get('map_id')!=self.map_snapshot['map_id']):
            return None
        if self._dock_room in self.map_snapshot["rooms"]:
            return self._dock_room if allow_last_known else None
        overlay=self.display_overlay()
        room=(overlay or {}).get('room')
        if room is None:
            room=self._fresh_working(time.monotonic()).get('cleaning_zone_id')
        return room if room in self.map_snapshot['rooms'] else None

    def active_job_info(self):
        robot_job = self._robot_job
        if (robot_job and self.base_is_fresh() and task_code(self.base,1) in CLEANING
                and self.base.get('map_id') == robot_job['map_id']):
            progress = self._room_pass_timeline
            # The timeline lacks a unique task ID. Correlate with current assignment,
            # fresh map and independently reported current room; otherwise omit.
            if (progress and time.monotonic()-self._room_pass_at <= 45
                    and -120 <= time.time()-progress['last_event_ns']/1e9 <= 3600
                    and self.current_job_room(allow_last_known=False) == progress['last_room']):
                return {**robot_job, 'state': 'observed', 'pass_timeline': progress['rooms']}
            return {**robot_job, 'state': 'observed'}
        job = self._active_job
        if not job or not self.base_is_fresh() or self.base.get('map_id')!=job['map_id']:
            return None
        if self._active_job_seen and task_code(self.base,1) in CLEANING | {8,10}:
            return {**job,'state':'observed'}
        if not self._active_job_seen and time.monotonic()-self._active_job_at<=90:
            return {**job,'state':'acknowledged'}
        return None

    def clean_start_block_reason(self, *, z_ultra_trial=False, x_plus_trial=False):
        """Explain the cached status guard; actual starts still request fresh status."""
        if self.base_is_fresh() and paused_at_dock(self.base):
            return PAUSED_DOCK_MESSAGE
        if not self.maps_enabled or not self.controls_enabled:
            return 'Enable map and vacuum controls first.'
        room_plan = self.profile.product_id in ROOM_TRIAL_PRODUCT_IDS and self.plans is not None
        if not (x_plus_trial and self.x_plus_trial_enabled) and not room_plan and not (z_ultra_trial and self.z_ultra_trial_enabled) and not self.profile.cleaning(self.capability_flags)['configured_cleaning']:
            return 'Configured cleaning is not verified for this robot model.'
        if not self.base_is_fresh():
            return 'Waiting for fresh robot status.'
        if self.active_job_info():
            return 'A cleaning start is already acknowledged or active.'
        return clean_start_block(self.base, allow_mop_drying=not (x_plus_trial or z_ultra_trial or room_plan),
                                 product_id=self.profile.product_id)

    async def _fresh_clean_start(self, allow_mop_drying):
        self.pending = None
        reply = await self._exchange(REQUEST)
        base = reply.get('base_status') or {}
        if reply.get('result_code') != 1 or not base:
            raise ServiceValidationError('Could not verify fresh robot status. No cleaning started.')
        reason = clean_start_block(base, allow_mop_drying, product_id=self.profile.product_id)
        if reason:
            raise CleanStartDeferred(reason + ' No cleaning started.')
        return base

    async def _fresh_idle(self):
        self.pending = None
        reply = await self._exchange(REQUEST)
        base = reply.get('base_status') or {}
        if reply.get('result_code') != 1 or task_code(base,1) != 1 or task_code(base,2)==1 or base.get('station_contact_code') not in (2,3):
            raise ServiceValidationError('Requires fresh idle, docked robot status. No action sent.')
        if base.get('parallel_task_unknown') or any(t != 1 for t in base.get('parallel_tasks', [])):
            raise ServiceValidationError('Conflicting or unknown parallel task. No action sent.')
        return base

    async def _fetch_map_locked(self, *, raw_snapshot=False):
        self.map_last_attempt = time.monotonic()
        raw = await self._exchange(MAP_TOPIC)
        try:
            snapshot = await self.hass.async_add_executor_job(decode_map, raw, self.room_overrides)
            native_points = snapshot.pop("native_trajectory", [])
            self.last_map_format = snapshot.get('format')
            key = (snapshot['map_id'],snapshot['width'],snapshot['height'],snapshot['left'],snapshot['bottom'],snapshot['rotation'])
            trail = list(self.map_trail) if self.map_trail_key==key else []
            active = None
            if self.base_is_fresh() and self.base.get('map_id') == snapshot['map_id'] and task_code(self.base,1) in ACTIVE_TASKS:
                active = self._dock_room or self._fresh_working(time.monotonic()).get('cleaning_zone_id')
                pos = normalized(snapshot,snapshot.get('robot'))
                if pos is not None and (not trail or pos != trail[-1]): trail.append(pos)
            trail = trail[-180:]
            render_key = (snapshot, active, tuple(trail))
            cache_hit = self._render_cache is not None and self._render_cache[0] == render_key
            if cache_hit:
                png, metadata = self._render_cache[1:]
                self.map_render_hits += 1
            else:
                png, metadata = await self.hass.async_add_executor_job(render,snapshot,active,trail)
                self._render_cache = (render_key, png, metadata)
                self.map_renders += 1
        except (ValueError, TypeError, OverflowError, IndexError, OSError, KeyError) as err:
            self.map_error = 'Map rendering failed; last map retained'
            self.notify()
            raise HomeAssistantError('Narwal map response could not be rendered.') from None
        unchanged = cache_hit and not self.map_cached
        self.map_trail, self.map_trail_key = trail,key
        self.map_snapshot = {**{k:snapshot[k] for k in ('map_id','rooms','blocked','map_name')}, **metadata}
        new_key=(key,tuple((metadata.get('vector_map') or {}).get('view_box',[])))
        if self.display_key!=new_key:
            self.display_trail=[]
            self.native_trail.clear()
            self.display_at=0.0
            self.display_stamp=None
        self.display_key=new_key
        self.display_grid=(snapshot['width'],snapshot['height'],snapshot['left'],snapshot['bottom'])
        if self.base_is_fresh() and self.base.get('map_id')==snapshot['map_id'] and task_code(self.base,1) in (*ACTIVE_TASKS,10):
            self.native_trail.seed(native_points)
        self.map_field_summary=snapshot.get('opaque_fields',{})
        self.map_png = png
        self.map_updated = datetime.now(timezone.utc)
        self.map_cached = False
        self.map_error = None
        if not unchanged:
            self._save_map()
        self.notify()
        return snapshot if raw_snapshot else self.map_snapshot

    async def async_fetch_saved_maps(self):
        if not self.maps_enabled: raise ServiceValidationError('Map access is not enabled.')
        if self.capability_flags.get('multi_map') is False:
            raise ServiceValidationError('This robot explicitly reports no multi-map support.')
        async with self.control_lock:
            if self.capability_flags.get('multi_map') is False:
                raise ServiceValidationError('This robot explicitly reports no multi-map support.')
            self.pending = None
            self.saved_maps_last_attempt = time.monotonic()
            try:
                raw = await self._exchange(SAVED_MAP_TOPIC)
                self.saved_maps = await self.hass.async_add_executor_job(decode_saved_maps,raw,self.room_overrides)
                self.saved_maps_loaded = True
                self.saved_maps_active_id = self.base.get('map_id')
                self.saved_maps_error = None
            except (HomeAssistantError,ValueError,TypeError,IndexError,OverflowError):
                self.saved_maps_error = 'Saved map discovery failed; previous list retained.'
                raise HomeAssistantError(self.saved_maps_error) from None
            finally:
                self.notify()

    async def async_fetch_map(self):
        if not self.maps_enabled:
            raise ServiceValidationError('Map access is not enabled.')
        async with self.control_lock:
            self.pending = None
            return await self._fetch_map_locked()

    @single_flight(action_key)
    async def async_start_clean(self, rooms=None, mode=None, fan=None, humidity=None, passes=1, expected_map_id=None, *, allow_mop_drying=True, zone=None, expected_grid=None, room_preferences=None, precision=None, smart_clean=None, x_plus_trial=False, z_ultra_trial=False, area_rooms=False, mapped_names=None, z_ultra_plan=False, custom_settings=None):
        if not self.maps_enabled or not self.controls_enabled:
            raise ServiceValidationError('Enable map and vacuum controls first.')
        if x_plus_trial:
            # Separate opt-in. Never grant the Ultra presets, plans or area actions.
            if (not self.x_plus_trial_enabled or self.profile.product_id != FREO_X_PLUS_PRODUCT_ID
                    or z_ultra_trial or z_ultra_plan or area_rooms
                    or type(expected_map_id) is not int or not 0 < expected_map_id < 2**31
                    or not isinstance(rooms, list) or len(rooms) != 1
                    or type(rooms[0]) is not int or not 0 < rooms[0] < 2**31
                    or mode != 'Vacuum' or type(passes) is not int or passes != 1
                    or any(v is not None for v in (fan, humidity, zone, expected_grid, room_preferences,
                                                   precision, smart_clean, custom_settings, mapped_names))):
                raise ServiceValidationError('Enable the Freo X Plus trial and select one room to vacuum.')
            rooms = list(rooms)
            fan = 2
            allow_mop_drying = False
        elif custom_settings is not None:
            permitted = (self.plans is not None if z_ultra_plan else self.z_ultra_trial_enabled)
            if (not permitted or self.profile.product_id != FREO_Z_ULTRA_PRODUCT_ID
                    or z_ultra_trial == z_ultra_plan or area_rooms or mode != 'Custom'
                    or type(expected_map_id) is not int or expected_map_id <= 0
                    or not isinstance(rooms, list) or not 1 <= len(rooms) <= 16
                    or any(type(r) is not int or not 0 < r < 2**31 for r in rooms)
                    or any(v is not None for v in (fan, humidity, zone, expected_grid, room_preferences, precision, smart_clean))):
                raise ServiceValidationError('Invalid custom room request or dashboard cleaning disabled.')
            from copy import deepcopy
            rooms, custom_settings = list(rooms), deepcopy(custom_settings)
            if z_ultra_plan and isinstance(custom_settings, dict) and any(
                    isinstance(p, dict) and 'smart' in p for p in custom_settings.values()):
                raise ServiceValidationError('Freo Mind is available for manual room starts only.')
            allow_mop_drying = False
        elif area_rooms:
            if (not self.area_rooms_enabled or self.profile.product_id not in ROOM_TRIAL_PRODUCT_IDS
                    or z_ultra_trial or type(expected_map_id) is not int or expected_map_id <= 0
                    or not isinstance(rooms, list) or not rooms
                    or any(type(r) is not int or r <= 0 for r in rooms) or len(set(rooms)) != len(rooms)
                    or mode not in X_ULTRA_ROOM_MODES or type(passes) is not int or passes != 1
                    or any(v is not None for v in (zone, expected_grid, room_preferences, precision, smart_clean))):
                raise ServiceValidationError('Unsupported area cleaning request. No action sent.')
            rooms = list(rooms)
            # The reference uses normal (2) as its fallback for both controls.
            fan = 2 if fan is None else fan
            humidity = 2 if humidity is None else humidity
            if not z_ultra_settings_allowed(mode, fan, humidity, passes):
                raise ServiceValidationError('Invalid suction or humidity.')
            allow_mop_drying = False
        elif z_ultra_trial or z_ultra_plan:
            permitted = (self.plans is not None and self.profile.product_id in ROOM_TRIAL_PRODUCT_IDS
                         if z_ultra_plan else self.z_ultra_trial_enabled)
            if (not permitted or self.profile.product_id not in ROOM_TRIAL_PRODUCT_IDS
                    or type(expected_map_id) is not int or expected_map_id <= 0
                    or not isinstance(rooms, list) or not rooms
                    or any(type(rid) is not int or rid <= 0 for rid in rooms)
                    or len(set(rooms)) != len(rooms)
                    or not z_ultra_settings_allowed(mode, fan, humidity, passes)
                    or any(v is not None for v in (zone, expected_grid, room_preferences, precision, smart_clean))):
                raise ServiceValidationError('Dashboard room trial disabled or unsupported parameters. No action sent.')
            rooms = list(rooms)
            allow_mop_drying = False
        elif not self.profile.cleaning(self.capability_flags)['configured_cleaning']:
            raise ServiceValidationError('Configured cleaning is not verified for this robot model. No action sent.')
        async with self.control_lock:
            if self.active_job_info():
                if self.base_is_fresh() and paused_at_dock(self.base):
                    raise CleanStartDeferred(PAUSED_DOCK_MESSAGE)
                raise CleanStartDeferred('A cleaning start is already acknowledged or active. No cleaning started.')
            await self._fresh_clean_start(allow_mop_drying)
            snapshot = await self._fetch_map_locked(raw_snapshot=True) if zone is not None else await self._fetch_map_locked()
            base = await self._fresh_clean_start(allow_mop_drying)
            if base.get('map_id') != snapshot['map_id'] or (expected_map_id is not None and expected_map_id != snapshot['map_id']):
                raise ServiceValidationError('Cannot confirm current map ID matches the retrieved map. No cleaning started.')
            if area_rooms and mapped_names is not None and any(
                r not in mapped_names or snapshot['rooms'].get(r) != mapped_names[r] for r in rooms
            ):
                raise ServiceValidationError('Room mapping changed. Remap vacuum segments to areas before cleaning.')
            if mode is None:
                mode = 'Vacuum and mop' if self.profile.has_tanks() else 'Vacuum'
            fan = base.get('fan_level_code') if fan is None else fan
            humidity = base.get('mop_humidity_code') if humidity is None else humidity
            # Settings unused for this mode are not transmitted.
            if mode == 'Mop': fan = 2
            if mode == 'Vacuum': humidity = 2
            needs_water = mode != 'Vacuum'
            if custom_settings is not None:
                try:
                    payload = z_custom_payload(snapshot, rooms, custom_settings)
                except ValueError as err:
                    raise ServiceValidationError(str(err)) from None
                needs_water = any(p['mode'] != 'Vacuum' for p in custom_settings.values())
            if needs_water and (base.get('clean_water_tank_code') != 1 or base.get('dirty_water_tank_code') != 1):
                raise ServiceValidationError('Both water tanks must report normal for mopping.')
            try:
                if not (x_plus_trial or z_ultra_trial or area_rooms or z_ultra_plan):
                    validate_cleaning(self.profile.cleaning(self.capability_flags), mode, fan, humidity, passes, room_preferences, precision, smart_clean, zone)
                if zone is not None:
                    if rooms is not None or room_preferences is not None or precision is not None or smart_clean is not None or not self.profile.has_tanks() or self.capability_flags.get('multi_zone_clean') is False:
                        raise ValueError('Zone cleaning not supported')
                    payload = await self.hass.async_add_executor_job(zone_start_payload,snapshot,zone,expected_grid,mode,fan,humidity,passes)
                elif custom_settings is None:
                    payload = start_payload(snapshot, rooms, mode, fan, humidity, passes, room_preferences, precision, smart_clean)
            except (ValueError, TypeError, KeyError) as err:
                raise ServiceValidationError(str(err)+'. No action sent.' if zone is not None and isinstance(err,ValueError) else 'Invalid or restricted rooms or cleaning preferences. No action sent.') from None
            requested_rooms = [] if zone is not None else sorted(set(snapshot['rooms'])-set(snapshot['blocked'])) if rooms is None else list(rooms)
            self.control_last_result = {'command':'start_clean','outcome':'pending'}
            try:
                reply = await self._exchange(START_TOPIC,payload)
            except HomeAssistantError:
                self.control_last_result = {'command':'start_clean','outcome':'unconfirmed'}
                self.notify()
                raise
            self.control_last_result = {'command':'start_clean',**reply}
            self.notify()
            if reply.get('result_code') != 1:
                raise HomeAssistantError(f"Narwal rejected start (result {reply.get('result_code')}).")
            self._active_job = {'map_id':snapshot['map_id'],'rooms':requested_rooms,'mode':mode,'source':'integration_start'}
            if zone is not None: self._active_job['zones']=zone_rectangles(zone)
            self._active_job_at = time.monotonic()
            self._active_job_seen = task_code(self.base,1) in CLEANING and self.base.get('map_id')==snapshot['map_id']
            self.notify()
            # No automatic retry or optimistic task state.

    @single_flight(action_key)
    async def async_start_or_resume(self):
        if not self.maps_enabled or not self.profile.cleaning(self.capability_flags)['configured_cleaning']:
            return await self.async_control('resume')
        # Fresh read under lock, then use normal guarded method (which rechecks).
        async with self.control_lock:
            self.pending=None
            status=await self._exchange(REQUEST)
        if status.get('result_code')!=1:
            raise HomeAssistantError('Unable to confirm current task.')
        if task_code(status.get('base_status') or {},2)==1:
            return await self.async_control('resume')
        return await self.async_start_clean()

    def start_reset_watch(self):
        """Temporarily listen for another client resetting this device. Never publish."""
        if not self.ready or self.client is None or self._watch_timer is not None:
            raise HomeAssistantError("Connect to the robot and wait for any previous observation to finish.")
        options = SubscribeOptions(qos=0, noLocal=True, retainAsPublished=True, retainHandling=2)
        rc, mid = self.client.subscribe(self.prefix + RESET_TOPIC, options=options)
        if rc != mqtt.MQTT_ERR_SUCCESS:
            raise HomeAssistantError("Unable to start reset observation.")
        self._watch_mid = mid
        self.reset_observation = {"status": "Subscribing"}
        self._watch_timer = self.loop.call_later(15, self._end_watch, "Subscription timed out")
        self.notify()

    def _watch_ack(self, client, mid, accepted):
        if client is not self.client or mid != self._watch_mid:
            return
        if not accepted:
            self._end_watch("Subscription denied")
            return
        self._watch_mid = None
        self._watch_timer.cancel()
        self._watch_timer = self.loop.call_later(300, self._end_watch, "No request observed")
        self.reset_observation = {"status": "Listening", "started_at": datetime.now(timezone.utc).isoformat()}
        self.notify()

    def _watch_received(self, client, ids):
        if client is not self.client or self.reset_observation["status"] != "Listening":
            return
        self._end_watch("Request observed" if ids and any(ids.values()) else "Unrecognized request", ids)

    def _end_watch(self, status, ids=None):
        if self._watch_timer is None:
            return
        self._watch_timer.cancel()
        self._watch_timer = self._watch_mid = None
        if self.client is not None and self.connected:
            self.client.unsubscribe(self.prefix + RESET_TOPIC)
        self.reset_observation = {**self.reset_observation, "status": status,
                                  "finished_at": datetime.now(timezone.utc).isoformat(), **(ids or {})}
        self.notify()

    async def async_capture_filter(self, phase):
        """Keep partial reads separate from the last complete before/after pair."""
        if self.filter_capture_lock.locked():
            _LOGGER.warning("Station filter %s skipped: another capture is running", phase)
            raise HomeAssistantError("A filter capture is already running.")
        async with self.filter_capture_lock:
            coordinator = self.coordinator
            previous = coordinator.filter_probe
            before = previous.get("before")
            if phase not in ("before", "after", "cloud", "check") or (phase == "after" and not before):
                raise HomeAssistantError("Capture the filter before the app reset first.")
            if phase == "before" and before and not previous.get("changes", {}).get("filter_decreased"):
                raise HomeAssistantError("A baseline is already saved. Use Capture after instead.")

            attempt = {"phase": phase, "started_at": datetime.now(timezone.utc).isoformat(),
                       "cloud": "Refreshing", "mqtt": "Not requested" if phase == "cloud" else "Pending"}

            def publish(status):
                coordinator.filter_probe = {**previous, "status": status, "last_attempt": dict(attempt)}
                self.notify()

            _LOGGER.info("Station filter %s: refreshing cloud counters", phase)
            publish("Refreshing cloud counters")
            current = None
            try:
                last = coordinator.last_success_at
                await coordinator.async_refresh()
                if not coordinator.last_update_success or coordinator.last_success_at == last:
                    attempt["cloud"] = "No fresh cloud counters"
                    attempt["cloud_error"] = coordinator.last_error
                else:
                    attempt["cloud"] = "Updated"
                    current = snapshot(coordinator.data, {}, coordinator.last_success_at.isoformat())
                    attempt["cloud_snapshot"] = current
                    if before and before["filter_code"] == current["filter_code"]:
                        attempt["cloud_filter_decreased"] = current["filter_used_seconds"] < before["filter_used_seconds"]
            except ValueError:
                attempt["cloud_error"] = "Cannot identify station filter"
            except Exception as err:
                attempt["cloud"] = "Refresh failed: " + type(err).__name__

            attention = None
            if phase != "cloud":
                attempt["mqtt"] = "Requesting"
                publish("Reading robot maintenance IDs")
                _LOGGER.info("Station filter %s: cloud=%s, reading MQTT", phase, attempt["cloud"])
                if not self.ready:
                    attempt["mqtt"] = "Disconnected"
                elif INFO_TOPIC + "/response" not in self.control_subscriptions:
                    attempt["mqtt"] = "Response subscription unavailable"
                elif self.control_lock.locked():
                    attempt["mqtt"] = "Robot communication busy"
                else:
                    unmatched = self.filter_unmatched_replies
                    try:
                        async with self.control_lock:
                            raw = await self._exchange(INFO_TOPIC)
                        attempt["reply_shape"] = reply_shape(raw)
                        attention = decode_attention(raw)
                        attempt["mqtt"] = "Decoded"
                        attempt["attention"] = attention
                        # Maintenance 4 (wash ribs) and replacement 4 are different.
                        attempt["wash_ribs_pending"] = WASH_RIBS in attention["maintain"]
                    except ValueError:
                        attempt["mqtt"] = "Unrecognized maintenance reply"
                    except HomeAssistantError as err:
                        attempt["mqtt"] = ("No matching reply" if str(err).startswith("No matching")
                                           else "Request failed or disconnected")
                    except Exception as err:
                        attempt["mqtt"] = "Read failed: " + type(err).__name__
                    attempt["unmatched_replies"] = self.filter_unmatched_replies - unmatched

            report = dict(previous)
            if attempt["cloud"] != "Updated":
                status = "Cloud refresh failed"
            elif phase == "cloud":
                status = "Cloud refreshed"
            elif not current:
                status = "Cannot identify station filter"
            elif attention is None:
                status = "Cloud updated, MQTT failed"
            elif phase == "check":
                status = "Reminders checked"
                trial_before = previous.get("wash_ribs_trial", {}).get("before")
                if trial_before and trial_before["filter_code"] == current["filter_code"]:
                    attempt["since_wash_ribs_trial"] = compare(trial_before, {**current, **attention})
                baseline = previous.get("after")
                if (baseline and previous.get("changes", {}).get("filter_decreased")
                        and baseline["filter_code"] == current["filter_code"]):
                    attempt["since_filter_reset"] = compare(baseline, {**current, **attention})
                    attempt["filter_usage_change_seconds"] = (
                        current["filter_used_seconds"] - baseline["filter_used_seconds"]
                    )
            elif phase == "before":
                if current["filter_used_seconds"] and any(attention.values()):
                    report = {"before": {**current, **attention}}
                    if "wash_ribs_trial" in previous:
                        report["wash_ribs_trial"] = previous["wash_ribs_trial"]
                    status = "Before captured"
                else:
                    status = "No usage or pending IDs"
            elif before["filter_code"] != current["filter_code"]:
                status = "Station filter changed"
            else:
                after = {**current, **attention}
                delta = compare(before, after)
                report.update(after=after, changes=delta)
                status = "Filter usage decreased" if delta["filter_decreased"] else "Waiting for cloud reset"

            attempt["finished_at"] = datetime.now(timezone.utc).isoformat()
            report.update(status=status, last_attempt=attempt)
            try:
                await coordinator.probe_store.async_save(report)
            except Exception as err:
                _LOGGER.error("Station filter %s: storage failed (%s)", phase, type(err).__name__)
                publish("Capture storage failed")
                raise HomeAssistantError("Filter report could not be saved. Previous baseline retained.") from None
            coordinator.filter_probe = report
            self.notify()
            log = _LOGGER.info if status in ("Cloud refreshed", "Before captured", "Filter usage decreased",
                                              "Waiting for cloud reset") else _LOGGER.warning
            log("Station filter %s: %s (cloud=%s, MQTT=%s)", phase, status, attempt["cloud"], attempt["mqtt"])

    @single_flight(action_key)
    async def async_reset(self, item_code, expected_enum):
        """Send one replacement command, then independently check cloud usage."""
        from .cloud import CloudError

        if not self.resets_enabled:
            raise ServiceValidationError("Maintenance reset buttons are disabled.")
        coordinator = self.coordinator

        async def read_counters():
            return await coordinator.client.consumables(coordinator.device_id, coordinator.product_id)

        async with self.control_lock:
            await self._fresh_idle()
            try:
                before = await read_counters()
            except CloudError:
                raise HomeAssistantError("Cannot retrieve current cloud counters. No reset sent.") from None
            target = before.get(item_code)
            if (not target or reset_item(target) != expected_enum or target.used <= 0
                    or sum(reset_item(x) == expected_enum for x in before.values()) != 1):
                raise ServiceValidationError("Reset target is ambiguous, unsupported, or already zero. No reset sent.")
            payload = reset_payload(expected_enum)
            await self._fresh_idle()
            report = {
                "started_at": reset_check.timestamp(), "component_code": item_code,
                "replacement_id": expected_enum, "before": reset_check.snapshot(before),
                "after": None, "reply": "pending", "checks": [],
            }
            control = {"command": "reset_consumable", "outcome": "pending"}
            self.control_last_result = control

            def publish(status):
                # Replace the report so existing Home Assistant states stay immutable.
                self.reset_diagnostics = {**report, "status": status}
                self.notify()

            publish("Sending")
            try:
                await self._exchange(RESET_TOPIC, payload)
            except (HomeAssistantError, TimeoutError):
                # No matching reply is not proof the robot missed the command.
                report["reply"] = "unconfirmed"
            except (Exception, asyncio.CancelledError):
                control["outcome"] = "unconfirmed"
                report.update(reply="unconfirmed", finished_at=reset_check.timestamp())
                publish("Interrupted")
                raise
            else:
                report["reply"] = "received"

        # Keep the reset guard, but release the shared control lock so a stop
        # or pause need not wait for cloud synchronization.
        control["outcome"] = "verifying"
        publish("Verifying")
        try:
            for delay in (3, 7, 20):
                await asyncio.sleep(delay)
                try:
                    current = await read_counters()
                except CloudError as err:
                    check = {"result": "read_failed"}
                    limited = str(err.code) == "429"
                else:
                    limited = False
                    check = reset_check.assess(before, current, item_code, expected_enum)
                    report["after"] = reset_check.snapshot(current)
                    if not check["missing_codes"] and not check["added_codes"]:
                        await coordinator.async_reconcile_reminders(current)
                        coordinator.async_set_updated_data(current)
                report["checks"] = [*report["checks"], {**check, "at": reset_check.timestamp()}]
                publish("Verifying")
                if limited or (len(report["checks"]) >= 2 and check["result"] == "zero"):
                    break
        except (Exception, asyncio.CancelledError):
            control["outcome"] = "unconfirmed"
            report["finished_at"] = reset_check.timestamp()
            publish("Interrupted")
            raise
        result = reset_check.outcome(report["checks"])
        report["finished_at"] = reset_check.timestamp()
        control["outcome"] = {"Cloud reset verified": "cloud_reset_verified",
                              "Unexpected changes": "unexpected_changes",
                              "Unconfirmed": "unconfirmed"}[result]
        publish(result)
        if result != "Cloud reset verified":
            raise HomeAssistantError(
                f"{result}. Check Consumable reset diagnostics and the Narwal app. Do not repeat the reset."
            )

    async def _wait(self, seconds):
        # Clearing before waiting is safe: all callbacks run on this loop.
        self.changed.clear()
        if self.stop_event.is_set():
            return
        with suppress(asyncio.TimeoutError):
            await asyncio.wait_for(self.changed.wait(),seconds)

    async def _run(self):
        if self.cloud.region not in BROKERS:
            self.connection_state = 'Unsupported region'
            self.last_error = 'MQTT region not mapped'
            self.notify()
            return
        backoff = 5
        while not self.stop_event.is_set():
            client = None
            try:
                self.connection_state = 'Connecting'
                self.retry_at = None
                self.notify()
                if self.refresh_auth or not self.cloud.token or not self.cloud.user_uuid:
                    expected = self.mqtt_auth_generation if self.refresh_auth and self.cloud.user_uuid else self.cloud.auth_generation
                    await self.cloud.login(expected_generation=expected)
                    self.refresh_auth = False
                if not self.cloud.user_uuid:
                    raise ValueError('Missing MQTT account UUID')
                if self.stop_event.is_set():
                    break
                # TLS initialization may read CA certificates; do it off-loop.
                self.mqtt_auth_generation = self.cloud.auth_generation
                client = await self.hass.async_add_executor_job(self._make_client, self.cloud.user_uuid, self.cloud.token)
                self.client = client
                self.connected = self.ready = False
                self.setup_failed = False
                self._active_job = None
                self._clear_robot_job()
                self.pending = None
                # Keep bounded base cache across transient reconnects.
                self._clear_working()
                await self.hass.async_add_executor_job(self._open,client,BROKERS[self.cloud.region])
                deadline = time.monotonic()+20
                while not self.ready and not self.setup_failed and not self.stop_event.is_set() and time.monotonic()<deadline:
                    await self._wait(1)
                if self.stop_event.is_set():
                    break
                if not self.ready:
                    raise ConnectionError('MQTT setup incomplete')
                connected_at = time.monotonic()
                if not self.control_lock.locked():
                    self._request()
                last_periodic_notify = 0.0
                while self.connected and self.ready and not self.stop_event.is_set():
                    now = time.monotonic()
                    if self.base_confirmed and now-connected_at >= 30:
                        backoff = 5
                    if self.pending is not None and now-self.last_request>=20:
                        self.pending = None
                        self._status_failed('No status reply (robot may be asleep)')
                        self.notify()
                    # A silent broker is different from an asleep robot. Rebuild once
                    # after sustained silence, then keep backing off until valid data arrives.
                    if recover_silent_connection(self.consecutive_status_failures, self.base_at, connected_at, now, BASE_MAX_AGE, self.silent_recovery_attempted, self.control_lock.locked()):
                        self.silent_recovery_attempted = True
                        self.silent_recoveries += 1
                        self.last_error = 'Attempting recovery after prolonged status silence'
                        break
                    self._recover_cleaning_stream(now)
                    _, interval = polling_policy(self.base, self.consecutive_status_failures)
                    if poll_due(now, self.last_request, self.base_at if self.base_confirmed else 0, interval, self.pending, self.control_lock.locked()):
                        self._request()
                    if now-last_periodic_notify >= 10:
                        self.notify()  # expire stale entities even without messages
                        last_periodic_notify = now
                    await self._wait(min(5, interval))
            except asyncio.CancelledError:
                raise
            except Exception as err:
                self.connection_failures += 1
                if not self.setup_failed or not self.last_error:
                    self.last_error = f'MQTT setup/connection: {type(err).__name__}'
                _LOGGER.debug('Narwal MQTT connection failed (%s)',type(err).__name__)
            finally:
                self.client = None
                self.connected = self.ready = False
                self._end_watch("Disconnected")
                self._active_job = None
                self._clear_robot_job()
                self.pending = None
                self.connection_state = 'Disconnected'
                self.connected_at = None
                self.base_confirmed = False
                self._clear_working()
                self.native_trail.clear()
                self._trail_projection = None
                self.automation_events.disconnected()
                if self.history.active:
                    self.history.active["partial"] = True
                self._cancel_control()
                if client is not None:
                    try:
                        await self.hass.async_add_executor_job(self._close,client)
                    except Exception:
                        _LOGGER.debug('Narwal MQTT cleanup failed')
                self.notify()
            if not self.stop_event.is_set():
                self.reconnects += 1
                self.connection_state = 'Retrying'
                delay = reconnect_delay(backoff, random.random())
                self.retry_at = time.monotonic()+delay
                self.notify()
                with suppress(asyncio.TimeoutError):
                    await asyncio.wait_for(self.stop_event.wait(),delay)
                backoff = min(backoff*2,900)

    def base_is_fresh(self):
        return bool(self.ready and self.base_confirmed and self.base_at and time.monotonic()-self.base_at<=BASE_MAX_AGE)

    def values(self):
        now = time.monotonic()
        age = max(0, now-self.base_at) if self.base_at else None
        fresh = self.base_is_fresh()
        cached = age is not None and age <= BASE_CACHE_MAX_AGE
        result = {'mqtt_connection':self.connection_state,
                  'data_freshness':'Fresh' if fresh else 'Cached' if cached else 'Unavailable',
                  'last_status_update':self.last_base_update,
                  'mqtt_reconnects':self.reconnects}
        if cached:
            if self._base_value_cache is None or self._base_value_cache[0] is not self.base:
                self._base_value_cache = (self.base, base_values(self.base))
            result.update(self._base_value_cache[1])
            # Cached battery and consumable/tank readings remain useful, but
            # activity and charging/contact/error transitions need live evidence.
            if not fresh:
                for key in ('activity','station_activity','charging_status','station_contact','reported_error_codes'):
                    result.pop(key, None)
        else:
            self._base_value_cache = None
        if self.history_enabled:
            result.update(self.history.values())
        # Do not use cached activity to fabricate live timer values. When the
        # connection is healthy, recognized inactive tasks still report zero.
        if fresh:
            working = self._fresh_working(now)
            if self.profile.drying(self.capability_flags):
                result.update(drying_values(self.base, working))
            result.update(cleaning_values(self.base, working))
            if self._dock_values:
                result.update(self._dock_values)
                result["last_known_cleaning_fields"] = sorted(self._dock_values)
            if self._dock_room is not None:
                result["last_known_room"] = True
        return result

    def diagnostics(self):
        return {'connection':self.connection_state,'last_error':self.last_error,
                'last_message':self.last_message,'message_counts':dict(self.message_counts),
                'decode_errors':self.decode_errors,'reconnects':self.reconnects,
                'status_requests':self.status_requests,'health':self.connection_health(),'values':self.values(), 'capabilities': self.capability_info(),
                'controls_enabled':self.controls_enabled,'station_controls_enabled':self.station_controls_enabled,'preferences_enabled':self.preferences_enabled,'error_codes':self.base.get('error_codes',[]),'parallel_tasks':self.base.get('parallel_tasks',[]),
                'paused_parallel_tasks':self.base.get('paused_parallel_tasks',[]),
                'parallel_wash_statuses':self.base.get('parallel_wash_statuses',[]),
                'parallel_task_unknown':bool(self.base.get('parallel_task_unknown')),
                'command_subscriptions':sorted(self.control_subscriptions),
                'current_task_readback': {'subscribed': CURRENT_TASK_TOPIC+'/response' in self.control_subscriptions, 'room_count': len(self._robot_job['rooms']) if self._robot_job else 0, 'assignment_source': (self.active_job_info() or {}).get('source')}, 'last_control_result':self.control_last_result, 'robot_settings':{'enabled':self.settings_enabled,'values':dict(self.settings_values),'fields':list(self.settings_fields),'last_success':self.settings_updated,'last_error':self.settings_error}, 'maps_enabled':self.maps_enabled, 'map_room_count':len(self.map_snapshot['rooms']) if self.map_snapshot else 0, 'map_image_available':bool(self.map_png), 'saved_map_count':len(self.saved_maps),'saved_maps_loaded':self.saved_maps_loaded,'map_payload_fields':self.map_field_summary, 'last_map_format':self.last_map_format, 'display_map_subscription':self.display_subscribed, 'display_map_messages':self.display_count, 'display_trajectory_bytes':self.display_trajectory_bytes, 'resets_enabled':self.resets_enabled, 'history_enabled':self.history_enabled, 'local_history_count':len(self.history.records)}
