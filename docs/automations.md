# Home Assistant automation examples

[← Project overview](../README.md)

Replace every example entity, map ID, room ID and entry/plan ID with your own values. Examples use Home Assistant action syntax and should be tested in Developer tools before unattended use. Enable the corresponding optional capabilities first. Do not automatically retry a physical command with an unknown result.

## Consumable reminder

Use the actual remaining-percent sensor for the part. This triggers when the value crosses below 15%, not every time it is polled.

```yaml
alias: Narwal filter replacement reminder
triggers:
  - trigger: numeric_state
    entity_id: sensor.your_filter_remaining_percent
    below: 15
actions:
  - action: persistent_notification.create
    data:
      title: Narwal maintenance
      message: Check the dust bin filter and replace it if needed.
mode: single
```

## Run a saved plan

A generated plan button can be pressed from HA, or use the stable plan ID from the vacuum entity's `local_plans` attribute. Test manually and keep equivalent native app schedules disabled.

```yaml
action: vacuum.send_command
target:
  entity_id: vacuum.your_narwal_cloud_vacuum
data:
  command: run_plan
  params:
    id: YOUR_PLAN_ID
```

Alternatively, use `run_plan_by_name` with `params: {name: "Kitchen nightly"}` when the name is exact and unique. Stable IDs are preferable if plans may be renamed.

## Clean specific rooms

Read actual current `map_id` and `rooms` in Developer tools → States. The room IDs are ordered; no guessed IDs or inactive maps. Example values below are placeholders.

```yaml
action: vacuum.send_command
target:
  entity_id: vacuum.your_narwal_cloud_vacuum
data:
  command: clean_rooms
  params:
    map_id: 123
    rooms: [4, 5]
    mode: Vacuum
    fan: 3
    passes: 1
```

Supported modes are capability-dependent. Suction accepts numeric codes 1–5 (Flow 2 card offers 1–4; code 4 is Max, and 5 is legacy). Humidity is 1–3. Cycles (`passes`) are 1 or 2, or 3 for experimental vacuum-and-mop room cleaning. Optional `precision: 1` (Standard) or `precision: 2` (Intensive) is supported for vacuum-and-mop room cleaning; omit to preserve default behavior. For individual settings, specify precision in each room preference rather than at the top level. For advanced individual settings or zones, use a manually verified saved plan rather than constructing raw geometry in an automation. If supported by the HA version, native vacuum area/segment mapping is another option; review mapping after room changes.

## Notify when a native history record reports an error

Enable cleaning history. The integration publishes `narwal_maintenance_event` with a config `entry_id` and an `event_type`. Replace the entry ID (inspect a sanitized event in Developer tools → Events). Native history polling is not instant; new records are reported after the first successful baseline sync, not replayed at startup.

```yaml
alias: Narwal cloud record error
triggers:
  - trigger: event
    event_type: narwal_maintenance_event
    event_data:
      entry_id: YOUR_ENTRY_ID
      event_type: cleaning_record_error
actions:
  - action: persistent_notification.create
    data:
      title: Narwal cleaning record reported an error
      message: "Record error code {{ trigger.event.data.error_code }}"
mode: single
```

## More automation signals

| Event subtype | Meaning |
| --- | --- |
| `cleaning_recorded` | New native history record returned by cloud |
| `cleaning_record_error` | New record explicitly reports positive error code |
| `room_pass_ended` | Newly observed native paired pass end |
| `room_pass_sequence_ended` | Last configured pass end observed in supported timeline |
| `plan_result` | Plan dispatch result (acknowledged, skipped, failed or unconfirmed, etc.) |
| `plan_execution_result` | Best-effort tracking of acknowledged execution, observed task end, matching record, mismatch or tracking loss |

For room-specific events, filter by actual map ID and room ID. Initial timelines establish a baseline rather than replaying earlier passes. Disconnects, missing data or fast jobs can prevent a pass event. Cloud history record matching is best-effort and currently requires uniquely matching room plans. None of these events proves cleaning success. Do not use them as safety-critical signals or blindly re-run unconfirmed jobs.

The read-only `refresh_cleaning_history` command requests a sync through the existing worker when history is enabled and is rate-limited to one request per minute. Cached battery/tank readings may persist briefly, but live activity and charging can become unavailable during reconnect. Handle unknown/unavailable states explicitly in automations.
