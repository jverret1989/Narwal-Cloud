"""Bounded map decoding and explicit reset/start encoding.
Protocol reference: nadavbau/narwal-integration, MIT (2026 Nadav Baumer).
No raw map or room names are included in diagnostics.
"""
import struct
import json
import zlib
from .live_protocol import fields, unframe, varint, pb_int, encode_varint
from .native_trajectory import decode_trajectory
from .cleaning_profile import FREO_Z_ULTRA_PRODUCT_ID

MAP_TOPIC = 'map/get_map'
START_TOPIC = 'clean/start_clean'
CURRENT_TASK_TOPIC = 'clean/current_clean_task/get'
RESET_TOPIC = 'consumable/reset_consumable_info'
WASH_RIBS = 4
MODES = {'Vacuum': (2, 1), 'Mop': (3, 2), 'Vacuum and mop': (4, 4), 'Vacuum then mop': (5, 3)}
# Exact, deliberately narrow English aliases; no fuzzy name matching or guessed codes.
RESET_ITEMS = {'station bag':20, 'station dust bag':20, 'dust bin filter':1, 'dustbin filter':1,
               'side brush':3, 'anti-tangle side brush':3, 'main floating brush':5,
               'roller brush':5, 'main brush':5}

def reset_item(item):
    if not item.reset_supported:
        return None
    name = item.name.strip().casefold()
    if getattr(item, 'product_id', None) == FREO_Z_ULTRA_PRODUCT_ID:
        # Issue #4. No confirmed replacement ID for the insert bin or Silver Ion Mop.
        if name in ('dust bin filter', 'dustbin filter'):
            return None
        # Issue #4: the app and dashboard both stayed at 296 hours after reset.
        if name == 'zero-tangling floating brush' or RESET_ITEMS.get(name) == 5:
            return None
        if name == 'base station disinfection dust bag':
            return 20
    return RESET_ITEMS.get(name)

def blob(n, data):
    return encode_varint(n << 3 | 2) + encode_varint(len(data)) + data

def first(f, n, wire=0, default=None):
    return next((v for w,v in f.get(n, []) if w == wire), default)

def reset_payload(code):
    if type(code) is not int or code not in RESET_ITEMS.values():
        raise ValueError('Unsupported reset item')
    # ConsumableInfoPayload.replaceItems is a packed repeated enum.
    return blob(1, blob(2, encode_varint(code)))


# Upstream RoomInfo.type enum mapping (MIT attribution in LICENSE).
ROOM_TYPES = {1:'Master bedroom',2:'Bedroom',3:'Living Room',4:'Kitchen',5:'Bathroom',6:'Toilet',7:'Dining room',8:'Dining room',9:'Balcony',10:'Utility room',11:'Study',12:'Nursery',13:'Recreation room',14:'Storage room',15:'Other'}

def parse_room_overrides(value):
    if not isinstance(value,str) or len(value)>20000:
        raise ValueError('Invalid room overrides')
    data=json.loads(value or '{}')
    if not isinstance(data,dict): raise ValueError('Expected an object')
    for mid,rooms in data.items():
        if not mid.isascii() or not mid.isdecimal() or not 0<int(mid)<2**31 or str(int(mid))!=mid or not isinstance(rooms,dict): raise ValueError('Invalid map ID')
        for rid,name in rooms.items():
            if not rid.isascii() or not rid.isdecimal() or not 0<int(rid)<2**31 or str(int(rid))!=rid or not isinstance(name,str) or not 0<len(name.strip())<=100 or any(ord(c)<32 for c in name): raise ValueError('Invalid room ID or name')
    return data

def distinct_room_names(rooms):
    """Keep unique labels intact, including explicit overrides."""
    from collections import Counter
    counts = Counter(name.casefold() for name in rooms.values())
    used = set(counts)
    result = {}
    for rid, name in rooms.items():
        if counts[name.casefold()] > 1:
            name = f'{name} (ID {rid})'
            while name.casefold() in used:
                name += '*'
            used.add(name.casefold())
        result[rid] = name
    return result


def decode_map(payload, overrides=None):
    f = fields(unframe(payload))
    if first(f,1) != 1 or first(f,3) == 0:
        raise ValueError('Map not available or rejected')
    raw = first(f,2,2)
    if raw is None: raise ValueError('Missing map')
    m = fields(raw)
    map_id = first(m,1) or first(f,5)
    if not isinstance(map_id,int) or not 0 < map_id < 2**31 or first(m,19)==1:
        raise ValueError('Invalid or unfinished map')
    rooms = {}
    for w,b in m.get(12,[]):
        if w != 2: raise ValueError('Unknown room format')
        r = fields(b); rid=first(r,1)
        if type(rid) is not int or not 0 < rid < 2**31 or rid in rooms or len(rooms)>=250:
            raise ValueError('Invalid room ID')
        name = first(r,3,2,b'').decode('utf-8','replace').strip()[:100]
        kind=first(r,2); instance=first(r,8,default=0)
        fallback=ROOM_TYPES.get(kind, f'Room {rid}')
        if kind in ROOM_TYPES and instance>1: fallback+=f' {instance}'
        override=(overrides or {}).get(str(map_id),{}).get(str(rid))
        rooms[rid] = (override.strip() if override else name or fallback)
    rooms = distinct_room_names(rooms)
    blocked=set()
    for w,b in m.get(9,[]):
        if w != 2: raise ValueError('Unknown restriction format')
        r=fields(b); mode=first(r,5,default=0); rid=first(r,4)
        # Exclude all whole-room restrictions, including mode-specific ones.
        if mode==1 or rid:
            if not rid or rid not in rooms: raise ValueError('Unresolved room restriction')
            blocked.add(rid)
        elif mode!=0: raise ValueError('Unknown restriction mode')
    from .map_renderer import geometry
    from .map_layers import decode_layers,map_name
    g={**geometry(m),'width':first(m,4),'height':first(m,5)}
    return {**g,**decode_layers(m,g),'map_name':map_name(m,map_id),'map_id':map_id,'map_revision':first(m,34),'rooms':rooms,'blocked':sorted(blocked),'width':first(m,4),
            'height':first(m,5),'native_trajectory':decode_trajectory(first(m,13,2)), 'grid':first(m,17,2,b''),'format':first(m,18),'rotation':first(m,25,default=0)}

def validate_room_preferences(value, rooms, mode):
    """Strict JSON-compatible per-room settings, or None for uniform plans."""
    if value is None:
        return None
    if mode != 'Vacuum and mop' or not isinstance(rooms, list) or not rooms or not isinstance(value, dict) or set(value) != {str(r) for r in rooms}:
        raise ValueError('Individual preferences require vacuum and mop and exactly the selected room IDs')
    result = {}
    for rid, pref in value.items():
        if not isinstance(pref, dict) or not {'fan','humidity','passes'} <= set(pref) or set(pref)-{'fan','humidity','passes','precision'}:
            raise ValueError('Invalid individual room preferences')
        for k, allowed in [('fan',range(1,6)),('humidity',range(1,4)),('passes',(1,2,3)),('precision',(1,2))]:
            if k == 'precision' and k not in pref: continue
            if type(pref[k]) is not int or pref[k] not in allowed:
                raise ValueError('Invalid individual room preference value')
        result[rid] = dict(pref)
    return result


def z_custom_payload(snapshot, rooms, settings):
    """Issue #4, Freo Z Ultra task type 5. Bind each setting to its room ID."""
    validate_z_settings(rooms, settings)
    allowed = set(snapshot['rooms']) - set(snapshot['blocked'])
    if not set(rooms) <= allowed:
        raise ValueError('Invalid custom room selection')
    body = pb_int(1, snapshot['map_id'])
    for order, rid in enumerate(rooms, 1):
        pref = settings[str(rid)]
        mode = MODES[pref['mode']][0]
        if pref.get('smart'):
            # Issue #4 task 5, room field 9. Standard fallback if smart is ignored.
            param = pb_int(1, mode)
            if mode != 3:
                param += pb_int(2, 2)
            if mode != 2:
                param += pb_int(4, 2)
            for field in {2:(5,), 3:(6,), 4:(5,6,7), 5:(5,6)}[mode]:
                param += pb_int(field, 1)
            param += pb_int(8, 1) + pb_int(9, 1)
        else:
            level = 'fan' if mode == 2 else 'humidity'
            param = (pb_int(1, mode) + pb_int(2 if mode == 2 else 4, pref[level])
                     + pb_int(5 if mode == 2 else 6, pref['passes']) + pb_int(8, pref['coverage']))
        body += blob(2, blob(1, pb_int(1, 1) + pb_int(2, rid)) + blob(2, param) + pb_int(3, order))
    return blob(1, body + pb_int(5, 5))


def validate_z_settings(rooms, settings):
    if not 1 <= len(rooms) <= 16 or len(set(rooms)) != len(rooms):
        raise ValueError('Choose 1 to 16 distinct rooms')
    if not isinstance(settings, dict) or set(settings) != {str(r) for r in rooms}:
        raise ValueError('Missing or extra room preferences')
    for rid in rooms:
        pref = settings[str(rid)]
        if isinstance(pref, dict) and 'smart' in pref:
            if (pref['smart'] is not True or set(pref) != {'mode','smart'}
                    or not isinstance(pref['mode'], str) or pref['mode'] not in MODES):
                raise ValueError('Freo Mind requires a supported mode without fixed preferences')
            continue
        if not isinstance(pref, dict) or pref.get('mode') not in ('Vacuum', 'Mop'):
            raise ValueError('Choose Vacuum or Mop for each room')
        vacuum = pref['mode'] == 'Vacuum'
        level = 'fan' if vacuum else 'humidity'
        limits = {level: 4 if vacuum else 3, 'passes': 3, 'coverage': 2}
        if set(pref) != {'mode', *limits} or any(
            type(pref[k]) is not int or not 1 <= pref[k] <= limit for k, limit in limits.items()
        ):
            raise ValueError('Invalid room preference')


def mode_parameters(cm, fan, humidity, passes):
    # Only include settings for the requested operation.
    param = pb_int(1, cm)
    if cm in (2, 4, 5):
        param += pb_int(2, fan)
    if cm in (3, 4, 5):
        param += pb_int(4, humidity)
    for field in {2:(5,), 3:(6,), 4:(7,), 5:(5,6)}[cm]:
        param += pb_int(field, passes)
    return param


def start_payload(snapshot, rooms=None, mode='Vacuum and mop', fan=2, humidity=2, passes=1, room_preferences=None, precision=None, smart_clean=None):
    if mode not in MODES or type(fan) is not int or fan not in range(1,6) or type(humidity) is not int or humidity not in range(1,4) or type(passes) is not int or passes not in (1,2,3) or (passes == 3 and mode != 'Vacuum and mop') or (precision is not None and (type(precision) is not int or precision not in (1,2) or mode != 'Vacuum and mop')):
        raise ValueError('Invalid cleaning preferences')
    allowed=set(snapshot['rooms'])-set(snapshot['blocked'])
    ids=sorted(allowed) if rooms is None else rooms
    if not isinstance(ids,list) or not ids or any(type(i) is not int or i not in allowed for i in ids) or len(set(ids))!=len(ids):
        raise ValueError('No eligible rooms or invalid/restricted room selection')
    custom=validate_room_preferences(room_preferences, rooms, mode)
    if custom is not None and precision is not None:
        raise ValueError('Choose uniform or individual coverage precision, not both')
    if custom is None and (precision is not None or passes == 3):
        custom={str(r):{'fan':fan,'humidity':humidity,'passes':passes,'precision':precision or 1} for r in ids}
    if smart_clean is not None and (type(smart_clean) is not bool or custom is None):
        raise ValueError("Experimental AI Smart Cleaning requires custom vacuum-and-mop room cleaning")
    cm, task=MODES[mode]
    if custom is not None: task=7  # captured custom room task
    body=pb_int(1,snapshot['map_id'])
    for order,rid in enumerate(ids,1):
        if custom is not None:
            p=custom[str(rid)]
            # Observed auxiliary values: field 3 = 1; field 8 = 1 or 2.
            # Field 8 is the provisional coverage precision mapping from native Flow 2 captures.
            param=b''.join(pb_int(k,v) for k,v in [(1,4),(2,p['fan']),(3,1),(4,p['humidity']),(7,p['passes']),(8,p.get('precision',1))])
            # Experimental: explicit Freo Mind flag, default OFF for custom tasks.
            # Do not infer support from a missing field in current-task readback.
            param+=pb_int(9,int(smart_clean is True))
            body+=blob(2,blob(1,pb_int(1,1)+pb_int(2,rid))+blob(2,param)+pb_int(3,order))
            continue
        param = mode_parameters(cm, fan, humidity, passes)
        body+=blob(2,blob(1,pb_int(1,1)+pb_int(2,rid))+blob(2,param)+pb_int(3,order))
    if custom is not None:
        # TaskOption is nested at task field 3; its field 1 is the candidate AI flag.
        # Leave unrelated TaskOption fields untouched.
        body+=blob(3,pb_int(1,int(smart_clean is True)))
    return blob(1,body+pb_int(5,task))

def render_png(snapshot):
    """Static room grid only (no trajectory, markers, or inferred no-go polygons)."""
    w,h=snapshot['width'],snapshot['height']; compressed=snapshot['grid']
    if not isinstance(w,int) or not isinstance(h,int) or not 0<w<=1500 or not 0<h<=1500 or w*h>750000 or not compressed:
        return None
    if snapshot['format'] not in (None,0,3): return None
    try:
        d=zlib.decompressobj(47); raw=d.decompress(compressed, w*h*6+32)
        if not d.eof or d.unconsumed_tail: return None
        f=fields(raw); packed=first(f,1,2)
        if packed is None: return None
        pixels=[]; pos=0
        while pos<len(packed) and len(pixels)<=w*h:
            v,pos=varint(packed,pos); pixels.append(v)
        if len(pixels)!=w*h or pos!=len(packed): return None
        colors=[(166,205,240),(192,226,195),(243,205,160),(208,190,238),(244,192,207),(161,220,217)]
        def color(v):
            if v==0:return (245,245,247)
            if v==32:return (218,223,229)
            if v==40:return (114,123,135)
            rid=v>>8; c=colors[(rid-1)%len(colors)] if rid else (190,199,210)
            if rid in snapshot['blocked']:c=(223,155,155)
            return tuple(max(0,x-65) for x in c) if v&16 else c
        # Grid orientation follows the raw map, not app rotation.
        rows=b''.join(b'\0'+bytes(k for v in pixels[y*w:(y+1)*w] for k in color(v)) for y in range(h-1,-1,-1))
        def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
        return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b'')
    except (ValueError,zlib.error,OverflowError):return None


def decode_current_task(payload, *, include_settings=False):
    """Read-only CleanTask response; reject unknown or mixed zone shapes.

    Shape documented in sjmotew/NarwalIntegration issue #25 (Flow 2).
    Cloud readback verified on a Flow 2 multi-room capture.
    """
    f = fields(unframe(payload))
    raw = first(f, 2, 2)
    if first(f, 1) != 1 or raw is None:
        return None
    task = fields(raw)
    mid = first(task, 1)
    items = task.get(2, [])
    if not isinstance(mid, int) or not 0 < mid < 2**31 or not 0 < len(items) <= 250:
        return None
    ordered = []
    settings = {}
    kinds=set()
    from .zone_protocol import read_rectangle
    for w, value in items:
        if w != 2: return None
        item = fields(value)
        zone = fields(first(item, 1, 2, b''))
        rid, order, kind = first(zone, 2), first(item, 3), first(zone,1)
        if not isinstance(order,int) or not 0<order<=250:return None
        kinds.add(kind)
        if kind==1 and isinstance(rid,int) and 0<rid<2**31:
            ordered.append((order,rid))
            if include_settings and len(items) <= 16:
                # Read only known numeric fields. Never infer omitted values or
                # reuse the observations as commands.
                try:
                    param = fields(first(item, 2, 2, b''))
                except ValueError:
                    param = {}
                keys = {1:'mode', 2:'fan', 4:'humidity', 5:'vacuum_cycles',
                        6:'mop_cycles', 7:'combined_cycles', 8:'overlap', 9:'smart'}
                settings[rid] = {key: value for n, key in keys.items()
                                 if len(param.get(n, [])) == 1
                                 and (value := first(param, n)) is not None and 0 <= value <= 255}
        elif kind==2:
            rect=read_rectangle(zone)
            if rect is None:return None
            ordered.append((order,rect))
        else:return None
    if len(kinds)!=1 or len({o for o,_ in ordered})!=len(ordered):return None
    values=[value for _,value in sorted(ordered)]
    if 2 in kinds:return {'map_id':mid,'rooms':[],'zones':values,'source':'robot_current_task'}
    if len(set(values))!=len(values):return None
    job = {'map_id':mid,'rooms':values,'source':'robot_current_task'}
    if settings and any(settings.values()):
        job['reported_settings'] = {
            'task_type': first(task, 5),
            'in_room_order': [settings[rid] for rid in values],
        }
    return job
