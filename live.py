"""Optional MQTT status client and explicitly enabled vacuum controls."""
from __future__ import annotations

import asyncio
import logging
import ssl
import time
import uuid
from contextlib import suppress
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from paho.mqtt.packettypes import PacketTypes
from paho.mqtt.properties import Properties

from .live_protocol import TOPICS, auth_frame, base_values, decode_response, decode_status, drying_values, cleaning_values, pb_int, pb_string
from .const import OPTION_VACUUM_CONTROLS, OPTION_STATION_CONTROLS, OPTION_CLEANING_PREFERENCES
from .control_protocol import COMMANDS, VACUUM_COMMANDS, STATION_COMMANDS, command_allowed, decode_command_result, PREFERENCE_COMMANDS, PREFERENCE_OPTIONS, PREFERENCE_FIELDS, command_payload
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

_LOGGER = logging.getLogger(__name__)
BROKERS = {'us':'us-01.mqtt.narwaltech.com','eu':'eu-01.mqtt.narwaltech.com','il':'us-01.mqtt.narwaltech.com','cn':'cn-mqtt.narwaltech.com'}
REQUEST = 'status/get_device_base_status'
RESPONSE = REQUEST + '/response'
POLL_SECONDS = 300
BASE_MAX_AGE = 720
WORK_MAX_AGE = 120
BASE_CACHE_MAX_AGE = 1800


class LiveStatus:
    """Run MQTT independently of the maintenance coordinator.

    All state mutation and entity notification happen on the HA event loop;
    blocking socket operations run in an executor and paho owns its network thread.
    """
    def __init__(self, hass, entry, coordinator):
        self.hass = hass
        self.entry = entry
        self.cloud = coordinator.client
        self.prefix = f'/{coordinator.product_id}/{coordinator.device_id}/'
        self.loop = asyncio.get_running_loop()
        self.stop_event = asyncio.Event()
        self.changed = asyncio.Event()
        self.task = None
        self.client = None
        self.listeners = set()
        self.connected = False
        self.ready = False
        self.connection_state = 'Starting'
        self.last_error = None
        self.last_message = None
        self.last_base_update = None
        self.base_confirmed = False
        self.base = {}
        self.working = {}
        self.base_at = self.work_at = 0.0
        self.pending = None
        self.subscriptions = set()
        self.message_counts = {topic:0 for topic in (*TOPICS, RESPONSE)}
        self.decode_errors = 0
        self.reconnects = 0
        self.status_requests = 0
        self.last_request = -POLL_SECONDS
        self.refresh_auth = False
        self.controls_enabled = bool(entry.options.get(OPTION_VACUUM_CONTROLS, False))
        self.station_controls_enabled = bool(entry.options.get(OPTION_STATION_CONTROLS, False))
        self.preferences_enabled = bool(entry.options.get(OPTION_CLEANING_PREFERENCES, False))
        self.enabled_commands = {**(VACUUM_COMMANDS if self.controls_enabled else {}),
                                 **(STATION_COMMANDS if self.station_controls_enabled else {}),
                                 **(PREFERENCE_COMMANDS if self.preferences_enabled else {})}
        self.control_responses = {topic + "/response" for topic in self.enabled_commands.values()}
        self.control_subscriptions = set()
        self.control_lock = asyncio.Lock()
        self.control_pending = None
        self.control_last_result = None

    def start(self):
        self.task = self.entry.async_create_background_task(self.hass, self._run(), 'narwal MQTT status')

    async def stop(self):
        self.stop_event.set()
        self.changed.set()
        if self.task:
            with suppress(asyncio.CancelledError):
                await self.task

    def add_listener(self, listener):
        self.listeners.add(listener)
        return lambda: self.listeners.discard(listener)

    def notify(self):
        for listener in tuple(self.listeners):
            listener()

    def _dispatch(self, callback, *args):
        with suppress(RuntimeError):
            self.loop.call_soon_threadsafe(callback, *args)

    def _connection(self, client, success, auth_failure):
        if client is not self.client or self.stop_event.is_set():
            return
        self.connected = success
        self.ready = False
        self.base_confirmed = False
        self.subscriptions.clear()
        self.control_subscriptions.clear()
        self._cancel_control()
        self.connection_state = 'Subscribing' if success else 'Disconnected'
        if not success:
            self.last_error = 'MQTT connection rejected or lost'
            self.refresh_auth |= auth_failure
        self.changed.set()
        self.notify()

    def _subscribed(self, client, topic, success):
        if client is not self.client or not self.connected:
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
            self.connected = False
            self.changed.set()
            return
        if self.subscriptions == set((*TOPICS, RESPONSE)):
            self.ready = True
            self.connection_state = 'Connected'
            self.last_error = None
        self.changed.set()
        self.notify()

    def _message(self, client, topic, payload, corr):
        if client is not self.client or not self.connected or self.stop_event.is_set():
            return
        if self.control_pending is not None:
            expected_topic, expected_corr, future = self.control_pending
            if topic == expected_topic and corr == expected_corr and not future.done():
                try:
                    decoded = decode_response(payload) if topic == RESPONSE else decode_command_result(payload)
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
                    self.last_error = 'Status request rejected or empty'
                    return
                data = decoded['base_status']
            else:
                data = decode_status(topic, payload)
            now = time.monotonic()
            if topic == TOPICS[1]:
                if not any(key != 'field_numbers' for key in data):
                    return
                self.working, self.work_at = data, now
            else:
                if not any(key in data for key in ('battery_percentage','robot_task_status_fields','station_contact_code','clean_water_tank_code','dirty_water_tank_code','charging_status_code','fan_level_code','mop_humidity_code')):
                    return
                self._store_base(data)
            self.last_message = datetime.now(timezone.utc).isoformat()
            self.last_error = None
            self.notify()
        except (ValueError, TypeError, OverflowError, IndexError):
            self.decode_errors += 1

    def _store_base(self, data):
        if self.base and any(self.base.get('robot_task_status_fields', {}).get(key) != data.get('robot_task_status_fields', {}).get(key) for key in ('1','12')):
            self.working, self.work_at = {}, 0.0
        self.base, self.base_at = data, time.monotonic()
        self.base_confirmed = True
        self.last_base_update = datetime.now(timezone.utc).isoformat()
        self.last_message = self.last_base_update
        self.notify()

    def _cancel_control(self):
        if self.control_pending is not None:
            _, _, future = self.control_pending
            if not future.done():
                future.set_result(None)

    def _make_client(self):
        account, token = self.cloud.user_uuid, self.cloud.token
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
                for topic in (*TOPICS, RESPONSE, *sorted(self.control_responses)):
                    rc, mid = c.subscribe(prefix + topic, qos=1)
                    if rc == mqtt.MQTT_ERR_SUCCESS:
                        pending_subs[mid] = topic
                    else:
                        self._dispatch(self._subscribed, c, topic, False)
        def on_subscribe(c, userdata, mid, reasons, props):
            topic = pending_subs.pop(mid, None)
            if topic:
                self._dispatch(self._subscribed, c, topic, bool(reasons) and all(not r.is_failure for r in reasons))
        def on_message(c, userdata, msg):
            if msg.topic.startswith(prefix) and len(msg.payload) <= 65536:
                topic = msg.topic[len(prefix):]
                if topic in (*TOPICS, RESPONSE, *self.control_responses):
                    corr = getattr(msg.properties,'CorrelationData',None)
                    self._dispatch(self._message,c,topic,bytes(msg.payload),bytes(corr) if corr is not None else None)
        def on_disconnect(c, userdata, flags, reason, props):
            self._dispatch(self._connection,c,False,reason.value in (134,135))
        client.on_connect = on_connect
        client.on_subscribe = on_subscribe
        client.on_message = on_message
        client.on_disconnect = on_disconnect
        return client

    @staticmethod
    def _open(client, broker):
        client.connect(broker,8883,keepalive=30)
        client.loop_start()

    @staticmethod
    def _close(client):
        try:
            client.disconnect()
        finally:
            client.loop_stop()

    def _request(self):
        correlation = pb_string(1,str(uuid.uuid4())) + pb_int(3,0) + pb_int(4,int(time.time()*1000))
        props = Properties(PacketTypes.PUBLISH)
        props.ResponseTopic = self.prefix + RESPONSE
        props.CorrelationData = correlation
        self.pending = correlation
        self.last_request = time.monotonic()
        result = self.client.publish(self.prefix+REQUEST, auth_frame(self.cloud.user_uuid), qos=0, properties=props)
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            self.status_requests += 1
        else:
            self.pending = None
            self.last_error = 'Status request could not be sent'

    async def _exchange(self, topic, request=b''):
        """Send one request; require an exact response topic and correlation."""
        if not self.ready or self.client is None or self.stop_event.is_set():
            raise HomeAssistantError('Narwal MQTT is not connected.')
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
                decoded = await asyncio.wait_for(future, 20)
            except asyncio.TimeoutError:
                decoded = None
            if decoded is None:
                raise HomeAssistantError('No matching Narwal reply. Outcome unknown; check the robot before retrying.')
            return decoded
        finally:
            self.control_pending = None

    def preference_available(self, command):
        topic = self.enabled_commands.get(command)
        return bool(self.preferences_enabled and topic and topic + '/response' in self.control_subscriptions
                    and self.base_is_fresh() and command_allowed(command, self.base)[0])

    async def async_control(self, command, value=None):
        if command not in self.enabled_commands:
            raise ServiceValidationError('This Narwal control is not enabled.')
        try:
            payload = command_payload(command, value)
        except ValueError as err:
            raise ServiceValidationError(str(err)) from None
        async with self.control_lock:
            # Avoid using cached state to authorize actions. No wake or retry.
            self.pending = None
            before = await self._exchange(REQUEST)
            base = before.get('base_status')
            if before.get('result_code') != 1 or not base:
                raise HomeAssistantError('Could not verify fresh robot status. No control command sent.')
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
                raise HomeAssistantError(f"Narwal rejected {command} (result {reply.get('result_code')}).")
            # Re-read state once, but never resend a physical action.
            await asyncio.sleep(2)
            after = None
            if self.ready and not self.stop_event.is_set():
                try:
                    after = await self._exchange(REQUEST)
                except HomeAssistantError:
                    self.last_error = 'Command acknowledged; status refresh failed'
            if command in PREFERENCE_COMMANDS:
                # Never set an optimistic value: require a successful readback.
                verified = bool(after and after.get('result_code') == 1 and
                    (after.get('base_status') or {}).get(PREFERENCE_FIELDS[command]) == PREFERENCE_OPTIONS[command][value])
                self.control_last_result['outcome'] = 'confirmed' if verified else 'acknowledged_not_verified'
                self.notify()
                if not verified:
                    raise HomeAssistantError('Narwal acknowledged the preference but its new value was not verified. Check the app before retrying.')
            self.notify()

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
        backoff = 30
        while not self.stop_event.is_set():
            client = None
            try:
                self.connection_state = 'Connecting'
                self.notify()
                if self.refresh_auth or not self.cloud.token or not self.cloud.user_uuid:
                    await self.cloud.login()
                    self.refresh_auth = False
                if not self.cloud.user_uuid:
                    raise ValueError('Missing MQTT account UUID')
                if self.stop_event.is_set():
                    break
                # TLS initialization may read CA certificates; do it off-loop.
                client = await self.hass.async_add_executor_job(self._make_client)
                self.client = client
                self.connected = self.ready = False
                self.pending = None
                # Keep bounded base cache across transient reconnects.
                self.working, self.work_at = {}, 0.0
                await self.hass.async_add_executor_job(self._open,client,BROKERS[self.cloud.region])
                deadline = time.monotonic()+20
                while not self.ready and not self.stop_event.is_set() and time.monotonic()<deadline:
                    await self._wait(1)
                if not self.ready:
                    raise ConnectionError('MQTT setup incomplete')
                connected_at = time.monotonic()
                self._request()
                while self.connected and self.ready and not self.stop_event.is_set():
                    now = time.monotonic()
                    if now-connected_at >= 300:
                        backoff = 30
                    if self.pending is not None and now-self.last_request>=20:
                        self.pending = None
                        self.last_error = 'No status reply (robot may be asleep)'
                    # Do not poll when fresh push status is already arriving.
                    if not self.control_lock.locked() and now-self.last_request>=POLL_SECONDS and now-self.base_at>=POLL_SECONDS:
                        self._request()
                    self.notify()  # expire stale entities even without messages
                    await self._wait(10)
            except asyncio.CancelledError:
                raise
            except Exception as err:
                self.last_error = f'MQTT setup/connection: {type(err).__name__}'
                _LOGGER.debug('Narwal MQTT connection failed (%s)',type(err).__name__)
            finally:
                self.client = None
                self.connected = self.ready = False
                self.pending = None
                self.connection_state = 'Disconnected'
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
                self.notify()
                with suppress(asyncio.TimeoutError):
                    await asyncio.wait_for(self.stop_event.wait(),backoff)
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
            result.update(base_values(self.base))
        # Do not use cached activity to fabricate live timer values. When the
        # connection is healthy, recognized inactive tasks still report zero.
        if fresh:
            working = self.working if self.work_at and now-self.work_at<=WORK_MAX_AGE else {}
            result.update(drying_values(self.base, working))
            result.update(cleaning_values(self.base, working))
        return result

    def diagnostics(self):
        return {'connection':self.connection_state,'last_error':self.last_error,
                'last_message':self.last_message,'message_counts':dict(self.message_counts),
                'decode_errors':self.decode_errors,'reconnects':self.reconnects,
                'status_requests':self.status_requests,'values':self.values(),
                'controls_enabled':self.controls_enabled,'station_controls_enabled':self.station_controls_enabled,'preferences_enabled':self.preferences_enabled,'error_codes':self.base.get('error_codes',[]),'parallel_tasks':self.base.get('parallel_tasks',[]),'command_subscriptions':sorted(self.control_subscriptions),
                'last_control_result':self.control_last_result}
