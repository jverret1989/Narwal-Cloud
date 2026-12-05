"""Read-only display-map pose decoder; no binary trajectory guesses."""
from .advanced_protocol import first
from .live_protocol import fields, unframe
from .map_renderer import pose
DISPLAY_TOPIC = 'map/display_map'

def decode_display(payload):
    f=fields(unframe(payload))
    return {'position':pose(first(f,1,2)), 'room':first(f,4), 'map_type':first(f,6),
            'timestamp':first(f,10), 'trajectory_bytes':sum(len(b) for w,b in f.get(2,[]) if w==2)}

def project(position, grid, vector):
    if position is None or not grid or not vector: return None
    w,h,left,bottom=grid
    if left is None or bottom is None: return None
    x,y=position[0]-left,position[1]-bottom
    if not 0<=x<w or not 0<=y<h: return None
    bx,by,bw,bh=vector['view_box']
    u,v=(x+.5-bx)/bw,(h-y-.5-by)/bh
    if not 0<=u<=1 or not 0<=v<=1: return None
    return [round(u,6),round(v,6)]
