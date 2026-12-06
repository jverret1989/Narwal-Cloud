"""Locally stored cleaning shortcuts and opt-in weekly schedules.

Uses HA local time; no Narwal schedule API, catch-up, or start retries.
"""
from __future__ import annotations
import asyncio
import logging
import json
from pathlib import Path
import re
import uuid
from contextlib import suppress
from datetime import datetime
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from .const import DOMAIN
from .advanced_protocol import MODES

_LOGGER = logging.getLogger(__name__)
MAX_PLANS = 20
FIELDS = {'name','map_id','rooms','mode','fan','humidity','passes','days','time','enabled'}
ID_RE = re.compile(r'[0-9a-f]{32}\Z')
TIME_RE = re.compile(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]\Z')


def validate_plan(data):
    if not isinstance(data, dict) or set(data) != FIELDS:
        raise ValueError('Unexpected or missing plan fields')
    name = data['name']
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 60 or any(ord(c)<32 for c in name):
        raise ValueError('Enter a name (1–60 characters)')
    mid, rooms = data['map_id'], data['rooms']
    if type(mid) is not int or not 0 < mid < 2**31 or not isinstance(rooms,list) or not 1 <= len(rooms) <= 250 or any(type(r) is not int or not 0<r<2**31 for r in rooms) or len(set(rooms))!=len(rooms):
        raise ValueError('Select unique rooms on a valid map')
    mode = data['mode']
    if not isinstance(mode,str) or mode not in MODES:
        raise ValueError('Invalid cleaning mode')
    for key, choices in [('fan',range(1,6)),('humidity',range(1,4)),('passes',(1,2))]:
        if type(data[key]) is not int or data[key] not in choices:
            raise ValueError('Invalid cleaning preference')
    days, clock, enabled = data['days'],data['time'],data['enabled']
    if not isinstance(days,list) or any(type(d) is not int or d not in range(7) for d in days) or len(set(days))!=len(days) or type(enabled) is not bool:
        raise ValueError('Invalid weekly schedule')
    if clock is not None and (not isinstance(clock,str) or not TIME_RE.fullmatch(clock)):
        raise ValueError('Use a 24-hour time HH:MM')
    if (clock is None and (days or enabled)) or (clock is not None and not days):
        raise ValueError('Choose at least one weekday and a time, or create a manual shortcut')
    return {**data,'name':name.strip(),'rooms':list(rooms),'days':sorted(days)}


def due_slot(plan, now):
    """One slot per local calendar day/time; repeated DST hour cannot run twice."""
    if plan['enabled'] and now.weekday() in plan['days'] and now.strftime('%H:%M') == plan['time']:
        slot = now.strftime('%Y-%m-%dT%H:%M')
        if plan.get('last_slot') != slot:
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
                plan=validate_plan({k:row[k] for k in FIELDS})
                last_slot=row.get('last_slot')
                if last_slot is not None:
                    if not isinstance(last_slot,str) or len(last_slot)!=16:
                        raise ValueError('Invalid slot')
                    datetime.strptime(last_slot,'%Y-%m-%dT%H:%M')
                result=row.get('last_result')
                if result is not None and (not isinstance(result,dict) or not isinstance(result.get('at'),str) or result.get('status') not in ('attempting','acknowledged','failed_or_unconfirmed','skipped_overlap','skipped_busy')):
                    raise ValueError('Invalid result')
                loaded[pid]={**plan,'id':pid,'last_slot':last_slot,'last_result':result}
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
        return [dict(p) for p in self.plans.values()]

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
                except ValueError as err:
                    raise ServiceValidationError(str(err)) from err
                pid=params.get('id')
                old=self._plan(pid) if pid is not None else None
                if old is None and len(self.plans)>=MAX_PLANS:
                    raise ServiceValidationError(f'Maximum {MAX_PLANS} cleaning plans.')
                # Only save new/changed room selections against a current retrieved map.
                snapshot=self.live.map_snapshot
                unchanged=old and old['map_id']==plan['map_id'] and old['rooms']==plan['rooms']
                if not unchanged and (not snapshot or snapshot['map_id']!=plan['map_id'] or not set(plan['rooms']) <= ({int(x) for x in snapshot['rooms']}-{int(x) for x in snapshot['blocked']})):
                    raise ServiceValidationError('Refresh the current map and select eligible rooms.')
                pid=pid or uuid.uuid4().hex
                # Never run automatically in the same minute as creation/editing/enabling.
                current=dt_util.now().strftime('%Y-%m-%dT%H:%M')
                previous=old.get('last_slot') if old else None
                slot=current if due_slot(plan,dt_util.now()) else previous
                record={**plan,'id':pid,'last_slot':slot,'last_result':old.get('last_result') if old else None}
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
                new={**old,'enabled':params['enabled']}
                if due_slot(new,dt_util.now()): new['last_slot']=dt_util.now().strftime('%Y-%m-%dT%H:%M')
                await self._save({**self.plans,old['id']:new})
            elif command=='run_plan':
                if set(params)!={'id'}: raise ServiceValidationError('Invalid run parameters.')
                plan=self._plan(params['id'])
                # A manual run in the scheduled minute consumes that occurrence too.
                slot=due_slot(plan,dt_util.now())
                await self._attempt(plan,slot)
            else:
                raise ServiceValidationError('Unknown plan command.')

    async def _result(self, plan, status, slot=None, *, scheduled=False):
        now=dt_util.now()
        updated={**plan,'last_result':{'at':now.isoformat(),'status':status}}
        if slot is not None: updated['last_slot']=slot
        await self._save({**self.plans,plan['id']:updated})
        self.live.automation_events.emit('plan_result', plan_id=plan['id'], plan_name=plan['name'], status=status, scheduled=scheduled, at=now.isoformat())
        return updated

    async def _attempt(self, plan, slot=None, *, scheduled=False):
        self._check()
        plan=await self._result(plan,'attempting',slot,scheduled=scheduled)
        self._check()
        try:
            await self.live.async_start_clean(plan['rooms'],plan['mode'],plan['fan'],plan['humidity'],plan['passes'],expected_map_id=plan['map_id'],allow_mop_drying=not scheduled)
        except HomeAssistantError:
            await self._result(plan,'failed_or_unconfirmed',scheduled=scheduled)
            raise
        await self._result(plan,'acknowledged',scheduled=scheduled)

    async def tick(self, now):
        if self.stopping or self.error or self.lock.locked() or not self.live.hass.is_running: return
        async with self.lock:
            if self.stopping or self.error: return
            due=[(p,slot) for p in self.plans.values() if (slot:=due_slot(p,now))]
            if not due: return
            # Overlapping schedules never queue or start one after another.
            for plan,slot in due[1:]:
                await self._result(plan,'skipped_overlap',slot,scheduled=True)
            plan,slot=due[0]
            try:
                if self.live.control_lock.locked():
                    await self._result(plan,'skipped_busy',slot,scheduled=True)
                else:
                    await self._attempt(plan,slot,scheduled=True)
            except HomeAssistantError:
                _LOGGER.info('Local scheduled cleaning failed or was unconfirmed; no retry.')

    async def _loop(self):
        # Delay initial tick, then check only the current local minute. No catch-up.
        while not self.stopping and not self.error:
            await asyncio.sleep(10)
            try:
                await self.tick(dt_util.now())
                if self.buttons_sync_pending and not self.stopping and not self.lock.locked():
                    async with self.lock:
                        await self.sync_buttons()
            except HomeAssistantError:
                _LOGGER.warning('Local schedules could not be processed; no retry of consumed occurrences.')
