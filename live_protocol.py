"""Minimal Narwal status protobuf codec.
Adapted from the locally validated probes; protocol reference: nadavbau/narwal-integration (MIT, 2026 Nadav Baumer).
Only numeric status fields are retained; identifiers and raw payloads are discarded.
"""
import base64
import json
import math
import struct

TOPICS = ('status/robot_base_status', 'status/working_status')

class ProbeError(ValueError):
    pass

def account_uuid(auth, token):
    value = auth.get('uuid')
    if not value:
        try:
            part = token.split('.')[1]
            value = json.loads(base64.urlsafe_b64decode(part + '=' * (-len(part) % 4))).get('uuid')
        except (ValueError, IndexError, TypeError, AttributeError):
            value = None
    if not isinstance(value, str) or not value:
        raise ProbeError('Login succeeded but the MQTT account UUID was not returned.')
    return value


def varint(data, pos):
    value = 0
    for shift in range(0, 70, 7):
        if pos >= len(data):
            raise ValueError('truncated varint')
        byte = data[pos]; pos += 1
        value |= (byte & 127) << shift
        if byte < 128:
            return value, pos
    raise ValueError('oversized varint')


def unframe(data):
    if data[:1] != b'\x01':
        return data
    size, pos = varint(data, 1)
    if pos + size > len(data):
        raise ValueError('truncated header')
    return data[pos + size:]


def fields(data):
    result = {}
    pos = 0
    while pos < len(data):
        tag, pos = varint(data, pos)
        num, wire = tag >> 3, tag & 7
        if not num:
            raise ValueError('invalid field')
        if wire == 0:
            value, pos = varint(data, pos)
        elif wire in (1, 2, 5):
            size = 8 if wire == 1 else 4 if wire == 5 else None
            if size is None:
                size, pos = varint(data, pos)
            if pos + size > len(data):
                raise ValueError('truncated field')
            value = data[pos:pos + size]; pos += size
        else:
            raise ValueError('unsupported field type')
        result.setdefault(num, []).append((wire, value))
    return result


def decode_status(topic, data):
    f = fields(unframe(data))
    out = {}
    def number(num, name, wire=0):
        for w, v in f.get(num, []):
            if w != wire:
                continue
            if w == 5:
                v = struct.unpack('<f', v)[0]
                if not math.isfinite(v):
                    continue
                v = round(v, 2)
            out[name] = v
    if topic == TOPICS[0]:
        number(2, 'battery_percentage', 5)
        for num, name in [(11,'station_contact_code'), (20,'dust_box_state_code'),
                          (12,'detergent_code'), (21,'dust_bag_state_code'), (23,'clean_water_tank_code'),
                          (24,'dirty_water_tank_code'), (26,'fan_level_code'),
                          (29,'mop_humidity_code'), (30,'map_id'), (39,'station_bag_code'),
                          (40,'heavy_detergent_code'), (41,'heavy_detergent_percent'), (47,'charging_status_code')]:
            number(num, name)
        number(35, 'station_bag_health', 5)
        for wire, value in f.get(3, []):
            if wire == 2:
                out['robot_task_status_fields'] = {str(k): [v for w, v in vals if w == 0]
                                                   for k, vals in fields(value).items()
                                                   if any(w == 0 for w, _ in vals)}
        out['error_entries'] = len(f.get(1, []))
        out['error_codes'] = []
        for wire, raw in f.get(1, []):
            if wire == 2:
                detail = fields(raw)
                identity = next((v for w,v in detail.get(1, []) if w == 0), None)
                level = next((v for w,v in detail.get(2, []) if w == 0), None)
                if identity is not None:
                    out['error_codes'].append({'code': identity, 'level': level})
        # Field 32 is a repeated RobotTaskStatus. New V2 task fields are opaque;
        # do not guess their contents or retain their raw bytes.
        out['parallel_tasks'] = []
        out['parallel_wash_statuses'] = []
        out['paused_parallel_tasks'] = []
        for wire, raw in f.get(32, []):
            if wire != 2:
                out['parallel_task_unknown'] = True
                continue
            pf = fields(raw)
            tasks, pauses = pf.get(1, []), pf.get(2, [])
            if (len(tasks) != 1 or tasks[0][0] != 0
                    or pauses not in ([], [(0, 0)], [(0, 1)])):
                out['parallel_task_unknown'] = True
                continue
            t = tasks[0][1]
            out['parallel_tasks'].append(t)
            if pauses == [(0, 1)]:
                out['parallel_task_paused'] = True
                out['paused_parallel_tasks'].append(t)
            if t == 14:
                wash = pf.get(12, [])
                out['parallel_wash_statuses'].append(
                    wash[0][1] if len(wash) == 1 and wash[0][0] == 0 else None)
        # Flow 2 task list (sjmotew/NarwalIntegration docs/PROTOCOL.md).
        # A paused background task must not override an active primary task.
        for wire, raw in f.get(48, []):
            if wire != 2:
                continue
            try:
                for kind, entry in fields(raw).get(1, []):
                    if kind != 2:
                        continue
                    task_fields = fields(entry)
                    if any(w == 2 for w, _ in task_fields.get(10, [])):
                        out['bag_drying'] = (0, 1) not in task_fields.get(1, [])
            except ValueError:
                continue  # Unknown extensions should not discard base telemetry.

    else:
        number(1, 'working_progress_raw', 5)
        number(2, 'cleaned_area_m2', 5)
        for num, name in [(3,'elapsed_seconds'),(4,'remaining_seconds'),(6,'cleaning_zone_id'),
                          (8,'drying_time_raw'),(9,'total_drying_time_raw')]:
            number(num, name)
    # Only explicitly selected numeric fields and field numbers are output.
    # No account identifiers, map geometry, raw bytes or free-form strings.
    out['field_numbers'] = sorted(f)
    return out


def encode_varint(n):
    out = bytearray()
    while n > 127:
        out.append((n & 127) | 128)
        n >>= 7
    out.append(n)
    return bytes(out)


def pb_string(n, value):
    raw = value.encode('utf-8')
    return encode_varint(n << 3 | 2) + encode_varint(len(raw)) + raw


def pb_int(n, value):
    return encode_varint(n << 3) + encode_varint(value)


def auth_frame(account):
    body = pb_string(1, account) + pb_string(2, account)
    return b'\x01' + encode_varint(len(body)) + body


def decode_response(payload):
    f = fields(unframe(payload))
    out = {'result_code': next((v for w, v in f.get(1, []) if w == 0), None)}
    base = next((v for w, v in f.get(2, []) if w == 2), None)
    if base is not None:
        out['base_status'] = decode_status(TOPICS[0], base)
    out['response_field_numbers'] = sorted(f)
    return out



# Enum mappings from the upstream schema; unknown codes are preserved.
TASK = {0:'Unspecified',1:'Idle',2:'Vacuuming',3:'Mopping',4:'Vacuum then mop',5:'Vacuum and mop',6:'Smart cleaning',7:'Mapping',8:'Parking',9:'Departing',10:'Returning to dock',11:'Network setup',12:'Updating',13:'Relocalizing',14:'Washing or drying mop',15:'Pairing',16:'Updating map',17:'Composite cleaning',19:'Emptying dustbin',20:'Drying station bag',28:'Waiting for command'}
WASH = {1:'Returning to dock',2:'Parking',3:'Washing mop',4:'Drying mop',5:'Relocalizing',6:'Drying dust bag',7:'Waiting for command',8:'Drying station bag',9:'Humidity detection'}
ENUMS = {
    'station_contact_code': {0:'Unspecified',1:'Not docked',2:'Docked',3:'Charging contact'},
    'clean_water_tank_code': {0:'Unspecified',1:'Normal',2:'Empty',3:'Not installed',4:'Abnormal'},
    'dirty_water_tank_code': {0:'Unspecified',1:'Normal',2:'Full or not installed',3:'Abnormal'},
    'fan_level_code': {0:'Unspecified',1:'Quiet',2:'Normal',3:'Strong',4:'Deep',5:'Max'},
    'mop_humidity_code': {0:'Unspecified',1:'Dry',2:'Normal',3:'Wet'},
    'dust_box_state_code': {0:'Unspecified',1:'Normal',2:'Not installed',3:'Abnormal',4:'Suggest cleaning'},
    'detergent_code': {0:'Unspecified',1:'Installed and not empty',2:'Not installed',3:'Empty',4:'Running low',5:'Not in use'},
    'heavy_detergent_code': {0:'Unspecified',1:'Not installed',2:'Installed and not empty',3:'Empty',4:'Running low'},
    'charging_status_code': {0:'Unspecified',1:'Charging',2:'Discharging',3:'Not charging',4:'Full',5:'Battery protection'},
}

# Upstream protocol labels; physical interpretation is not verified for Flow 2.
STATION_BAG_STATUS = {0:'Unspecified',1:'Installed',2:'Not installed',3:'Replacement suggested',4:'Abnormal'}

def task_code(data, key):
    values = data.get('robot_task_status_fields', {}).get(str(key), [])
    return values[-1] if values else None

def enum_label(mapping, value):
    return None if value is None else mapping.get(value, f'Unknown ({value})')

def bag_drying(data):
    return data.get('bag_drying', task_code(data, 18) == 4)


def base_values(data):
    result = {key.removesuffix('_code'): enum_label(mapping, data.get(key)) for key, mapping in ENUMS.items()}
    result['battery_percentage'] = data.get('battery_percentage')
    if result['battery_percentage'] is not None and not 0 <= result['battery_percentage'] <= 100:
        result['battery_percentage'] = None
    task = task_code(data, 1)
    state = enum_label(TASK, task)
    if task == 19 and bag_drying(data):
        state = 'Drying dock dust bag'
    if task == 14 and task_code(data,12) is not None:
        state = enum_label(WASH, task_code(data,12))
    if task_code(data,2) == 1:
        state = f'Paused ({state})' if state else 'Paused'
    result['activity'] = state
    # Preserve the numeric code in diagnostics alongside the protocol label.
    result['station_bag_code'] = data.get('station_bag_code')
    result['station_bag_status'] = enum_label(STATION_BAG_STATUS, result['station_bag_code'])
    percent = data.get('heavy_detergent_percent')
    result['heavy_detergent_remaining'] = percent if percent is not None and 0 <= percent <= 100 else None
    result['station_activity'] = station_activity(data)
    codes = data.get('error_codes')
    if codes is not None:
        # Keep raw codes; 0 and empty structures are not necessarily errors.
        nonzero = sorted({e['code'] for e in codes if e['code'] != 0})
        if nonzero:
            label = ', '.join(map(str, nonzero))
            result['reported_error_codes'] = label if len(label) <= 240 else f'{len(nonzero)} reported codes (see attributes)'
        else:
            # Empty protobuf entries provide no error code. Keep counts in diagnostics.
            result['reported_error_codes'] = 'None reported'
    return result


def station_activity(base):
    task, wash = task_code(base,1), task_code(base,12)
    if task in (1, 19) and bag_drying(base):
        return 'Drying dock dust bag'
    if task == 14:
        return enum_label(WASH, wash) if wash in WASH else None
    if task in (19,20):
        return TASK[task]
    if 4 in base.get('parallel_wash_statuses', []):
        return 'Drying mop'
    if 3 in base.get('parallel_wash_statuses', []):
        return 'Washing mop'
    if task == 1 and base.get('station_contact_code') in (2,3):
        if base.get('parallel_task_unknown') or any(t != 1 for t in base.get('parallel_tasks',[])):
            return 'Parallel activity reported'
        return 'Idle (primary task)'
    if task in TASK and task != 0:
        return 'No primary station task'
    return None


def cleaning_values(base, working):
    task = task_code(base,1)
    if task not in (2,3,4,5,6,17):
        if task in TASK and task != 0:
            return dict(cleaning_area=0, cleaning_elapsed=0, cleaning_remaining=0, cleaning_progress=0)
        return {}
    result = {}
    for source, key in [('cleaned_area_m2','cleaning_area'),('elapsed_seconds','cleaning_elapsed'),('remaining_seconds','cleaning_remaining')]:
        value = working.get(source)
        if value is not None and value >= 0:
            result[key] = value
    progress = working.get('working_progress_raw')
    if progress is not None and 0 <= progress <= 100:
        # Upstream convention: <=1 is fractional; exact scale not verified on Flow 2.
        result['cleaning_progress'] = round(progress * 100 if progress <= 1 else progress, 1)
    return result


def drying_values(base, working):
    # The primary task must be recognized before declaring drying inactive.
    task, wash = task_code(base,1), task_code(base,12)
    if task not in TASK or task == 0:
        return {}
    if task == 14 and wash not in WASH:
        return {}
    if not (task == 14 and wash == 4) and 4 not in base.get('parallel_wash_statuses',[]):
        if 14 in base.get('parallel_tasks',[]) and any(x is None for x in base.get('parallel_wash_statuses',[])):
            return {}
        return {'drying_elapsed':0, 'drying_total':0, 'drying_remaining':0, 'drying_progress':0}
    elapsed, total = working.get('drying_time_raw'), working.get('total_drying_time_raw')
    if elapsed is None or total is None or not 0 <= elapsed <= total or total <= 0:
        return {}
    return {'drying_elapsed':elapsed, 'drying_total':total, 'drying_remaining':total-elapsed,
            'drying_progress':round(100*elapsed/total, 2)}
