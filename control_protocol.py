"""Allowlisted control topics and conservative state guards.

Protocol reference: nadavbau/narwal-integration (MIT, Nadav Baumer).
Flow 2 physical command compatibility has not yet been verified.
"""
from .cleaning_profile import FLOW2_PRODUCT_ID
from .live_protocol import fields, unframe, task_code, pb_int, station_activity, base_values

from homeassistant.exceptions import ServiceValidationError


class CleanStartDeferred(ServiceValidationError):
    """Fresh preflight blocked a start; no physical start request was sent."""


VACUUM_COMMANDS = {'locate':'common/yell', 'pause':'task/pause', 'resume':'task/resume',
            'stop':'task/force_end', 'dock':'supply/recall'}
STATION_COMMANDS = {'wash_mop':'supply/wash_mop', 'dry_mop':'supply/dry_mop',
                    'wash_and_dry_mop':'supply/wash_and_dry_mop', 'empty_dustbin':'supply/dust_gathering'}
PREFERENCE_COMMANDS = {'set_fan_level': 'clean/set_fan_level',
                       'set_mop_humidity': 'clean/set_mop_humidity'}
PREFERENCE_OPTIONS = {
    'set_fan_level': {'Quiet': 1, 'Normal': 2, 'Strong': 3, 'Deep': 4, 'Max': 5},
    'set_mop_humidity': {'Dry': 1, 'Normal': 2, 'Wet': 3},
}
PREFERENCE_FIELDS = {'set_fan_level': 'fan_level_code',
                     'set_mop_humidity': 'mop_humidity_code'}
COMMANDS = {**VACUUM_COMMANDS, **STATION_COMMANDS, **PREFERENCE_COMMANDS}
CLEANING = frozenset({2,3,4,5,6,17})


def decode_command_result(payload):
    f = fields(unframe(payload))
    return {'result_code': next((v for w,v in f.get(1,[]) if w == 0), None),
            'unified_error_code': next((v for w,v in f.get(2,[]) if w == 0), None)}


def command_payload(command, value=None):
    """Encode only allowlisted settings; no free-form MQTT payloads."""
    if command in PREFERENCE_COMMANDS:
        options = PREFERENCE_OPTIONS[command]
        if not isinstance(value, str) or value not in options:
            raise ValueError('Unsupported Narwal cleaning preference.')
        # Field 1 is the enum; field 3 = SET_VALUE (3), not relative up/down.
        return pb_int(1, options[value]) + pb_int(3, 3)
    if command not in COMMANDS or value is not None:
        raise ValueError('Unsupported Narwal command or value.')
    return b''


def command_allowed(command, base):
    task = task_code(base,1)
    paused = task_code(base,2) == 1
    station = base.get('station_contact_code')
    if command not in COMMANDS:
        return False, 'Unsupported Narwal command.'
    if command in PREFERENCE_COMMANDS:
        if task not in CLEANING or paused or station != 1:
            return False, 'Cleaning preferences require an active, unpaused, undocked cleaning task.'
        if command == 'set_fan_level' and task == 3:
            return False, 'Suction cannot be adjusted during a mop-only task.'
        if command == 'set_mop_humidity' and task == 2:
            return False, 'Mop humidity cannot be adjusted during a vacuum-only task.'
        if base.get(PREFERENCE_FIELDS[command]) not in PREFERENCE_OPTIONS[command].values():
            return False, 'The robot has not reported a recognized value for this preference.'
        return True, ''
    if command in STATION_COMMANDS:
        if task != 1 or paused or station not in (2,3):
            return False, 'Station actions require a confirmed idle, docked robot.'
        # Fail closed if the parallel-task report contains a non-idle or unknown task.
        if base.get('parallel_task_unknown') or any(t != 1 for t in base.get('parallel_tasks', [])):
            return False, 'Another or unknown parallel task is reported. No station action sent.'
        if command in ('wash_mop','wash_and_dry_mop') and (base.get('clean_water_tank_code') != 1 or base.get('dirty_water_tank_code') != 1):
            return False, 'Both water tanks must report normal before washing.'
        # Station bag code 2 is reported even with a bag fitted on the tested Flow 2.
        # Do not infer physical presence from this unvalidated field. User must check bag.
        if command == 'empty_dustbin' and base.get('station_bag_code') in (3,4):
            return False, 'Station bag reports replacement or abnormal status. Check the bag first.'
        return True, ''
    # Never interrupt wash/dry, mapping, upgrading, unknown, or other special tasks.
    if task not in CLEANING | {1}:
        return False, 'Robot is not idle or cleaning (it may be drying, washing, or busy). No command sent.'
    if command == 'locate':
        return True, ''
    if command == 'resume':
        return (True, '') if task in CLEANING and paused else (False, 'Start only resumes a paused cleaning task in this release. Start new cleaning in the Narwal app.')
    if command == 'pause':
        return (True, '') if task in CLEANING and not paused else (False, 'No running cleaning task to pause.')
    if command == 'stop':
        return (True, '') if task in CLEANING else (False, 'No cleaning task to stop.')
    if command == 'dock':
        return (True, '') if station == 1 else (False, 'Robot is docked or station contact is unknown; no dock command sent.')
    return False, 'Unsupported command.'


def activity_name(base):
    task = task_code(base,1)
    station = base.get('station_contact_code')
    if task in CLEANING:
        return 'paused' if task_code(base,2) == 1 else 'cleaning'
    if task in (8,10) or (task == 14 and task_code(base,12) in (1,2)):
        return 'returning'
    if task == 1 or task in (14,19,20):
        if station in (2,3):
            return 'docked'
        if task == 1 and station == 1:
            return 'idle'
    return None


def paused_at_dock(base):
    return (task_code(base, 1) in CLEANING and task_code(base, 2) == 1
            and base.get('station_contact_code') in (2, 3))


PAUSED_DOCK_MESSAGE = (
    'A paused cleaning job is blocking new starts while docked. '
    'Resume it or choose Clear paused job to end it, then wait for Idle.'
)


def clean_start_block(base, allow_mop_drying=True, *, product_id=None):
    """Allow only idle or explicitly reported mop drying for a new clean.

    Other commands keep their original idle-only guard. A drying start sends
    the normal clean command; the robot decides whether to interrupt drying.
    """
    task = task_code(base, 1)
    if paused_at_dock(base):
        return PAUSED_DOCK_MESSAGE
    primary_drying = task == 14 and task_code(base, 12) == 4
    if not allow_mop_drying and (primary_drying or 4 in base.get('parallel_wash_statuses', [])):
        return 'Wait for mop drying to finish. This start cannot interrupt the dock cycle.'
    if task_code(base, 2) == 1 or not (task == 1 or (allow_mop_drying and primary_drying)):
        activity = station_activity(base) or base_values(base).get('activity') or 'unknown activity'
        if activity == 'No primary station task':
            activity = base_values(base).get('activity') or 'unknown activity'
        if not allow_mop_drying:
            return f'Robot is busy ({activity}). Wait for any disinfection or drying cycle to finish and the robot to be idle and docked.'
        return f'Robot is busy ({activity}). Wait until it is idle and docked.'
    if base.get('station_contact_code') not in (2, 3):
        return 'The robot must be docked before starting.'
    parallel = base.get('parallel_tasks', [])
    washes = base.get('parallel_wash_statuses', [])
    # Issue #9: the Flow 2 can keep a paused task 19 throughout mop drying.
    # Never allow an active 19, a paused wash, or an ambiguous task list.
    if (product_id == FLOW2_PRODUCT_ID and allow_mop_drying and primary_drying
            and not base.get('parallel_task_unknown') and base.get('parallel_task_paused')
            and base.get('paused_parallel_tasks') == [19]
            and parallel in ([14, 19], [19, 14]) and washes == [4]):
        return None
    if (base.get('parallel_task_unknown') or base.get('parallel_task_paused')
            or any(t not in ((1, 14) if allow_mop_drying else (1,)) for t in parallel)
            or len(washes) != parallel.count(14) or any(w != 4 for w in washes)):
        return 'Another or unknown task is active. Wait for all tasks, including drying or disinfection, to finish.'
    return None
