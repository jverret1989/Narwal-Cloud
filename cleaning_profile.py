"""Model-specific cleaning command coverage. Exact product IDs only.

Reported feature flags are evidence, not proof of compatible numeric enums.
The current encoder supports the Flow 2 wire layout; other models require
verified mappings before configured cleaning starts are enabled.
"""
from copy import deepcopy

FLOW2_PRODUCT_ID = 'iSuVlI1If2'
FLOW2_MODES = ('Vacuum and mop', 'Vacuum then mop', 'Vacuum', 'Mop')
FREO_X_PLUS_PRODUCT_ID = '3rIGshGNAj'
STREAM_PRODUCT_IDS = frozenset({FLOW2_PRODUCT_ID, FREO_X_PLUS_PRODUCT_ID})
FREO_X_ULTRA_PRODUCT_ID = 'EHf6cRNRGT'
X_ULTRA_ROOM_MODES = ('Vacuum', 'Mop', 'Vacuum and mop', 'Vacuum then mop')
FREO_Z_ULTRA_PRODUCT_ID = 'hEA7OEshlx'
# Models allowed to use the opt-in dashboard room trial. The Freo X Ultra
# entry is experimental: it reuses the community-tested Freo Z Ultra presets.
ROOM_TRIAL_PRODUCT_IDS = frozenset({FREO_Z_ULTRA_PRODUCT_ID, FREO_X_ULTRA_PRODUCT_ID})
# Preserve the original single-room YAML contract from v0.28.14.
Z_ULTRA_PAIRS = frozenset({(3, 1), (4, 2), (1, 3)})
# Community-tested one-pass presets. Unused settings are omitted by start_payload.
Z_ULTRA_PRESETS = {
    'Vacuum then mop': (3, 1),
    'Vacuum': (2, 2),
    'Mop': (2, 1),
    'Vacuum and mop': (3, 1),
}


def z_ultra_settings_allowed(mode, fan, humidity, passes):
    # Three cycles would switch to the Flow 2 custom task encoder.
    return (isinstance(mode, str) and mode in Z_ULTRA_PRESETS
            and type(fan) is int and 1 <= fan <= 4
            and type(humidity) is int and 1 <= humidity <= 3
            and type(passes) is int and passes in (1, 2))

PROFILES = {
    FLOW2_PRODUCT_ID: {
        'name': 'Flow 2', 'status': 'development-tested',
        'configured_cleaning': True,
        'modes': list(FLOW2_MODES),
        'fan': [[1, 'Noise Reduction'], [2, 'Standard'], [3, 'Turbo'], [4, 'Max']],
        'humidity': [[1, 'Slightly dry'], [2, 'Standard'], [3, 'High']],
        'passes': [[1, '1×'], [2, '2×'], [3, '3×']],
        'precision': [[1, 'Standard'], [2, 'Intensive']],
        'individual_rooms': True, 'zone': True, 'zone_modes': list(FLOW2_MODES), 'smart_clean': True,
        'legacy_fan_codes': [5],
        'experimental': ['precision', 'three_cycles', 'zone', 'smart_clean'],
    },
}
UNKNOWN = {'name': 'Unrecognized model', 'status': 'unverified',
           'configured_cleaning': False, 'modes': [], 'fan': [], 'humidity': [],
           'passes': [], 'precision': [], 'individual_rooms': False,
           'zone': False, 'smart_clean': False, 'legacy_fan_codes': [], 'experimental': []}


PROFILES[FREO_Z_ULTRA_PRODUCT_ID] = {
    **UNKNOWN, 'name': 'Freo Z Ultra', 'status': 'community-tested room cleaning',
    'room_plans': True, 'modes': list(Z_ULTRA_PRESETS),
    'fan': [[1, 'Noise Reduction'], [2, 'Standard'], [3, 'Turbo'], [4, 'Max']],
    'humidity': [[1, 'Slightly dry'], [2, 'Standard'], [3, 'High']],
    'passes': [[1, '1×'], [2, '2×']],
    'custom_rooms': {
        'modes': ['Vacuum', 'Mop'], 'max_rooms': 16,
        'passes': [[1, '1×'], [2, '2×'], [3, '3×']],
        'coverage': [[1, 'Standard'], [2, 'Intensive']],
    },
    'community_tested': ['room_cleaning', 'area_cleaning', 'custom_rooms', 'scheduled_cleaning',
                         'mop_area', 'freo_mind'],
    'freo_mind_modes': list(X_ULTRA_ROOM_MODES),
    'freo_mind_plans': True,
    'experimental': ['freo_mind_plans'],
}


def cleaning_profile(product_id, flags=None):
    result = deepcopy(PROFILES.get(str(product_id), UNKNOWN))
    if product_id == FREO_X_PLUS_PRODUCT_ID:
        result.update(name='Freo X Plus', status='experimental single-room vacuum',
                      modes=['Vacuum'], passes=[[1, '1×']], experimental=['freo_x_plus_vacuum_trial'])
    # PR #5 confirms single-room Vacuum and Vacuum and mop on X Ultra.
    if product_id == FREO_X_ULTRA_PRODUCT_ID:
        result.update(name='Freo X Ultra', status='community-tested room cleaning',
                      room_plans=True, modes=list(X_ULTRA_ROOM_MODES),
                      fan=[[1, 'Noise Reduction'], [2, 'Standard'], [3, 'Turbo'], [4, 'Max']],
                      humidity=[[1, 'Slightly dry'], [2, 'Standard'], [3, 'High']],
                      passes=[[1, '1×'], [2, '2×']],
                      experimental=['freo_z_ultra_room_trial'])
    if (flags or {}).get('multi_zone_clean') is False:
        result['zone'] = False
        result['zone_modes'] = []
    return result


def validate_cleaning(profile, mode, fan, humidity, passes, room_preferences=None,
                      precision=None, smart_clean=None, zone=None):
    """Validate before sending, or saving/enabling a configured cleaning plan.

    Legacy code 5 remains accepted on Flow 2 for existing automations/plans;
    this is not a migration or an endorsement of its meaning.
    Structural validation remains in the existing protocol encoders.
    """
    if not profile['configured_cleaning']:
        raise ValueError('Configured cleaning is not verified for this robot model')
    if mode not in profile['modes']:
        raise ValueError('Cleaning mode unavailable for this robot model')
    if zone is not None and (not profile['zone'] or mode not in profile.get('zone_modes', ())):
        raise ValueError('Zone cleaning unavailable for this robot model')
    if zone is not None and (passes not in (1, 2) or any(
            value is not None for value in (room_preferences, precision, smart_clean))):
        raise ValueError('Zones require shared settings and one or two passes')
    if room_preferences is not None and not profile['individual_rooms']:
        raise ValueError('Individual room preferences unavailable for this robot model')
    if smart_clean is not None and not profile['smart_clean']:
        raise ValueError('AI Smart Cleaning unavailable for this robot model')
    def allowed(key, value, *, legacy=False):
        codes = [v for v, _ in profile[key]]
        if legacy: codes += profile['legacy_fan_codes']
        if type(value) is not int or value not in codes:
            raise ValueError(f'{key} value unavailable for this robot model')
    def check(f, h, p, pr):
        if mode != 'Mop': allowed('fan', f, legacy=True)
        if mode != 'Vacuum': allowed('humidity', h)
        allowed('passes', p)
        if pr is not None: allowed('precision', pr)
    check(fan, humidity, passes, precision)
    if room_preferences is not None:
        for pref in room_preferences.values():
            check(pref['fan'], pref['humidity'], pref['passes'], pref.get('precision'))


def validate_plan_profile(profile, plan):
    if plan.get('custom_settings') is not None:
        if not profile.get('custom_rooms') or plan.get('allow_mop_drying'):
            raise ValueError('Individual Freo Z Ultra plans require an idle dock and compatible model')
        return
    if profile.get('room_plans'):
        if plan.get('allow_mop_drying'):
            raise ValueError('Freo room plans must wait for drying to finish')
        profile = {**profile, 'configured_cleaning': True}
    validate_cleaning(profile, plan['mode'], plan['fan'], plan['humidity'], plan['passes'],
                      plan.get('room_preferences'), plan.get('precision'), plan.get('smart_clean'), plan.get('zone'))
