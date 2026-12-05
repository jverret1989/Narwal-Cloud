"""Best-effort icons for maintenance components; numeric codes are model-dependent."""
import re

def part_icon(code, name):
    text = re.sub(r'[^a-z0-9]+', ' ', f'{name} {code}'.lower())
    for pattern, icon in (
        (r'dust\s*(bag|sack)|station bag', 'mdi:delete-outline'),
        (r'filter', 'mdi:air-filter'),
        (r'scraper|squeegee', 'mdi:format-paint'),
        (r'brush cover|roller cover', 'mdi:rectangle-outline'),
        (r'side brush', 'mdi:fan'),
        (r'brush|roller', 'mdi:brush'),
        (r'detergent|cleaning solution', 'mdi:bottle-tonic-outline'),
        (r'crawler|mop|pad', 'mdi:layers-outline'),
        (r'sensor|lidar|radar', 'mdi:radar'),
        (r'caster|wheel', 'mdi:wheel'),
    ):
        if re.search(pattern,text):
            return icon
    return 'mdi:tools'
