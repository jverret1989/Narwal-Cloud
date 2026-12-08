"""Bounded local observed-session maps. Never infer coverage or success."""
import json
from copy import deepcopy
from .display_map import project

MAX_MAPS = 3
MAX_BYTES = 260_000


def capture_map(snapshot, grid, points, recovered):
    if not snapshot or not grid or not points or not snapshot.get('vector_map'):
        return None
    v = snapshot['vector_map']
    # Require the exact same source grid for the trajectory and map.
    zone_grid = v.get('zone_grid')
    if not isinstance(zone_grid, list) or len(zone_grid) != 5:
        return None
    left, bottom, width, height, _ = zone_grid
    if tuple(grid) != (width, height, left, bottom):
        return None
    if not recovered:
        return None  # only retain native trail correlated with full map
    trail = [project(p, grid, v) for p in points[-12000:]]
    if sum(p is not None for p in trail) < 2:
        return None
    vector = {k: deepcopy(v[k]) for k in ('version','view_box','rooms','unassigned','obstacles') if k in v}
    data = {'map_id':snapshot['map_id'], 'map_name':snapshot.get('map_name'),
            'rooms':dict(snapshot['rooms']), 'room_centers':deepcopy(snapshot.get('room_centers', {})),
            'vector_map':vector, 'display_overlay':{'trail':trail,'trajectory_source':'native'},
            'excluded_room_ids':list(snapshot['blocked'])}
    while len(json.dumps(data, separators=(',', ':')).encode()) > MAX_BYTES:
        if len(trail) <= 512:
            return None
        trail = trail[len(trail)//4:]
        data['display_overlay']['trail'] = trail
        data['truncated'] = True
    if sum(p is not None for p in trail) < 2:
        return None
    return data


def prune_maps(records, enabled):
    keep = MAX_MAPS if enabled else 0
    for r in reversed(records):
        if 'map_archive' not in r:
            continue
        if keep and isinstance(r['map_archive'],dict):
            keep -= 1
        else:
            r.pop('map_archive',None)
