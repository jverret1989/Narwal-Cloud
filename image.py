"""Private static map image, refreshed explicitly."""
from homeassistant.components.image import ImageEntity
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN

async def async_setup_entry(hass, entry, async_add_entities):
    c=entry.runtime_data
    if c.live and c.live.maps_enabled:
        async_add_entities([NarwalMapImage(hass,c)])

class NarwalMapImage(ImageEntity):
    _attr_has_entity_name=True
    _attr_name='Floor map'
    _attr_content_type='image/png'
    _attr_should_poll=False
    _unrecorded_attributes=frozenset({'vector_map','display_overlay','saved_maps','map_name'})
    def __init__(self,hass,c):
        super().__init__(hass)
        self.live=c.live
        ident=f'{c.client.region}:{c.device_id}'
        self._attr_unique_id=f'{ident}:map:image'
        self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,ident)})
    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.live.add_map_listener(self.async_write_ha_state))
    @property
    def image_last_updated(self):return self.live.map_updated
    @property
    def available(self):return self.live.map_png is not None
    @property
    def extra_state_attributes(self):
        m=self.live.map_snapshot
        return {'map_id':m['map_id'],'rooms':m['rooms'],'excluded_room_ids':m['blocked'],
                **{k:m.get(k) for k in ('room_centers','image_width','image_height','robot_position','dock_position','active_room_id','vector_map')},
                'map_name':m.get('map_name'),'saved_maps':self.live.saved_maps,'saved_maps_loaded':self.live.saved_maps_loaded,'saved_maps_error':self.live.saved_maps_error,'display_overlay':self.live.display_overlay(),'cached_map':self.live.map_cached,'map_error':self.live.map_error,'auto_refresh':self.live.map_auto} if m else None
    async def async_image(self):return self.live.map_png
