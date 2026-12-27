"""Read-only evidence for a single replacement command. Never retry a write."""
from datetime import datetime, timezone

from .advanced_protocol import reset_item


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def snapshot(items):
    return {code: {"used_seconds": item.used, "total_seconds": item.total}
            for code, item in items.items()}


def assess(before, current, target, enum):
    """Require a complete, comparable inventory and an isolated return to zero."""
    missing = sorted(before.keys() - current.keys())
    added = sorted(current.keys() - before.keys())
    common = before.keys() & current.keys()
    changed = sorted(code for code in common if (
        before[code].total != current[code].total or
        before[code].name != current[code].name or
        (code != target and before[code].used != current[code].used)
    ))
    item = current.get(target)
    if changed:
        result = "unexpected_change"
    elif item is not None and (reset_item(item) != enum or
                               sum(reset_item(x) == enum for x in current.values()) != 1):
        result = "target_mismatch"
    elif missing or added:
        result = "inventory_changed"
    elif item.used == 0 and before[target].used > 0:
        result = "zero"
    elif item.used < before[target].used:
        result = "partial_decrease"
    else:
        result = "not_reset"
    return {"result": result, "target_used_seconds": item.used if item else None,
            "changed_codes": changed, "missing_codes": missing, "added_codes": added,
            "changed_readings": snapshot({code: current[code] for code in changed})}


def outcome(checks):
    """A later clean reading cannot erase evidence of another counter changing."""
    if any(c["result"] in ("unexpected_change", "target_mismatch") for c in checks):
        return "Unexpected changes"
    if checks and checks[-1]["result"] == "zero":
        return "Cloud reset verified"
    return "Unconfirmed"
