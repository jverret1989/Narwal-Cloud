"""Conservative, per-device compatibility evidence. No model-name guessing.
Absence is unknown, not unsupported; only directly matching feature flags deny.
Observed capabilities are monotonic for this runtime, not availability guarantees.
"""
from .live_protocol import task_code, bag_drying
from .cleaning_profile import cleaning_profile

OPTIONAL_SENSORS = {
    'clean_water_tank': 'clean_water_tank_code',
    'dirty_water_tank': 'dirty_water_tank_code',
    'fan_level': 'fan_level_code',
    'mop_humidity': 'mop_humidity_code',
    'dust_box_state': 'dust_box_state_code',
    'station_bag_code': 'station_bag_code',
    'detergent': 'detergent_code',
    'heavy_detergent': 'heavy_detergent_code',
    'heavy_detergent_remaining': 'heavy_detergent_percent',
}
DRYING_SENSORS = frozenset({'drying_elapsed','drying_total','drying_remaining','drying_progress'})

class ModelProfile:
    def __init__(self, product_id):
        self.product_id = str(product_id)
        self.reported = set()
        self.tank_codes_observed = set()
        self.bag_code_observed = False
        self.drying_observed = False
        self.washing_observed = False
        self.emptying_observed = False

    def observe(self, base):
        self.reported.update(k for k in OPTIONAL_SENSORS.values() if base.get(k) is not None)
        self.tank_codes_observed.update(k for k, allowed in (("clean_water_tank_code", (1,2,3,4)), ("dirty_water_tank_code", (1,2,3))) if base.get(k) in allowed)
        self.bag_code_observed |= base.get("station_bag_code") in (1,2,3,4)
        task = task_code(base, 1)
        wash = task_code(base, 12) if task == 14 else None
        parallel = base.get('parallel_wash_statuses', [])
        self.drying_observed |= wash == 4 or 4 in parallel
        self.washing_observed |= wash == 3 or 3 in parallel
        self.emptying_observed |= not bag_drying(base) and (task == 19 or 19 in base.get('parallel_tasks', []))

    def has_tanks(self):
        return {'clean_water_tank_code','dirty_water_tank_code'} <= self.tank_codes_observed

    def drying(self, flags):
        return self.drying_observed or flags.get('single_dry_mop') is True or flags.get('dry_mop_auto_resume') is True

    def sensor_observed(self, key, flags):
        if key in OPTIONAL_SENSORS:
            return OPTIONAL_SENSORS[key] in self.reported
        if key in DRYING_SENSORS:
            return self.drying(flags)
        return True

    def station_action(self, command, flags):
        """Evidence to OFFER an experimental action, not proof it will work."""
        if command == 'dry_mop':
            if flags.get('single_dry_mop') is False:
                return 'unsupported'
            return 'indicated' if self.drying(flags) else 'unknown'
        if command == 'wash_mop':
            return 'indicated' if self.has_tanks() or self.washing_observed else 'unknown'
        if command == 'wash_and_dry_mop':
            return 'indicated' if (self.has_tanks() or self.washing_observed) and self.drying(flags) else 'unknown'
        if command == 'empty_dustbin':
            return 'indicated' if self.bag_code_observed or self.emptying_observed else 'unknown'
        return 'unknown'

    def modes(self):
        # Mopping room commands already require both tank codes on fresh status.
        return ['Vacuum and mop','Vacuum then mop','Vacuum','Mop'] if self.has_tanks() else ['Vacuum']

    def cleaning(self, flags=None):
        return cleaning_profile(self.product_id, flags)

    def info(self, flags):
        return {'product_id': self.product_id, 'observed_status_fields': sorted(self.reported),
                'mop_tank_telemetry': 'observed' if self.has_tanks() else 'unknown',
                'mop_drying_telemetry': 'indicated' if self.drying(flags) else 'unknown',
                'station_actions': {k:self.station_action(k, flags) for k in ('wash_mop','dry_mop','wash_and_dry_mop','empty_dustbin')},
                'room_cleaning_modes': [m for m in self.modes() if m in self.cleaning(flags)['modes']],
                'cleaning_preferences': self.cleaning(flags)}
