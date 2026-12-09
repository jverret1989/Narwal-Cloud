"""Read-only native history, separate from observed telemetry and control tasks."""
from __future__ import annotations
import asyncio
from contextlib import suppress
from datetime import datetime, date, timezone
import hashlib
import math
import time
from homeassistant.helpers.storage import Store
from .cloud import CloudError
from .const import DOMAIN

MAX_RECORDS = 200
MAX_DAYS = 730

def number(v):
    if type(v) not in (int, float) or not 0 <= v <= 1e15 or not math.isfinite(v):
        return None
    return v

def integer(v):
    return v if type(v) is int and v >= 0 else None

def timestamp(v):
    if type(v) not in (int, float) or not 946684800 <= v <= 4102444800 or not math.isfinite(v):
        return None
    return datetime.fromtimestamp(v, timezone.utc).isoformat()

def parse_records(raw):
    if not isinstance(raw, list):
        raise CloudError('History records', 'unexpected_format')
    rows = {}
    for r in raw:
        if not isinstance(r, dict):
            continue
        start, end = timestamp(r.get('start_time')), timestamp(r.get('end_time'))
        if not start or not end or end < start:
            continue
        identity = r.get('record_id') or r.get('id') or r.get('report_id')
        if type(identity) not in (str, int) or not identity:
            identity = start + ':' + end
        key = hashlib.sha256(str(identity).encode()).hexdigest()[:32]
        ext = r.get('extend_data') if isinstance(r.get('extend_data'),dict) else {}
        order = r.get('clean_order', ext.get('clean_order'))
        infos = r.get('room_infos', ext.get('room_infos'))
        names = {}
        if isinstance(infos, list):
            for info in infos[:100]:
                if not isinstance(info, dict): continue
                rid, name = info.get('room_id'), info.get('custom_name')
                if type(rid) in (str,int) and isinstance(name,str) and name.strip():
                    names[str(rid)] = name.strip()[:80]
        task = r.get('clean_task', ext.get('clean_task'))
        task = task if isinstance(task,dict) else {}
        items=task.get('items')
        room_ids=None
        if isinstance(items,list) and 0<len(items)<=250:
            ordered=[]
            for item in items:
                zone=item.get('zone') if isinstance(item,dict) else None
                if not isinstance(zone,dict) or zone.get('zone_type')!=1 or not integer(zone.get('zone_id')) or not integer(item.get('order')):
                    ordered=[];break
                ordered.append((item['order'],zone['zone_id']))
            if ordered and len({o for o,_ in ordered})==len(ordered) and len({i for _,i in ordered})==len(ordered):room_ids=[i for _,i in sorted(ordered)]
        map_id=integer(task.get('map_id'))
        if map_id is None:map_id=integer(r.get('map_id'))
        rooms = [names.get(str(x), f'Room {x}') for x in room_ids[:30]] if room_ids else []
        rows[key] = {'key':key,'started_at':start,'ended_at':end,'area_m2':number(r.get('area')),
                     'elapsed_seconds':number(r.get('duration')),'wall_seconds':round((datetime.fromisoformat(end)-datetime.fromisoformat(start)).total_seconds()),
                     'record_status':integer(r.get('record_status')), 'error_code':integer(r.get('error_code')),
                     'rooms':rooms if room_ids is not None else [],'map_id':map_id,'room_ids':room_ids}
    if raw and not rows:
        raise CloudError('History records','no_valid_records')
    return list(rows.values())

def parse_statistics(raw):
    if not isinstance(raw,dict):
        raise CloudError('History statistics','unexpected_format')
    totals={'area_m2':number(raw.get('area')), 'duration_seconds':number(raw.get('duration')), 'count':integer(raw.get('cleanTimes'))}
    if all(v is None for v in totals.values()):
        raise CloudError('History statistics','missing_totals')
    daily={}
    source=raw.get('dataList')
    if isinstance(source,list):
        for r in source:
            if not isinstance(r,dict) or not isinstance(r.get('day'),str):continue
            try: d=date.fromisoformat(r['day']).isoformat()
            except ValueError:continue
            count=integer(r.get('cleanTimes'))
            if count is None:continue
            daily[d]=[d,number(r.get('area')),number(r.get('duration')),count]
    return {'totals':totals,'daily':[daily[d] for d in sorted(daily)[-MAX_DAYS:]],'daily_available':isinstance(source,list) and (not source or bool(daily))}

class NativeHistory:
    def __init__(self,live):
        self.live=live
        self.store=Store(live.hass,1,f'{DOMAIN}.{live.entry.entry_id}.native_history')
        self.records=[];self.stats=None;self.records_at=None;self.stats_at=None
        self.records_error=None;self.stats_error=None;self.task=None;self.wake=asyncio.Event();self.manual_refresh=False;self.last_sync=0.0
    async def load(self):
        try: data=await self.store.async_load()
        except (OSError,ValueError):return
        if not isinstance(data,dict):return
        if isinstance(data.get('records'),list):self.records=data['records'][-MAX_RECORDS:]
        if isinstance(data.get('stats'),dict):self.stats=data['stats']
        self.records_at=data.get('records_at');self.stats_at=data.get('stats_at')
    def snapshot(self):
        return {'records':self.records,'stats':self.stats,'records_at':self.records_at,'stats_at':self.stats_at}
    def request_after_clean(self):self.wake.set()
    def request_refresh(self):
        if time.monotonic()-self.last_sync>=60:
            self.manual_refresh=True;self.wake.set()
            return True
        return False
    def start(self):
        self.task=self.live.entry.async_create_background_task(self.live.hass,self.run(),'narwal native history sync')
    async def stop(self):
        if self.task:
            self.task.cancel()
            with suppress(asyncio.CancelledError):await self.task
    async def run(self):
        while True:
            self.wake.clear()
            await self.sync()
            try:
                await asyncio.wait_for(self.wake.wait(),timeout=900)
                # Allow the cloud time to finalize the record; no extra robot commands.
                if not self.manual_refresh:await asyncio.sleep(60)
                self.manual_refresh=False
            except TimeoutError:pass
    async def sync(self):
        self.last_sync=time.monotonic()
        c=self.live.coordinator
        changed=False
        for kind,func,parser in [('records',c.client.history_records,parse_records),('stats',c.client.history_statistics,parse_statistics)]:
            try:
                result=parser(await func(c.device_id,c.product_id))
            except CloudError as err:
                setattr(self,kind+'_error',str(err))
                if err.code in (401,403,429,130105,130109,'token_error'):break
                continue
            if kind=='records':
                merged={r['key']:r for r in self.records};merged.update({r['key']:r for r in result})
                self.records=sorted(merged.values(),key=lambda r:r['ended_at'])[-MAX_RECORDS:]
                self.live.automation_evidence.cloud_records(result)
            else:self.stats=result
            setattr(self,kind+'_at',datetime.now(timezone.utc).isoformat());setattr(self,kind+'_error',None);changed=True
        if changed:
            try:await self.store.async_save(self.snapshot())
            except OSError:pass
        self.live.notify()
    def attributes(self):
        return {'native_records':self.records,'native_daily':self.stats.get('daily') if self.stats and self.stats.get('daily_available') else None,
                'native_totals':self.stats.get('totals') if self.stats else None,'native_records_at':self.records_at,'native_stats_at':self.stats_at,
                'native_records_error':self.records_error,'native_stats_error':self.stats_error}
