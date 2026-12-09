"""Observed robot events; never equate a return to idle with successful cleaning."""
from datetime import datetime, timezone
from .control_protocol import CLEANING
from .live_protocol import task_code, station_activity

EVENT = 'narwal_maintenance_event'

class AutomationEvents:
    def __init__(self, live):
        self.live = live
        self.previous = None
        self.baseline_idle = False
        self.last_at = None
        self.session = False
        self.partial = False
        self.errors = set()
        self.last_result = None
        self.interruption = None

    def emit(self, kind, **data):
        if self.live.hass.is_running:
            self.live.hass.bus.async_fire(EVENT, {'entry_id': self.live.entry.entry_id,
                'event_type': kind, **data})

    def disconnected(self):
        self.live.automation_evidence.disconnected()
        self.last_at = None
        self.baseline_idle = False
        if self.session:
            self.partial = True

    def interrupt(self, command):
        if self.session:
            self.interruption = command
        self.emit('cleaning_interruption_requested', command=command)

    def observe(self, base, now):
        task = task_code(base, 1)
        if task is not None and task != 0:
            gap = self.last_at is None or (now-self.last_at).total_seconds()>720
            self.last_at = now
            if gap:
                self.baseline_idle = False
                if self.session:
                    self.partial = True
            if task in CLEANING and not self.session:
                self.session = True
                self.partial = gap or not self.baseline_idle
                self.baseline_idle = False
                self.interruption = None
                if not self.partial:
                    self.emit('cleaning_started', task_code=task)
            elif task == 1 and self.session:
                outcome = 'interruption_requested' if self.interruption else 'ended_unverified'
                self.last_result = {'outcome':outcome, 'ended_at':now.isoformat(), 'partial':self.partial}
                self.session = False
                self.interruption = None
                self.emit('cleaning_ended', **self.last_result)
                self.live.automation_evidence.observe_end(self.last_result)
                if self.live.native_history:self.live.native_history.request_after_clean()
            if task == 1 or (not self.session and station_activity(base)=='Drying mop'):
                self.baseline_idle = True
            elif task not in CLEANING and task not in (9, 13) and not self.session:
                self.baseline_idle = False
            self.previous = task
        # Only compare explicitly decoded error lists; no fabricated dock/robot classification.
        if 'error_codes' in base:
            codes = {(e['code'], e.get('level')) for e in base['error_codes'] if type(e.get('code')) is int and e['code']>0}
            for code, level in sorted(codes-self.errors, key=lambda x:(x[0], str(x[1]))):
                self.emit('error_reported', code=code, level=level)
            # An opaque error entry is not proof that an earlier error cleared.
            if base.get('error_entries',len(base['error_codes'])) <= len(base['error_codes']):
                for code, level in sorted(self.errors-codes,key=lambda x:(x[0],str(x[1]))):
                    self.emit('error_cleared',code=code,level=level)
                self.errors = codes
            else:
                self.errors |= codes
