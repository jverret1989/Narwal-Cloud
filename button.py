"""Opt-in physical station commands; never send automatically."""
from homeassistant.components.button import ButtonEntity
from homeassistant.helpers import entity_platform, entity_registry
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN
from .local_plans import ID_RE
from homeassistant.const import EntityCategory

SPECS = (
    ('wash_mop', 'Wash mop', 'mdi:waves'),
    ('dry_mop', 'Dry mop', 'mdi:weather-windy'),
    ('wash_and_dry_mop', 'Wash and dry mop', 'mdi:water-sync'),
    ('empty_dustbin', 'Empty dustbin', 'mdi:delete-outline'),
)

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    if coordinator.live:
        async_add_entities([FilterCaptureButton(coordinator, phase) for phase in ("before", "after", "cloud", "check")])
        async_add_entities([ObserveResetButton(coordinator)])
    if coordinator.live and coordinator.live.plans:
        plans = coordinator.live.plans
        # Capture the platform during setup, not from the vacuum service's
        # task context. Await actual additions instead of assuming a scheduled
        # callback has registered the entity.
        platform = entity_platform.async_get_current_platform()
        registry = entity_registry.async_get(hass)
        active = True
        prefix = f'{coordinator.client.region}:{coordinator.device_id}:plan:'

        async def discover_plans():
            if not active or plans.stopping or plans.error:
                return True  # Never purge registry entries on a failed storage load/write.
            # Remove only generated plan buttons owned by this config entry and
            # robot, including disabled or orphaned entries from older releases.
            # Registry removal also unloads the live entity via HA's registry event.
            removed = set()
            for registered in (entity_registry.async_entries_for_config_entry(registry, entry.entry_id)
                               if plans.storage_confirmed else []):
                uid = registered.unique_id
                if (registered.domain == 'button' and registered.platform == DOMAIN
                        and uid.startswith(prefix) and ID_RE.fullmatch(uid[len(prefix):])
                        and uid[len(prefix):] not in plans.plans):
                    registry.async_remove(registered.entity_id)
                    removed.add(uid[len(prefix):])
            # Handle any remaining live-only buttons (e.g. a partial addition).
            # A registered entity is already being removed by HA's registry event;
            # don't invoke removal twice. Only remove live-only entities if they
            # did not have a registry entry at the beginning of reconciliation.
            existing = {entity.pid: entity for entity in platform.entities.values()
                        if isinstance(entity, PlanButton)}
            for pid, entity in existing.items():
                if plans.storage_confirmed and pid not in plans.plans and pid not in removed:
                    await entity.async_remove(force_remove=True)
            new = []
            for pid, plan in plans.plans.items():
                if pid in existing:
                    existing[pid]._attr_name = 'Run ' + plan['name']
                    existing[pid].async_write_ha_state()
                    continue
                button = PlanButton(coordinator, pid, plan['name'])
                eid = registry.async_get_entity_id('button', DOMAIN, button.unique_id)
                registered = registry.async_get(eid) if eid else None
                if registered is not None and registered.disabled_by is not None:
                    continue  # respect user-disabled entities
                new.append(button)
            if new:
                await platform.async_add_entities(new)
            # HA can log an addition error without raising. Confirm platform
            # membership and retry missing entities rather than marking known.
            added = {entity.pid for entity in platform.entities.values()
                     if isinstance(entity, PlanButton)}
            return all(button.pid in added or (
                (eid := registry.async_get_entity_id('button', DOMAIN, button.unique_id))
                and (registered := registry.async_get(eid)) is not None
                and registered.disabled_by is not None
            ) for button in new)

        @callback
        def unload():
            nonlocal active
            active = False
            plans.plan_listeners.discard(discover_plans)

        plans.plan_listeners.add(discover_plans)
        entry.async_on_unload(unload)
        await plans.sync_buttons()
    if coordinator.live and coordinator.live.station_controls_enabled:
        registry = entity_registry.async_get(hass)
        prefix = f'{coordinator.client.region}:{coordinator.device_id}:station:'
        station_known = set()
        def discover_station():
            new = []
            for spec in SPECS:
                command = spec[0]
                if command in station_known:
                    continue
                if not (registry.async_get_entity_id('button', DOMAIN, prefix + command)
                        or coordinator.live.profile.station_action(command, coordinator.live.capability_flags) == 'indicated'):
                    continue
                station_known.add(command)
                new.append(StationButton(coordinator, *spec))
            if new:
                async_add_entities(new)
        discover_station()
        entry.async_on_unload(coordinator.live.add_listener(discover_station))
    if coordinator.live and coordinator.live.settings_enabled:
        async_add_entities([RefreshSettingsButton(coordinator)])
    if coordinator.live and coordinator.live.maps_enabled:
        async_add_entities([MapRefreshButton(coordinator)])
    if coordinator.live and coordinator.live.resets_enabled:
        from .advanced_protocol import reset_item
        from .cleaning_profile import FLOW2_PRODUCT_ID
        if coordinator.product_id == FLOW2_PRODUCT_ID:
            async_add_entities([WashRibsTrialButton(coordinator)])
        known=set()
        def discover():
            data=list((coordinator.data or {}).values())
            new=[]
            for item in data:
                if item.local_reminder and item.code not in known:
                    known.add(item.code)
                    new.append(LocalReminderButton(coordinator, item))
                    if item.sensor_reminder:
                        new.append(LocalReminderButton(coordinator, item, restore=True))
                    continue
                enum=reset_item(item)
                if enum is not None and item.code not in known and sum(reset_item(x)==enum for x in data)==1:
                    known.add(item.code)
                    new.append(ResetButton(coordinator,item,enum))
            if new: async_add_entities(new)
        discover()
        entry.async_on_unload(coordinator.async_add_listener(discover))

class StationButton(ButtonEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, coordinator, command, name, icon):
        self.live = coordinator.live
        self.command = command
        identifier = f'{coordinator.client.region}:{coordinator.device_id}'
        self._attr_unique_id = f'{identifier}:station:{command}'
        self._attr_name = name
        self._attr_icon = icon
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN,identifier)})

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.live.add_listener(self.async_write_ha_state))

    @property
    def available(self):
        topic = self.live.enabled_commands.get(self.command)
        return bool(self.live.ready and topic and self.live.supports_command(self.command) and topic + '/response' in self.live.control_subscriptions)

    async def async_press(self):
        await self.live.async_control(self.command)

class ObserveResetButton(StationButton):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator):
        super().__init__(coordinator, 'observe_reset', 'Observe next reset for 5 minutes', 'mdi:timer-outline')

    @property
    def available(self):
        return self.live.ready and self.live.reset_observation["status"] not in ("Subscribing", "Listening")

    async def async_press(self):
        self.live.start_reset_watch()


class FilterCaptureButton(StationButton):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, phase):
        name = {
            "cloud": "Refresh cloud consumables",
            "check": "Check maintenance reminders",
        }.get(phase, f"Capture filter {phase} app reset")
        super().__init__(coordinator, 'filter_probe_' + phase, name, 'mdi:clipboard-search-outline')
        self.phase = phase

    @property
    def available(self):
        report = self.live.coordinator.filter_probe
        if self.phase in ("cloud", "check"):
            return True
        if self.phase == "after":
            return "before" in report
        return "before" not in report or report.get("changes", {}).get("filter_decreased", False)

    async def async_press(self):
        await self.live.async_capture_filter(self.phase)


class MapRefreshButton(StationButton):
    def __init__(self,c):
        super().__init__(c,'refresh_map','Refresh floor map','mdi:map-refresh')
    @property
    def available(self):
        from .advanced_protocol import MAP_TOPIC
        return self.live.ready and MAP_TOPIC+'/response' in self.live.control_subscriptions
    async def async_press(self):
        await self.live.async_fetch_map()

class LocalReminderButton(StationButton):
    def __init__(self, coordinator, item, restore=False):
        self.restore = restore
        self.sensors = item.sensor_reminder
        action = 'filter_reminder'
        label = 'Reset '+item.name+' reminder in Home Assistant'
        if self.sensors:
            action = 'sensors_cloud' if restore else 'sensors_reminder'
            label = 'Use Narwal cloud Sensors counter' if restore else 'Set local Sensors reminder to 100%'
        super().__init__(coordinator, action+':'+item.code, label, 'mdi:restore')
        self.coordinator = coordinator
        self.item_code = item.code

    @property
    def available(self):
        item = self.coordinator.maintenance_item(self.item_code)
        if not (self.live.resets_enabled and self.coordinator.last_update_success
                and item and item.local_reminder and item.sensor_reminder == self.sensors):
            return False
        if self.restore:
            return self.item_code in self.coordinator.filter_offsets
        return item.used > 0

    async def async_press(self):
        if self.restore:
            await self.coordinator.async_use_cloud_sensors(self.item_code)
        else:
            await self.coordinator.async_reset_reminder(self.item_code)

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.coordinator.async_add_listener(self.async_write_ha_state))


class WashRibsTrialButton(StationButton):
    """Keep the unverified write out of the normal maintenance card."""

    _attr_entity_registry_enabled_default = False
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator):
        super().__init__(coordinator, "wash_ribs_trial",
                         "Experimental reset wash ribs (maintenance ID 4)", "mdi:alert-outline")

    @property
    def available(self):
        return self.live.ready and "wash_ribs_trial" not in self.live.coordinator.filter_probe

    async def async_press(self):
        await self.live.async_wash_ribs_trial()


class ResetButton(StationButton):
    def __init__(self,c,item,enum):
        super().__init__(c,'reset:'+item.code,'Reset '+item.name+' counter','mdi:restore')
        self.coordinator=c
        self.item_code=item.code
        self.enum=enum
    @property
    def available(self):
        from .advanced_protocol import RESET_TOPIC,reset_item
        item=(self.coordinator.data or {}).get(self.item_code)
        return bool(self.live.ready and RESET_TOPIC+'/response' in self.live.control_subscriptions and item and reset_item(item)==self.enum and item.used>0)
    async def async_press(self):
        await self.live.async_reset(self.item_code,self.enum)
    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.coordinator.async_add_listener(self.async_write_ha_state))


class RefreshSettingsButton(StationButton):
    def __init__(self,c): super().__init__(c,'refresh_settings','Refresh robot settings','mdi:refresh')
    @property
    def available(self):
        from .settings_protocol import GET_CONFIG
        return self.live.ready and GET_CONFIG+'/response' in self.live.control_subscriptions
    async def async_press(self): await self.live.async_refresh_settings()


class PlanButton(StationButton):
    """Stable plan ID, never automatically runs or embeds plan data in YAML."""
    def __init__(self, coordinator, pid, name):
        super().__init__(coordinator, 'plan:' + pid, 'Run ' + name, 'mdi:play-circle-outline')
        self.pid = pid
        self._attr_unique_id = f'{coordinator.client.region}:{coordinator.device_id}:plan:{pid}'

    @property
    def available(self):
        plans = self.live.plans
        plan = plans.plans.get(self.pid) if plans else None
        snapshot = self.live.map_snapshot
        return bool(plan and not plans.stopping and not plans.error and snapshot
                    and snapshot['map_id'] == plan['map_id'] == self.live.base.get('map_id')
                    and ((not self.live.map_cached and (snapshot.get('vector_map') or {}).get('zone_grid')==plan['zone_grid']) if plan.get('zone') is not None else set(plan['rooms']) <= ({int(r) for r in snapshot['rooms']} - {int(r) for r in snapshot['blocked']}))
                    and self.live.base_is_fresh() and not self.live.clean_start_block_reason())

    async def async_press(self):
        await self.live.plans.command('run_plan', {'id':self.pid})
