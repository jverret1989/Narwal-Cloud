"""Read-only experimental map layers from observed Narwal protobuf structures.
Furniture type codes are preserved for automatic classification by the card. No raw payloads
are retained or exported in diagnostics. Saved map browsing never switches maps.
"""
import math
from .live_protocol import fields, unframe
from .advanced_protocol import first, ROOM_TYPES, distinct_room_names

SAVED_MAP_TOPIC = 'map/get_all_reduced_maps'


def grid_point(raw):
    from .map_renderer import signed32
    f=fields(raw)
    if not f or set(f)-{1,2} or any(w!=0 for vs in f.values() for w,_ in vs):
        raise ValueError('Unknown grid point format')
    return tuple(signed32(first(f,n,default=0)) for n in (1,2))


def inside(s,p):
    return (s.get('left') is not None and s.get('bottom') is not None and
            isinstance(s.get('width'),int) and isinstance(s.get('height'),int) and
            s['left']<=p[0]<s['left']+s['width'] and s['bottom']<=p[1]<s['bottom']+s['height'])


def outline(raw, field, snapshot, limit=5000):
    f=fields(raw); entries=f.get(field,[])
    if not 3<=len(entries)<=limit or any(w!=2 for w,_ in entries):
        raise ValueError('Invalid outline')
    pts=[grid_point(b) for _,b in entries]
    if len(set(pts))<3 or not all(inside(snapshot,p) for p in pts):
        raise ValueError('Outline outside map')
    if any(max(abs(a[0]-b[0]),abs(a[1]-b[1]))>2 for a,b in zip(pts,pts[1:]+pts[:1])):
        raise ValueError('Outline is not a continuous grid boundary')
    return pts


def decode_layers(m,s):
    from .map_renderer import point,float_field
    carpets=[]; objects=[]
    for w,raw in m.get(26,[])[:40]:
        if w!=2 or len(raw)>150000: continue
        try: carpets.append(outline(raw,2,s))
        except (ValueError,TypeError,OverflowError,IndexError): continue
    # VisionData field 1 carries furniture records; preserve field 2 type codes.
    # Angle convention and cross-model alignment still need live verification.
    for w,raw in m.get(32,[])[:2]:
        if w!=2 or len(raw)>100000: continue
        try: records=fields(raw).get(1,[])
        except ValueError: continue
        for wire,record in records[:100]:
            if wire!=2: continue
            try:
                f=fields(record); dims=fields(first(f,3,2,b'')); center=point(first(dims,1,2))
                width,height=float_field(dims,2),float_field(dims,3)
                angle=float_field(f,4) if 4 in f else 0.0
                kind=first(f,2)
                if center is None or width is None or height is None or angle is None or not isinstance(kind,int): continue
                if not (0<width<=s['width'] and 0<height<=s['height'] and abs(angle)<=360 and inside(s,center)): continue
                # Beds and sofas use clockwise angles in the app's furniture frame.
                # The original 0/180-degree captures could not distinguish the sign.
                # A subsequent capture with 90/269.955-degree rotations showed the
                # opposite facing direction. Correct the full angle before projecting
                # into Y-up map cells; preserve the other families' prior convention.
                # Related bed/sofa variants use this convention provisionally.
                rad=math.radians(-angle if kind in (1,2,3,13,14,15,16,30) else angle)
                c=math.cos(rad); sn=math.sin(rad)
                corners=[(center[0]+x*c-y*sn,center[1]+x*sn+y*c) for x,y in ((-width/2,-height/2),(width/2,-height/2),(width/2,height/2),(-width/2,height/2))]
                if all(inside(s,p) for p in corners): objects.append({'type_code':kind,'points':corners})
            except (ValueError,TypeError,OverflowError,IndexError): continue
    return {'carpets':carpets,'vision_objects':objects}


def map_name(m,mid):
    name=first(m,28,2,b'').decode('utf-8','replace').strip()[:100]
    return ''.join(c for c in name if ord(c)>=32) or f'Map {mid}'


def decode_saved_maps(payload,overrides=None):
    from .map_renderer import geometry,normalized,signed32
    if len(payload)>5_000_000: raise ValueError('Saved map response too large')
    f=fields(unframe(payload))
    if first(f,1)!=1: raise ValueError('Saved maps request rejected')
    result=[]; seen=set()
    for w,raw in f.get(2,[])[:12]:
        if w!=2: continue
        m=fields(raw); mid=first(m,1); width,height=first(m,4),first(m,5)
        if not isinstance(mid,int) or not 0<mid<2**31 or mid in seen or first(m,19)==1: continue
        if not isinstance(width,int) or not isinstance(height,int) or not 0<width<=1500 or not 0<height<=1500 or width*height>750000: continue
        border=fields(first(m,6,2,b''))
        s={'left':signed32(first(border,3,default=0)),'bottom':signed32(first(border,1,default=0)),'width':width,'height':height}
        if not first(m,6,2): continue
        rooms={}
        for ww,b in m.get(12,[])[:250]:
            if ww!=2: continue
            r=fields(b); rid=first(r,1)
            if not isinstance(rid,int) or not 0<rid<2**31: continue
            name=first(r,3,2,b'').decode('utf-8','replace').strip()[:100]
            rooms[rid]=(overrides or {}).get(str(mid),{}).get(str(rid)) or name or ROOM_TYPES.get(first(r,2),f'Room {rid}')
        rooms = distinct_room_names(rooms)
        # Reduced map field 1: room ID + ordered grid contour. Preview only.
        paths={}; centers={}; count=0
        try:
            reduced=fields(first(m,29,2,b''))
            for ww,b in reduced.get(1,[])[:100]:
                if ww!=2: continue
                r=fields(b); rid=first(r,1)
                if rid not in rooms or rid in paths: continue
                pts=outline(first(r,2,2,b''),1,s)
                count+=len(pts)
                if count>10000: break
                coords=[(x-s['left'],height-1-(y-s['bottom'])) for x,y in pts]
                paths[str(rid)]='M'+'L'.join(f'{x} {y}' for x,y in coords)+'Z'
                center_raw=first(fields(first(r,2,2,b'')),2,2)
                try: center=normalized(s,grid_point(center_raw)) if center_raw else None
                except ValueError: center=None
                if center: centers[str(rid)]=center
        except (ValueError,TypeError,OverflowError,IndexError): paths={}; centers={}
        layers=decode_layers(m,s)
        def shape(pts): return [normalized(s,p) for p in pts]
        vector={'version':1,'view_box':[0,0,width,height],'rooms':paths,'unassigned':'','obstacles':'','regions':[],'walls':[],'no_carpet':[],'trail':[], 'carpets':[shape(p) for p in layers['carpets']], 'vision_objects':[{'type_code':o['type_code'],'points':shape(o['points'])} for o in layers['vision_objects']]}
        result.append({'map_id':mid,'name':map_name(m,mid),'main_map':first(m,30)==1,'rooms':rooms,'room_centers':centers,'vector_map':vector if paths else None})
        seen.add(mid)
    return result
