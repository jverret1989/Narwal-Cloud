"""Bounded packed float trajectory decoder, validated on Flow 2 cloud captures.
Field 13 of full map and field 2 of display map contain matching x/y arrays.
No inference of cleaned coverage or room completion from positions.
"""
import math
import struct
from .live_protocol import fields

MAX_POINTS = 12000

def decode_trajectory(raw):
    if not raw or len(raw)>MAX_POINTS*8+32:
        return []
    try:
        f=fields(raw)
        if any(len(f.get(n,[]))!=1 or f[n][0][0]!=2 for n in (1,2)):
            return []
        x,y=f[1][0][1],f[2][0][1]
        if not x or len(x)!=len(y) or len(x)%4 or len(x)>MAX_POINTS*4:
            return []
        points=list(zip(struct.unpack(f'<{len(x)//4}f',x),struct.unpack(f'<{len(y)//4}f',y)))
        return points if all(math.isfinite(a) and math.isfinite(b) and abs(a)<100000 and abs(b)<100000 for a,b in points) else []
    except (ValueError,TypeError,struct.error,OverflowError):
        return []


def overlap(a,b):
    # Rolling window is small; never do a quadratic search over full maps.
    return next((n for n in range(min(len(a),len(b),128),0,-1) if a[-n:]==b[:n]),0)


def locate(path, window):
    if len(window)<4 or len(window)>128: return None
    # Prefer latest exact match. Restrict search to bounded path.
    for i in range(len(path)-len(window),-1,-1):
        if path[i]==window[0] and path[i:i+len(window)]==window: return i
    return None


class NativeTrail:
    def __init__(self):
        self.clear()
    def clear(self):
        self.points=[]
        self.pending=[]
        self.window=[]
        self.recovered=False
    def seed(self,points):
        # Only accept a full map after correlation against the live window.
        if points:
            self.pending=points[-MAX_POINTS:]
            self._recover()
    def _recover(self):
        if not self.pending or not self.window:return
        i=locate(self.pending,self.window)
        if i is None:return
        # The complete map includes the last observed window; it may extend past it.
        self.points=self.pending
        self.pending=[]
        self.recovered=True
    def update(self,window):
        if not window or len(window)>128:return
        self.window=window
        self._recover()
        if not self.points:
            self.points=list(window)
        elif locate(self.points[-256:],window) is not None:
            return
        else:
            n=overlap(self.points,window)
            # Require a meaningful exact overlap; otherwise mark a discontinuity.
            self.points=(self.points+window[n:]) if n>=2 else (self.points+[None]+window)
        self.points=self.points[-MAX_POINTS:]
