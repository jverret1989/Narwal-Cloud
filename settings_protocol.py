"""Allowlisted config/get and config/set codec (Narwal schema: nadavbau/narwal-integration, MIT).
Missing fields are unknown; never synthesize protobuf defaults for unknown models.
"""
from .live_protocol import fields, unframe, pb_int

GET_CONFIG = 'config/get'
SET_CONFIG = 'config/set'
# key: (read field, write field, label, group, icon, options or bool/int)
SPECS = {
    'voice_volume': (1,1,'Voice volume','Robot','mdi:volume-high',int),
    'auto_add_detergent': (6,7,'Automatically add detergent','Dock','mdi:bottle-tonic-outline',bool),
    'clean_carpet': (8,9,'Clean carpets','Carpet','mdi:rug',bool),
    'boost_crossing': (10,11,'Boost threshold crossing','Robot','mdi:arrow-up-bold',bool),
    'smart_clean_detection': (11,12,'Smart dirt detection','Robot','mdi:creation',bool),
    'dry_mop_strength': (12,13,'Mop drying intensity','Dock','mdi:weather-windy',{1:'Quiet',2:'Strong',3:'Smart'}),
    'mop_wash_frequency': (13,14,'Mop washing frequency','Dock','mdi:waves',{1:'Efficient',2:'Normal',3:'Deep'}),
    'carpet_clean_option': (15,15,'Carpet cleaning mode','Carpet','mdi:rug',{1:'Across',2:'Pressure',3:'Ignore',4:'Avoid'}),
    'smart_clean_setting': (19,19,'Smart cleaning intensity','Robot','mdi:robot-vacuum',{1:'Quick',2:'Normal',3:'Deep'}),
    'smart_deep_clean': (23,23,'Smart deep cleaning','Robot','mdi:creation',bool),
    'moisture_proof_pad_protection': (26,26,'Moisture protection','Dock','mdi:water-off',bool),
    'dust_gathering': (27,27,'Automatic dust collection','Dock','mdi:delete-outline',bool),
    'smart_dust_gathering': (28,28,'Smart dust collection','Dock','mdi:delete-clock',bool),
    'dry_robot_bag': (31,31,'Dust bag drying','Dock','mdi:weather-windy',bool),
    'hot_water_wash': (32,32,'Hot water mop wash','Dock','mdi:water-thermometer',bool),
    'massive_dirty_deep_clean': (33,33,'Heavy dirt deep cleaning','Robot','mdi:creation',bool),
    'dust_sensor_dirty_detection': (43,43,'Dust sensor dirt detection','Robot','mdi:radar',bool),
    'corner_clean_mode': (41,41,'Corner cleaning mode','Robot','mdi:angle-right',{1:'Flexible mop',2:'Rotate robot',3:'Disabled'}),
    'carpet_priority': (46,45,'Carpet cleaning priority','Carpet','mdi:rug',{1:'Default',2:'Carpet first'}),
    'carpet_deep_clean': (47,46,'Carpet deep cleaning','Carpet','mdi:rug',{1:'Disabled',2:'Enabled'}),
    'station_light': (51,49,'Station lighting','Dock','mdi:lightbulb-outline',{1:'Off',2:'On'}),
}
# Only gates with a direct documented correspondence. Missing flag != false.
FEATURE_GATES = {'hot_water_wash':'hot_water_wash','carpet_clean_option':'carpet_settings','carpet_priority':'carpet_clean_priority_config','carpet_deep_clean':'carpet_deep_clean','corner_clean_mode':'corner_clean'}

def scalar(f,n):
    v=[v for w,v in f.get(n,[]) if w==0]
    return v[-1] if len(v)==1 else None

def decode_config(payload):
    f=fields(unframe(payload))
    if scalar(f,1)!=1:
        raise ValueError('Configuration request rejected')
    nested=[v for w,v in f.get(2,[]) if w==2]
    if len(nested)!=1: raise ValueError('Missing configuration')
    config=fields(nested[0]); values={}
    for key,(read,_,_,_,_,kind) in SPECS.items():
        value=scalar(config,read)
        if kind is bool and value in (0,1): values[key]=bool(value)
        elif kind is int and value is not None and 0<=value<=100: values[key]=value
        elif isinstance(kind,dict) and value in kind: values[key]=kind[value]
    # No raw location/time fields or opaque payloads retained.
    return {'values':values,'fields':sorted(config)}

def encode_setting(key,value):
    if key not in SPECS: raise ValueError('Unknown setting')
    _,write,_,_,_,kind=SPECS[key]
    if kind is bool and type(value) is bool: code=int(value)
    elif kind is int and type(value) is int and 0<=value<=100: code=value
    elif isinstance(kind,dict) and isinstance(value,str) and value in kind.values(): code=next(k for k,v in kind.items() if v==value)
    else: raise ValueError('Invalid setting value')
    return pb_int(write,code)
