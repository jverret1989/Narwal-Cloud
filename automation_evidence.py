"""Conservative automation evidence; no unverified status code implies success."""
from datetime import datetime, timezone
from homeassistant.helpers.storage import Store
from .const import DOMAIN
from .zone_protocol import zone_rectangles


def map_revision(m):
    rev=m.get('map_revision')
    if type(rev) is int and rev>0:return rev
    grid=(m.get('vector_map') or {}).get('zone_grid')
    return grid[4] if isinstance(grid,list) and len(grid)==5 and type(grid[4]) is int and grid[4]>0 else None


def utcnow():
    return datetime.now(timezone.utc)


def stamp(value):
    try:
        d = datetime.fromisoformat(value)
        return d if d.tzinfo is not None else None
    except (TypeError, ValueError):
        return None


class AutomationEvidence:
    def __init__(self, live):
        self.live = live
        self.store = Store(live.hass, 1, f'{DOMAIN}.{live.entry.entry_id}.automation', private=True) if live.history_enabled else None
        self.rooms = {}
        self.plans = {}
        self.last_cloud = None
        self.cloud_baseline = None
        self.cloud_seen = set()
        self.pending = None
        self.timeline_epoch = None
        self.timeline_seen = set()
        self.timeline_floor = 0

    def snapshot(self):
        return {'rooms':self.rooms,'plans':self.plans,'last_cloud':self.last_cloud}

    async def load(self):
        if not self.store:return
        try: data = await self.store.async_load()
        except (OSError, ValueError):return
        if not isinstance(data,dict):return
        for name in ('rooms','plans'):
            rows=data.get(name)
            if isinstance(rows,dict):
                setattr(self,name,{k:v for k,v in list(rows.items())[-500:] if isinstance(k,str) and isinstance(v,dict) and stamp(v.get('at'))})
        row=data.get('last_cloud')
        if isinstance(row,dict) and stamp(row.get('ended_at')):self.last_cloud=row
        for row in self.plans.values():
            if row.get('status') in ('acknowledged','assignment_observed','ended_unverified'):
                row['status']='tracking_lost_after_restart'

    def save(self):
        if self.store:self.store.async_delay_save(self.snapshot,2)

    def emit(self,kind,**data):
        self.live.automation_events.emit(kind,**data)

    def current_rooms(self):
        m=self.live.map_snapshot or {}
        mid,rev=m.get('map_id'),map_revision(m)
        if not mid or not rev:return {}
        return {str(rid):{**self.rooms.get(f'{mid}:{rev}:{rid}',{}),'name':name}
                for rid,name in m.get('rooms',{}).items()}

    def observe_timeline(self, epoch, job, progress, now=None):
        now=now or utcnow()
        m=self.live.map_snapshot or {}
        rev=map_revision(m)
        if (not progress or not rev or self.live.map_cached or m.get('map_id')!=job.get('map_id')
                or self.live.current_job_room()!=progress.get('last_room')):return
        # A timeline has no unique task ID. Establish a per-assignment baseline,
        # and only emit new, explicitly paired end events after that baseline.
        ns=int(now.timestamp()*1e9)
        if not 0<=ns-progress['last_event_ns']<=3600*10**9:return
        if self.timeline_epoch!=epoch:
            self.timeline_epoch=epoch
            self.timeline_seen=set()
            self.timeline_floor=progress['last_event_ns']
        for rid, r in progress['rooms'].items():
            for ordinal, ended_ns in enumerate(r.get('end_events',[]),1):
                token=(rid,ordinal,ended_ns)
                if token in self.timeline_seen or ended_ns>ns or ended_ns<ns-3600*10**9:continue
                self.timeline_seen.add(token)
                # Do not replay stale/earlier jobs or events from before observation.
                if ended_ns<=self.timeline_floor:continue
                at=datetime.fromtimestamp(ended_ns/1e9,timezone.utc).isoformat()
                info={'map_id':m['map_id'],'map_revision':rev,'room_id':int(rid),
                      'room_name':m['rooms'].get(int(rid),f'Room {rid}'),'pass_number':ordinal,
                      'total_passes':r['total'],'at':at,'success_verified':False}
                self.emit('room_pass_ended',**info)
                if ordinal==r['total']:
                    key=f"{m['map_id']}:{rev}:{rid}"
                    old=self.rooms.get(key,{})
                    if old.get('at','')>=at:continue
                    self.rooms[key]=info
                    if len(self.rooms)>500:
                        oldest=min(self.rooms,key=lambda k:self.rooms[k]['at']);self.rooms.pop(oldest)
                    self.save()
                    self.emit('room_pass_sequence_ended',**info)

    def plan_acknowledged(self, plan, scheduled, requested_at):
        # One robot, one pending plan. A subsequent start supersedes old tracking.
        if self.pending:self.finish_plan('tracking_superseded')
        p={'plan_id':plan['id'],'plan_name':plan['name'],'scheduled':scheduled,
           'map_id':plan['map_id'],'rooms':list(plan['rooms']),
           'zones':zone_rectangles(plan['zone']) if plan.get('zone') is not None else [],
           'requested_at':requested_at.isoformat(),'at':utcnow().isoformat(),
           'status':'acknowledged','success_verified':False}
        self.pending=p
        self.plans[p['plan_id']]=dict(p)
        if len(self.plans)>100:
            oldest=min(self.plans,key=lambda k:self.plans[k]['at']);self.plans.pop(oldest)
        self.save()

    def finish_plan(self,status,**extra):
        if not self.pending:return
        p={**self.pending,**extra,'status':status,'at':utcnow().isoformat()}
        self.plans[p['plan_id']]=p
        self.pending=None
        self.save();self.emit('plan_execution_result',**p)

    def observe_assignment(self,job,now=None):
        p=self.pending
        if not p or p['status'] not in ('acknowledged','assignment_observed'):return
        now=now or utcnow()
        if p['status']=='acknowledged' and (now-stamp(p['requested_at'])).total_seconds()>120:
            self.finish_plan('assignment_unconfirmed');return
        if (job.get('map_id')!=p['map_id'] or job.get('rooms')!=p['rooms']
                or job.get('zones',[])!=p['zones']):
            self.finish_plan('assignment_mismatch');return
        if p['status']=='assignment_observed':return
        p.update(status='assignment_observed',at=now.isoformat())
        self.plans[p['plan_id']]=dict(p);self.save()
        self.emit('plan_execution_result',**p)

    def observe_end(self,result):
        p=self.pending
        if not p or p['status']=='ended_unverified':return
        if p['status']!='assignment_observed' or result.get('partial'):
            self.finish_plan('ended_unconfirmed');return
        if result.get('outcome')=='interruption_requested':
            self.finish_plan('interruption_requested');return
        p.update(status='ended_unverified',ended_at=result['ended_at'],at=utcnow().isoformat())
        self.plans[p['plan_id']]=dict(p);self.save();self.emit('plan_execution_result',**p)
        # Zones have no verified cloud geometry matching; avoid attributing another job.
        if not self.live.native_history or p['zones']:
            self.pending=None

    def disconnected(self):
        self.timeline_epoch=None; self.timeline_seen.clear()
        if self.pending:self.finish_plan('tracking_lost_connection')

    def tick(self,now):
        p=self.pending
        if not p:return
        age=(now-stamp(p['requested_at'])).total_seconds()
        if p['status']=='acknowledged' and age>120:self.finish_plan('assignment_unconfirmed')
        elif p['status']=='ended_unverified' and (now-stamp(p['ended_at'])).total_seconds()>1800:self.finish_plan('cloud_record_unmatched')
        elif age>86400:self.finish_plan('tracking_expired')

    def cloud_records(self, rows, now=None):
        now=now or utcnow()
        valid=[r for r in rows if stamp(r.get('ended_at')) and stamp(r.get('started_at')) and stamp(r['ended_at'])<=now]
        previous=self.cloud_baseline
        if not valid:
            if previous is None:self.cloud_baseline=now
            return
        latest=max(valid,key=lambda r:(stamp(r['ended_at']),r['key']))
        if self.last_cloud is None or stamp(latest['ended_at'])>=stamp(self.last_cloud['ended_at']):
            self.last_cloud={**latest,'success_verified':False};self.save()
        # No startup replay; remember recent keys including ties at the watermark.
        self.cloud_baseline=max(previous or stamp(latest['ended_at']),stamp(latest['ended_at']))
        new=[r for r in valid if previous is not None and stamp(r['ended_at'])>=previous and r['key'] not in self.cloud_seen]
        if previous is None or self.cloud_baseline>previous:self.cloud_seen={r['key'] for r in valid if stamp(r['ended_at'])==self.cloud_baseline}
        else:self.cloud_seen.update(r['key'] for r in valid if stamp(r['ended_at'])==self.cloud_baseline)
        if previous is None:return
        for r in sorted(new,key=lambda r:r['ended_at']):
            self.emit('cleaning_recorded',**r,success_verified=False)
            if type(r.get('error_code')) is int and r['error_code']>0:
                self.emit('cleaning_record_error',**r,success_verified=False)
        p=self.pending
        if not p or p['status']!='ended_unverified':return
        start=stamp(p['requested_at']);end=stamp(p['ended_at'])
        matches=[r for r in new if r.get('map_id')==p['map_id'] and r.get('room_ids')==p['rooms']
                 and -15<=(stamp(r['started_at'])-start).total_seconds()<=120
                 and abs((stamp(r['ended_at'])-end).total_seconds())<=180]
        if len(matches)==1:
            r=matches[0]
            self.finish_plan('matching_cloud_record',record_key=r['key'],record_status=r.get('record_status'),error_code=r.get('error_code'))
        elif len(matches)>1:self.finish_plan('cloud_record_ambiguous')
