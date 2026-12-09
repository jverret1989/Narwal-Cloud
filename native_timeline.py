"""Read-only Flow 2 vacuum-and-mop pass timeline, validated on a scheduled job.
A pass-end marker is not proof of cleaning success or full area coverage.
"""
from .live_protocol import fields, unframe
from .advanced_protocol import first

TIMELINE_TOPIC = 'info/get_clean_time_line'


def task_passes(payload):
    """Only the captured custom room task/mode and one/two-pass settings."""
    try:
        f=fields(unframe(payload))
        if first(f,1)!=1:return {}
        task=fields(first(f,2,2,b''))
        if first(task,5)!=7:return {}
        out={}
        for w,b in task.get(2,[]):
            if w!=2:return {}
            item=fields(b); zone=fields(first(item,1,2,b'')); param=fields(first(item,2,2,b''))
            rid=first(zone,2); n=first(param,7)
            if first(zone,1)!=1 or first(param,1)!=4 or n not in (1,2) or not rid or rid in out:return {}
            out[rid]=n
        return out
    except (ValueError,TypeError,IndexError,OverflowError):return {}


def decode_pass_timeline(payload, passes, rooms):
    """Return only explicitly paired start/end records; ignore unrelated events.
    On this capture end events report the next ordinal, not the ended ordinal.
    Never turn a room transition alone into a completion indicator.
    """
    if not passes or set(passes)!=set(rooms) or len(payload)>65536:return None
    try:
        f=fields(unframe(payload))
        if first(f,1)!=1:return None
        data=fields(first(f,2,2,b'')); events=data.get(1,[])
        if not 0<len(events)<=512:return None
        active=None; started={}; ended={}; end_events={}; stamp=0; latest=0
        for w,b in events:
            if w!=2:return None
            e=fields(b); ts=first(e,1)
            if not isinstance(ts,int) or ts<=stamp:return None
            stamp=ts
            if first(e,2)!=4:continue
            op=fields(first(e,3,2,b'')); code=first(op,1)
            if code not in (1,2):continue
            detail=fields(first(op,2,2,b'')); rid=first(detail,2); ordinal=first(detail,3)
            if first(detail,1)!=1 or first(detail,4)!=4 or rid not in passes:return None
            if code==1:
                if ordinal not in range(1,passes[rid]+1) or active is not None:return None
                if ordinal!=started.get(rid,0)+1:return None
                if ordinal==1 and rid!=rooms[len(started)]:return None
                if ordinal>1 and ended.get(rid,0)!=ordinal-1:return None
                started[rid]=ordinal;active=(rid,ordinal);latest=rid
            else:
                if active is None or active!=(rid,ordinal-1):return None
                ended[rid]=ordinal-1;end_events.setdefault(rid,[]).append(ts);active=None
        if not latest:return None
        return {'last_room':latest,'active_room':active[0] if active else None,
                'last_event_ns':stamp, 'rooms':{str(rid):{'total':passes[rid],'started':started.get(rid,0),'ended':ended.get(rid,0),'end_events':end_events.get(rid,[])} for rid in rooms}}
    except (ValueError,TypeError,IndexError,OverflowError):return None
