"""Read-only station filter evidence. Never derive a write command automatically."""
from .live_protocol import fields, unframe, varint

INFO_TOPIC = "consumable/get_consumable_info"


def reply_shape(payload):
    """Only record field numbers and wire types, never payload values."""
    shape = {"size": len(payload)}
    if len(payload) <= 8192:
        try:
            outer = fields(unframe(payload))
            shape["fields"] = sorted({f"{n}:{w}" for n, pairs in outer.items() for w, _ in pairs})[:32]
            for n, pairs in list(outer.items())[:8]:
                wire, data = pairs[0]
                if wire == 2:
                    try:
                        shape[f"nested_{n}"] = sorted(fields(data))[:32]
                    except ValueError:
                        pass
        except ValueError:
            pass
    return shape


def decode_attention(payload):
    """Decode the packed or unpacked lists in ConsumableInfoPayload.

    Reference: sjmotew/NarwalIntegration docs/PROTOCOL.md, Consumables and station wear.
    An unfamiliar reply must not look like two empty lists.
    """
    if len(payload) > 8192:
        raise ValueError("Oversized consumable response")
    outer = fields(unframe(payload))
    if set(outer) != {1} or len(outer[1]) != 1 or outer[1][0][0] != 2:
        raise ValueError("Unexpected consumable envelope")
    body = fields(outer[1][0][1])
    if body.keys() - {1, 2}:
        raise ValueError("Unexpected consumable fields")
    result = {}
    for number, key in ((1, "maintain"), (2, "replace")):
        ids = set()
        for wire, value in body.get(number, []):
            if wire == 0:
                ids.add(value)
            elif wire == 2:
                pos = 0
                while pos < len(value):
                    item, pos = varint(value, pos)
                    ids.add(item)
            else:
                raise ValueError("Unexpected consumable encoding")
        if len(ids) > 128 or any(i > 65535 for i in ids):
            raise ValueError("Invalid consumable IDs")
        result[key] = sorted(ids)
    return result


def snapshot(items, attention, timestamp):
    matches = [item for item in items.values() if item.local_filter_reset]
    if len(matches) != 1:
        raise ValueError("No unique station filter")
    target = matches[0]
    return {
        "captured_at": timestamp,
        "filter_code": target.code,
        "filter_used_seconds": target.used,
        "filter_total_seconds": target.total,
        "usage_seconds": {item.code: item.used for item in items.values()},
        **attention,
    }


def compare(before, after):
    if before["filter_code"] != after["filter_code"]:
        raise ValueError("Filter changed")
    result = {}
    for key in ("maintain", "replace"):
        if key not in after:
            continue  # No reply is not evidence that a reminder cleared.
        old, new = set(before[key]), set(after[key])
        result[key + "_removed"] = sorted(old - new)
        result[key + "_added"] = sorted(new - old)
    usage = after["usage_seconds"]
    result["decreased_counters"] = sorted(
        code for code, used in before["usage_seconds"].items()
        if code in usage and usage[code] < used
    )
    result["filter_decreased"] = before["filter_code"] in result["decreased_counters"]
    return result
