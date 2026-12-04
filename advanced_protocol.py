"""Bounded map decoding and explicit reset/start encoding.
Protocol reference: nadavbau/narwal-integration, MIT (2026 Nadav Baumer).
No raw map or room names are included in diagnostics.
"""
import struct
import zlib
from .live_protocol import fields, unframe, varint, pb_int, encode_varint

MAP_TOPIC = 'map/get_map'
START_TOPIC = 'clean/start_clean'
RESET_TOPIC = 'consumable/reset_consumable_info'
MODES = {'Vacuum': (2, 1), 'Mop': (3, 2), 'Vacuum and mop': (4, 4), 'Vacuum then mop': (5, 3)}
# Exact, deliberately narrow English aliases; no fuzzy name matching or guessed codes.
RESET_ITEMS = {'station bag':20, 'station dust bag':20, 'dust bin filter':1, 'dustbin filter':1,
               'side brush':3, 'anti-tangle side brush':3, 'main floating brush':5,
               'roller brush':5, 'main brush':5}

def reset_item(item):
    return RESET_ITEMS.get(item.name.strip().casefold()) if item.reset_supported else None

def blob(n, data):
    return encode_varint(n << 3 | 2) + encode_varint(len(data)) + data

def first(f, n, wire=0, default=None):
    return next((v for w,v in f.get(n, []) if w == wire), default)

def reset_payload(code):
    if type(code) is not int or code not in RESET_ITEMS.values():
        raise ValueError('Unsupported reset item')
    return blob(1, pb_int(2, code))

def decode_map(payload):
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
        rooms[rid] = name or f'Room {rid}'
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
    return {**geometry(m),'map_id':map_id,'rooms':rooms,'blocked':sorted(blocked),'width':first(m,4),
            'height':first(m,5),'grid':first(m,17,2,b''),'format':first(m,18),'rotation':first(m,25,default=0)}

def start_payload(snapshot, rooms=None, mode='Vacuum and mop', fan=2, humidity=2, passes=1):
    if mode not in MODES or type(fan) is not int or fan not in range(1,6) or type(humidity) is not int or humidity not in range(1,4) or type(passes) is not int or passes not in (1,2):
        raise ValueError('Invalid cleaning preferences')
    allowed=set(snapshot['rooms'])-set(snapshot['blocked'])
    ids=sorted(allowed) if rooms is None else rooms
    if not isinstance(ids,list) or not ids or any(type(i) is not int or i not in allowed for i in ids) or len(set(ids))!=len(ids):
        raise ValueError('No eligible rooms or invalid/restricted room selection')
    cm, task=MODES[mode]
    body=pb_int(1,snapshot['map_id'])
    for order,rid in enumerate(ids,1):
        param=pb_int(1,cm)
        if cm in (2,4,5): param+=pb_int(2,fan)
        if cm in (3,4,5): param+=pb_int(4,humidity)
        for field in {2:(5,),3:(6,),4:(7,),5:(5,6)}[cm]: param+=pb_int(field,passes)
        body+=blob(2,blob(1,pb_int(1,1)+pb_int(2,rid))+blob(2,param)+pb_int(3,order))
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
