"""Allowlisted control topics and conservative state guards.

Protocol reference: nadavbau/narwal-integration (MIT, Nadav Baumer).
Flow 2 physical command compatibility has not yet been verified.
"""
from .live_protocol import fields, unframe, task_code

VACUUM_COMMANDS = {'locate':'common/yell', 'pause':'task/pause', 'resume':'task/resume',
            'stop':'task/force_end', 'dock':'supply/recall'}
STATION_COMMANDS = {'wash_mop':'supply/wash_mop', 'dry_mop':'supply/dry_mop',
                    'wash_and_dry_mop':'supply/wash_and_dry_mop', 'empty_dustbin':'supply/dust_gathering'}
COMMANDS = {**VACUUM_COMMANDS, **STATION_COMMANDS}
CLEANING = frozenset({2,3,4,5,6,17})


def decode_command_result(payload):
    f = fields(unframe(payload))
    return {'result_code': next((v for w,v in f.get(1,[]) if w == 0), None),
            'unified_error_code': next((v for w,v in f.get(2,[]) if w == 0), None)}


def command_allowed(command, base):
    task = task_code(base,1)
    paused = task_code(base,2) == 1
    station = base.get('station_contact_code')
    if command not in COMMANDS:
        return False, 'Unsupported Narwal command.'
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
