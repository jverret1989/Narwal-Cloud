"""Local observed cleaning sessions, not Narwal cloud history."""
from datetime import datetime, timezone
import math
from .control_protocol import CLEANING
from .live_protocol import task_code

class HistoryTracker:
    def __init__(self, records=None):
        self.records=list(records or [])[-100:]
        self.active=None
        self.last_seen=None
        self.previous_task=None

    def observe(self, base, working, now):
        """Return True on new finalized record. Never infer success from idle."""
        task=task_code(base,1)
        if task is None:return False
        gap=self.last_seen is None or (now-self.last_seen).total_seconds()>720
        self.last_seen=now
        if self.active and gap:self.active['partial']=True
        if task in CLEANING:
            if self.active is None:
                self.active={'started_at':now.isoformat(),'partial':gap or self.previous_task!=1,
                             'area_m2':None,'elapsed_seconds':None}
            for key,source in [('area_m2','cleaned_area_m2'),('elapsed_seconds','elapsed_seconds')]:
                value=working.get(source)
                if isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>=0:
                    old=self.active[key]
                    self.active[key]=value if old is None else max(old,value)
        elif task==1 and self.active:
            self.records.append({**self.active,'ended_at':now.isoformat(),'outcome':'Observed end; success unknown'})
            self.records=self.records[-100:]; self.active=None; self.previous_task=task
            return True
        self.previous_task=task
        return False

    def values(self):
        # Totals are over retained observed records, not all-time usage.
        return {'observed_sessions':len(self.records),'observed_area':round(sum(r['area_m2'] or 0 for r in self.records),2) if not self.records or any(r['area_m2'] is not None for r in self.records) else None,
                'observed_duration':sum(r['elapsed_seconds'] or 0 for r in self.records) if not self.records or any(r['elapsed_seconds'] is not None for r in self.records) else None,
                'last_session':self.records[-1]['ended_at'] if self.records else None}
