"""Read-only feature-list decoder. Narwal schema reference: nadavbau/narwal-integration (MIT).
Missing fields are unknown, never inferred false. No raw payloads retained.
"""
from .live_protocol import fields, unframe

FEATURE_TOPIC = 'common/get_feature_list'
# Known boolean fields in GetFeatureList_Response. Enum/int fields are excluded.
FEATURE_FIELDS = {
    1:'multi_map', 2:'map_rotation', 3:'carpet_settings', 4:'furniture',
    5:'corner_clean', 6:'pet_mode', 7:'overlap_adjust', 8:'station_clean_mode',
    9:'room_forbidden', 10:'operate_language', 11:'upload_configuration',
    12:'carpet_region_modify', 13:'rotate_room_texture', 14:'publish_upgrade_status',
    15:'firmware_version', 16:'multi_layer_map', 17:'custom_voice',
    18:'floor_texture_tatami_and_marble', 19:'customize_smart_clean_param',
    20:'maintain_floor', 21:'quiet_dust_gathering', 22:'parallel_task',
    23:'scheduled_maintain_floor_task', 24:'avoid_mode_config', 25:'heavy_dirty_clean',
    26:'build_new_map_and_clean', 27:'recall_on_map_without_station',
    28:'speech_argot', 29:'app_update_map', 30:'floor_plan_edit', 31:'multi_zone_clean',
    32:'automatic_poweroff_when_discharging', 33:'valley_charging', 34:'dry_mop_auto_resume',
    35:'heavy_dirty_clean_by_frequency', 36:'robot_water_tank_pump_control',
    37:'base_board_clean', 38:'single_dry_mop', 39:'seg_room_cross_obstacles',
    40:'seg_room_cross_door', 41:'video_cruise_task', 42:'ai_voice_sound_effect',
    43:'massive_deep_clean', 44:'temp_humidity_detection_for_dry_dust_bag',
    45:'scheduled_task_execute_once', 46:'object_explore', 47:'stop_clean_task',
    48:'custom_clean_order_configure', 50:'multimap_custom_clean_order_configure',
    51:'ai_voice_sound_effect_for_waiting', 52:'flexible_mop', 53:'battery_health_info',
    54:'video_streaming', 55:'clean_task_massive_dirty_clean', 56:'pet_icon_type_setting',
    57:'dust_sensor', 58:'chinese_wake_word', 59:'pet_heat_area', 60:'telecontrol_heartbeat',
    61:'pet_furniture_heat_area_expansion', 62:'agora_video_streaming', 63:'video_streaming_has_ldc',
    64:'pump_troubleshooting', 65:'hot_water_wash', 66:'wash_mop_by_robot_status',
    68:'map_configuration', 69:'cloud_consumables', 70:'robot_water_tank',
    71:'edit_not_current_map', 72:'map_distinct_configuration', 73:'robot_water_tank_auto_fill',
    74:'clean_with_building_map', 75:'carpet_clean_priority_config', 76:'carpet_deep_clean',
    77:'direct_dev_option_key_mapping_interface', 78:'configurable_cycle_schedule_task',
    79:'track_mop', 80:'dry_station_bag', 83:'speech', 84:'user_set_threshold',
    85:'navo_intelligence_agent', 86:'material_color_modify', 87:'iss_map_update',
    88:'tease_pet', 89:'multi_replenish', 90:'multi_map_20', 91:'search_pet',
    92:'no_station_map_room_clean_param', 93:'new_obs_recognition', 94:'all_things_recognition',
}

def decode_features(payload):
    data = fields(unframe(payload))
    flags = {}
    for number, name in FEATURE_FIELDS.items():
        values = [v for wire,v in data.get(number,[]) if wire == 0]
        if values and values[-1] in (0,1):
            flags[name] = bool(values[-1])
    if not flags:
        raise ValueError('No recognizable feature flags')
    return {'flags':flags, 'response_fields':sorted(data)}

def capability_state(flags, last_success):
    return 'Discovered' if last_success else 'Not yet discovered'

def command_supported(command, flags):
    # Only a directly matching flag is used. Missing fields are not denials.
    # Do not treat multi_map=False as lack of a single map, or station_clean_mode
    # as lack of a station. Feature flags do not establish command compatibility.
    return not (command == 'dry_mop' and flags.get('single_dry_mop') is False)
