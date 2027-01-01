"""Run with python -I tests/freo_z_checks.py. No broker or device required."""
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, MagicMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reset_checks import HAError, LiveSensor, LiveStatus, SPECS, stub

stub("homeassistant.components.vacuum", StateVacuumEntity=object, Segment=NS,
     VacuumActivity=str, VacuumEntityFeature=NS(STATE=1, START=2, PAUSE=4, STOP=8,
         RETURN_HOME=16, LOCATE=32, FAN_SPEED=64, SEND_COMMAND=128, CLEAN_AREA=256))
from integration.advanced_protocol import START_TOPIC, start_payload
from integration.cleaning_profile import (
    FLOW2_PRODUCT_ID, FREO_X_ULTRA_PRODUCT_ID, FREO_Z_ULTRA_PRODUCT_ID, FREO_X_PLUS_PRODUCT_ID,
    cleaning_profile, validate_cleaning,
)
from integration.const import OPTION_MAP, OPTION_VACUUM_CONTROLS, OPTION_Z_ULTRA_TRIAL, OPTION_X_ULTRA_ROOMS
from integration.vacuum import NarwalCloudVacuum
from integration.const import OPTION_Z_ULTRA_AREAS, OPTION_X_PLUS_TRIAL


class FreoZChecks(unittest.IsolatedAsyncioTestCase):
    async def test_option_visibility_and_dependencies(self):
        class Flow:
            def __init_subclass__(cls, **kwargs):
                pass

        stub("voluptuous", Schema=lambda fields: fields,
             Required=lambda key, default: key, Optional=lambda key, default: key)
        import homeassistant
        from homeassistant import helpers
        homeassistant.config_entries = NS(ConfigFlow=Flow, OptionsFlow=Flow)
        helpers.selector = MagicMock()
        from integration.config_flow import NarwalMaintenanceOptionsFlow
        from integration.const import OPTION_REFRESH_MINUTES, OPTION_LIVE_STATUS, OPTION_ROOM_OVERRIDES
        flow = NarwalMaintenanceOptionsFlow()
        flow.async_show_form = lambda **kw: kw["errors"] or kw["data_schema"]
        flow.add_suggested_values_to_schema = lambda schema, values: schema
        flow.async_create_entry = lambda **kw: kw["data"]
        for product in (FLOW2_PRODUCT_ID, FREO_Z_ULTRA_PRODUCT_ID, FREO_X_ULTRA_PRODUCT_ID, FREO_X_PLUS_PRODUCT_ID, "unknown"):
            flow.config_entry = NS(data={"product_id": product}, options={})
            fields = await flow.async_step_init()
            supported = product in (FREO_Z_ULTRA_PRODUCT_ID, FREO_X_ULTRA_PRODUCT_ID)
            self.assertEqual(OPTION_Z_ULTRA_TRIAL in fields, supported)
            self.assertEqual(OPTION_X_ULTRA_ROOMS in fields, product == FREO_X_ULTRA_PRODUCT_ID)
            self.assertEqual(OPTION_Z_ULTRA_AREAS in fields, product == FREO_Z_ULTRA_PRODUCT_ID)
            params = {key: True for key in fields}
            params.update({OPTION_ROOM_OVERRIDES: "{}", OPTION_REFRESH_MINUTES: 60})
            saved = await flow.async_step_init(params)
            self.assertEqual(saved.get(OPTION_Z_ULTRA_TRIAL, False), supported)
            self.assertEqual(OPTION_X_PLUS_TRIAL in fields, product == FREO_X_PLUS_PRODUCT_ID)
            if product == FREO_X_PLUS_PRODUCT_ID:
                self.assertTrue(saved[OPTION_X_PLUS_TRIAL])
                for key in (OPTION_MAP, OPTION_VACUUM_CONTROLS, OPTION_LIVE_STATUS):
                    self.assertEqual(await flow.async_step_init({**params, key: False}),
                                     {OPTION_X_PLUS_TRIAL: "trial_dependencies"})
                continue
            if supported:
                area = OPTION_X_ULTRA_ROOMS if product == FREO_X_ULTRA_PRODUCT_ID else OPTION_Z_ULTRA_AREAS
                self.assertTrue(saved[area])
                for key in (OPTION_MAP, OPTION_VACUUM_CONTROLS, OPTION_LIVE_STATUS):
                    self.assertEqual(await flow.async_step_init({**params, key: False}),
                                     {area: "trial_dependencies", OPTION_Z_ULTRA_TRIAL: "trial_dependencies"})
                for enabled, disabled in ((area, OPTION_Z_ULTRA_TRIAL), (OPTION_Z_ULTRA_TRIAL, area)):
                    saved = await flow.async_step_init({**params, disabled: False})
                    self.assertTrue(saved[enabled])
                    self.assertFalse(saved[disabled])
                continue
            for key in (OPTION_MAP, OPTION_VACUUM_CONTROLS, OPTION_LIVE_STATUS, OPTION_Z_ULTRA_TRIAL):
                saved = await flow.async_step_init({**params, key: False})
                self.assertFalse(saved.get(OPTION_Z_ULTRA_TRIAL, False))

    def robot(self, product=FREO_Z_ULTRA_PRODUCT_ID, enabled=True, **overrides):
        options = {OPTION_MAP: True, OPTION_VACUUM_CONTROLS: True,
                   OPTION_Z_ULTRA_TRIAL: enabled, **overrides}
        c = NS(client=NS(region="eu"), product_id=product, device_id="test", device_name="demo")
        with patch("integration.live.Store"):
            c.live = live = LiveStatus(Mock(), NS(options=options, entry_id="test"), c)
        self.base = {"robot_task_status_fields": {"1": [1]}, "station_contact_code": 2,
                     "map_id": 7, "clean_water_tank_code": 1, "dirty_water_tank_code": 1}
        self.map = {"map_id": 7, "rooms": {8: "demo", 9: "other"}, "blocked": []}
        live._exchange = AsyncMock(return_value={"result_code": 1, "base_status": self.base})
        live._fetch_map_locked = AsyncMock(return_value=self.map)
        live.notify = Mock()
        self.live = live
        self.vacuum = NarwalCloudVacuum(c)

    async def trial(self, **changes):
        params = {"map_id": 7, "room_id": 8, "fan": 3, "humidity": 1,
                  "experimental_confirmed": True, **changes}
        await self.vacuum.async_send_command(OPTION_Z_ULTRA_TRIAL, params)

    def writes(self):
        return [c.args[1] for c in self.live._exchange.await_args_list if c.args[0] == START_TOPIC]

    async def test_clear_paused_job(self):
        from integration.live import REQUEST
        from integration.control_protocol import COMMANDS, clean_start_block
        for contact in (2, 3):
            self.robot(FREO_X_ULTRA_PRODUCT_ID, **{OPTION_MAP: False})
            paused = dict(self.base, station_contact_code=contact,
                          robot_task_status_fields={"1": [4], "2": [1]})
            self.assertIn("Clear paused job", clean_start_block(paused))
            self.live.ready = True
            self.live.automation_events = Mock()
            self.live._exchange.side_effect = [
                {"result_code": 1, "base_status": paused}, {"result_code": 1},
                {"result_code": 1, "base_status": self.base},
            ]
            with patch("integration.live.asyncio.sleep", new_callable=AsyncMock):
                await self.vacuum.async_send_command("clear_paused_job")
            self.assertEqual([c.args[0] for c in self.live._exchange.await_args_list],
                             [REQUEST, COMMANDS["stop"], REQUEST])
            self.assertEqual(self.live.control_last_result["outcome"], "confirmed")

    async def test_clear_rechecks_dock_and_pause(self):
        for contact, task, paused in ((1, 4, 1), (None, 4, 1), (2, 4, 0), (2, 1, 0), (2, 14, 1)):
            self.robot()
            self.base.update(station_contact_code=contact,
                             robot_task_status_fields={"1": [task], "2": [paused]})
            with self.assertRaisesRegex(HAError, "No stop sent"):
                await self.vacuum.async_send_command("clear_paused_job")
            self.assertEqual(self.live._exchange.await_count, 1)

    async def test_clear_unverified_no_retry(self):
        self.robot()
        self.base["robot_task_status_fields"] = {"1": [4], "2": [1]}
        self.live.ready = True
        self.live.automation_events = Mock()
        with patch("integration.live.asyncio.sleep", new_callable=AsyncMock):
            with self.assertRaisesRegex(HAError, "Idle is not confirmed"):
                await self.vacuum.async_send_command("clear_paused_job")
        self.assertEqual(self.live._exchange.await_count, 3)
        self.assertEqual(self.live.control_last_result["outcome"], "acknowledged_not_verified")

    async def test_x_plus_one_dry_pass(self):
        self.robot(FREO_X_PLUS_PRODUCT_ID, **{OPTION_X_PLUS_TRIAL: True})
        self.assertFalse(self.live.z_ultra_trial_enabled or self.live.area_rooms_enabled)
        self.assertFalse(self.vacuum._attr_supported_features & 256)
        self.assertEqual(self.live.profile.cleaning()["name"], "Freo X Plus")
        self.assertEqual(self.live.profile.info({})["room_cleaning_modes"], ["Vacuum"])
        self.assertFalse(self.live.profile.cleaning()["configured_cleaning"])
        self.base.pop("clean_water_tank_code")
        await self.vacuum.async_send_command(OPTION_X_PLUS_TRIAL, {
            "room_id": 8, "map_id": 7, "experimental_confirmed": True})
        self.assertEqual(self.writes(), [bytes.fromhex("0a16 0807 1210 0a04 0801 1008 1206 0802 1002 2801 1801 2801")])

    async def test_x_plus_rejects_out_of_scope_commands(self):
        good = {"map_id": 7, "room_id": 8, "experimental_confirmed": True}
        for product, enabled in ((FREO_X_PLUS_PRODUCT_ID, False), (FREO_X_ULTRA_PRODUCT_ID, True),
                                 (FREO_Z_ULTRA_PRODUCT_ID, True), ("3rigshgnaj", True)):
            self.robot(product, **{OPTION_X_PLUS_TRIAL: enabled})
            with self.assertRaises(HAError):
                await self.vacuum.async_send_command(OPTION_X_PLUS_TRIAL, good)
            self.assertFalse(self.writes())
        self.robot(FREO_X_PLUS_PRODUCT_ID, **{OPTION_X_PLUS_TRIAL: True})
        self.map["blocked"] = [9]
        for change in ({"experimental_confirmed": 1}, {"room_id": True}, {"rooms": [8, 9]},
                       {"room_id": 9}, {"room_id": 99}, {"map_id": 4}, {"mode": "Mop"}, {"fan": 3}):
            with self.assertRaises(HAError):
                await self.vacuum.async_send_command(OPTION_X_PLUS_TRIAL, {**good, **change})
        for args in ({"rooms": [8, 9]}, {"mode": "Mop"}, {"passes": 2}, {"z_ultra_plan": True}):
            with self.assertRaises(HAError):
                await self.live.async_start_clean(**{**dict(rooms=[8], mode="Vacuum", expected_map_id=7,
                                                              x_plus_trial=True), **args})
        with self.assertRaises(HAError):
            await self.trial()
        self.base["robot_task_status_fields"] = {"1": [2]}
        with self.assertRaises(HAError):
            await self.vacuum.async_send_command(OPTION_X_PLUS_TRIAL, good)
        self.assertFalse(self.writes())

    async def test_x_ultra_assist(self):
        self.robot(FREO_X_ULTRA_PRODUCT_ID, **{OPTION_X_ULTRA_ROOMS: True})
        self.assertTrue(self.vacuum._attr_supported_features & 256)
        self.map["blocked"] = [9]
        segments = await self.vacuum.async_get_segments()
        self.assertEqual(segments, [NS(id="7:8", name="demo")])
        self.vacuum.last_seen_segments = segments
        await self.vacuum.async_clean_segments(["7:8"])
        # One sweep, room 8, map 7. No humidity or mop cycle fields.
        self.assertEqual(self.writes(), [bytes.fromhex("0a16 0807 1210 0a04 0801 1008 1206 0802 1002 2801 1801 2801")])

    async def test_z_voice_opt_in(self):
        self.robot()
        self.assertFalse(self.vacuum._attr_supported_features & 256)
        self.robot(enabled=False, **{OPTION_Z_ULTRA_AREAS: True})
        self.assertTrue(self.vacuum._attr_supported_features & 256)
        self.vacuum.last_seen_segments = await self.vacuum.async_get_segments()
        self.map["rooms"][8] = "changed"
        with self.assertRaises(HAError):
            await self.vacuum.async_clean_segments(["7:8"])
        await self.vacuum.async_clean_segments(["7:9"])
        self.assertEqual(self.writes(), [start_payload(self.map, [9], "Vacuum", 2, 2, 1)])

    async def test_z_freo_mind(self):
        from integration.advanced_protocol import decode_current_task, pb_int
        for code, mode in enumerate(("Vacuum","Mop","Vacuum and mop","Vacuum then mop"),2):
            self.robot()
            args = dict(map_id=7, rooms=[8], experimental_confirmed=True,
                        settings={"8":dict(mode=mode,smart=True)})
            self.base["dirty_water_tank_code"] = 2
            if mode != "Vacuum":
                with self.assertRaises(HAError):
                    await self.vacuum.async_send_command("freo_z_custom_rooms", args)
                self.assertFalse(self.writes())
                self.base["dirty_water_tank_code"] = 1
            await self.vacuum.async_send_command("freo_z_custom_rooms", args)
            payload, = self.writes()
            job = decode_current_task(pb_int(1,1)+bytes([18])+payload[1:],include_settings=True)
            expected = dict(mode=code,smart=1,overlap=1)
            if code != 3:
                expected.update(fan=2,vacuum_cycles=1)
            if code != 2:
                expected.update(humidity=2,mop_cycles=1)
            if code == 4:
                expected.update(combined_cycles=1)
            self.assertEqual(job["reported_settings"],dict(task_type=5,in_room_order=[expected]))

    async def test_custom_settings(self):
        from integration.advanced_protocol import decode_current_task, pb_int
        args = dict(map_id=7, rooms=[9,8], experimental_confirmed=True, settings={
            "9":dict(mode="Vacuum",fan=3,passes=3,coverage=2),
            "8":dict(mode="Mop",humidity=2,passes=2,coverage=1)})
        async def send(**changes):
            await self.vacuum.async_send_command("freo_z_custom_rooms", {**args, **changes})
        for product,enabled in [(FREO_X_ULTRA_PRODUCT_ID,True),(FREO_Z_ULTRA_PRODUCT_ID,False)]:
            self.robot(product, enabled)
            with self.assertRaises(HAError):
                await send()
            self.assertFalse(self.writes())
        self.robot()
        for change in [dict(map_id=1),dict(rooms=[9,9]),dict(settings={}),dict(experimental_confirmed=False)]:
            with self.assertRaises(HAError):
                await send(**change)
        for bad in [dict(smart=True),dict(smart=1),dict(fan=True),dict(passes=4),dict(humidity=1),dict(coverage=0)]:
            with self.assertRaises(HAError):
                await send(settings={**args["settings"],"9":{**args["settings"]["9"], **bad}})
        self.map["blocked"] = [8]
        with self.assertRaises(HAError):
            await send()
        self.map["blocked"] = []
        self.base["dirty_water_tank_code"] = 2
        with self.assertRaises(HAError):
            await send()
        self.assertFalse(self.writes())
        self.base["dirty_water_tank_code"] = 1
        await send()
        payload, = self.writes()
        self.assertEqual(payload[0], 10)
        reply = pb_int(1,1) + bytes([18]) + payload[1:]
        job = decode_current_task(reply, include_settings=True)
        self.assertEqual(job["rooms"], [9,8])
        self.assertEqual(job["reported_settings"], dict(task_type=5,in_room_order=[
            dict(mode=2,fan=3,vacuum_cycles=3,overlap=2),
            dict(mode=3,humidity=2,mop_cycles=2,overlap=1)]))

    async def test_explicit_mop_area(self):
        self.robot(enabled=False, **{OPTION_Z_ULTRA_AREAS: True})
        self.vacuum.registry_entry = NS(options={"vacuum":{"area_mapping":{"hall":["7:8"]}}})
        self.vacuum.last_seen_segments = await self.vacuum.async_get_segments()
        for area in ("other", "hall"):
            self.map["rooms"][8] = "changed"
            with self.assertRaises(HAError):
                await self.vacuum.async_send_command("mop_area", {"area_id":area})
        self.assertFalse(self.writes())
        self.map["rooms"][8] = "demo"
        await self.vacuum.async_send_command("mop_area", {"area_id":"hall"})
        self.assertEqual(self.writes(), [start_payload(self.map,[8],"Mop",2,2,1)])

    async def test_x_levels_and_names(self):
        from integration.advanced_protocol import distinct_room_names
        self.assertEqual(distinct_room_names({2:"Bath",7:"Bath",8:"Hall"}),
                         {2:"Bath (ID 2)",7:"Bath (ID 7)",8:"Hall"})
        self.robot(FREO_X_ULTRA_PRODUCT_ID, **{OPTION_X_ULTRA_ROOMS:True})
        args = dict(map_id=7, rooms=[9,8], mode="Vacuum and mop", fan=3, humidity=3)
        for bad in [dict(mode="Mop"),dict(mode="Vacuum"),dict(fan=True),dict(humidity=4),dict(fan=5)]:
            with self.assertRaises(HAError):
                await self.vacuum.async_send_command("clean_rooms", {**args,**bad})
        await self.vacuum.async_send_command("clean_rooms", args)
        self.assertEqual(self.writes(),[start_payload(self.map,[9,8],"Vacuum and mop",3,3,1)])

    async def test_x_plan_schedule(self):
        await self._plan_schedule(FREO_X_ULTRA_PRODUCT_ID)

    async def test_z_plan_schedule(self):
        await self._plan_schedule(FREO_Z_ULTRA_PRODUCT_ID)

    async def test_z_individual_schedule(self):
        await self._plan_schedule(FREO_Z_ULTRA_PRODUCT_ID, individual=True)

    async def test_z_individual_manual(self):
        await self._plan_schedule(FREO_Z_ULTRA_PRODUCT_ID, individual=True, manual=True)

    async def test_x_rejects_individual_schedule(self):
        await self._plan_schedule(FREO_X_ULTRA_PRODUCT_ID, individual=True)

    async def test_mixed_mind_plans(self):
        for manual in (False,True):
            await self._plan_schedule(FREO_Z_ULTRA_PRODUCT_ID,individual=True,manual=manual,smart=True)
        await self._plan_schedule(FREO_X_ULTRA_PRODUCT_ID,individual=True,smart=True)

    def zone_fixture(self):
        import zlib
        from integration.live_protocol import encode_varint
        from integration.advanced_protocol import blob
        from integration.zone_protocol import zone_grid
        self.map.update(format=3,left=0,bottom=0,width=48,height=32,map_revision=1,
                        grid=zlib.compress(blob(1,encode_varint(8<<8)*(48*32))))
        grid=zone_grid(self.map)
        self.map["vector_map"]={"zone_grid":grid}
        self.live.map_cached=False
        self.live.hass.async_add_executor_job=AsyncMock(side_effect=lambda fn,*args:fn(*args))
        return grid

    async def test_zone_modes(self):
        from integration.live_protocol import fields
        from integration.advanced_protocol import first
        for mode,task_type,expected in [
            ("Vacuum",1,{1:2,2:3,5:2}),("Mop",2,{1:3,4:2,6:2}),
            ("Vacuum then mop",3,{1:5,2:3,4:2,5:2,6:2}),
            ("Vacuum and mop",4,{1:4,2:3,3:1,4:2,7:2,8:2,9:1})]:
            self.robot(FLOW2_PRODUCT_ID,enabled=False)
            params=dict(map_id=7,zone=[[2,2,14,14],[20,2,32,14]],grid=self.zone_fixture(),
                        mode=mode,passes=2,experimental_confirmed=True)
            if mode!="Mop": params["fan"]=3
            if mode!="Vacuum":
                params["humidity"]=2
                with self.assertRaises(HAError):
                    await self.vacuum.async_send_command("clean_zone",params)
                self.live.profile.tank_codes_observed.update(("clean_water_tank_code","dirty_water_tank_code"))
            for invalid in (dict(passes=3),dict(grid=[0,0,48,32,99]),dict(zone=[2,2,60,60])):
                with self.assertRaises(HAError):
                    await self.vacuum.async_send_command("clean_zone",{**params,**invalid})
            self.assertFalse(self.writes())
            await self.vacuum.async_send_command("clean_zone",params)
            payload,=self.writes()
            task=fields(first(fields(payload),1,2))
            self.assertEqual(first(task,5),task_type)
            self.assertEqual(len(task[2]),2)
            for wire,entry in task[2]:
                param=fields(first(fields(entry),2,2))
                self.assertEqual({k:first(param,k) for k in param},expected)
            await self._plan_schedule(FLOW2_PRODUCT_ID,zone_mode=mode)

    async def _plan_schedule(self,product,individual=False,manual=False,drying=None,smart=False,zone_mode=None):
        from integration.advanced_protocol import z_custom_payload
        from datetime import datetime, timedelta, timezone
        from integration import local_plans
        self.robot(product,enabled=False)
        live = self.live
        with patch.object(local_plans, "Store"):
            live.plans = plans = local_plans.LocalPlans(live)
        live.map_snapshot = self.map
        live.base, live.ready = self.base, True
        live.base_is_fresh = lambda: True
        live.automation_events = live.automation_evidence = Mock()
        async def persist(rows):
            plans.plans = rows
        plans._save = persist
        start = datetime(2026, 12, 28, 9, 0, tzinfo=timezone.utc)
        plan = dict(name="Morning",map_id=7,rooms=[9,8],mode="Vacuum",fan=2,humidity=2,
                    passes=2,days=[start.weekday()],time="09:01",enabled=True)
        with patch.object(local_plans, "dt_util") as clock:
            clock.now.return_value = clock.utcnow.return_value = start
            if zone_mode:
                live.profile.tank_codes_observed.update(("clean_water_tank_code","dirty_water_tank_code"))
                plan.update(rooms=[],zone=[2,2,14,14],zone_grid=self.zone_fixture(),
                            zone_schedule_confirmed=True,allow_mop_drying=False,mode=zone_mode)
            elif drying is not None:
                self.base.update(self.drying_status())
                plan["allow_mop_drying"] = drying
            else:
                for bad in (dict(passes=3,mode="Vacuum and mop"),dict(allow_mop_drying=True),dict(fan=5)):
                    with self.assertRaises(HAError):
                        await plans.command("save_plan", {"plan": {**plan, **bad}})
            if individual:
                settings = {"9":dict(mode="Vacuum",fan=3,passes=3,coverage=2),
                            "8":dict(mode="Mop",humidity=2,passes=1,coverage=1)}
                if smart: settings["9"]={"mode":"Vacuum then mop","smart":True}
                plan.update(mode="Custom",custom_settings=settings,passes=1,enabled=not manual)
                if product == FREO_X_ULTRA_PRODUCT_ID:
                    with self.assertRaises(HAError):
                        await plans.command("save_plan", {"plan": plan})
                    self.assertFalse(plans.plans)
                    return
                self.assertEqual(live.profile.cleaning()["custom_rooms"]["passes"][-1][0],3)
                for bad in (dict(mode="Vacuum"),dict(allow_mop_drying=True),dict(custom_settings={}),
                            dict(custom_settings={**settings,"9":{"mode":"Vacuum","smart":True,"fan":2}}),
                            dict(custom_settings={**settings,"9":{**settings["9"],"coverage":3}})):
                    with self.assertRaises(HAError):
                        await plans.command("save_plan", {"plan": {**plan,**bad}})
            await plans.command("save_plan", {"plan": plan})
            if zone_mode:
                different="Mop" if zone_mode=="Vacuum" else "Vacuum"
                with self.assertRaises(HAError):
                    await plans.command("save_plan",{"id":next(iter(plans.plans)),"plan":{**plan,"mode":different}})
            if individual:
                plans.store.async_load = AsyncMock(return_value={"plans":list(plans.plans.values())})
                plans.plans = {}
                await plans.load()
                self.assertIsNone(plans.error)
                self.assertEqual(next(iter(plans.plans.values()))["custom_settings"],settings)
            if manual:
                await plans.command("run_plan", {"id":next(iter(plans.plans))})
                self.assertEqual(self.writes(), [z_custom_payload(self.map,[9,8],settings)])
                return
            self.assertEqual(next(iter(plans.plans.values()))["allow_mop_drying"],bool(drying))
            self.assertFalse(self.writes())
            due = start + timedelta(minutes=1)
            clock.now.return_value = clock.utcnow.return_value = due
            await plans.tick(due)
            await plans.tick(due)
            expected = z_custom_payload(self.map,[9,8],settings) if individual else start_payload(self.map,[9,8],"Vacuum",2,2,2)
            if zone_mode:
                from integration.zone_protocol import zone_start_payload
                expected=zone_start_payload(self.map,plan["zone"],plan["zone_grid"],zone_mode,2,2,2)
            self.assertEqual(self.writes(), [] if drying is False else [expected])

    @staticmethod
    def drying_status(tasks=((14,0),(19,1)), wash=4):
        from integration.advanced_protocol import blob, pb_int
        from integration.live_protocol import decode_status, TOPICS
        data = blob(3, pb_int(1,14)+pb_int(12,4))+pb_int(11,2)+pb_int(30,7)
        for task, paused in tasks:
            fields = pb_int(1,task)+pb_int(2,paused)
            if task == 14:
                fields += pb_int(12,wash)
            data += blob(32,fields)
        return decode_status(TOPICS[0],data)

    def test_flow_drying_guard(self):
        from integration.control_protocol import clean_start_block
        def guard(status):
            return clean_start_block(status, product_id=FLOW2_PRODUCT_ID)
        base = self.drying_status()
        self.assertEqual(base["paused_parallel_tasks"],[19])
        self.assertIsNone(guard(base))
        self.assertIsNone(guard(self.drying_status([(19,1),(14,0)])))
        self.assertIsNone(guard(self.drying_status([(14,0)])))
        self.assertTrue(clean_start_block(base,False,product_id=FLOW2_PRODUCT_ID))
        self.assertTrue(clean_start_block(base))
        self.assertTrue(clean_start_block(base,product_id=FREO_Z_ULTRA_PRODUCT_ID))
        for tasks in ([(19,1)],[(14,0),(19,0)],[(14,1),(19,0)],[(14,1),(19,1)],
                      [(14,0),(19,1),(20,0)],[(14,0),(19,2)],[(14,0),(19,1),(19,1)]):
            self.assertTrue(guard(self.drying_status(tasks)),tasks)
        self.assertTrue(guard(self.drying_status(wash=3)))
        for change in (dict(station_contact_code=1),dict(parallel_task_unknown=True),
                       dict(paused_parallel_tasks=[]),dict(parallel_wash_statuses=[]),
                       dict(robot_task_status_fields={"1":[1]}),
                       dict(robot_task_status_fields={"1":[14],"2":[1],"12":[4]}),
                       dict(robot_task_status_fields={"1":[14],"12":[3]})):
            self.assertTrue(guard({**base,**change}),change)

    async def test_flow_drying_preflight(self):
        for conflict in (True,False):
            self.robot(FLOW2_PRODUCT_ID,enabled=False)
            self.base.update(self.drying_status())
            self.live.base = self.base
            self.live.base_is_fresh = lambda: True
            self.assertIsNone(self.live.clean_start_block_reason())
            if conflict:
                self.live._exchange.side_effect = [
                    {"result_code":1,"base_status":self.base},
                    {"result_code":1,"base_status":self.drying_status([(14,0),(19,0)])}]
                with self.assertRaises(HAError):
                    await self.live.async_start_clean([8],"Vacuum",2,2,expected_map_id=7)
                self.assertFalse(self.writes())
            else:
                await self.live.async_start_clean([8],"Vacuum",2,2,expected_map_id=7)
                self.assertEqual(self.writes(),[start_payload(self.map,[8],"Vacuum",2,2,1)])

    async def test_flow_drying_schedule(self):
        for allow in (False,True):
            await self._plan_schedule(FLOW2_PRODUCT_ID,drying=allow)

    def test_observed_settings(self):
        from integration.advanced_protocol import blob, pb_int, decode_current_task
        def item(room, order, passes):
            zone = blob(1, pb_int(1,1)+pb_int(2,room))
            return blob(2,zone+blob(2,pb_int(1,4)+pb_int(7,passes)+pb_int(90,42))+pb_int(3,order))
        task = pb_int(1,7)+item(9,2,3)+item(8,1,1)+pb_int(5,7)
        reply = pb_int(1,1)+blob(2,task)
        self.assertNotIn("reported_settings",decode_current_task(reply))
        data = decode_current_task(reply, include_settings=True)["reported_settings"]
        self.assertEqual(data, {"task_type":7, "in_room_order":[
            {"mode":4,"combined_cycles":1},{"mode":4,"combined_cycles":3}]})

    async def test_independent_x_ultra_controls(self):
        for dashboard, assist in ((True, False), (False, True), (True, True), (False, False)):
            self.robot(FREO_X_ULTRA_PRODUCT_ID, dashboard, **{OPTION_X_ULTRA_ROOMS: assist})
            self.assertEqual(bool(self.vacuum._attr_supported_features & 256), assist)
            if dashboard:
                await self.configured_trial(mode="Vacuum", passes=1, fan=2, rooms=[8])
                self.assertEqual(self.writes(), [start_payload(self.map, [8], "Vacuum", 2, 2, 1)])
            else:
                with self.assertRaises(HAError):
                    await self.configured_trial()
                self.assertFalse(self.writes())

    async def test_x_ultra_mapping_guards(self):
        self.robot(FREO_X_ULTRA_PRODUCT_ID, **{OPTION_X_ULTRA_ROOMS: True})
        self.vacuum.last_seen_segments = [NS(id="7:8", name="renamed"), NS(id="7:9", name="other")]
        self.map["blocked"] = [9]
        for segments in ([], ["7:8"], ["7:9"], ["6:9"], ["7:8","6:9"], ["9"], [8], ["7:99"]):
            with self.assertRaises(HAError):
                await self.vacuum.async_clean_segments(segments)
        self.assertFalse(self.writes())

    async def test_x_ultra_exact_product_and_opt_in(self):
        for product, enabled in ((FREO_X_ULTRA_PRODUCT_ID, False), ("Pro", True),
                                 (FREO_Z_ULTRA_PRODUCT_ID, True), ("unknown", True)):
            self.robot(product, **{OPTION_X_ULTRA_ROOMS: enabled})
            self.assertFalse(self.vacuum._attr_supported_features & 256)
            with self.assertRaises(HAError):
                await self.vacuum.async_clean_segments(["7:8"])
            self.live._exchange.assert_not_awaited()

    async def test_x_ultra_explicit_modes(self):
        args = {"map_id": 7, "rooms": [9, 8], "mode": "Mop"}
        for mode in ("Vacuum", "Mop", "Vacuum and mop", "Vacuum then mop"):
            self.robot(FREO_X_ULTRA_PRODUCT_ID, **{OPTION_X_ULTRA_ROOMS: True})
            await self.vacuum.async_send_command("clean_rooms", {**args, "mode": mode})
            self.assertEqual(self.writes(), [start_payload(self.map, [9, 8], mode, 2, 2, 1)])
        self.robot(FREO_X_ULTRA_PRODUCT_ID, **{OPTION_X_ULTRA_ROOMS: True})
        for change in ({"rooms": []}, {"rooms": [8, 8]}, {"mode": None}, {"map_id": 1}, {"passes": 2}):
            with self.assertRaises(HAError):
                await self.vacuum.async_send_command("clean_rooms", {**args, **change})
        self.base["clean_water_tank_code"] = 2
        with self.assertRaises(HAError):
            await self.vacuum.async_send_command("clean_rooms", args)
        self.assertFalse(self.writes())

    async def test_z_community_testing_scope(self):
        self.robot()
        profile = self.live.profile.cleaning()
        self.assertCountEqual(profile["community_tested"],
                              ["room_cleaning", "area_cleaning", "custom_rooms", "scheduled_cleaning", "mop_area", "freo_mind"])
        self.assertEqual(profile["experimental"], ["freo_mind_plans"])
        self.assertTrue(profile["freo_mind_plans"])
        self.assertFalse(profile["configured_cleaning"])
        self.robot(FREO_X_ULTRA_PRODUCT_ID)
        self.assertNotIn("custom_rooms", self.live.profile.cleaning().get("community_tested", []))

    async def test_read_only_labels(self):
        self.robot(enabled=False)
        self.assertEqual(self.live.profile.cleaning()["name"], "Freo Z Ultra")
        for key, labels in (("fan_level", {1: "Noise Reduction", 2: "Standard", 3: "Turbo", 4: "Max"}),
                            ("mop_humidity", {1: "Slightly dry", 2: "Standard", 3: "High"})):
            sensor = LiveSensor(self.live.coordinator, *next(s for s in SPECS if s[0] == key))
            self.live.values = lambda: {key: "reported", "data_freshness": "fresh", "last_status_update": None}
            for code, expected in labels.items():
                self.live.base[key + "_code"] = code
                attrs = sensor.extra_state_attributes
                self.assertEqual(attrs["raw_code"], code)
                self.assertEqual(attrs["app_label"], expected)
                self.assertNotIn("flow_2_app_label", attrs)

    async def test_opt_in_and_product_guards(self):
        for product in (FLOW2_PRODUCT_ID, "hea7oeshLX", "ehf6cRNRGT", "unknown"):
            self.robot(product)
            with self.assertRaises(HAError):
                await self.trial()
            self.live._exchange.assert_not_awaited()
        for options in ({"enabled": False}, {OPTION_MAP: False}, {OPTION_VACUUM_CONTROLS: False}):
            self.robot(**options)
            with self.assertRaises(HAError):
                await self.trial()
            self.live._exchange.assert_not_awaited()

    async def test_confirmed_combinations(self):
        for fan, humidity in ((3, 1), (4, 2), (1, 3)):
            self.robot()
            await self.trial(fan=fan, humidity=humidity)
            self.assertEqual(self.writes(), [start_payload(self.map, [8], "Vacuum then mop", fan, humidity, 1)])
            self.assertEqual(self.live._exchange.await_count, 3)

    async def test_card_presets(self):
        for mode, fan, humidity in (("Vacuum then mop", 3, 1), ("Vacuum", 2, 2),
                                    ("Mop", 2, 1), ("Vacuum and mop", 3, 1)):
            self.robot()
            await self.vacuum.async_send_command(OPTION_Z_ULTRA_TRIAL, {
                "map_id": 7, "room_id": 8, "mode": mode, "experimental_confirmed": True})
            self.assertEqual(self.writes(), [start_payload(self.map, [8], mode, fan, humidity, 1)])

    async def configured_trial(self, **changes):
        params = {"map_id": 7, "rooms": [9, 8], "mode": "Vacuum and mop",
                  "fan": 4, "humidity": 3, "passes": 2, "experimental_confirmed": True, **changes}
        if params["mode"] == "Vacuum":
            del params["humidity"]
        if params["mode"] == "Mop":
            del params["fan"]
        await self.vacuum.async_send_command(OPTION_Z_ULTRA_TRIAL, params)

    async def test_room_order_and_shared_settings(self):
        for mode in ("Vacuum", "Mop", "Vacuum then mop", "Vacuum and mop"):
            for passes in (1, 2):
                self.robot()
                await self.configured_trial(mode=mode, passes=passes)
                self.assertEqual(self.writes(), [start_payload(self.map, [9, 8], mode, 4, 3, passes)])
                self.assertEqual(self.live._active_job["rooms"], [9, 8])

    async def test_configured_trial_guardrails(self):
        for change in ({"rooms": []}, {"rooms": [8, 8]}, {"rooms": [True]}, {"rooms": [9, 10]},
                       {"rooms": "8"}, {"rooms": None}, {"fan": 5}, {"fan": False},
                       {"humidity": 4}, {"passes": 3}, {"passes": True}, {"map_id": 1},
                       {"mode": "Custom"}, {"zone": []}, {"experimental_confirmed": 1}):
            self.robot()
            with self.assertRaises(HAError):
                await self.configured_trial(**change)
            self.assertFalse(self.writes())
        for product, enabled in ((FREO_X_ULTRA_PRODUCT_ID, False), (FLOW2_PRODUCT_ID, True),
                                 (FREO_Z_ULTRA_PRODUCT_ID, False)):
            self.robot(product, enabled)
            with self.assertRaises(HAError):
                await self.configured_trial()
            self.live._exchange.assert_not_awaited()
        self.robot()
        self.map["blocked"] = [8]
        with self.assertRaises(HAError):
            await self.configured_trial()
        self.assertFalse(self.writes())

    async def test_card_guards(self):
        params = {"map_id": 7, "room_id": 8, "mode": "Vacuum", "experimental_confirmed": True}
        for change in ({"mode": "Zone"}, {"mode": []}, {"room_id": [8, 9]},
                       {"experimental_confirmed": 1}, {"passes": 2}, {"fan": 1}, {"map_id": 9}):
            self.robot()
            with self.assertRaises(HAError):
                await self.vacuum.async_send_command(OPTION_Z_ULTRA_TRIAL, {**params, **change})
            self.assertFalse(self.writes())
        for product, enabled in ((FREO_Z_ULTRA_PRODUCT_ID, False), (FREO_X_ULTRA_PRODUCT_ID, False),
                                 (FLOW2_PRODUCT_ID, True)):
            self.robot(product, enabled)
            with self.assertRaises(HAError):
                await self.vacuum.async_send_command(OPTION_Z_ULTRA_TRIAL, params)
            self.live._exchange.assert_not_awaited()

    async def test_x_ultra_uses_same_trial_payload(self):
        for mode in ("Vacuum", "Vacuum and mop"):
            params = {"map_id": 7, "room_id": 8, "mode": mode, "experimental_confirmed": True}
            self.robot()
            await self.vacuum.async_send_command(OPTION_Z_ULTRA_TRIAL, params)
            expected = self.writes()
            self.assertTrue(expected)
            self.robot(FREO_X_ULTRA_PRODUCT_ID)
            await self.vacuum.async_send_command(OPTION_Z_ULTRA_TRIAL, params)
            self.assertEqual(self.writes(), expected)

    async def test_card_status_and_drying(self):
        self.robot()
        self.live.base = self.base
        self.live.base_is_fresh = lambda: True
        self.live.values = lambda: {"fan_level": "Strong", "mop_humidity": "Dry"}
        self.base.update(fan_level_code=3, mop_humidity_code=1)
        self.vacuum._settings_entities = self.vacuum._card_buttons = lambda: {}
        attrs = self.vacuum.extra_state_attributes
        self.assertEqual(attrs["suction_level"], "Turbo")
        self.assertEqual(attrs["mop_humidity"], "Slightly dry")
        self.assertIsNone(attrs["freo_z_ultra_start_block"])
        self.assertTrue(attrs["clean_start_block_reason"])
        self.base.update(parallel_tasks=[14], parallel_wash_statuses=[4])
        self.assertIn("drying", self.vacuum.extra_state_attributes["freo_z_ultra_start_block"])
        with self.assertRaisesRegex(HAError, "drying"):
            await self.trial()
        self.assertFalse(self.writes())

    async def test_reject_ambiguous_and_unobserved_inputs(self):
        self.robot()
        for params in ({"experimental_confirmed": 1}, {"passes": 2}, {"room_id": True},
                       {"map_id": 0}, {"fan": 2}, {"fan": 4}, {"humidity": True}, {"room_id": [8, 9]}):
            with self.assertRaises(HAError):
                await self.trial(**params)
        self.live._exchange.assert_not_awaited()

    async def test_fresh_map_tanks_and_dock(self):
        for change in ({"station_contact_code": 1}, {"clean_water_tank_code": 2},
                       {"dirty_water_tank_code": None}, {"map_id": 99}, {"parallel_task_unknown": True}):
            self.robot()
            self.base.update(change)
            with self.assertRaises(HAError):
                await self.trial()
            self.assertFalse(self.writes())
        self.robot()
        self.map["blocked"] = [8]
        for params in ({}, {"map_id": 2}, {"room_id": 10}):
            with self.assertRaises(HAError):
                await self.trial(**params)
        self.assertFalse(self.writes())

    async def test_normal_starts_remain_locked(self):
        self.robot()
        self.live.async_control = AsyncMock()
        await self.live.async_start_or_resume()
        self.live.async_control.assert_awaited_once_with("resume")
        with self.assertRaises(HAError):
            await self.live.async_start_clean([8], "Vacuum then mop", 3, 1)
        with self.assertRaises(ValueError):
            validate_cleaning(self.live.profile.cleaning(), "Vacuum then mop", 3, 1, 1)
        self.live._exchange.assert_not_awaited()
        validate_cleaning(cleaning_profile(FLOW2_PRODUCT_ID), "Vacuum then mop", 2, 1, 1)


if __name__ == "__main__":
    unittest.main()
