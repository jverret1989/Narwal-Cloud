"""Opt-in physical station commands; never send automatically."""
from homeassistant.components.button import ButtonEntity
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN

SPECS = (
    ('wash_mop', 'Wash mop', 'mdi:waves'),
    ('dry_mop', 'Dry mop', 'mdi:weather-windy'),
    ('wash_and_dry_mop', 'Wash and dry mop', 'mdi:water-sync'),
    ('empty_dustbin', 'Empty dustbin', 'mdi:delete-outline'),
)

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    if coordinator.live and coordinator.live.station_controls_enabled:
        async_add_entities([StationButton(coordinator, *spec) for spec in SPECS])
    if coordinator.live and coordinator.live.settings_enabled:
        async_add_entities([RefreshSettingsButton(coordinator)])
    if coordinator.live and coordinator.live.maps_enabled:
        async_add_entities([MapRefreshButton(coordinator)])
    if coordinator.live and coordinator.live.resets_enabled:
        from .advanced_protocol import reset_item
        known=set()
        def discover():
            data=list((coordinator.data or {}).values())
            new=[]
            for item in data:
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

class MapRefreshButton(StationButton):
    def __init__(self,c):
        super().__init__(c,'refresh_map','Refresh floor map','mdi:map-refresh')
    @property
    def available(self):
        from .advanced_protocol import MAP_TOPIC
        return self.live.ready and MAP_TOPIC+'/response' in self.live.control_subscriptions
    async def async_press(self):
        await self.live.async_fetch_map()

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
