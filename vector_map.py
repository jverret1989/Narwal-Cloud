"""Trace exact cell-union outlines. No invented geometry or remote SVG markup."""
from collections import defaultdict

MAX_EDGES=100_000
MAX_PATH_CHARS=140_000

def trace(cells, w, h):
    """Return closed orthogonal rings; preserve holes and disconnected islands."""
    edges=set()
    for i in cells:
        x,y=i%w,i//w
        if y==0 or i-w not in cells: edges.add((x,y,x+1,y))
        if x==w-1 or i+1 not in cells: edges.add((x+1,y,x+1,y+1))
        if y==h-1 or i+w not in cells: edges.add((x+1,y+1,x,y+1))
        if x==0 or i-1 not in cells: edges.add((x,y+1,x,y))
        if len(edges)>MAX_EDGES: raise ValueError('Vector edge limit')
    starts=defaultdict(set)
    for x,y,u,v in edges: starts[x,y].add((u,v))
    paths=[]; size=0
    while edges:
        x,y,u,v=next(iter(edges)); origin=(x,y); points=[origin]; prev=(x,y); cur=(u,v)
        while True:
            edges.remove((*prev,*cur)); starts[prev].remove(cur)
            if cur==origin: break
            dx,dy=cur[0]-prev[0],cur[1]-prev[1]
            # Clockwise boundary; turn right first at a diagonal contact.
            opts=starts[cur]
            nxt=next(((cur[0]+a,cur[1]+b) for a,b in ((-dy,dx),(dx,dy),(dy,-dx),(-dx,-dy)) if (cur[0]+a,cur[1]+b) in opts),None)
            if nxt is None: raise ValueError('Open outline')
            if (nxt[0]-cur[0],nxt[1]-cur[1])!=(dx,dy): points.append(cur)
            prev,cur=cur,nxt
        d='M'+'L'.join(f'{a} {b}' for a,b in points)+'Z'; size+=len(d)
        if size>MAX_PATH_CHARS: raise ValueError('Vector path limit')
        paths.append(d)
    return ''.join(paths)

def build_vector(pixels,w,h,known,view_box,regions,trail):
    """Pixel indices follow PNG orientation. Return bounded JSON geometry."""
    rooms=defaultdict(set); obstacles=set(); unknown=set()
    for i,v in enumerate(pixels):
        if not v: continue
        j=(h-1-i//w)*w+i%w; rid=v>>8
        if rid in known: rooms[rid].add(j)
        else: unknown.add(j)
        if v&16 or v==40: obstacles.add(j)
    if not rooms or len(rooms)>100: return None
    try:
        paths={str(k):trace(c,w,h) for k,c in sorted(rooms.items())}
        other=trace(unknown,w,h); obstacle=trace(obstacles,w,h)
        if sum(map(len,paths.values()))+len(other)+len(obstacle)>MAX_PATH_CHARS:return None
    except ValueError:return None
    return {'version':1,'view_box':view_box,'rooms':paths,'unassigned':other,'obstacles':obstacle,'regions':regions,'trail':trail}
