"""Bounded static-grid map renderer with room hit points and sampled positions.
Coordinates use the raw grid orientation, consistent with v0.9.0.
Protocol reference: nadavbau/narwal-integration (MIT; attribution in LICENSE).
"""
import math
import struct
import zlib
from io import BytesIO
from collections import defaultdict
from PIL import Image, ImageDraw, ImageFont
from .advanced_protocol import first
from .vector_map import build_vector
from .live_protocol import fields, varint

PALETTE = [(182,224,246),(212,202,243),(208,201,244),(174,188,246),(201,219,249),(183,211,248),(196,226,210),(189,200,246),(205,235,179)]
ACTIVE_TASKS = (2,3,4,5,6,17)


def signed32(n):
    return None if n is None else (n & 0xffffffff) - (2**32 if n & 0x80000000 else 0)


def float_field(f,n):
    value=first(f,n,5)
    if value is None: return None
    value=struct.unpack('<f',value)[0]
    return value if math.isfinite(value) else None


def point(raw):
    if not raw: return None
    f=fields(raw); x,y=float_field(f,1),float_field(f,2)
    return (x,y) if x is not None and y is not None else None


def pose(raw):
    if not raw: return None
    f=fields(raw); xy=point(first(f,1,2))
    return xy if xy is not None else None


def geometry(m):
    border=fields(first(m,6,2,b''))
    left,bottom=signed32(first(border,3)),signed32(first(border,1))
    # Proto3 may omit zero-valued border coordinates; use zero only when border exists.
    if first(m,6,2) is not None:
        left=0 if left is None else left; bottom=0 if bottom is None else bottom
    regions=[]
    for wire,raw in m.get(9,[]):
        if wire != 2: continue
        f=fields(raw)
        if first(f,5,default=0)!=0: continue
        pts=[point(b) for w,b in f.get(1,[]) if w==2]
        if 3<=len(pts)<=500 and all(p is not None for p in pts) and len(regions)<100:
            regions.append(pts)
    walls=[]
    for wire,raw in m.get(50,[])[:100]:
        if wire!=2: continue
        f=fields(raw); a,b=point(first(f,2,2)),point(first(f,3,2))
        if a is not None and b is not None and a!=b: walls.append([a,b])
    # Field 51 is an explicit no-carpet area, NOT a carpet detection.
    no_carpet=[]
    for wire,raw in m.get(51,[])[:100]:
        if wire!=2: continue
        pts=[]
        for w,b in fields(raw).get(2,[])[:500]:
            if w!=2: continue
            f=fields(b); x,y=signed32(first(f,1,default=0)),signed32(first(f,2,default=0))
            pts.append((x,y))
        if len(pts)>=3: no_carpet.append(pts)
    # Presence/counts only: never expose raw home geometry in diagnostics.
    opaque={name:{'count':len(m.get(n,[])), 'bytes':sum(len(b) for w,b in m.get(n,[]) if w==2)}
            for n,name in ((13,'trajectory'),(14,'robot_trajectory'),(26,'carpets'),(31,'trajectory_infos'),(32,'vision_data'),(38,'room_contours'),(43,'trajectory_arcs'))}
    return {'left':left,'bottom':bottom,'station':pose(first(m,8,2)),
            'robot':pose(first(m,24,2)), 'regions':regions, 'walls':walls,
            'no_carpet':no_carpet, 'opaque_fields':opaque}


def grid_pixels(snapshot):
    w,h=snapshot['width'],snapshot['height']; compressed=snapshot['grid']
    if not isinstance(w,int) or not isinstance(h,int) or not 0<w<=1500 or not 0<h<=1500 or w*h>750000 or not compressed:
        raise ValueError('Map dimensions or grid unsupported')
    if snapshot['format'] not in (None,0,3): raise ValueError('Map format unsupported')
    d=zlib.decompressobj(47); raw=d.decompress(compressed,w*h*6+32)
    if not d.eof or d.unconsumed_tail: raise ValueError('Invalid compressed map')
    packed=first(fields(raw),1,2)
    if packed is None: raise ValueError('Missing grid')
    result=[]; pos=0
    while pos<len(packed) and len(result)<w*h:
        v,pos=varint(packed,pos); result.append(v)
    if pos!=len(packed) or len(result)!=w*h: raise ValueError('Grid length mismatch')
    return result


def normalized(snapshot, xy):
    if xy is None or snapshot['left'] is None or snapshot['bottom'] is None: return None
    w,h=snapshot['width'],snapshot['height']
    if not w or not h: return None
    x,y=xy[0]-snapshot['left'],xy[1]-snapshot['bottom']
    if not 0<=x<w or not 0<=y<h: return None
    return (round((x+.5)/w,6),round((h-y-.5)/h,6))


def render(snapshot, active_room=None, trail=()):
    """Return PNG and normalized room label positions, in the same image space."""
    w,h=snapshot['width'],snapshot['height']; pixels=grid_pixels(snapshot)
    colors=[]; rooms=defaultdict(list)
    for i,v in enumerate(pixels):
        rid=v>>8; obstacle=bool(v&16)
        if v==0: c=(246,247,250)
        elif v==32: c=(220,225,230)
        elif v==40: c=(115,123,135)
        else:
            c=PALETTE[(rid-1)%len(PALETTE)] if rid else (190,199,210)
            if rid in snapshot['blocked']: c=(233,166,166)
            if rid==active_room: c=tuple(int(a*.72+b*.28) for a,b in zip(c,(116,71,220)))
            if obstacle: c=tuple(round(x*.83+255*.17) for x in c)
            if rid in snapshot['rooms'] and not obstacle: rooms[rid].append((i%w,h-1-i//w))
        colors.append(c)
    # Outline neighboring room boundaries without inventing wall geometry.
    for i,v in enumerate(pixels):
        rid=v>>8
        if not rid: continue
        x,y=i%w,i//w
        if x==0 or y==0 or x==w-1 or y==h-1 or any(pixels[j]>>8!=rid for j in (i-1,i+1,i-w,i+w)):
            colors[i]=(99,110,148)
    img=Image.new('RGB',(w,h)); img.putdata([c for y in range(h-1,-1,-1) for c in colors[y*w:(y+1)*w]])
    # Scale without resampling floor pixels, bounded to 1500px on longest side.
    scale=min(8, max(1, 1600//max(w,h)))
    img=img.resize((w*scale,h*scale),Image.Resampling.BILINEAR)
    W,H=img.size; draw=ImageDraw.Draw(img,'RGBA')
    def px(p): return (round(p[0]*(W-1)),round(p[1]*(H-1)))
    for region in snapshot.get('regions',[]):
        points=[normalized(snapshot,p) for p in region]
        if all(p is not None for p in points):
            poly=[px(p) for p in points]; draw.polygon(poly,fill=(220,61,61,65),outline=(165,45,45,200),width=max(1,scale//2))
    for wall in snapshot.get('walls',[]):
        points=[normalized(snapshot,p) for p in wall]
        if all(p is not None for p in points): draw.line([px(p) for p in points],fill=(190,50,67,240),width=max(2,scale//2))
    for region in snapshot.get('no_carpet',[]):
        points=[normalized(snapshot,p) for p in region]
        if all(p is not None for p in points): draw.polygon([px(p) for p in points],fill=(72,144,190,35),outline=(72,144,190,180),width=max(1,scale//2))
    for region in snapshot.get('carpets',[]):
        pts=[normalized(snapshot,p) for p in region]
        if all(p is not None for p in pts): draw.polygon([px(p) for p in pts],fill=(103,111,135,50),outline=(100,106,130,160),width=max(1,scale//3))
    # Observed samples only; dots avoid implying a known route between readings.
    for p in trail[-180:]:
        x,y=px(p); r=max(2,scale//2+1); draw.ellipse((x-r,y-r,x+r,y+r),fill=(109,72,194,185))
    centers={}; label_bounds=[]; font_size=max(13,min(28,round(min(W,H)/25)))
    try: font=ImageFont.truetype('DejaVuSans-Bold.ttf',font_size)
    except OSError: font=ImageFont.load_default(size=font_size)
    for rid,pts in rooms.items():
        cx=sum(x for x,y in pts)/len(pts); cy=sum(y for x,y in pts)/len(pts)
        x,y=min(pts,key=lambda p:(p[0]-cx)**2+(p[1]-cy)**2)
        norm=((x+.5)/w,(y+.5)/h); centers[str(rid)]=[round(a,6) for a in norm]
        label=snapshot['rooms'][rid][:32]; X,Y=px(norm)
        bb=draw.textbbox((0,0),label,font=font,anchor='lt'); tw,th=bb[2]-bb[0],bb[3]-bb[1]
        X=max(tw/2+3,min(W-tw/2-3,X)); Y=max(th/2+3,min(H-th/2-3,Y))
        draw.text((X,Y),label,font=font,anchor='mm',fill=(46,58,95,255),stroke_width=max(1,font_size//14),stroke_fill=(245,248,255,235))
        bb=draw.textbbox((X,Y),label,font=font,anchor='mm',stroke_width=max(1,font_size//14)); label_bounds.extend([(bb[0],bb[1]),(bb[2],bb[3])])
    station=normalized(snapshot,snapshot.get('station')); robot=normalized(snapshot,snapshot.get('robot'))
    r=max(5,min(12,scale*2))
    if station:
        x,y=px(station); draw.rounded_rectangle((x-r,y-r,x+r,y+r),radius=3,fill=(51,63,78,255),outline='white',width=2)
    if robot:
        x,y=px(robot); draw.ellipse((x-r,y-r,x+r,y+r),fill=(255,255,255,255),outline=(105,63,202,255),width=3)
        draw.ellipse((x-2,y-2,x+2,y+2),fill=(105,63,202,255))
    # Crop unused grid margins without altering real room geometry. Include all
    # known overlays so image metadata and interactive markers share one space.
    occupied=[(i%w,h-1-i//w) for i,v in enumerate(pixels) if v]
    if occupied:
        xs,ys=zip(*occupied)
        padding=max(18,round(min(W,H)*.045))
        ext=[px(p) for p in [station,robot,*trail[-180:],*centers.values()] if p is not None]+label_bounds
        for region in [*snapshot.get('regions',[]),*snapshot.get('walls',[]),*snapshot.get('no_carpet',[]),*snapshot.get('carpets',[]),*[o['points'] for o in snapshot.get('vision_objects',[])]]:
            ext.extend(px(n) for q in region if (n:=normalized(snapshot,q)) is not None)
        x0=int(max(0,min([min(xs)*scale]+[x for x,y in ext])-padding))
        y0=int(max(0,min([min(ys)*scale]+[y for x,y in ext])-padding))
        x1=int(min(W,max([(max(xs)+1)*scale]+[x+1 for x,y in ext])+padding))
        y1=int(min(H,max([(max(ys)+1)*scale]+[y+1 for x,y in ext])+padding))
    else: x0,y0,x1,y1=0,0,W,H
    def remap(p):
        if p is None:return None
        return [round((p[0]*(W-1)-x0)/max(1,x1-x0-1),6),round((p[1]*(H-1)-y0)/max(1,y1-y0-1),6)]
    # SVG uses grid-cell coordinates; overlays share the normalized crop.
    region_points=[]
    for region in snapshot.get('regions',[]):
        points=[normalized(snapshot,p) for p in region]
        if all(p is not None for p in points): region_points.append([remap(p) for p in points])
    vector=build_vector(pixels,w,h,snapshot['rooms'],[x0/scale,y0/scale,(x1-x0)/scale,(y1-y0)/scale],region_points,[remap(p) for p in trail[-180:]])
    if vector:
        if snapshot.get('format')==3 and type(snapshot.get('map_revision')) is int and snapshot['map_revision']>0:
            vector['zone_grid']=[snapshot[k] for k in ('left','bottom','width','height','map_revision')]
        for key in ('walls','no_carpet','carpets'):
            vector[key]=[]
            for shape in snapshot.get(key,[]):
                pts=[normalized(snapshot,q) for q in shape]
                if all(q is not None for q in pts): vector[key].append([remap(q) for q in pts])
        vector['vision_objects']=[]
        for obj in snapshot.get('vision_objects',[]):
            pts=[normalized(snapshot,q) for q in obj['points']]
            if all(q is not None for q in pts): vector['vision_objects'].append({'type_code':obj['type_code'],'points':[remap(q) for q in pts]})
    img=img.crop((x0,y0,x1,y1))
    out=BytesIO(); img.save(out,format='PNG')
    return out.getvalue(), {'room_centers':{k:remap(v) for k,v in centers.items()},'image_width':img.width,'image_height':img.height,
                           'robot_position':remap(robot),'dock_position':remap(station),'active_room_id':active_room,'vector_map':vector}
