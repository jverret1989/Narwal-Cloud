"""Pure status polling policy; never retries physical commands."""
from .live_protocol import task_code, station_activity


def polling_policy(base, failures=0):
    """Return mode and minimum interval, with a bounded missing-reply backoff."""
    task = task_code(base, 1)
    station = station_activity(base)
    if task in (2, 3, 4, 5, 6, 7, 8, 9, 10, 13, 16, 17) and task_code(base, 2) != 1:
        mode, interval = 'Active', 5
    elif station in ('Washing mop', 'Emptying dustbin'):
        mode, interval = 'Station activity', 15
    elif station in ('Drying mop', 'Drying station bag', 'Drying dust bag', 'Drying dock dust bag'):
        mode, interval = 'Drying', 30
    elif task == 1 and base.get('charging_status_code') == 4:
        mode, interval = 'Fully charged', 120
    elif task == 1 or task_code(base, 2) == 1:
        mode, interval = 'Idle or paused', 60
    else:
        mode, interval = 'Unknown activity', 60
    if failures:
        return 'Missing reply backoff', min(300, max(interval, 30) * 2 ** min(failures - 1, 4))
    return mode, interval


def poll_due(now, last_request, base_at, interval, pending, command_busy):
    return not pending and not command_busy and now-last_request >= interval and (not base_at or now-base_at >= interval)
