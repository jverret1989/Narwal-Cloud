"""Experimental one/two-rectangle start, derived from Flow 2 native readback.
Each rectangle must be within a single unrestricted room.
"""
from .advanced_protocol import first, blob, MODES, mode_parameters
from .live_protocol import fields, pb_int
from .map_renderer import grid_pixels, signed32

MAX_SIDE = 150
MIN_SIDE = 10

def read_rectangle(zone):
    if first(zone,1)!=2 or len(zone.get(3,[]))!=4: return None
    corners=[]
    for w,b in zone[3]:
        if w!=2: return None
        p=fields(b)
        if any(k not in (1,2) or len(v)!=1 or v[0][0]!=0 for k,v in p.items()):return None
        x,y=(signed32(first(p,k,default=0)) for k in (1,2))
        if abs(x)>100000 or abs(y)>100000:return None
        corners.append((x,y))
    x0,y0=min(x for x,y in corners),min(y for x,y in corners)
    x1,y1=max(x for x,y in corners),max(y for x,y in corners)
    if x0==x1 or y0==y1 or set(corners)!={(x0,y0),(x0,y1),(x1,y0),(x1,y1)}:return None
    return [x0,y0,x1,y1]

def rectangle_points(rect):
    x0,y0,x1,y1=rect
    # Observed map-cell contour: top edge one cell above selection corner.
    top=y1+1
    corners=[(x0,y1),(x1,y1),(x1,y0),(x0,y0)]
    boundary=([(x,top) for x in range(x0,x1+1)]+[(x1,y) for y in range(top-1,y0-1,-1)]
              +[(x,y0) for x in range(x1-1,x0-1,-1)]+[(x0,y) for y in range(y0+1,top)])
    return corners,boundary

def zone_grid(snapshot):
    return [snapshot.get(k) for k in ('left','bottom','width','height','map_revision')]

def validate_rectangle(snapshot, rect, expected_grid):
    if snapshot.get('format')!=3 or zone_grid(snapshot)!=expected_grid or len(expected_grid)!=5 or any(type(x) is not int for x in expected_grid) or expected_grid[4]<=0:
        raise ValueError('Refresh the active floor: map geometry changed or unsupported')
    if not isinstance(rect,list) or len(rect)!=4 or any(type(x) is not int or abs(x)>100000 for x in rect):raise ValueError('Invalid rectangle')
    x0,y0,x1,y1=rect
    if not MIN_SIDE<=x1-x0<=MAX_SIDE or not MIN_SIDE<=y1-y0<=MAX_SIDE:raise ValueError('Rectangle size outside supported bounds')
    left,bottom,w,h,_=expected_grid
    if not(left<=x0<x1<left+w and bottom<=y0<y1+1<bottom+h):raise ValueError('Rectangle outside current floor')
    pixels=grid_pixels(snapshot);rid=None
    for y in range(y0,y1+2):
        for x in range(x0,x1+1):
            cell=pixels[(y-bottom)*w+x-left];room=cell>>8
            if cell&16 or room not in snapshot['rooms'] or room in snapshot['blocked'] or rid is not None and rid!=room:raise ValueError('Choose open floor inside one unrestricted room')
            rid=room
    # Conservative bounding-box rejection for no-go areas and virtual walls.
    for poly in snapshot.get('regions',[])+snapshot.get('walls',[]):
        if not poly:continue
        if min(x for x,y in poly)<=x1+1 and max(x for x,y in poly)>=x0-1 and min(y for x,y in poly)<=y1+2 and max(y for x,y in poly)>=y0-1:
            raise ValueError('Rectangle overlaps or approaches a mapped restriction')
    return rid

def encode_point(p):
    return b''.join(pb_int(i,v & ((1<<64)-1)) for i,v in enumerate(p,1) if v)

def zone_rectangles(zone):
    """Keep legacy flat rectangle; accept a list of one or two rectangles."""
    if not isinstance(zone,list): raise ValueError('Invalid zone selection')
    rects=[zone] if len(zone)==4 and all(type(v) is int for v in zone) else zone
    if not 1<=len(rects)<=2 or any(not isinstance(r,list) or len(r)!=4 or any(type(v) is not int or abs(v)>100000 for v in r) for r in rects):
        raise ValueError('Select one or two valid rectangles')
    if len(rects)==2:
        a,b=rects
        if a[0]<=b[2] and b[0]<=a[2] and a[1]<=b[3]+1 and b[1]<=a[3]+1:
            raise ValueError('Zones and their cleaning boundaries must not overlap')
    return [list(r) for r in rects]


def zone_start_payload(snapshot,rect,expected_grid,mode,fan,humidity,passes):
    rects=zone_rectangles(rect)
    for r in rects: validate_rectangle(snapshot,r,expected_grid)
    if (not isinstance(mode, str) or mode not in MODES
            or type(passes) is not int or passes not in (1,2)
            or (mode != 'Mop' and (type(fan) is not int or fan not in range(1,6)))
            or (mode != 'Vacuum' and (type(humidity) is not int or humidity not in range(1,4)))):
        raise ValueError('Unsupported experimental zone preferences')
    cm, task_type = MODES[mode]
    # Preserve the original Flow 2 combined capture byte for byte. Other
    # modes use the ordinary fixed room parameters with rectangular targets.
    if cm == 4:
        param=b''.join(pb_int(k,v) for k,v in [(1,4),(2,fan),(3,1),(4,humidity),(7,passes),(8,2),(9,1)])
    else:
        param = mode_parameters(cm, fan, humidity, passes)
    task=pb_int(1,snapshot['map_id'])
    for order,r in enumerate(rects,1):
        corners,boundary=rectangle_points(r)
        zone=pb_int(1,2)+pb_int(2,order)+b''.join(blob(3,encode_point(p)) for p in corners)+b''.join(blob(4,encode_point(p)) for p in boundary)
        task+=blob(2,blob(1,zone)+blob(2,param)+pb_int(3,order))
    if cm == 4:
        task += blob(3, pb_int(1, 1))
    task += pb_int(5, task_type)
    return blob(1,task)
