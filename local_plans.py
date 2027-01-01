"""Locally stored cleaning shortcuts and opt-in weekly schedules.

Uses HA local time; bounded opt-in catch-up and pre-send busy retries only.
"""
from __future__ import annotations
import asyncio
import logging
import json
from pathlib import Path
import re
import uuid
from contextlib import suppress
from datetime import datetime, timedelta
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from .const import DOMAIN
from .advanced_protocol import MODES, validate_room_preferences, validate_z_settings
from .cleaning_profile import validate_plan_profile
from .zone_protocol import MIN_SIDE, MAX_SIDE, zone_rectangles
from .control_protocol import CleanStartDeferred, clean_start_block

_LOGGER = logging.getLogger(__name__)
MAX_PLANS = 20
FIELDS = {'name','map_id','rooms','mode','fan','humidity','passes','days','time','enabled'}
OPTIONAL_FIELDS = {'custom_settings','room_preferences','zone','zone_grid','zone_schedule_confirmed','precision','smart_clean'}
POLICY_DEFAULTS = {'allow_mop_drying':False, 'busy_retry_minutes':0, 'missed_recovery_minutes':0}
RESULTS = {'attempting','acknowledged','failed_or_unconfirmed','skipped_overlap','skipped_busy','waiting_busy','expired_busy','waiting_connection','expired_connection','cancelled_pending'}
ID_RE = re.compile(r'[0-9a-f]{32}\Z')
TIME_RE = re.compile(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]\Z')


def validate_plan(data):
    if not isinstance(data, dict) or not FIELDS <= set(data) or set(data)-FIELDS-set(POLICY_DEFAULTS)-OPTIONAL_FIELDS:
        raise ValueError('Unexpected or missing plan fields')
    data={**POLICY_DEFAULTS,**data}
    if type(data['allow_mop_drying']) is not bool or any(type(data[k]) is not int or data[k] not in (0,15,30,60) for k in ('busy_retry_minutes','missed_recovery_minutes')):
        raise ValueError('Invalid schedule recovery policy')
    name = data['name']
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 60 or any(ord(c)<32 for c in name):
        raise ValueError('Enter a name (1–60 characters)')
    mid, rooms = data['map_id'], data['rooms']
    if type(mid) is not int or not 0 < mid < 2**31 or not isinstance(rooms,list) or not 0 <= len(rooms) <= 250 or any(type(r) is not int or not 0<r<2**31 for r in rooms) or len(set(rooms))!=len(rooms):
        raise ValueError('Select unique rooms on a valid map')
    mode = data['mode']
    if mode == 'Custom':
        validate_z_settings(rooms, data.get('custom_settings'))
        if (any(data.get(k) is not None for k in ('zone','precision','smart_clean','room_preferences'))
                or data['allow_mop_drying'] or (data['fan'],data['humidity'],data['passes']) != (2,2,1)):
            raise ValueError('Individual rooms cannot use shared options or interrupt drying')
    elif data.get('custom_settings') is not None or not isinstance(mode,str) or mode not in MODES:
        raise ValueError('Invalid cleaning mode')
    for key, choices in [('fan',range(1,6)),('humidity',range(1,4)),('passes',(1,2,3))]:
        if type(data[key]) is not int or data[key] not in choices:
            raise ValueError('Invalid cleaning preference')
    zone, grid = data.get('zone'), data.get('zone_grid')
    precision=data.get('precision')
    if precision is not None and (type(precision) is not int or precision not in (1,2) or mode!='Vacuum and mop' or zone is not None or data.get('room_preferences') is not None):
        raise ValueError('Coverage precision requires uniform vacuum-and-mop room cleaning')
    if data['passes']==3 and (zone is not None or mode!='Vacuum and mop'):
        raise ValueError('Three cycles require vacuum-and-mop room cleaning')
    if precision is None: data.pop('precision',None)
    confirmed = data.get('zone_schedule_confirmed',False)
    if type(confirmed) is not bool: raise ValueError('Invalid zone schedule confirmation')
    if zone is None:
        if not rooms or grid is not None or confirmed: raise ValueError('Select rooms or zones')
        for key in ('zone','zone_grid','zone_schedule_confirmed'): data.pop(key,None)
    else:
        if rooms or mode not in MODES or data.get('room_preferences') is not None:
            raise ValueError('Zone plans require rectangular targets and shared settings')
        rects=zone_rectangles(zone)
        if not isinstance(grid,list) or len(grid)!=5 or any(type(v) is not int or abs(v)>2**31-1 for v in grid): raise ValueError('Invalid zone map geometry')
        left,bottom,w,h,rev=grid
        for x0,y0,x1,y1 in rects:
            if not (0<w<=1500 and 0<h<=1500 and rev>0 and left<=x0<x1<left+w and bottom<=y0<y1+1<bottom+h and MIN_SIDE<=x1-x0<=MAX_SIDE and MIN_SIDE<=y1-y0<=MAX_SIDE): raise ValueError('Zone outside supported map or size')
        if data['enabled'] and not confirmed: raise ValueError('Verify this zone manually before enabling automatic cleaning')
        data.update(zone=rects[0] if len(rects)==1 else rects,zone_grid=list(grid),zone_schedule_confirmed=confirmed)
    data['room_preferences']=validate_room_preferences(data.get('room_preferences'), rooms, mode)
    smart=data.get('smart_clean')
    custom=zone is None and mode=='Vacuum and mop' and (data['room_preferences'] is not None or precision is not None or data['passes']==3)
    if smart is not None and (type(smart) is not bool or not custom):
        raise ValueError('AI Smart Cleaning requires custom vacuum-and-mop room preferences')
    if custom: data['smart_clean']=smart is True
    else: data.pop('smart_clean',None)
    days, clock, enabled = data['days'],data['time'],data['enabled']
    if not isinstance(days,list) or any(type(d) is not int or d not in range(7) for d in days) or len(set(days))!=len(days) or type(enabled) is not bool:
        raise ValueError('Invalid weekly schedule')
    if clock is not None and (not isinstance(clock,str) or not TIME_RE.fullmatch(clock)):
        raise ValueError('Use a 24-hour time HH:MM')
    if (clock is None and (days or enabled)) or (clock is not None and not days):
        raise ValueError('Choose at least one weekday and a time, or create a manual shortcut')
    return {**data,'name':name.strip(),'rooms':list(rooms),'days':sorted(days)}


def slot_time(slot, now):
    """Local wall clock slot; reject nonexistent DST times; use first fold."""
    dt=datetime.strptime(slot,'%Y-%m-%dT%H:%M').replace(tzinfo=now.tzinfo,fold=0)
    if datetime.fromtimestamp(dt.timestamp(),now.tzinfo).strftime('%Y-%m-%dT%H:%M') != slot:
        return None
    return dt


def slot_age(slot, now):
    dt=slot_time(slot,now)
    return now.timestamp()-dt.timestamp() if dt is not None else float('inf')


def due_slot(plan, now, *, catchup=False):
    """One occurrence per local wall-clock minute, including repeated DST hours."""
    if not plan['enabled'] or not plan['time']:
        return None
    window=plan.get('missed_recovery_minutes',0)*60 if catchup else 0
    for day in (now.date(),now.date()-timedelta(days=1)):
        if day.weekday() not in plan['days']: continue
        slot=f"{day.isoformat()}T{plan['time']}"
        if plan.get('last_slot') and slot<=plan['last_slot']: continue
        dt=slot_time(slot,now)
        if dt is None: continue
        since=plan.get('schedule_since')
        if since and dt.timestamp()<datetime.fromisoformat(since).timestamp(): continue
        age=slot_age(slot,now)
        # Exact minute is eligible even on a second DST fold if no attempt was made.
        if now.strftime('%Y-%m-%dT%H:%M')==slot or 0<=age<max(60,window):
            return slot
    return None


class LocalPlans:
    def __init__(self, live):
        self.live = live
        self.store = Store(live.hass, 1, f'{DOMAIN}.{live.entry.entry_id}.plans', private=True, atomic_writes=True)
        self.plans = {}
        self.lock = asyncio.Lock()
        self.task = None
        self.stopping = False
        self.error = None
        self.plan_listeners = set()
        self.buttons_sync_pending = False
        self.storage_confirmed = False

    async def load(self):
        try:
            raw = await self.store.async_load()
            if raw is None:
                return
            rows = raw['plans']
            if not isinstance(rows,list) or len(rows)>MAX_PLANS:
                raise ValueError('Invalid stored plans')
            loaded={}
            for row in rows:
                pid=row['id']
                if not isinstance(pid,str) or not ID_RE.fullmatch(pid) or pid in loaded:
                    raise ValueError('Invalid plan ID')
                plan=validate_plan({k:row[k] for k in FIELDS | set(POLICY_DEFAULTS) | OPTIONAL_FIELDS if k in row})
                last_slot=row.get('last_slot')
                if last_slot is not None:
                    if not isinstance(last_slot,str) or len(last_slot)!=16:
                        raise ValueError('Invalid slot')
                    datetime.strptime(last_slot,'%Y-%m-%dT%H:%M')
                result=row.get('last_result')
                if result is not None and (not isinstance(result,dict) or not isinstance(result.get('at'),str) or result.get('status') not in RESULTS):
                    raise ValueError('Invalid result')
                pending=row.get('pending_slot')
                if pending is not None and (pending != last_slot or not result or result['status'] not in ('waiting_busy','waiting_connection')):
                    raise ValueError('Invalid pending occurrence')
                since=row.get('schedule_since')
                if since is not None and (not isinstance(since,str) or datetime.fromisoformat(since).tzinfo is None):
                    raise ValueError('Invalid schedule activation time')
                loaded[pid]={**plan,'id':pid,'last_slot':last_slot,'last_result':result,'pending_slot':pending,'schedule_since':since}
            self.plans=loaded
            self.storage_confirmed = True
        except (KeyError,TypeError,ValueError,OSError,HomeAssistantError):
            self.error='Could not read saved cleaning plans. Schedules disabled; check storage before retrying.'
            _LOGGER.warning(self.error)

    def start(self):
        if not self.error:
            self.task=self.live.entry.async_create_background_task(self.live.hass,self._loop(),'Narwal local schedules')

    async def stop(self):
        self.stopping=True
        if self.task:
            self.task.cancel()
            with suppress(asyncio.CancelledError):
                await self.task
        # Let any already-started manual action finish before MQTT shuts down.
        async with self.lock:
            pass

    def _check(self):
        if self.stopping or self.error or not self.live.hass.is_running:
            raise ServiceValidationError(self.error or 'Local plans are shutting down.')

    async def _save(self, plans):
        # Commit before sending any scheduled start. A failed write must not start cleaning.
        try:
            data={'plans':list(plans.values())}
            await self.store.async_save(data)
            # HA Store may log write errors without raising; verify actual file,
            # rather than trusting its in-memory cache or return value.
            def verify():
                with Path(self.store.path).open(encoding='utf-8') as f:
                    return json.load(f).get('data') == data
            if not await self.live.hass.async_add_executor_job(verify):
                raise OSError('Plan write not confirmed')
        except (OSError,HomeAssistantError,ValueError,TypeError,AttributeError) as err:
            self.error='Could not persist cleaning plans. Schedules disabled.'
            self.live.notify()
            raise HomeAssistantError(self.error) from err
        old_ids = set(self.plans)
        old_names = {k:v['name'] for k,v in self.plans.items()}
        self.plans=plans
        self.storage_confirmed = True
        if old_ids != set(plans) or any(old_names.get(k)!=v['name'] for k,v in plans.items()):
            await self.sync_buttons()
        self.live.notify()

    async def sync_buttons(self):
        """Reconcile native button entities after the plan has been persisted."""
        if self.stopping:
            return
        retry = False
        for callback in tuple(self.plan_listeners):
            try:
                if not await callback():
                    retry = True
            except Exception:
                retry = True
                if not self.buttons_sync_pending:
                    _LOGGER.exception('Could not update local plan button entities; will retry')
        if retry and not self.buttons_sync_pending:
            _LOGGER.warning('Some local plan button changes were not completed; will retry')
        self.buttons_sync_pending = retry

    def attributes(self):
        return [dict(p, last_execution=self.live.automation_evidence.plans.get(p['id'])) for p in self.plans.values()]

    def _plan(self, pid):
        if not isinstance(pid,str) or pid not in self.plans:
            raise ServiceValidationError('Unknown cleaning plan.')
        return self.plans[pid]

    async def command(self, command, params):
        self._check()
        if not isinstance(params,dict):
            raise ServiceValidationError('Plan parameters must be an object.')
        async with self.lock:
            self._check()
            if command=='save_plan':
                if set(params)-{'id','plan'} or 'plan' not in params:
                    raise ServiceValidationError('Invalid save parameters.')
                try:
                    plan=validate_plan(params['plan'])
                    validate_plan_profile(self.live.profile.cleaning(self.live.capability_flags), plan)
                except ValueError as err:
                    raise ServiceValidationError(str(err)) from err
                pid=params.get('id')
                old=self._plan(pid) if pid is not None else None
                if 'allow_mop_drying' not in params['plan']:
                    plan['allow_mop_drying']=old.get('allow_mop_drying',False) if old else not self.live.profile.cleaning().get('room_plans')
                if old is not None:
                    if old.get('custom_settings') and 'custom_settings' not in params['plan']:
                        raise ServiceValidationError('Update the card before editing individual Freo settings.')
                    if old.get('zone') is not None and 'zone' not in params['plan']:
                        raise ServiceValidationError('Update the card before editing a zone plan.')
                    if old.get('room_preferences') is not None and 'room_preferences' not in params['plan']:
                        raise ServiceValidationError('Update the card before editing individual room preferences.')
                    if old.get('precision') is not None and 'precision' not in params['plan']:
                        raise ServiceValidationError('Update the card before editing coverage precision.')
                    if old.get('room_preferences') and any('precision' in pref for pref in old['room_preferences'].values()) and params['plan'].get('room_preferences') and any('precision' not in pref for pref in params['plan']['room_preferences'].values()):
                        raise ServiceValidationError('Update the card before editing individual coverage precision.')
                    if old.get('smart_clean') is True and 'smart_clean' not in params['plan'] and 'smart_clean' in plan:
                        raise ServiceValidationError('Update the card before editing AI Smart Cleaning.')
                    for k in ('busy_retry_minutes','missed_recovery_minutes'):
                        if k not in params['plan']: plan[k]=old.get(k,0)
                if old is None and len(self.plans)>=MAX_PLANS:
                    raise ServiceValidationError(f'Maximum {MAX_PLANS} cleaning plans.')
                # Only save new/changed room selections against a current retrieved map.
                snapshot=self.live.map_snapshot
                unchanged=old and all(old.get(k)==plan.get(k) for k in ('map_id','rooms','zone','zone_grid'))
                if plan.get('zone') is not None:
                    if old and (not unchanged or old['mode'] != plan['mode']) and plan['zone_schedule_confirmed']:
                        raise ServiceValidationError('Save changed zones or modes without confirmation, test manually, then confirm again.')
                    if not unchanged and (not snapshot or self.live.map_cached or snapshot['map_id']!=plan['map_id'] or (snapshot.get('vector_map') or {}).get('zone_grid')!=plan['zone_grid']):
                        raise ServiceValidationError('Refresh the current map and draw the zone again.')
                    if plan['enabled'] and not plan['zone_schedule_confirmed']:
                        raise ServiceValidationError('Verify this zone manually before scheduling.')
                elif not unchanged and (not snapshot or snapshot['map_id']!=plan['map_id'] or not set(plan['rooms']) <= ({int(x) for x in snapshot['rooms']}-{int(x) for x in snapshot['blocked']})):
                    raise ServiceValidationError('Refresh the current map and select eligible rooms.')
                pid=pid or uuid.uuid4().hex
                # Never run automatically in the same minute as creation/editing/enabling.
                current=dt_util.now().strftime('%Y-%m-%dT%H:%M')
                previous=old.get('last_slot') if old else None
                slot=current if due_slot(plan,dt_util.now()) else previous
                record={**plan,'id':pid,'last_slot':slot,'last_result':({'at':dt_util.now().isoformat(),'status':'cancelled_pending'} if old and old.get('pending_slot') else old.get('last_result') if old else None),'pending_slot':None,'schedule_since':dt_util.now().isoformat()}
                await self._save({**self.plans,pid:record})
            elif command=='delete_plan':
                if set(params)!={'id'}: raise ServiceValidationError('Invalid delete parameters.')
                self._plan(params['id'])
                await self._save({k:v for k,v in self.plans.items() if k!=params['id']})
            elif command=='enable_plan':
                if set(params)!={'id','enabled'} or type(params['enabled']) is not bool:
                    raise ServiceValidationError('Invalid enable parameters.')
                old=self._plan(params['id'])
                if old['time'] is None: raise ServiceValidationError('This is a manual shortcut.')
                if params['enabled']:
                    try: validate_plan_profile(self.live.profile.cleaning(self.live.capability_flags), old)
                    except ValueError as err: raise ServiceValidationError(str(err)) from err
                if params['enabled'] and old.get('zone') is not None and not old.get('zone_schedule_confirmed'):
                    raise ServiceValidationError('Verify this zone manually and confirm in Edit before enabling.')
                new={**old,'enabled':params['enabled'],'pending_slot':None,'schedule_since':dt_util.now().isoformat()}
                if old.get('pending_slot'): new['last_result']={'at':dt_util.now().isoformat(),'status':'cancelled_pending'}
                if due_slot(new,dt_util.now()): new['last_slot']=dt_util.now().strftime('%Y-%m-%dT%H:%M')
                await self._save({**self.plans,old['id']:new})
            elif command=='run_plan':
                if set(params)!={'id'}: raise ServiceValidationError('Invalid run parameters.')
                plan=self._plan(params['id'])
                # A manual run in the scheduled minute consumes that occurrence too.
                slot=plan.get('pending_slot') or due_slot(plan,dt_util.now(),catchup=True)
                await self._attempt(plan,slot)
            else:
                raise ServiceValidationError('Unknown plan command.')

    async def _result(self, plan, status, slot=None, *, scheduled=False, pending=False):
        now=dt_util.now()
        updated={**plan,'last_result':{'at':now.isoformat(),'status':status},'pending_slot':slot if pending else None}
        if slot is not None: updated['last_slot']=slot
        await self._save({**self.plans,plan['id']:updated})
        self.live.automation_events.emit('plan_result', plan_id=plan['id'], plan_name=plan['name'], status=status, scheduled=scheduled, at=now.isoformat())
        return updated

    async def _attempt(self, plan, slot=None, *, scheduled=False):
        self._check()
        plan=await self._result(plan,'attempting',slot,scheduled=scheduled)
        requested_at=dt_util.utcnow()
        self._check()
        try:
            kwargs=dict(expected_map_id=plan['map_id'],allow_mop_drying=not scheduled or plan.get('allow_mop_drying',False))
            if self.live.profile.cleaning().get('room_plans'):
                kwargs.update(z_ultra_plan=True, allow_mop_drying=False)
            if plan.get('custom_settings') is not None:
                await self.live.async_start_clean(plan['rooms'], 'Custom', custom_settings=plan['custom_settings'], **kwargs)
            elif plan.get('zone') is not None:
                if scheduled and not plan.get('zone_schedule_confirmed'): raise ServiceValidationError('Zone schedule not confirmed')
                await self.live.async_start_clean(None,plan['mode'],plan['fan'],plan['humidity'],plan['passes'],zone=plan['zone'],expected_grid=plan['zone_grid'],**kwargs)
            else:
                await self.live.async_start_clean(plan['rooms'],plan['mode'],plan['fan'],plan['humidity'],plan['passes'],room_preferences=plan.get('room_preferences'),precision=plan.get('precision'),smart_clean=plan.get('smart_clean'),**kwargs)
        except CleanStartDeferred:
            if scheduled and slot and self._can_wait(plan,slot,dt_util.now(),'busy'):
                await self._result(plan,'waiting_busy',slot,scheduled=True,pending=True)
                return
            await self._result(plan,'skipped_busy' if scheduled else 'failed_or_unconfirmed',scheduled=scheduled)
            raise
        except HomeAssistantError:
            await self._result(plan,'failed_or_unconfirmed',scheduled=scheduled)
            raise
        self.live.automation_evidence.plan_acknowledged(plan,scheduled,requested_at)
        await self._result(plan,'acknowledged',scheduled=scheduled)

    @staticmethod
    def _can_wait(plan, slot, now, kind):
        minutes=plan.get('busy_retry_minutes' if kind=='busy' else 'missed_recovery_minutes',0)
        return minutes>0 and 0<=slot_age(slot,now)<minutes*60

    async def _defer(self, plan, slot, now, kind):
        waiting='waiting_'+kind
        if self._can_wait(plan,slot,now,kind):
            if plan.get('pending_slot')!=slot or (plan.get('last_result') or {}).get('status')!=waiting:
                await self._result(plan,waiting,slot,scheduled=True,pending=True)
        else:
            await self._result(plan,'expired_'+kind if plan.get('pending_slot') else ('skipped_busy' if kind=='busy' else 'expired_connection'),slot,scheduled=True)

    async def tick(self, now):
        if self.stopping or self.error or self.lock.locked() or not self.live.hass.is_running: return
        async with self.lock:
            if self.stopping or self.error: return
            due=[]
            for p in list(self.plans.values()):
                pending=p.get('pending_slot')
                if pending:
                    kind='connection' if (p.get('last_result') or {}).get('status')=='waiting_connection' else 'busy'
                    if not p['enabled'] or not self._can_wait(p,pending,now,kind):
                        await self._result(p,'expired_'+kind,pending,scheduled=True)
                    else:
                        due.append((p,pending))
                        continue
                if slot:=due_slot(self.plans[p['id']],now,catchup=True):
                    due.append((self.plans[p['id']],slot))
            if not due: return
            # At most one pending scheduled occurrence; no queue of overlapping jobs.
            due.sort(key=lambda pair:pair[1])
            for plan,slot in due[1:]:
                await self._result(plan,'skipped_overlap',slot,scheduled=True)
            plan,slot=due[0]
            try:
                if not self.live.ready or not self.live.base_is_fresh():
                    # A previously deferred busy occurrence retains its original deadline.
                    kind='busy' if plan.get('pending_slot') and (plan.get('last_result') or {}).get('status')=='waiting_busy' else 'connection'
                    await self._defer(plan,slot,now,kind)
                elif self.live.control_lock.locked() or self.live.active_job_info() or clean_start_block(
                        self.live.base, plan.get('allow_mop_drying', False), product_id=self.live.profile.product_id):
                    await self._defer(plan,slot,now,'busy')
                else:
                    await self._attempt(plan,slot,scheduled=True)
            except HomeAssistantError:
                _LOGGER.info('Local scheduled cleaning failed or was unconfirmed; no physical command retry.')

    async def _loop(self):
        # Delay initial tick; bounded opt-in recovery is evaluated against local time.
        while not self.stopping and not self.error:
            await asyncio.sleep(10)
            try:
                await self.tick(dt_util.now())
                if self.buttons_sync_pending and not self.stopping and not self.lock.locked():
                    async with self.lock:
                        await self.sync_buttons()
            except HomeAssistantError:
                _LOGGER.warning('Local schedules could not be processed; no retry of consumed occurrences.')
