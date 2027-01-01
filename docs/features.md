# Feature reference

[← Project overview](../README.md)

This guide describes v0.28.30. The card picker shows an embedded, non-interactive sample screenshot before a vacuum is configured. It uses a fictional floor map and requires no network access. The Flow 2 profile supplies cleaning preferences; unknown models cannot start configured cleaning or edit/enable plans. Existing guarded basic controls and read-only capabilities remain available where supported. Experimental AI Smart Cleaning is available for custom vacuum-and-mop room tasks (individual preferences, explicit coverage precision or three cycles). It defaults Off, and sends explicit 0 or 1 at both task and room level. The mapping is not verified on Flow 2; ordinary uniform and zone tasks are unchanged. Supervise the first run. Do not treat this as a confirmed cross-model feature. Features are optional and capability-dependent; the Flow 2 is the development robot, not a guarantee of every function on every firmware. Test physical actions under supervision.

## Live telemetry and activity

Enable live MQTT status. Battery, charge state, station contact, robot and station activity, tank and bag status, reported suction/humidity, cleaning area/time/progress, drying timers and error codes are exposed when reported and recognized. Connection health and data freshness distinguish live readings from cached or unavailable readings. Missing/unknown fields are not interpreted as normal. The station bag code is not a reliable replacement indicator on the development Flow 2; use the timed consumable and physical inspection as well.

The card header displays battery, charging and current activity. Active or paused cleaning shows metrics; idle and docking hide them. Drying progress remains in the activity header. Some firmware omits timers, in which case progress is unavailable rather than fabricated.

### Troubleshooting live cleaning updates

During an active Flow 2 or Freo X Plus job at the station, **Last known** marks retained area, elapsed time, progress and room. The integration keeps the last reported values without advancing the clock or adding samples to cleaning history. Each metric sensor exposes a `last_known` attribute. The map prefers the native trail at the dock and hides stale live positions. The retained values are released individually as new readings arrive after departure. Task or floor changes, disconnects and restarts clear the retained readings. A job first detected at the station may have no previous readings to show.

On Flow 2 and Freo X Plus, after 15 seconds without a cleaning metric during an active clean, HA can request a 60-second stream of status updates. The request includes position updates only when automatic map refresh and the display map subscription are active. After a requested stream supplies metrics, the integration attempts renewal from 45 seconds until the 60-second window ends. It skips requests while paused or docked. Check `stream_last_check`, `robot_task_code` and `station_contact_code` to see why. Recovery waits while commands are in progress and backs off up to five minutes if metrics stay missing.

Check `stream_requests` and `stream_result` under **Connection health**. **Requested** means the MQTT client accepted the request for sending. **Metrics received** means at least one cleaning metric arrived afterward. Check the individual readings and position age to verify both feeds. **Send failed** indicates a local send problem. The `working_field_numbers` list helps diagnose unrecognized messages without sharing raw packets.

**Fresh** describes base status. If the robot moves but the path or metrics stop updating, open **Connection health** in Developer Tools → States. Compare two readings about 30 seconds apart during active cleaning.

- For missing metrics, check `working_status_messages`, `working_age_seconds` and `working_fields`. The fields for area, time and progress are `cleaned_area_m2`, `elapsed_seconds` and `working_progress_raw`. Each reading expires after 120 seconds.
- For a missing path, check that **Map layers → Cleaning trail** is enabled. Compare `display_map_subscribed`, `display_map_messages`, `live_position_age_seconds`, `native_trail_points`, `observed_trail_points` and `decode_errors`. A moving marker can come from position updates even if the native path is missing. Observed positions show movement only.

## Freo X Plus vacuum trial

[Issue #6](https://github.com/jverret1989/Narwal-Cloud/issues/6) reports two US robots with product ID `3rIGshGNAj`. This experimental trial uses the existing single-room vacuum command format. The robot's response to that command has not been verified.

1. In the integration options for one robot, enable live MQTT status, vacuum controls, map and room cleaning, and **Enable experimental Freo X Plus single-room vacuuming**. The trial is off by default.
2. Wait for the robot to be idle and docked. Check the current map, open **Clean**, select one unrestricted room and press **Vacuum one room**. Confirm only if you can supervise it. Stop the robot if the room or mode is wrong.
3. Check the Narwal app for one vacuum pass in the selected room. Compare the path and progress with Home Assistant. If updates stall, share the message counts, ages and stream result from **Connection health**.

The trial does not enable mopping, multi-room starts, plans or Assist. Ordinary Start still resumes a paused job. Live telemetry recovery runs independently of the trial. The tester’s basic status stayed fresh while both live feeds stalled for 354 seconds. When `charging_status_code` is missing, charging stays unavailable even if station contact is reported.

## Freo X Ultra room cleaning and Assist

This experimental option is specific to product ID `EHf6cRNRGT`. The [Narwal Robot Vacuum integration](https://github.com/nadavbau/narwal-integration#readme) reports testing on Freo X Ultra. Its [room request format](https://github.com/nadavbau/narwal-integration/blob/HEAD/custom_components/narwal/narwal_client/client.py#L723-L761) matches our existing encoder for ordinary room jobs. Assist requests still need hardware verification. The Freo Pro product ID and behavior are unconfirmed.

### Dashboard controls

After restarting Home Assistant and refreshing the dashboard, enable live MQTT, vacuum controls, map and room cleaning, and **experimental room cleaning on the dashboard**. This switch is independent of the area and Assist option. The existing dashboard command and attribute names retain the Freo Z Ultra prefix for compatibility.

Select one room in **Clean** and review the mode before confirming. The initial X Ultra selection is Vacuum. [@noanflaherty tested Vacuum and Vacuum and mop](https://github.com/jverret1989/Narwal-Cloud/pull/5) in a single room. Issue #3 also confirms a multi-room Vacuum and mop start via `clean_rooms`. Changed settings and two cycles still need testing. Supervise the run and stop if the room or mode is wrong. A busy dock can block starts, including during extended dust-bag drying.

**Freo X Ultra plans** are experimental. Enable local cleaning shortcuts and schedules separately and follow the [plan instructions](#shortcuts-and-schedules). Start with one vacuum-only room. Check room IDs before scheduling.

### Map rooms for voice requests

For either Ultra model, refresh the map. Duplicate labels now include a room ID. The integration reads the robot’s custom-name field when present. If an app name is missing, use **Room name overrides** in the integration options. For example, `{"1":{"2":"Hall bathroom","7":"Guest bathroom"}}` assigns names to rooms 2 and 7 on map 1. Replace the IDs with your own. These names are local. Check each ID on the map and remap areas after changes.

1. Enable live MQTT, vacuum controls, map and room cleaning, and **experimental Freo X Ultra area and Assist control** in the integration options. Check the vacuum entity for `freo_x_ultra_rooms_enabled: true`.
2. Open the **Cloud vacuum** entity settings and select [Map vacuum segments to areas](https://www.home-assistant.io/integrations/vacuum/). Associate each eligible room with its Home Assistant area. Map only this vacuum for the test. If this feature is missing, check your Home Assistant version and integration options.
3. With the robot idle and docked, try **Vacuum: Clean area** in Developer Tools on one mapped area. This can start the robot immediately. Supervise the run. If the room is wrong, stop and review the mapping. Remap after floor changes or room edits.
4. Expose the vacuum to Assist with a unique name such as **Rover**. Try **Clean the kitchen with Rover** using the actual area name. See [Home Assistant's vacuum sentences](https://www.home-assistant.io/voice_control/builtin_sentences/). Area requests use one vacuum-only pass. The ordinary Start action still only resumes a paused job.

### Explicit mopping by voice

For Freo X Ultra and Freo Z Ultra, enable area control and map the rooms first. A generic Clean area request vacuums once. Use a separate [sentence trigger](https://www.home-assistant.io/triggers/conversation/) for mopping.

1. In **Settings → Automations & scenes → Blueprints**, import or re-import [Narwal - Mop a mapped area](https://github.com/jverret1989/Narwal-Cloud/blob/v0.28.30/blueprints/narwal_mop_area.yaml). Updating HACS alone does not update an imported blueprint.
2. Choose the vacuum and mapped area in one enabled automation per mop-safe area. Give each a unique sentence such as “blue orchid routine”. Avoid device, floor and room names. **Test phrase only** defaults to on in v0.28.28. Check it explicitly after re-importing, since saved values can override the default. Save the automation.
3. In Assist, select the Home Assistant conversation agent and type the exact sentence. Expect “Mop phrase recognized. No cleaning started.” Check the automation trace. A reply about a missing floor or an unknown vacuum action suggests a built-in intent matched instead. If no trace appears, verify the automation is enabled, the agent and language are correct, and no other automation uses the phrase. Try a different unique phrase before enabling mopping.
4. Once the phrase works, turn testing off and save. The next match can start a Standard mop pass on **all** segments mapped to that area. Supervise the run. If it fails, check the trace for mapping, tank or dock errors. Remap renamed segments. Verify the robot’s state before retrying.

**Alternative using fixed IDs**

Use a [sentence trigger](https://www.home-assistant.io/triggers/conversation/) for a specific mode. This automation example uses numeric IDs directly. Replace the entity ID, map ID and room ID with the values from your vacuum's `map_id` and `rooms` attributes. Review the IDs after editing a map. Test only in a mop-safe room with both tanks normal.

```yaml
alias: Rover kitchen mop
triggers:
  - trigger: conversation
    command: "Rover mop the kitchen"
actions:
  - action: vacuum.send_command
    target:
      entity_id: vacuum.example_cloud_vacuum
    data:
      command: clean_rooms
      params:
        map_id: 7
        rooms: [8]
        mode: Mop
mode: single
```

The explicit action accepts **Vacuum**, **Mop**, **Vacuum and mop** or **Vacuum then mop**. It requests one pass. Under `params`, optionally add `fan` (1 Noise Reduction, 2 Standard, 3 Turbo, 4 Max) for vacuuming and `humidity` (1 Slightly dry, 2 Standard, 3 High) for mopping. Both default to 2. Omit irrelevant settings. For example, use `params: {map_id: 1, rooms: [2], mode: "Vacuum and mop", fan: 3, humidity: 3}` with your own IDs. The robot must be idle and docked. An empty list never requests whole-home cleaning. After an error or timeout, verify the robot's activity before retrying.

<a id="freo-z-ultra-single-room-trial"></a>

## Freo Z Ultra room cleaning

**Community-tested on one Freo Z Ultra.** The card and `model_profile.cleaning_preferences.community_tested` identify features confirmed by a tester. Results can vary by firmware and settings. The existing option keys and YAML confirmation field remain compatible.

| Feature | What the tester verified |
| --- | --- |
| [Individual settings](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8198505324) | Turbo vacuuming with three passes and Intensive coverage. A separate job vacuumed one room twice at Max and mopped the next once at Slightly dry. The tester [confirmed both rooms](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8200925713) were correct. |
| [Saved plans](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8198505324) | A plan retained the settings after reopening. Both manual and scheduled starts completed two Standard vacuum passes followed by one Intensive mop pass in the next room. |
| [Assist vacuuming](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8163373884) | English and Greek requests cleaned a mapped room with one Standard vacuum pass. The [mopping blueprint test](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8276666283) confirmed typed and spoken phrase recognition, followed by one live mop pass via Assist in the mapped kitchen. Both Narwal and Home Assistant history showed the run. |
| [Dock controls](https://github.com/jverret1989/Narwal-Cloud/issues/4) | Wash, dry and wash-and-dry worked. [Dustbin emptying](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8113097030) worked after reseating the station bag. |

<a id="freo-mind-manual-trial"></a>

### Manual Freo Mind (community-tested)

The [five-room app capture](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8215744958) reported task type 5 and smart mode enabled in each room. The [protocol schema](https://github.com/nadavbau/narwal-integration/blob/01fda8680f6af9fa6fd90542051b5750a78e7d2c/custom_components/narwal/narwal_client/schema.py) identifies room field 9 as `enableSmartMode`. A status capture cannot confirm that the robot accepts the same field on an integration start. In [v0.28.27 testing](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8256673035), @panste13 reported the Freo Mind badge after a manual single-room vacuum job and a four-room job using all four modes. The attached attributes show the requested room order but lack independent per-room smart flags.

In **Clean**, select a room, choose **Individual · 3× & coverage**, then **Freo Mind**. Choose Vacuum, Mop, Vacuum and mop, or Vacuum then mop. Start with one supervised Vacuum run. The request includes Standard fallback levels, one cycle and Standard coverage. Narwal may adjust them. Check the app and compare `active_job.reported_settings.in_room_order` with the selected modes. The card counts rooms explicitly reporting `smart: 1`. This does not establish how the robot adapted its cleaning. Fixed settings remain the default.

### Freo Mind plans and schedules (experimental)

On Freo Z Ultra, open **Plans**, create or edit a room plan and choose **Individual · 3× & coverage**. Select **Freo Mind** for each room where you want the robot to adjust settings and choose one of the four modes above. Other rooms can keep fixed Vacuum or Mop settings. Save with the schedule disabled, then use **Run** and check the room order and Freo Mind badge in the Narwal app. Enable the schedule after a successful supervised run. Home Assistant runs these plans locally.

### Freo Z Ultra maintenance

**Parts** shows remaining hours rounded up and station bag time in days. The care guide includes the Dust Bin Filter and Cleaning Tray, plus recognized untimed accessories when the cloud lists them. Guide entries have no countdown or reset.

On Freo Z Ultra, use the Narwal app after replacing the Zero-tangling floating brush. In [issue #4](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8256673035), the app and dashboard both stayed at 296 hours after a reset. The integration now disables main brush resets for this model. Use the app for the Silver Ion Mop and replaceable insert bin too. Eligible Side Brush and Base station disinfection dust bag entries can still offer experimental resets. Only reset a replaced part. Check **Consumable reset diagnostics** and the app before taking further action.

### Shared room controls

Product ID `hEA7OEshlx` is recognized automatically. In **Developer Tools → States**, check the `app_label` and `raw_code` attributes on **Suction level** and **Mop humidity**. The existing state names stay unchanged. [Three app-started Custom runs](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8113097030) on EU firmware v01.13.11.02 confirmed these combinations.

| Suction | fan | Mop humidity | humidity |
| --- | --- | --- | --- |
| Turbo | 3 | Slightly dry | 1 |
| Max | 4 | Standard | 2 |
| Noise Reduction | 1 | High | 3 |

[A follow-up test](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8118143296) confirmed Standard suction (2) and a Home Assistant start for Vacuum then mop with Turbo and Slightly dry. The vacuum entity now uses the app labels for this model. Automations comparing its old text attributes should use the numeric codes or update those labels.

**Dashboard room cleaning** (bundled card v0.23.20). Restart Home Assistant after updating, then refresh the dashboard. In the integration options enable live MQTT status, vacuum controls, map and room cleaning, and dashboard room cleaning. Check that the vacuum entity shows `freo_z_ultra_trial_enabled: true`. Use a card with the current floor map.

Wait for the robot to be idle and docked after any drying or disinfection. Check both tanks before mopping. In **Clean**, tap eligible rooms on the map or in the room list in the order you want to request. Tap again to deselect or use **Clear**. For **Shared** settings, select the mode first. Switching modes restores the defaults below. Choose suction for vacuuming, humidity for mopping and **1×** or **2×**. One set of preferences applies to all selected rooms. Review the room order and settings in the confirmation before starting. Supervise the run and stop if the room or mode is wrong.

[Community testing](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8125406794) confirmed the four defaults below for one room and one pass. [Additional hardware tests](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8147397966) confirmed two rooms in order on Standard suction, Max in one room, and two passes in one room on Standard, all in Vacuum mode. [Issue #4](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8163373884) also confirms Standard mop humidity (2) and manual and scheduled two-room Turbo vacuuming with two passes.

| Mode | Suction | Humidity | Hardware evidence for HA starts |
| --- | --- | --- | --- |
| Vacuum then mop | Turbo | Slightly dry | Confirmed by one tester |
| Vacuum | Standard | — | Confirmed by one tester |
| Mop | — | Slightly dry | Confirmed by one tester |
| Vacuum and mop | Turbo | Slightly dry | Confirmed by one tester |

### Shortcuts and schedules

Enable **local cleaning shortcuts and schedules** in the integration options. In **Plans**, create a plan, name it, select rooms in order and choose **Shared** or, for Freo Z Ultra, **Individual · 3× & coverage**. Save it without a schedule and run it manually first. To test scheduling, edit the plan, choose weekdays and a future local time, then explicitly enable the schedule. Home Assistant must be running. Supervise the first scheduled start and disable the schedule after testing if you do not want it repeated. Plans cannot interrupt drying. A busy robot skips the occurrence unless you configure a retry window.

### Area mapping and Assist

Enable **Freo Z Ultra area and Assist control** separately. The vacuum should show `freo_z_ultra_areas_enabled: true`. Follow the [area mapping steps](#map-rooms-for-voice-requests) starting at step 2. Test **Vacuum: Clean area** on one mapped room before trying Assist. Each area request vacuums once at Standard suction. For community-tested Assist mopping, use the [explicit mopping blueprint](#explicit-mopping-by-voice). Supervise first runs and check the room and mode.

### Individual room settings

In **Clean** or the **Plans** editor, select up to 16 rooms in order. Under **Room settings**, choose **Individual · 3× & coverage**. Set Vacuum or Mop for each room, choose suction or humidity, 1–3 cycles and Standard or Intensive coverage. Review the confirmation carefully. Test one room first and supervise the entire run. For a weekly schedule, save a shortcut first, run it manually and verify the result before enabling automatic starts. Switching between Shared and Individual turns off scheduling in the editor. Existing plans are unchanged by the update.

The vacuum entity lists shared cycles (1× and 2×) in `model_profile.cleaning_preferences.passes`. Individual options are under `model_profile.cleaning_preferences.custom_rooms`, including `passes` and `coverage`. Check `freo_z_custom_rooms_supported` for dashboard control and `freo_z_custom_plans_supported` for local plans. These options can be enabled independently.

During cleaning, check `active_job.reported_settings` on the vacuum entity when available. Compare the requested order, cycles and coverage with what the robot actually does. Share only that subsection and your observations. Omit identifiers, names and maps.

### Existing YAML action for Vacuum then mop

1. In the integration options enable live MQTT status, experimental vacuum controls, map and room cleaning, and dashboard room cleaning.
2. Wait for the robot to be idle and docked with both tanks normal. Check the current vacuum entity’s `map_id` and `rooms` attributes. Pick one eligible room suitable for mopping.
3. In **Developer Tools → Actions**, replace the example entity, map ID and room ID below with your own. Choose a pair from the table. Running the action can start the robot immediately. Supervise it and stop it if the room or mode is wrong.

```yaml
action: vacuum.send_command
target:
  entity_id: vacuum.example_cloud_vacuum
data:
  command: freo_z_ultra_room_trial
  params:
    map_id: 7
    room_id: 8
    fan: 3
    humidity: 1
    experimental_confirmed: true
```

The integration checks the current map and robot status before sending a single start. If the command times out, check the robot before taking any further action. An acknowledgement alone does not confirm the selected room or preferences. Record the actual room match, mode and active readings without sharing maps or account identifiers. The legacy command name and confirmation field are retained for existing automations. Standard Start remains resume-only. Zone starts and live preference selectors are unavailable on this model.

## Maps

Enable map and room cleaning. Refresh the floor map when idle. Recognized maps can show colored room geometry, labels, robot and dock markers, reported restrictions, carpet areas and furniture. Expand Map layers to toggle them. Native trajectories are used when supported, with sampled positions as fallback; neither proves cleaned coverage. Automatic map refresh reduces the need for manual reads. Disk cache optionally retains the latest private map and marks restored data as cached until refreshed. Saved floor previews are read-only; activate a different floor in the official app.

## Cleaning rooms

Tap allowed rooms on the map in the desired order. Room selection and preferences are locked while an active or acknowledged job is running. Choose the supported cleaning mode: Vacuum, Mop, Vacuum and mop, or Vacuum then mop. Available modes depend on model evidence. The Flow 2 card offers Suction (Noise Reduction, Standard, Turbo, Max) and Mopping Humidity (Slightly dry, Standard, High). Vacuum & Mop Cycle offers 1×, 2× or 3× for supported room tasks. Coverage Precision offers Standard and Intensive in vacuum-and-mop room cleaning; uniform settings also allow Robot default. Individual rooms may use independent suction, humidity, cycles and precision; mixed cleaning modes are not supported. Precision and three cycles are experimental; test manually before scheduling. Zone precision and three-cycle zone commands are not supported. Old saved suction code 5 is shown as a disabled legacy value until a current level is selected, and legacy HA preference names remain unchanged. Detailed preference choices are based on Flow 2 and have not been validated for other models. Review selections and confirm Start selected rooms. Normal water tanks are required for mopping; commands validate fresh state and current map.

### Flow 2 starts during mop drying

[Issue #9](https://github.com/jverret1989/Narwal-Cloud/issues/9#issuecomment-8282177132) documents a docked Flow 2 reporting parallel tasks 14 and 19, with only 19 paused. When both the primary task and parallel task 14 report mop drying (wash status 4), this specific combination permits a new cleaning request. The integration checks fresh status before and after fetching the map. It sends a normal start request and leaves interruption to the robot. Hardware confirmation is pending.

For scheduled starts, **Allow cleaning during mop drying** must be on. Active task 19, washing, a paused primary task or an unknown parallel task still block this combination. Idle-only station commands and maintenance resets keep their existing restrictions. If a start fails, check the robot before retrying. Share only the block reason and the numeric `parallel_tasks`, `paused_parallel_tasks`, `parallel_wash_statuses` and `parallel_task_unknown` fields from live diagnostics.

### Cleaning controls

Pause/resume and Stop & dock are offered when supported by current state. The HA standard `vacuum.stop` only stops; the card's combined action waits for fresh idle/undocked status before sending a return command. Locate is available when supported. Cleaning can interrupt mop drying only when readiness checks permit; the card warns before starting. Do not resend a command that timed out without checking the robot/app.

## Cleaning zones

Select Zones on a supported current map. Draw a rectangle within one eligible unrestricted room. Drag the interior to move, handles to resize, or outside to add a second separate rectangle. Remove individual zones or swap their order. On Flow 2, both rectangles share one mode and one or two passes. Choose Vacuum, Mop, Vacuum then mop, or Vacuum and mop. Mopping options require tank telemetry. The integration checks both rectangles against the active grid. The UI allows at most two rectangles, with supported bounds and size limits. First test under supervision. Save as a plan only for a known intended area; zone schedules require explicit manual verification. Changing the mode, rectangle or map revision clears verification. Save with the schedule disabled, test the updated plan manually, then edit it again to confirm and enable the schedule. Native zone commands are experimental, not broadly hardware-tested.

## Base station and maintenance

Use Dock to view station activity and water tank/contact status. Enable base station controls to use wash, dry, wash and dry, or empty dustbin when supported and ready. The station must meet idle/docked and other readiness checks. Washing needs normal tanks; inspect bag/tanks before starting. The Parts tab shows cloud timed consumables; HA additionally exposes used/remaining hours, remaining percent and due indicators. Enable maintenance reset only if needed. Reset mappings are limited to unambiguous supported parts (such as certain bags, filters and brushes); unsupported parts have no reset button. Physically replace first, then confirm reset and verify counter read-back. Direct HA button presses may bypass the card confirmation dialog.

The Parts tab uses photos for recognized parts and icons for other parts. The bar turns orange at 20% remaining or below. At 0%, the empty track turns red and the row says **Maintenance due**. These thresholds apply to the timed counters only.

The Dock tab lists station bag and dust box readings separately. With fresh live status, the card displays installation or abnormal readings and reported error codes across tabs. The Flow 2 station bag reading can be unreliable. If a dock issue is missing or persists after reseating, compare **Station bag status**, **Dust box status** and **Reported robot and station error codes** during the fault and after it clears.

For the Base Station Replaceable Cleaning Filter, **Reset in HA** restarts the reminder after cleaning using the current cloud usage as a baseline. This only changes Home Assistant. It needs maintenance resets enabled and a successful cloud refresh. The reminder advances when Narwal reports more usage. If the cloud counter stops increasing or you want to clear the Narwal app reminder, reset it in the Narwal app. The local adjustment clears when a refresh detects lower usage, a change in rated lifetime, or usage below the saved baseline. If a reset and enough subsequent cleaning occur between polls, a reset may be impossible to detect.

### When the Sensors reminder differs from the app

Use **Refresh cloud consumables** to recheck the usage counter. With live status and cleaning history enabled, the integration also requests a refresh two minutes after an observed cleaning session ends, at most once every 15 minutes while cloud reads are healthy.

If the Narwal app still shows Sensors at 100% after reopening it and the cloud reading has not caught up, **Reset in HA** on the Sensors row starts an optional local reminder. Maintenance resets must be enabled. Use this only after cleaning the sensors and confirming the app reading. The integration checks the usage again before applying the adjustment. It sends no reset to the robot or cloud.

The local reminder subtracts the starting usage from later cloud readings. The card shows the cloud percentage alongside the adjusted reminder. The entity attributes include `cloud_used_seconds`, `cloud_total_seconds`, `cloud_remaining_percent` and `local_adjustment`. A drop in reported usage clears the offset. Use **Use Narwal cloud Sensors counter** on the device to undo the adjustment manually.

### Consumable reset diagnostics

With live status enabled, open the device in Home Assistant and look under **Diagnostic** for **Consumable reset diagnostics**. It reports the most recent experimental replacement command since integration startup. Before the first attempt it shows **No attempt**. The integration also includes this report in downloaded diagnostics. Local reminders, manual app resets and the read-only reset listener are separate.

The supported replacement IDs are Dust Bin Filter (1), Side Brush (3), Main/Roller Brush (5) and Station Bag (20). These are experimental on Flow 2. The [Freo Z10 side brush report](https://github.com/nozma/narwal-status/blob/88aad11b03d1a023e4ee0bfc2ef720bea542c269/docs/reference.md#L14-L21) concerns a different model.

After replacing a part, wait for the robot to be idle and docked. Press the matching button once. HA checks for a unique part with positive usage and sends one packed MQTT command. A second replacement request is blocked during verification. After the reply or timeout, HA waits 3 seconds, then 7 more, then 20 more if needed. Network delays can extend this window. A rate limit stops the checks. The integration never resends the reset.

- **Cloud reset verified** means the latest check found zero usage for the same part, a matching inventory and unchanged other counters. This confirms the cloud reading. Reopen Parts and Consumables to check the app display.
- **Unexpected changes** means a part identity, rated lifetime or unrelated usage changed, or the target became ambiguous. Review the affected codes even if a later reading returned to normal.
- **Unconfirmed** or **Interrupted** means the result is uncertain. Check the app and use **Refresh cloud consumables** instead of pressing reset again.

The attributes include the component code, replacement ID, MQTT reply status, UTC timestamps, before and latest successful after readings in seconds, and individual checks. If a read fails, the after snapshot may be older than the final check. No raw MQTT frames, credentials or maps are included in this report.

### Station filter diagnostics

After a successful cloud refresh, **Station filter diagnostics** includes a `cloud_inventory` attribute. It lists response field names and selected numeric values from up to 32 consumable rows, including untimed parts. Only timed parts include a component code. Check `truncated` for collection limits. If `see_downloaded_diagnostics` is true, use the integration diagnostics download to view the inventory. No reset or before/after capture is needed.

Timed maintenance entities and downloaded diagnostics include `cloud_type` and `cloud_item_type` alongside the component code. Missing or invalid values appear as null. These attributes are for comparison only and do not determine reset commands.

Enable live MQTT and open the Narwal device in Home Assistant. The capture buttons under Diagnostics only request readings. The maintenance reset option is unnecessary.

Use **Refresh cloud consumables** for a cloud-only update, even when the MQTT connection is down. Both capture buttons also refresh the cloud first. **Station filter diagnostics** shows progress and the last result. Its `last_attempt` attribute includes timestamps, cloud and MQTT outcomes, and any partial readings. A failed MQTT request never counts as an empty maintenance list. After an app reset, retry only **Capture filter after app reset** if needed. Saved v0.28.4 baselines still work.

1. While the Base Station Replaceable Cleaning Filter is due, press **Capture filter before app reset**. Wait for **Station filter diagnostics** to show **Before captured**. If it fails, keep the counter unchanged.
2. After servicing the filter, reset only that item in the Narwal app. Leave the Dust Bin Filter and **Reset in HA** alone.
3. Press **Capture filter after app reset**. If the sensor says **Waiting for cloud reset**, allow time for synchronization and repeat only the after capture.
4. Check the sensor attributes or download the integration diagnostics. The before and after records include usage in seconds and the robot's maintenance and replacement lists. The changes show which IDs disappeared and which cloud counters decreased. A change suggests a possible mapping, not proof of the correct write command.

The last pair of successful captures is stored per integration entry across restarts. A new before capture replaces a completed pair. Unknown formats expose limited field metadata for troubleshooting. Raw MQTT payloads are never saved by the probe.

### Observing an app reset

With live MQTT connected, press **Observe next reset for 5 minutes** on the device and check **Reset observation**. Only proceed if it shows **Listening** and you already need to reset a serviced part. Use the official app for one part and leave other controllers idle. The listener never sends a reset. It stops after one request, five minutes, or a disconnect.

The sensor records timestamps and any decoded maintenance and replacement IDs in memory. Another controller could also have sent the request. A denied subscription or silence cannot establish whether the app used a cloud API. Use **Refresh cloud consumables** to verify which counter changed. Keep the original counter intact if the part is not due.

### Component images

The Parts tab tries eligible HTTPS image links under Narwal domains. The browser requests these images directly with anonymous CORS and no referrer. This reveals the browser's network address to the image host. Missing, unsupported or failed images fall back to the bundled photos or icons. The cloud inventory reports `icon_status` for each row. Eligible means the URL passed validation, not that the image loaded.

## History and reporting

Enable cleaning history. Native cloud records/statistics are used when returned, with local observed sessions as a fallback. Choose week, month, or year and navigate periods. Totals and counts reflect the available source; observed records can be incomplete. Expand the Latest cleaning record, Room cleaning activity, Recent cleaning maps and Task records sections to inspect details when present. Local map history requires both history and map caching and retains at most three recent captured native paths. It is not a historical cloud map import. Room pass timestamps require a supported task timeline and fresh matching map/current-room evidence; they are not backfilled. Reported pass ends, task records and plan acknowledgments do not verify success. The official cloud success-status mapping remains unverified.

## Advanced settings

Enable experimental robot and dock settings. When reported by the device and allowed by capability flags, the card groups switches, selects and numbers into Dock, Robot and Carpet settings. Potential examples: automatic detergent, mop washing frequency, drying intensity, station lighting, dust collection, hot water wash, voice volume, threshold crossing, smart dirt detection, corner cleaning, carpet mode and priority. Not all settings appear on every model. Use Refresh settings if values are missing. Changes require fresh idle/docked status and read-back; unknown settings remain unknown. No arbitrary configuration writes, child lock, obstacle avoidance or do-not-disturb controls are provided.

## Cleaning plans

Saved plans show their room order, cleaning mode, schedule and latest outcome in compact cards. Expand **Details** for retry settings and timestamped execution evidence. An acknowledged command or matching cloud record is not proof of successful cleaning. Run, Edit, Pause/Enable and Delete stay in one row. Edit expands the form within the selected card; Save or Cancel returns it to the compact view.

Enable local shortcuts and schedules (requires live MQTT, map and vacuum controls). Create up to 20 plans per robot. For room plans tap rooms on the interactive current floor map in execution order, then choose mode and preferences. Map pins or a room list provide a fallback when geometry is missing; for zone plans draw on Clean and save to Plans. Set a name and save as a manual shortcut or add a weekly schedule (days and HA local time). Verify a manual run, then select Enable schedule. Manual Run remains available even for a paused schedule. Optional busy and missed schedule recovery windows of 15, 30 or 60 minutes are measured from scheduled time and only apply to jobs known not to have been sent. Same-minute overlapping schedules are guarded; unknown command outcomes are never replayed. HA must remain running, and native Narwal app schedules are not imported. Changing room/map or zone geometry can invalidate a plan. Delete removes its generated HA button; update automations that reference deleted plans.

## Not currently supported

Camera access, native schedule/shortcut import, changing the active floor from HA, map editing, arbitrary MQTT commands, historical cloud map geometry import, verified cleaned-area coverage and verified cloud success/completion semantics are not included. See [release notes](../CHANGELOG.md) for implementation history and validation limits.
