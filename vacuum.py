"""Native vacuum entity; opt-in, experimental, no automatic cleaning."""
from homeassistant.components.vacuum import StateVacuumEntity, VacuumActivity, VacuumEntityFeature
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN, VERSION, OPTION_Z_ULTRA_TRIAL, OPTION_X_PLUS_TRIAL
from .cleaning_profile import FREO_Z_ULTRA_PRODUCT_ID, ROOM_TRIAL_PRODUCT_IDS, Z_ULTRA_PAIRS, Z_ULTRA_PRESETS
from .cleaning_profile import X_ULTRA_ROOM_MODES
from .zone_protocol import zone_rectangles
from .control_protocol import activity_name, PREFERENCE_OPTIONS, command_allowed, paused_at_dock
from homeassistant.exceptions import ServiceValidationError
try:
    from homeassistant.components.vacuum import Segment
    CLEAN_AREA = VacuumEntityFeature.CLEAN_AREA
except (ImportError, AttributeError):
    Segment = None
    CLEAN_AREA = VacuumEntityFeature(0)


async def async_setup_entry(hass, entry, async_add_entities):
    if entry.runtime_data.live and entry.runtime_data.live.controls_enabled:
        async_add_entities([NarwalCloudVacuum(entry.runtime_data)])


class NarwalCloudVacuum(StateVacuumEntity):
    _attr_has_entity_name = True
    _attr_name = 'Cloud vacuum'
    _attr_should_poll = False
    _attr_supported_features = (VacuumEntityFeature.STATE | VacuumEntityFeature.START |
                                VacuumEntityFeature.PAUSE | VacuumEntityFeature.STOP |
                                VacuumEntityFeature.RETURN_HOME | VacuumEntityFeature.LOCATE)

    def __init__(self, coordinator):
        self._coordinator = coordinator
        self.live = coordinator.live
        if self.live.preferences_enabled and self.live.profile.cleaning()['configured_cleaning']:
            self._attr_supported_features = self._attr_supported_features | VacuumEntityFeature.FAN_SPEED
            self._attr_fan_speed_list = list(PREFERENCE_OPTIONS['set_fan_level'])
        self._attr_supported_features |= VacuumEntityFeature.SEND_COMMAND
        if self.live.maps_enabled:
            if self.live.profile.cleaning()['configured_cleaning'] or self.live.area_rooms_enabled:
                self._attr_supported_features |= CLEAN_AREA
        identifier = f'{coordinator.client.region}:{coordinator.device_id}'
        self._attr_unique_id = f'{identifier}:cloud_vacuum'
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN,identifier)})

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.live.add_listener(self.async_write_ha_state))

    @property
    def available(self):
        return self.live.base_is_fresh() and self.activity is not None

    @property
    def activity(self):
        if 'activity' not in self.live.values():
            return None
        value = activity_name(self.live.base)
        return VacuumActivity(value) if value else None

    def _settings_entities(self):
        if not self.live.settings_enabled or not self.hass:
            return []
        from homeassistant.helpers import entity_registry as er
        from .settings_protocol import SPECS
        registry=er.async_get(self.hass)
        prefix=self._attr_unique_id.removesuffix(':cloud_vacuum')
        result=[]
        for key,(_,_,name,group,icon,kind) in SPECS.items():
            if key not in self.live.settings_seen or not self.live.setting_supported(key): continue
            domain='switch' if kind is bool else 'number' if kind is int else 'select'
            entity_id=registry.async_get_entity_id(domain,DOMAIN,prefix+':setting:'+key)
            if entity_id and not registry.async_get(entity_id).disabled_by:
                result.append({'entity':entity_id,'name':name,'group':group,'icon':icon})
        return result

    def _card_buttons(self):
        """Publish same-device action targets without dashboard YAML references."""
        if not self.hass:
            return {}
        from homeassistant.helpers import entity_registry as er
        registry = er.async_get(self.hass)
        prefix = self._attr_unique_id.removesuffix(':cloud_vacuum')
        def entity_id(domain, suffix):
            target = registry.async_get_entity_id(domain, DOMAIN, prefix + suffix)
            record = registry.async_get(target) if target else None
            return target if record and not record.disabled_by else None
        specs = {}
        if self.live.maps_enabled:
            specs['refresh_entity'] = 'refresh_map'
        if self.live.settings_enabled:
            specs['settings_refresh_entity'] = 'refresh_settings'
        if self.live.station_controls_enabled:
            specs.update(wash_entity='wash_mop', dry_entity='dry_mop',
                         wash_and_dry_entity='wash_and_dry_mop', empty_entity='empty_dustbin')
        result = {key: target for key, command in specs.items()
                  if self.live.supports_command(command) and (target := entity_id('button', ':station:' + command))}
        resets = {}
        if self.live.resets_enabled:
            # Registry IDs are resolved from this vacuum's unique ID, not friendly names.
            from .advanced_protocol import reset_item
            items = list((self._coordinator.data or {}).values())
            for item in items:
                enum = reset_item(item)
                if not item.local_reminder and (enum is None or sum(reset_item(x) == enum for x in items) != 1):
                    continue
                sensor = entity_id('sensor', ':' + item.code + ':remaining_percent')
                action = 'filter_reminder' if item.local_filter_reset else 'reset'
                if item.sensor_reminder:
                    action = 'sensors_reminder'
                button = entity_id('button', f':station:{action}:' + item.code)
                if sensor and button:
                    resets[sensor] = button
        result['resets'] = resets
        return result

    @property
    def extra_state_attributes(self):
        v = self.live.values()
        if self.live.profile.product_id in ROOM_TRIAL_PRODUCT_IDS and self.live.base_is_fresh():
            profile = self.live.profile.cleaning(self.live.capability_flags)
            v = dict(v)
            for key, setting in (('fan_level', 'fan'), ('mop_humidity', 'humidity')):
                code = self.live.base.get(key + '_code')
                v[key] = dict(profile[setting]).get(code, v.get(key))
        return {'robot_activity':v.get('activity'), 'battery_percentage':v.get('battery_percentage'),
                'suction_level':v.get('fan_level'), 'mop_humidity':v.get('mop_humidity'),
                'suction_code':self.live.base.get('fan_level_code') if self.live.base_is_fresh() else None,
                'mopping_humidity_code':self.live.base.get('mop_humidity_code') if self.live.base_is_fresh() else None,
                'last_known_cleaning_fields':v.get('last_known_cleaning_fields', []),
                'last_known_room':v.get('last_known_room', False),
                'cleaning_area':v.get('cleaning_area'), 'cleaning_elapsed':v.get('cleaning_elapsed'),
                'cleaning_progress':v.get('cleaning_progress'), 'station_activity':v.get('station_activity'),
                'drying_progress':v.get('drying_progress'), 'drying_remaining':v.get('drying_remaining'),
                'charging_status':v.get('charging_status'), 'drying_total':v.get('drying_total'), 'drying_elapsed':v.get('drying_elapsed'),
                'station_contact':v.get('station_contact'), 'clean_water_tank':v.get('clean_water_tank'), 'dirty_water_tank':v.get('dirty_water_tank'),
                'station_bag_status':v.get('station_bag_status'),
                'dust_box_state':v.get('dust_box_state'),
                'reported_error_codes':v.get('reported_error_codes'),
                'mqtt_connection':v.get('mqtt_connection'), 'data_freshness':v.get('data_freshness'), 'clean_start_block_reason':self.live.clean_start_block_reason(), 'maps_enabled':self.live.maps_enabled,
                'station_controls_enabled':self.live.station_controls_enabled,
                'preferences_enabled':self.live.preferences_enabled,
                'freo_z_ultra_trial_enabled': self.live.z_ultra_trial_enabled,
                'freo_z_ultra_areas_enabled': self.live.z_ultra_areas_enabled,
                'freo_x_plus_trial_enabled': self.live.x_plus_trial_enabled,
                'freo_x_plus_start_block': self.live.clean_start_block_reason(x_plus_trial=True) if self.live.x_plus_trial_enabled else None,
                'freo_x_ultra_rooms_enabled': self.live.x_ultra_rooms_enabled,
                'freo_z_ultra_trial_modes': list(Z_ULTRA_PRESETS) if self.live.z_ultra_trial_enabled else [],
                'care_parts': getattr(self._coordinator.client, 'care_parts', []) if self.live.profile.product_id == FREO_Z_ULTRA_PRODUCT_ID else [],
                'freo_z_custom_plans_supported': self.live.plans is not None and self.live.profile.product_id == FREO_Z_ULTRA_PRODUCT_ID,
                'freo_z_custom_rooms_supported': self.live.z_ultra_trial_enabled and self.live.profile.product_id == FREO_Z_ULTRA_PRODUCT_ID,
                'freo_z_ultra_room_settings': self.live.z_ultra_trial_enabled,
                'freo_z_ultra_start_block': self.live.clean_start_block_reason(z_ultra_trial=True) if self.live.z_ultra_trial_enabled else None,
                'settings_enabled':self.live.settings_enabled, 'settings_entities':self._settings_entities(),
                'card_buttons':self._card_buttons(),
                'active_job':self.live.active_job_info(), 'current_job_room':self.live.current_job_room(),
                'can_pause_cleaning':self.live.base_is_fresh() and self.live.supports_command('pause') and command_allowed('pause',self.live.base)[0],
                'can_resume_cleaning':self.live.base_is_fresh() and self.live.supports_command('resume') and command_allowed('resume',self.live.base)[0],
                'stop_and_dock_supported':self.live.supports_command('dock') and 'dock' in self.live.enabled_commands,
                'can_stop_cleaning':self.live.base_is_fresh() and self.live.supports_command('stop') and command_allowed('stop',self.live.base)[0],
                'can_clear_paused_job':self.live.base_is_fresh() and self.live.supports_command('stop') and paused_at_dock(self.live.base),
                'individual_room_preferences_enabled':self.live.maps_enabled and self.live.controls_enabled and self.live.profile.has_tanks() and self.live.profile.cleaning(self.live.capability_flags)['individual_rooms'],
                'integration_version':VERSION,
                'local_plans_enabled':self.live.plans is not None,
                'local_plans':self.live.plans.attributes() if self.live.plans else [],
                'local_plans_error':self.live.plans.error if self.live.plans else None,
                'capabilities':dict(self.live.capability_flags),
                'model_profile':self.live.profile.info(self.live.capability_flags),
                'capability_status':self.live.capability_info()['status'],
                'start_behavior':'Resume paused or start eligible rooms' if self.live.maps_enabled and self.live.profile.cleaning()['configured_cleaning'] else 'Resume paused cleaning only',
                'rooms':self.live.map_snapshot['rooms'] if self.live.map_snapshot else {},
                'map_id':self.live.map_snapshot['map_id'] if self.live.map_snapshot else None,
                'excluded_room_ids':self.live.map_snapshot['blocked'] if self.live.map_snapshot else []}

    @property
    def fan_speed(self):
        value = self.live.values().get('fan_level')
        return value if self.live.preferences_enabled and self.live.profile.cleaning()['configured_cleaning'] and value in PREFERENCE_OPTIONS['set_fan_level'] else None

    async def async_set_fan_speed(self, fan_speed, **kwargs):
        await self.live.async_control('set_fan_level', fan_speed)

    async def async_start(self):
        await self.live.async_start_or_resume()

    async def async_pause(self):
        await self.live.async_control('pause')

    async def async_stop(self, **kwargs):
        await self.live.async_control('stop')

    async def async_return_to_base(self, **kwargs):
        await self.live.async_control('dock')

    async def async_locate(self, **kwargs):
        await self.live.async_control('locate')

    async def async_get_segments(self):
        if Segment is None or not self.live.maps_enabled:
            return []
        m=await self.live.async_fetch_map()
        return [Segment(id=f"{m['map_id']}:{rid}",name=name) for rid,name in m['rooms'].items() if rid not in m['blocked']]

    async def async_clean_segments(self,segment_ids,**kwargs):
        return await self._async_clean_mapped(segment_ids, 'Vacuum')

    async def _async_clean_mapped(self, segment_ids, mode):
        try:
            if not isinstance(segment_ids, list) or any(not isinstance(x, str) for x in segment_ids):
                raise ValueError('Invalid segments')
            ids=[tuple(int(n) for n in x.split(':')) for x in segment_ids]
            if not ids or any(len(x)!=2 or x[0]!=ids[0][0] for x in ids):
                raise ValueError('Invalid map IDs')
            rooms=[x[1] for x in ids]
        except (ValueError, TypeError):
            raise ServiceValidationError('Invalid Narwal room IDs.') from None
        if self.live.area_rooms_enabled:
            # A generic Assist request never opts into wet cleaning.
            saved = {s.id: s.name for s in (getattr(self, 'last_seen_segments', None) or [])}
            names = {r: saved[f'{m}:{r}'] for m, r in ids if f'{m}:{r}' in saved}
            return await self.live.async_start_clean(
                rooms, mode, expected_map_id=ids[0][0], area_rooms=True, mapped_names=names,
            )
        await self.live.async_start_clean(rooms,expected_map_id=ids[0][0])

    async def async_send_command(self,command,params=None,**kwargs):
        if command == 'clear_paused_job':
            if params not in (None, {}):
                raise ServiceValidationError('No parameters expected.')
            return await self.live.async_control('stop', clear_paused=True)
        if not self.live.maps_enabled and command not in ('resume_cleaning', 'stop_and_dock'):
            raise ServiceValidationError('Enable map controls to use this command.')
        if command == 'mop_area':
            if (not self.live.area_rooms_enabled or not isinstance(params, dict)
                    or set(params) != {'area_id'} or not isinstance(params['area_id'], str) or not params['area_id']):
                raise ServiceValidationError('Enable area control and supply one mapped area ID.')
            options = self.registry_entry.options if self.registry_entry else {}
            mapping = options.get('vacuum', {}).get('area_mapping', {})
            segments = mapping.get(params['area_id']) if isinstance(mapping, dict) else None
            if not segments:
                raise ServiceValidationError('Map this area to vacuum segments before mopping.')
            return await self._async_clean_mapped(segments, 'Mop')
        if command == 'freo_z_custom_rooms':
            if (not isinstance(params, dict) or set(params) != {'map_id','rooms','settings','experimental_confirmed'}
                    or params['experimental_confirmed'] is not True or not isinstance(params['settings'], dict)):
                raise ServiceValidationError('Confirm individual room settings first.')
            return await self.live.async_start_clean(
                params['rooms'], 'Custom', expected_map_id=params['map_id'], z_ultra_trial=True,
                custom_settings=params['settings'],
            )
        if command == OPTION_X_PLUS_TRIAL:
            if (not isinstance(params, dict) or set(params) != {'map_id', 'room_id', 'experimental_confirmed'}
                    or params['experimental_confirmed'] is not True):
                raise ServiceValidationError('Confirm the supervised single-room vacuum trial.')
            return await self.live.async_start_clean(
                [params['room_id']], 'Vacuum', expected_map_id=params['map_id'], x_plus_trial=True)
        if command == OPTION_Z_ULTRA_TRIAL:
            if isinstance(params, dict) and 'rooms' in params:
                required = {'map_id', 'rooms', 'mode', 'passes', 'experimental_confirmed'}
                if params.get('mode') != 'Mop':
                    required.add('fan')
                if params.get('mode') != 'Vacuum':
                    required.add('humidity')
                if set(params) != required or params['experimental_confirmed'] is not True:
                    raise ServiceValidationError('Check room settings and confirm the dashboard room trial.')
                return await self.live.async_start_clean(
                    params['rooms'], params['mode'], params.get('fan', 2), params.get('humidity', 2),
                    params['passes'], expected_map_id=params['map_id'], z_ultra_trial=True,
                )
            if (isinstance(params, dict) and set(params) == {'map_id', 'room_id', 'mode', 'experimental_confirmed'}
                    and params['experimental_confirmed'] is True and isinstance(params['mode'], str)
                    and params['mode'] in Z_ULTRA_PRESETS):
                return await self.live.async_start_clean(
                    [params['room_id']], params['mode'], *Z_ULTRA_PRESETS[params['mode']],
                    expected_map_id=params['map_id'], z_ultra_trial=True,
                )
            if (not isinstance(params, dict)
                    or set(params) != {'map_id', 'room_id', 'fan', 'humidity', 'experimental_confirmed'}
                    or type(params['fan']) is not int or type(params['humidity']) is not int
                    or (params['fan'], params['humidity']) not in Z_ULTRA_PAIRS
                    or params['experimental_confirmed'] is not True):
                raise ServiceValidationError('Supply map_id, room_id, a supported mode or fan/humidity pair, and experimental_confirmed: true.')
            return await self.live.async_start_clean(
                [params['room_id']], 'Vacuum then mop', params['fan'], params['humidity'],
                expected_map_id=params['map_id'], z_ultra_trial=True,
            )
        if command == 'refresh_cleaning_history':
            if params not in (None, {}): raise ServiceValidationError('No parameters expected.')
            if not self.live.native_history: raise ServiceValidationError('Enable cleaning history first.')
            if not self.live.native_history.request_refresh():
                raise ServiceValidationError('History was requested recently; try again after 60 seconds.')
            return
        if command == 'run_plan_by_name':
            if not self.live.plans or not isinstance(params,dict) or set(params)!={'name'} or not isinstance(params['name'],str):
                raise ServiceValidationError('Supply the exact saved plan name.')
            matches=[p for p in self.live.plans.plans.values() if p['name']==params['name']]
            if len(matches)!=1:raise ServiceValidationError('Plan name missing or ambiguous; use its ID instead.')
            return await self.live.plans.command('run_plan',{'id':matches[0]['id']})
        if command == 'stop_and_dock':
            if params not in (None, {}): raise ServiceValidationError('No parameters expected.')
            return await self.live.async_control('stop', return_to_dock=True)
        if command == 'resume_cleaning':
            if params not in (None, {}): raise ServiceValidationError('No parameters expected.')
            return await self.live.async_control('resume')
        if command == 'refresh_saved_maps':
            if params not in (None, {}): raise ServiceValidationError('No parameters expected.')
            return await self.live.async_fetch_saved_maps()
        if command in ('save_plan','delete_plan','enable_plan','run_plan'):
            if self.live.plans is None:
                raise ServiceValidationError('Enable local cleaning plans first.')
            return await self.live.plans.command(command,params)
        if command == 'clean_zone':
            if not isinstance(params,dict) or set(params)-{'zone','grid','map_id','mode','fan','humidity','passes','experimental_confirmed'} or params.get('experimental_confirmed') is not True:
                raise ServiceValidationError('Explicit experimental zone confirmation required.')
            mid=params.get('map_id'); zone=params.get('zone'); grid=params.get('grid')
            if type(mid) is not int or mid<=0  or not isinstance(grid,list) or len(grid)!=5 or any(type(x) is not int for x in grid):
                raise ServiceValidationError('Invalid zone or current map geometry.')
            try: zone_rectangles(zone)
            except ValueError as err: raise ServiceValidationError(str(err)) from err
            return await self.live.async_start_clean(mode=params.get('mode'),fan=params.get('fan'),humidity=params.get('humidity'),passes=params.get('passes',1),expected_map_id=mid,zone=zone,expected_grid=grid)
        if command != 'clean_rooms' or not isinstance(params,dict):
            raise ServiceValidationError('Use clean_rooms with a params dictionary containing room IDs.')
        if self.live.area_rooms_enabled:
            if (set(params) - {'fan', 'humidity'} != {'rooms', 'map_id', 'mode'}
                    or params['mode'] not in X_ULTRA_ROOM_MODES
                    or ('fan' in params and (params['mode'] == 'Mop' or type(params['fan']) is not int))
                    or ('humidity' in params and (params['mode'] == 'Vacuum' or type(params['humidity']) is not int))):
                raise ServiceValidationError('Supply rooms, map_id and an explicit room cleaning mode.')
            return await self.live.async_start_clean(
                params['rooms'], params['mode'], params.get('fan', 2), params.get('humidity', 2),
                expected_map_id=params['map_id'], area_rooms=True,
            )
        rooms=params.get('rooms')
        if not isinstance(rooms,list) or not rooms:
            raise ServiceValidationError('Explicit nonempty room list required.')
        if set(params)-{'rooms','map_id','mode','fan','humidity','passes','room_preferences','precision','smart_clean'}:
            raise ServiceValidationError('Unsupported cleaning parameter.')
        mid=params.get('map_id')
        if type(mid) is not int or mid<=0:
            raise ServiceValidationError('Supply the current map_id from the vacuum attributes.')
        await self.live.async_start_clean(rooms,params.get('mode'),params.get('fan'),params.get('humidity'),params.get('passes',1),expected_map_id=mid,room_preferences=params.get('room_preferences'),precision=params.get('precision'),smart_clean=params.get('smart_clean'))
