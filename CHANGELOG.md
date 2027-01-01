## v0.28.30 - Flow 2 zone modes and Freo Z Ultra Freo Mind plans (card v0.23.20)

- **Flow 2** adds Vacuum, Mop and Vacuum then mop alongside Vacuum and mop for one or two zones. Both rectangles share the selected settings. Changing the mode or rectangle requires a fresh manual confirmation before scheduling. Thanks to [@meni123 in #8](https://github.com/jverret1989/Narwal-Cloud/issues/8) for requesting these modes.
- **Freo Z Ultra** can now save Freo Mind settings per room in Home Assistant plans and schedules. Mix any of the four Freo Mind modes with fixed Vacuum or Mop rooms. Thanks to [@panste13 in #4](https://github.com/jverret1989/Narwal-Cloud/issues/4) for testing manual Freo Mind jobs.
- **Testing** Both additions are experimental. Restart Home Assistant after updating through HACS and refresh the dashboard. Supervise the first run before enabling a schedule. Please check the actual cleaning mode and boundaries for zones, or room order and the Freo Mind badge for plans.

## v0.28.29 - Flow 2 drying and Freo Z Ultra testing (card v0.23.19)

- Thanks to [@meni123 in #9](https://github.com/jverret1989/Narwal-Cloud/issues/9#issuecomment-8282177132) for identifying the paused background task. A docked Flow 2 can now request a clean during confirmed mop drying with parallel tasks 14 and 19 when only task 19 is paused. The robot still decides whether to accept the start. Hardware confirmation is pending.
- Scheduled starts respect the existing drying option. Diagnostics now identify paused parallel tasks and wash statuses. Station and maintenance actions still require idle status.
- Thanks to [@panste13 in #4](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8276666283) for verifying Assist mopping and the Parts guidance. Manual Freo Mind and mapped-area mopping through the blueprint are now marked community-tested on Freo Z Ultra. Freo Mind remains manual only.
- Update through HACS, restart Home Assistant and refresh the dashboard. The v0.28.28 voice blueprint is unchanged.

## v0.28.28 - Freo X Plus trial and Freo Z Ultra testing (card v0.23.18)

### Freo X Plus
Thanks to [@kleivonen](https://github.com/jverret1989/Narwal-Cloud/issues/6) for testing two units. The optional dashboard trial requests one vacuum pass in one room. Enable live MQTT, vacuum controls, maps and the Freo X Plus trial. Choose **Clean → one room → Vacuum one room** and supervise the run. No mopping, schedules or Assist starts are enabled for this model.

Live update recovery now includes the X Plus. Connection health exposes the charging code if reported. Station contact alone cannot establish charging.

### Freo Z Ultra
Thanks to [@panste13](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8256673035) for testing manual Freo Mind jobs. The dashboard brush reset left the app counter unchanged, so use the Narwal app for replacement resets on the main brush. Freo Mind stays manual and experimental.

### Updating
Update via HACS, restart Home Assistant and refresh the dashboard for card v0.23.18. [Re-import the voice blueprint](https://github.com/jverret1989/Narwal-Cloud/blob/v0.28.28/docs/features.md#explicit-mopping-by-voice) separately. Check **Test phrase only** before trying a unique sentence such as “blue orchid routine”. The new default is on. Existing explicit choices are preserved.

Offline tests passed. The X Plus trial and recovery, and Assist phrase recognition, still need device testing.

## v0.28.27 - Freo Z Ultra, maintenance and voice testing (card v0.23.17)

- Thanks to [@panste13 in issue #4](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8215744958) for the five-room capture and screenshots.
- Try Freo Mind per room in Clean → Individual. Manual starts only. Check the app and reported smart flags during a supervised run. Existing plans keep fixed settings.
- Parts shows station bag days, rounded-up hours and separate care guidance. Eligible Z Ultra roller brushes and station bags can offer experimental resets. Verify in Narwal only when a replacement is due.
- Restart Home Assistant and refresh the dashboard. [Re-import the voice blueprint](https://github.com/jverret1989/Narwal-Cloud/blob/v0.28.27/docs/features.md#explicit-mopping-by-voice) and enable **Test phrase only** to check Assist without starting a mop job.

## v0.28.26 - Community-tested Freo Z Ultra room cleaning (card v0.23.16)

- Thanks to [@panste13](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8198505324) for verifying three-pass vacuuming, Standard and Intensive coverage, mixed Vacuum and Mop rooms, and individual plans run manually and on schedule.
- The Freo Z Ultra card and model profile now mark individual room controls, schedules and Assist vacuuming as community-tested. [Testing notes](https://github.com/jverret1989/Narwal-Cloud/blob/v0.28.26/docs/features.md#freo-z-ultra-room-cleaning) cover the tested combinations and dock results.
- Voice mopping remains experimental. Robot commands, confirmation prompts for physical actions, saved settings and schedules retain their existing behavior.
- Restart Home Assistant and refresh the dashboard after updating through HACS.

## v0.28.25 - Freo Z Ultra individual room plans (card v0.23.15)

- Thanks to [@panste13 in issue #4](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8177789109) for the screenshots and map clarification.
- Restart Home Assistant and refresh the dashboard. Select rooms in Clean or Plans, then choose **Individual · 3× & coverage** under Room settings. Choose Vacuum or Mop per room, 1–3 cycles and Standard or Intensive coverage. Shared settings still offer 1× and 2×.
- Save individual settings as a shortcut or weekly schedule. Existing schedules are unchanged. These commands are experimental. Supervise a manual run before enabling a schedule.
- The vacuum entity reports individual options separately under `model_profile.cleaning_preferences.custom_rooms`. [Setup and testing guide](https://github.com/jverret1989/Narwal-Cloud/blob/v0.28.25/docs/features.md#individual-room-settings).

## v0.28.24 - Freo Ultra room controls and scheduling (card v0.23.14)

- Thanks to [@panste13](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8163373884) for testing Freo Z Ultra schedules and Assist and sharing a custom job. Try individual Vacuum or Mop settings, up to three cycles and coverage per room on the dashboard. This experimental feature requires manual confirmation. Plans keep shared settings.
- Thanks to [@hydrrrrra](https://github.com/jverret1989/Narwal-Cloud/issues/3#issuecomment-8165854093) for testing Freo X Ultra room commands. Try optional fan and humidity levels with `clean_rooms` and opt in to local shortcuts and weekly schedules. No schedule is created on update.
- Duplicate map labels include room IDs. Review area mappings before cleaning. Saved plans show only relevant suction and humidity settings.
- Restart Home Assistant and refresh the dashboard. For explicit voice mopping, [import the optional blueprint and map an area](https://github.com/jverret1989/Narwal-Cloud/blob/v0.28.24/docs/features.md#explicit-mopping-by-voice). Generic area requests still vacuum only. Supervise first runs.

## v0.28.23 - Freo Z Ultra plans and Assist (card v0.23.13)

- Thanks to [@panste13 in issue #4](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8147397966) for verifying ordered two-room vacuuming, Max suction, two vacuum passes, pause, resume and stop and dock. The dashboard now identifies the tested vacuum combinations.
- Save room shortcuts and enable weekly schedules in Home Assistant. Plans use shared preferences, one or two cycles and an idle, docked start. Scheduling and area control need hardware verification. No schedule is created on update.
- Opt into Freo Z Ultra area mapping and Assist separately. Generic area requests vacuum once. Ordinary Start remains resume-only.
- Read-only settings from app-started jobs help investigate three cycles and individual preferences. Neither command is enabled for the Z Ultra yet.

Update through HACS, restart Home Assistant and refresh the dashboard. See the [setup and testing guide](https://github.com/jverret1989/Narwal-Cloud/blob/v0.28.23/docs/features.md#freo-z-ultra-room-cleaning).

## v0.28.22 - Flow 2 cleaning updates during dock stops (card v0.23.12)

- During a dock stop in the same active job, the card keeps the last reported area, elapsed time, progress and room, labeled **Last known**. Each metric returns to live status independently. The integration keeps the native trail when available.
- While cleaning away from the dock, Home Assistant can renew a requested 60-second telemetry stream after 45 seconds if metrics arrived. No cleaning or docking commands are sent by this feature.
- **Connection health** shows the last stream check, task and contact codes, map availability and map errors.

Update through HACS, restart Home Assistant and refresh the dashboard. The bundled card is v0.23.12. Start a new job after restarting. Last known readings are held in memory and cannot be restored across a restart or disconnect.

Tested offline with simulated dock stops at 46%, 50% and 99%. Physical Flow 2 verification is pending.

## v0.28.21 - Flow 2 live telemetry recovery (card v0.23.11)

- During active Flow 2 cleaning, the integration requests fresh telemetry after 15 seconds without area, elapsed time or progress updates. It also requests live positions when automatic map refresh is enabled and the map subscription is active.
- Requests back off if metrics stay missing. Recovery sends no cleaning, docking or reset commands.
- **Connection health** now includes `stream_requests`, `stream_result` and `working_field_numbers`. A request alone does not confirm recovery.

Update through HACS, restart Home Assistant and refresh the dashboard. During a normal clean, watch Area, Time, Progress, the robot marker and the current room for several minutes. Tested with offline replays. Physical Flow 2 verification is pending.

## v0.28.20 - Live cleaning metrics and map trail recovery (card v0.23.11)

- Area, elapsed time and progress now expire independently after 120 seconds. Partial status messages no longer erase other recent readings during the same clean.
- When the native path stalls or has no usable segments, the live map can show observed robot positions instead. The native trail returns when it advances. Positions are not used to estimate cleaned area or progress.
- **Connection health** now shows working status and position ages, recent field names, message counts, trail point counts and decoding errors.

Update through HACS, restart Home Assistant and refresh the dashboard. The bundled card stays at v0.23.11. During a normal clean, check that the path follows the robot and Area, Time and Progress update. These changes passed offline replay tests and still need confirmation on a physical Flow 2.

## v0.28.19 - Clear a paused cleaning job at the dock (card v0.23.11)

- On the Clean tab, a paused, docked robot with fresh status and stop support offers **Resume** and **Clear paused job**. Clearing ends the job permanently after confirmation. The integration checks the robot again before sending one stop, without a return-to-base request.
- New messages explain why a paused job blocks cleaning and warn when Idle cannot be verified. See the [troubleshooting guide](https://github.com/jverret1989/Narwal-Cloud/blob/v0.28.19/docs/troubleshooting.md#paused-while-docked) for the manual stop fallback.
- Thanks to [@noanflaherty](https://github.com/jverret1989/Narwal-Cloud/pull/5#issuecomment-8128217716) for reporting this on the Freo X Ultra and verifying the manual workaround.

Update through HACS, restart Home Assistant and refresh the dashboard. No job is cleared automatically.

## v0.28.18 - Freo X Ultra dashboard and Assist controls (card v0.23.10)

Thanks to [@noanflaherty](https://github.com/noanflaherty) for contributing the Freo X Ultra dashboard integration and testing it on firmware v01.09.01.00 in [PR #5](https://github.com/jverret1989/Narwal-Cloud/pull/5).

- The contributor verified single-room Vacuum and Vacuum and mop, plus Stop and Dock. Mop, Vacuum then mop, multiple rooms, changed preferences and two cycles still need hardware tests.
- Dashboard and Assist controls have separate switches. Existing Assist settings are preserved. Both the initial X Ultra dashboard selection and generic area requests use vacuum-only cleaning.
- Wait for dock tasks to finish. The contributor reported dust-bag drying blocked starts for over 40 minutes on their unit.

Update in HACS, restart Home Assistant and refresh the dashboard. In the integration options, enable live MQTT, vacuum controls, map and room cleaning, then choose dashboard controls, area and Assist controls, or both. [Setup instructions](https://github.com/jverret1989/Narwal-Cloud/blob/v0.28.18/docs/features.md#freo-x-ultra-room-cleaning-and-assist).

## v0.28.17 - Freo X Ultra room cleaning and Assist trial (card v0.23.9)

- Freo X Ultra owners (product ID `EHf6cRNRGT`) can opt into Home Assistant area cleaning. Map vacuum segments to areas and expose the vacuum to Assist. Area requests start one vacuum-only pass. A changed room name or floor requires checking the mapping again.
- The `clean_rooms` action supports explicit Vacuum, Mop, Vacuum and mop, or Vacuum then mop requests. The [setup guide and voice automation example](https://github.com/jverret1989/Narwal-Cloud/blob/v0.28.17/docs/features.md#freo-x-ultra-room-cleaning-and-assist) explain how to request mopping separately.
- This feature defaults off and has been tested offline only. Freo Pro commands remain disabled pending product identification and verification. Ordinary Start on the X Ultra still only resumes paused cleaning.

Update through HACS, restart Home Assistant and refresh the dashboard. Enable live MQTT, vacuum controls, map and room cleaning, and the Freo X Ultra room and Assist option. Supervise the first run in one mapped room. A voice or area request can start the robot immediately.

## v0.28.16 - Freo Z Ultra room selection and preferences (card v0.23.8)

- Select one or more rooms in order, then choose suction, mop humidity and one or two cleaning cycles. The selected settings apply to every room. The confirmation shows the room order and settings.
- [Community testing](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8125406794) confirmed all four one-room, one-pass presets. **Multiple rooms, changed preferences and two cycles are experimental.** Supervise new combinations. Three cycles, zones and scheduled starts remain unavailable for this model.
- Existing single-room actions and the Freo Z Ultra opt-in are preserved. The trial still requires a fresh matching map and an idle, docked robot.

Update through HACS, restart Home Assistant and refresh the dashboard. See the [room cleaning guide](https://github.com/jverret1989/Narwal-Cloud/blob/v0.28.16/docs/features.md#freo-z-ultra-room-cleaning).

## v0.28.15 - Freo Z Ultra dashboard trials (card v0.23.7)

- Start a supervised, single-pass clean in one room from the bundled dashboard. [Issue #4](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8118143296) confirmed Vacuum then mop with Turbo and Slightly dry. Vacuum, Mop and Vacuum and mop are experimental and await hardware testing.
- Standard suction now maps to code 2. Freo Z Ultra vacuum attributes use Narwal app labels. Update automations that compare the old text labels or use the numeric codes.
- The options form explains missing prerequisites. Trials wait for idle, docked status and do not interrupt drying or disinfection. The ordinary Start action remains resume-only. Multi-room starts, zones and scheduled plans remain disabled for this model.

Update in HACS, restart Home Assistant, then refresh the dashboard. Check the [setup and test instructions](https://github.com/jverret1989/Narwal-Cloud/blob/v0.28.15/docs/features.md#freo-z-ultra-single-room-trial). The trial stays off by default and retains an existing opt-in. Confirming a start can move the robot immediately.

## v0.28.14 - Freo Z Ultra recognition and single-room trial

- Recognizes product ID `hEA7OEshlx`. The Suction level and Mop humidity sensors expose the app labels confirmed in [issue #4](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8113097030). Standard suction is awaiting a live reading. The tester confirmed that reseating the station bag resolved result 27.
- Adds an [experimental single-room action](docs/features.md#freo-z-ultra-single-room-trial) for Vacuum then mop. It requires the model-specific option and explicit confirmation for each command. This command has only been tested offline. Regular Start still resumes a paused task. Scheduled plans, zones and live preference writes remain unavailable on this model.
- Update through HACS and restart Home Assistant. Existing installations will not enable the trial automatically.

## v0.28.13 - Verify experimental replacement resets against the cloud

- The Dust Bin Filter, Side Brush, Main/Roller Brush and Station Bag buttons now send a packed replacement ID once. Only one replacement can be in progress. These commands still need verification on Flow 2 hardware.
- Home Assistant checks cloud usage after roughly 3, 10 and, if necessary, 30 seconds, even if the MQTT reply times out. A partial drop is insufficient. See [Consumable reset diagnostics](docs/features.md#consumable-reset-diagnostics) for the target, readings and any unexpected changes.
- **Reset in HA** for the station filter and Sensors stays local. A detected drop in station filter usage or a change in rated lifetime clears the previous adjustment, including when cleaning resumes before the next poll.
- Update through HACS and restart Home Assistant. Only reset a part after replacing it. Check the Narwal app before taking further action if verification is inconclusive.

## v0.28.12 - Retire the Flow 2 Wash Ribs experiment

- Removed the experimental button and its MQTT command. Setup removes the old button from the entity registry, including disabled entries. Remove any references to it from custom dashboards or automations.
- Kept **Reset in HA**, cloud usage tracking, read-only diagnostics and saved trial results. Use the Narwal app to reset the cloud timer. See the [Flow 2 filter findings](docs/flow-2-filter-reset.md).

## v0.28.11 — Flow 2 Wash Ribs reset experiment (card v0.23.6)

**Historical instructions only. The trial was retired in v0.28.12.**

**The link between maintenance ID 4 and the Base Station Replaceable Cleaning Filter is unverified.** This one-time test may clear a different reminder. The experimental button is disabled by default.

1. Update through HACS and restart Home Assistant. After servicing the filter, wait for the robot to be idle and docked.
2. Press **Check maintenance reminders**. In **Station filter diagnostics**, confirm that `last_attempt.wash_ribs_pending` is true and `last_attempt.cloud_snapshot.filter_used_seconds` is greater than zero.
3. With maintenance resets enabled, enable the **Experimental reset wash ribs (maintenance ID 4)** entity on the Flow 2 device and press it once. Leave the local HA reminder unchanged.
4. Inspect `wash_ribs_trial` and reopen Parts and Consumables in the Narwal app. Check whether the filter returned to full life and other counters stayed unchanged. For delayed updates, press **Check maintenance reminders** again.

The read-only check preserves earlier app-reset captures. Cloud diagnostics now identify additional untimed parts. Existing replacement reset buttons are unchanged.

## v0.28.10 — Account setup and Freo compatibility guidance (card v0.23.6)

- Explain how email-code users can set an account password where supported. The card editor now identifies both settings required for vacuum discovery.
- Recognize the community-tested Freo X Ultra product ID and document Freo X Ultra and Z Ultra reports. The card explains when Start can only resume a paused job. This update enables no new robot commands.
- When dust collection returns result 27, explain that the dock reports a missing station bag and suggest checking its fit.

## v0.28.9 — Post-clean consumable refresh and Sensors reminders (card v0.23.5)

- With live MQTT and cleaning history enabled, request fresh cloud counters two minutes after an observed cleaning session ends. These extra reads are limited to once every 15 minutes and respect cloud error backoff.
- Compare the raw Sensors usage and percentage with the app. If the app still shows 100%, **Reset in HA** can optionally start a local reminder. It leaves the cloud counter unchanged. A reported usage decrease clears the adjustment. Use **Use Narwal cloud Sensors counter** to undo it manually.
- To test synchronization, leave the reminder unchanged through the next cleaning run. See [Sensors troubleshooting](docs/features.md#when-the-sensors-reminder-differs-from-the-app).

## v0.28.8 — Reset observation and component images (card v0.23.4)

- Use **Observe next reset for 5 minutes** to listen for a reset on this robot. **Reset observation** reports the subscription result and any decoded maintenance or replacement IDs. The observer sends no reset commands. Broker support varies.
- The Parts tab tries eligible Narwal image URLs before falling back to bundled photos and icons. Direct browser requests reveal the browser's network address to the image host. Check `icon_status` in the cloud inventory for URL eligibility.

## v0.28.7 — Cloud consumables inventory

- Add `cloud_inventory` to Station filter diagnostics and downloaded integration diagnostics. The inventory includes nested field names and selected numeric metadata for timed and untimed parts.
- Reuse the existing cloud refresh. No extra requests, reset commands or changes to saved captures.

## v0.28.6 — Cloud consumable attributes

- Expose `cloud_type` and `cloud_item_type` on timed maintenance entities and in downloaded diagnostics. Missing or invalid values appear as null.
- Restart Home Assistant after updating. The first successful cloud refresh populates the attributes. No filter reset is necessary. Reset behavior is unchanged.

## v0.28.5 — Independent cloud refresh and filter capture logging

- **Refresh cloud consumables** refreshes timed counters without a robot request. Before and after captures refresh cloud counters even if MQTT is unavailable.
- **Station filter diagnostics** reports progress, timestamps, separate cloud and MQTT results, and unmatched reply counts. Failed captures log a warning and preserve the last complete snapshots.
- Existing v0.28.4 baselines remain valid. If you already reset the filter in the app, repeat only **Capture filter after app reset**.

## v0.28.4 — Read-only station filter diagnostics

- With live MQTT enabled, the device exposes two capture buttons and a Station filter diagnostics sensor. Compare maintenance and replacement IDs with fresh cloud usage before and after a manual reset in the Narwal app. See [capture instructions](docs/features.md#station-filter-diagnostics).
- Empty or undecodable entries no longer produce an “Unidentified entries” state on the vacuum or error sensor. The diagnostic count remains available. Numbered errors and installation warnings still appear.

## v0.28.3 — Dock activity and station filter reminder (card v0.23.3)

- Keep unidentified error entries in diagnostics without raising a dashboard alarm. Continue showing numbered errors and installation warnings.
- Recognize [Flow 2 dust bag drying signals](https://github.com/sjmotew/NarwalIntegration/blob/master/docs/PROTOCOL.md) when the primary task otherwise indicates emptying.
- Add **Reset in HA** for the Base Station Replaceable Cleaning Filter. This local reminder follows cloud usage and does not write to Narwal or change the separate Dust Bin Filter.

## v0.28.2 — Parts photos and live fault warnings (card v0.23.2)

- Show photos for recognized parts, orange remaining life at 20% or below and a red maintenance reminder at zero.
- Show fresh station bag and dust box warnings and robot or station error codes across card tabs. Flow 2 physical detection remains unverified. No changes to commands or resets.

## v0.28.1 — Card picker preview (card v0.23.1)

- Enable the native Home Assistant card-picker preview. An unconfigured card displays an embedded, non-interactive sample screenshot with a fictional floor map and setup guidance, without an entity or external requests. The card registration includes a GitHub documentation link. Configured cards retain the live dashboard, including v0.28.0 adaptive profiles and unknown-model safeguards. No robot command, schedule, storage or YAML changes. Restart Home Assistant and refresh the frontend after upgrading.

## v0.28.0 — Adaptive cleaning profiles (card v0.23.0)

- Exact Flow 2 product ID `iSuVlI1If2` selects the development profile. The backend publishes model-specific option lists to the card and validates configured starts and new/edited/enabled plans. Existing Flow 2 settings and legacy code 5 are retained without migration.
- Unknown models retain existing guarded basic controls and read-only discovery/telemetry where available; configured starts and live preference writes are blocked. Existing plans remain stored and can be paused or deleted. No additional model is claimed supported.
- Settings includes integration/card versions and profile identity; capability diagnostics include the profile. Flow 2 mappings remain provisional where not independently verified.

## v0.27.4 — Inline plan editing (card v0.22.4)

- Edit a saved schedule or shortcut directly inside its card. Keep one editor open at a time, highlight the active Edit button, and return focus to that plan on Save or Cancel. New plans still use the separate creation form. Switching plans asks before discarding the current draft. No changes to robot commands, AI flags, schedule persistence or configuration.

## v0.27.3 — Experimental AI Smart Cleaning (card v0.22.3)

- Add an experimental Freo Mind toggle for custom vacuum-and-mop room tasks. Encode TaskOption field 1 and CleanParam field 9 explicitly (0 off, 1 on). TaskOption is nested in task field 3. Existing custom plans default Off; preserve room order, preferences and schedule IDs. No global settings or ordinary uniform/zone commands changed. Mapping is inferred from another model, not verified on Flow 2. Native OFF readback omitted both flags; that does not establish the outgoing wire encoding. Supervise tests before unattended use.

## v0.27.2 — Compact saved plans (card v0.22.2)

- Saved plans have distinct theme-aware bordered cards, status chips, compact timing and one row of Run, Edit, Pause/Enable and Delete controls. Manual shortcuts have three controls. Advanced scheduling and timestamped execution details expand on demand; latest outcome, unverified success and map warnings remain visible. Existing commands, confirmations, guards, schedules and plan editor remain unchanged. Restart HA and refresh the bundled card.

## v0.27.1 — Interactive plan editor (card v0.22.1)

- Create or edit room plans with the interactive current floor map. Tap in execution order, tap again to remove; numbered selections, All rooms, Clear and an ordered summary. Restricted rooms cannot be selected. Raster map pins or a room list are used when interactive geometry is missing. A plan on another map must explicitly be moved to the current map. Plan editing selection is independent of manual cleaning and zone selection.
- Add compact selection-aware icons to native cleaning preference dropdowns and manual cleaning segments. The dropdown retains native keyboard and touch behavior; individual options remain text in the OS picker. Existing legacy suction code 5 is preserved as a disabled selected value, not a fifth selectable Flow 2 option. Selecting a current value removes the legacy entry. Existing backend protocol values, service options, schedules and entity IDs are unchanged.
- Cross-model support remains partial: the card already uses reported capabilities, observed tank telemetry, and available entities, but the detailed cleaning preference choices still use the provisional Flow 2 mapping. No new model compatibility is claimed by this patch.
- Chromium tests of map selection order, restriction guards, independent selection during active cleaning, keyboard activation, fallback maps, icons and legacy handling passed. Physical-device and actual HA mobile tests remain pending. Restart HA and refresh the bundled card.

## v0.27.0 — Cleaning preferences (card v0.22.0)

- The custom card uses the Flow 2 app labels: Suction (Noise Reduction, Standard, Turbo, Max), Mopping Humidity (Slightly dry, Standard, High), Vacuum & Mop Cycle and Coverage Precision (Standard, Intensive). Code 4 is Max in the supplied native Flow 2 capture. The lower suction codes are the provisional ordered mapping; code 5 remains selectable when editing a legacy plan that already uses it. Native Home Assistant live preference select options, service strings and sensor states remain unchanged for compatibility; read-only preference sensors expose `raw_code` and `flow_2_app_label` attributes.
- Uniform and per-room precision is available for vacuum-and-mop room cleaning, saved shortcuts and schedules. Optional `precision: 1` (Standard) or `precision: 2` (Intensive) uses the observed custom task type 7, field 8. Per-room precision belongs inside each `room_preferences` entry; do not also supply uniform precision. Omitting precision preserves prior behavior; old individual settings retain field 8 = 1. Uniform Robot default retains the existing uniform command unless 3 cycles are selected. Three cycles are experimental and limited to vacuum-and-mop room cleaning. Three-pass timeline events are not yet supported. Zones and other modes retain their previous limits and encoding. No Smart precision option is inferred.
- The Plans checkbox now reads Enable schedule. Existing stored numbers and entity IDs are retained. Test new settings using a supervised manual run before enabling a schedule. Field 8 interpretation is provisional: native readback differed in humidity, cycle count and precision simultaneously. Outgoing precision and 3-cycle commands have not been live tested. Offline payload/plan validation, 40 legacy uniform payload comparisons, legacy individual payload comparison, Python/JS syntax, and Chromium preference editor/scheduler tests passed.
- Restart HA and refresh the bundled card after updating. No new configuration YAML is required.

## v0.26.1 — Polished single-row navigation (card v0.21.1)

- A compact segmented navigation bar replaces the large wrapped buttons. All enabled destinations stay on one row; phone-sized cards keep small icons and labels, wide cards use inline icons and labels. Very narrow cards can scroll the bar horizontally rather than wrapping or shrinking tap targets below 44px.
- Theme-aware surface, subtle selected-tab outline, accent icon and label, hover/focus states and reduced-motion support. Keyboard focus and horizontal navigation scroll survive live updates.
- Existing v0.26.0 conditional cleaning metrics and expandable sections remain unchanged. No robot commands, entities, schedules, storage or YAML changes. Restart Home Assistant and refresh the browser; bundled URL: `/narwal-cloud/narwal-cloud-card.js?v=0.26.1`.

## v0.26.0 — Compact dashboard (card v0.21.0)

- Cleaning metrics appear only during fresh active or paused cleaning; docking, idle, maintenance/drying and stale telemetry no longer occupy a metrics row. Drying status remains in the activity header. Idle Stop is hidden unless the existing status permits stopping.
- Navigation moves above tab content, with one row on sufficiently wide cards and up to three buttons per row on narrower cards.
- History retains totals and the period chart up front. Latest record, room activity, recent maps and task records are independent expandable sections with summaries, animated chevrons and smooth expansion/collapse. Settings groups are also expandable. Sections start collapsed and keep their state across tab switches and live updates within the card instance. Reduced-motion preference disables transitions.
- No backend robot commands, entity IDs, storage or card YAML changed. Restart Home Assistant and hard-refresh the browser after upgrading. Bundled URL: `/narwal-cloud/narwal-cloud-card.js?v=0.26.0`.

## v0.25.0 — Reliability and optimization (card v0.20.0)

- MQTT: fail fast on rejected connection or required subscription instead of waiting for the full setup timeout. Retry with bounded jitter (maximum 15 minutes), retain the last sanitized setup error, and attempt one read-only connection rebuild after sustained silence even if no initial status was received. A valid new base status resets silent recovery eligibility. Retained MQTT messages are ignored because they may predate the current session. No physical action is retried or replayed, and command correlation and existing freshness gates are unchanged.
- Cloud: explicitly read-only device discovery, consumable and history endpoints retry once after transient connection/JSON or selected HTTP 5xx/408 errors. No immediate retry for HTTP 429 or permanent errors. Concurrent failed logins share a short cooldown (60 seconds for HTTP 429). Maintenance failures temporarily shorten the next poll to 1, 2, 4, 8 or 15 minutes (at least 5 minutes for 429), restoring the configured interval on success. Existing HA first-refresh retry behavior remains in place.
- Entity availability: bounded cached battery, tank and other base readings are labeled Cached for up to 30 minutes. Activity, charging/contact status, reported error status and live cleaning/drying timers require fresh evidence; they become unavailable during reconnect rather than reporting stale activity. The vacuum command guards remain unchanged. Local observed cleaning sessions crossing a disconnect are marked partial. This is an intentional change for automations using live activity/charging sensors: check freshness and handle unavailable states.
- Performance: reuse decoded base labels and projected native path for unchanged source data. The card reuses per-state signatures via weak references, avoiding repeated deep serialization of unchanged maps and unrelated HA updates. Responsive navigation, 44px map controls, focus outlines, reduced-motion styles and a clear cached/unavailable status notice improve mobile/tablet use.
- Diagnostics: additional counts for disconnects, setup failures, rejected subscriptions, retained messages, cloud read retries, failed maintenance updates and current retry interval. No account identifiers, credentials, or raw map geometry added. Existing entity IDs, local plans, storage versions and card YAML are retained.

Validation: Python syntax and JavaScript syntax, five offline policy/cloud/coordinator/cached-state tests with simulated HA infrastructure, and Chromium checks for narrow layout, unrelated update deduplication and cached status display. Live MQTT reconnect behavior, actual Home Assistant runtime, resource savings on hardware and robot operation have not been verified. Native map coverage, camera, historical map geometry and floor switching remain deferred.

Restart Home Assistant after upgrading, then hard-refresh the browser/tablet. Bundled card URL: `/narwal-cloud/narwal-cloud-card.js?v=0.25.0`. Do not install an additional standalone copy of the card.

## v0.24.0 — Advanced Home Assistant automations (card v0.19.0)

This release separates command acknowledgments, observed task endings, native pass-end markers and cloud history records. A record or a pass end does **not** verify that cleaning succeeded. No new physical robot commands are introduced; existing cleaning services, schedules and storage remain compatible.

- **Cloud cleaning record events**: `cleaning_recorded` when a new native history record is returned after the first successful sync; `cleaning_record_error` when that record explicitly reports a positive error code. Includes record key, start/end timestamps, raw record status and error code, map ID and ordered room IDs when explicitly encoded by the cloud. No startup history replay. Polling is not instantaneous; history must be enabled. A failed sync does not clear the previous record. `Last cloud cleaning record` is a timestamp sensor.
- **Room cleaning pass events**: `room_pass_ended` for a newly observed native paired pass end, `room_pass_sequence_ended` for the last configured pass. Requires supported room-mode timeline, map controls and a fresh matching map/current room. Initial timeline establishes a baseline, so already-ended passes are not replayed, including on reconnect/restart. Very short sessions, missing timeline frames, or final pass ends not observed before idle may not yield events. No guessed completion from room transitions. Sensors named `<room> last pass sequence ended` are timestamp entities when history and map controls are enabled. Stored by map ID, map revision and room ID; a changed revision returns unknown until observed again. History is retained locally and shown in the card's History tab; no historical backfill.
- **Plan execution results**: the existing `plan_result` events and last dispatch status are unchanged. New `plan_execution_result` events and the Plans card track matching native assignment, observed end, interruption requested, mismatch, tracking loss or a matching cloud record. A room plan can be correlated with a new record only when map, ordered room IDs and bounded start/end times match uniquely. No unique robot job ID is available; this is a best-effort match, not proof of success. Zone plans cannot be matched to cloud geometry yet. Disconnect/restart terminates tracking rather than retrying a job. No automatic recovery after an acknowledged command. With history enabled, last execution status and room timestamps persist; otherwise tracking is in-memory.
- Additional `vacuum.send_command` actions: `run_plan_by_name` with `params: {name: "Kitchen nightly"}` (exact unique name, uses existing guarded plan execution); `refresh_cleaning_history` with empty params (read-only, requires history, rate-limited to one request per minute, runs through existing sync worker). Existing `run_plan` by ID and `clean_rooms` remain preferable for stable automation references.

### Automation examples

Replace `YOUR_ENTRY_ID` with the integration entry ID and the vacuum entity with your own. All events continue to use `narwal_maintenance_event` and include `entry_id`.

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
```

```yaml
alias: Run kitchen cleaning plan
actions:
  - action: vacuum.send_command
    target:
      entity_id: vacuum.narwal_cloud
    data:
      command: run_plan_by_name
      params:
        name: Kitchen nightly
```

For room-based automations, filter `room_pass_sequence_ended` by `map_id` and `room_id` and treat it as reported pass activity only. Timestamp sensors may be unknown until a new full sequence end is observed. Do not use these events as safety-critical success signals or automatically retry failed/unconfirmed jobs. The status enum for cloud success and final room success remains unverified. Coverage, historical map geometry, camera and native floor switching are deferred.

## v0.23.1 — Native room pass timeline (card v0.18.1)

- Read-only `info/get_clean_time_line` query for verified custom vacuum-and-mop room assignments (one or two passes). Reports native pass start/end markers alongside room names, not inferred cleaned-area coverage or success. Other modes and unrecognized event sequences fall back to existing assignment labels.
- Poll with the existing current-task readback; require matching map/job context, a fresh timeline and independently reported current room. Clear across reconnects or task/map boundaries. Timeline query failure does not remove the room assignment. No new physical commands.
- Validated against the 30-minute scheduled Flow 2 capture: first room two passes ended, second room one ended and second started, third room not started. Live Home Assistant operation not yet tested.
- Coverage update arrays decoded, but their flags can clear as well as set. Do not interpret them as cumulative cleaned area. Native historical detail requests rejected (API 400); only latest record metadata returned. Saved-map capture contained one floor; floor activation not verified. These features remain pending.

## v0.23.0 — Stop & dock, clearer area selector and observed map history (card v0.18.0)

- Card Stop & dock: sends force_end once, then requests docking once only after fresh idle/undocked status. Already returning/docked is a no-op. Reports errors and unknown outcomes; no physical-command retries. Standard HA vacuum.stop still means stop only.
- Rooms / Zones selector has a filled selected state, icons, accessible pressed state and no beta suffix; zone safety confirmations remain.
- Live room list distinguishes currently reported room from assigned rooms, not completed rooms.
- Recent cleaning maps in History: retains up to 3 locally observed native trajectories correlated against the full map. Requires local history and opt-in local map cache. No retrospective cloud map import; maps may be partial; no area coverage or success inference. Map cache off removes these archives on reload.
- Native cleaned-area coverage, completion markers, cloud historical map retrieval and floor activation remain unverified; not enabled.

## v0.22.1 — Native two-zone cleaning (beta, card v0.17.1)

- Draw a second rectangle outside the first, move/resize either, remove individually, or swap their cleaning order.
- Save one or two nonoverlapping rectangles in a zone plan; existing flat single-zone records remain compatible.
- Both zones are validated against the fresh active map and sent together in one native type-4 task. Each rectangle must remain inside one unrestricted room.
- The first supervised manual run must be verified before scheduling; edits to geometry require renewed confirmation.
- Verified Flow 2 native readback: two ordered zone items, matching map geometry, exact 98- and 138-point contours and captured parameters. Outgoing execution has not yet been verified on hardware. Limited to two rectangles and shared vacuum-and-mop settings. No automatic retry of unconfirmed starts.

## v0.22.0 — Advanced single-zone cleaning (beta, card v0.17.0)

- Draw a rectangular zone, drag inside to move, drag any of its four handles to resize, or drag outside to redraw. Invalid-size or out-of-map edits retain the previous selection. Still limited to one rectangle per native job in Vacuum and mop mode, one unrestricted room, and the existing experimental protocol and robot state guards.
- Save zone as plan opens the Plans editor with the rectangle, current map ID and grid geometry/revision, and current cleaning preferences. Named zone plans use the existing persistent local plan storage and dedicated Run plan button entities. Edit the rectangle from the Plans tab; changes to the rectangle, map or grid pause scheduling and clear manual verification in the card. Geometry mismatch blocks execution rather than translating stale coordinates. Re-draw and re-test if the map revision changes.
- Optional weekly schedules reuse existing busy/missed recovery and drying policy. Explicit manual verification is required before enabling a zone schedule. Test the saved zone manually while supervising the robot; acknowledge only after it cleans the intended area. Plan save validates shape and map metadata; actual floor/restriction validation occurs against a fresh robot map on every start. No retries of unconfirmed physical commands. Native Narwal schedule synchronization is not included.
- The native single-zone start encoder is unchanged. Multi-zone starts, other zone modes, crossing room boundaries and irregular clipping remain disabled pending live protocol verification. No physical robot execution or full HA runtime test was performed for this release.
- Tests: previous real zone capture encoding, stale-map rejection, malformed zone and schedule confirmation rejection, local plan command/store/reload with simulated HA, manual and scheduled command routing, prior room preferences and uniform encoder regression, Chromium draw/move/resize/start/save/edit and schedule gating, Python and JavaScript syntax and ZIP checks. Private captures are not included.

## v0.21.0 — Individual room preferences (beta, card v0.16.0)

- Clean and Plans support an opt-in Individual rooms editor for a shared Vacuum and mop mode, with independently selected suction, mop humidity and one/two passes per room. New selections inherit the uniform defaults; saved plans preserve ordered room IDs and settings. Existing uniform commands and plans remain compatible.
- Flow 2 read-only cloud capture confirmed task type 7, two ordered room items and different humidity/pass settings. The experimental start encoder submits one native task with separate parameter blocks. Field 3 and field 8 use observed values of 1; field 8 semantics and opaque task metadata are not verified. This is not an exact replay of the original task. Mixed cleaning modes are not enabled. The outgoing custom start and settings behavior are not yet live tested. Test manually before enabling automatic schedules. Other models are not verified.
- Reuses existing fresh robot status, map ID, eligible room, normal tank and duplicate-start guards; rejects missing, extra or invalid per-room preferences. No automatic resend of unconfirmed physical commands. Existing schedule recovery rules are unchanged.
- Validation: capture field comparison, synthetic encoding/validation, byte-for-byte uniform command regression across four modes, plan JSON round trip, Chromium manual start and plan save/edit payload tests, Python and JS syntax checks. No installed HA runtime or real robot start was tested in this build. Existing zones/history/trajectory code is unchanged but not fully regression-tested in this release.

## v0.20.1 — Zone visibility during mop drying (card v0.15.1)

- Show the zone selector when map controls are enabled and no cleaning job is active, including normal mop drying. When required map geometry, model evidence or current floor is unavailable, show a disabled selector with an explanation instead of hiding it. Keep active/acknowledged jobs locked, including if drying is reported concurrently.
- Explicitly warn before starting a zone during mop drying. The existing fresh robot-status, normal tank, map revision and experimental rectangle validation remain unchanged. No forced stop or automatic retry.
- Correct the frontend cache-busting version (v0.20.0 inadvertently retained v0.19.0 in const.py). Restart HA and hard refresh.
- Browser simulation covers permitted drying, busy drying, missing map geometry, unsupported zone capability and active-job locking. Live drying behavior still needs verification.

## v0.20.0 — Experimental rectangular zone cleaning (card v0.15.0)

Flow 2 cloud readback confirms rectangular zone type 2, four selection corners and a separate grid-cell perimeter. A captured unobstructed rectangle was reproduced exactly (102 perimeter points). The Clean card can switch to Zone (beta), drag one rectangle, redraw it or clear it, and request a supervised native vacuum-and-mop zone clean. The start request is experimental: live start acceptance and firmware behavior are not yet verified. The mode is intentionally limited to vacuum-and-mop; auxiliary parameters reproduce the captured task; suction, humidity and passes use the established parameter fields.

Requires a fresh format-3 map, recognized map geometry, normal water tanks and idle/docked or permitted mop-drying state. The start validates map ID, geometry and revision against a fresh fetch, limits size, rejects unknown/obstructed cells, restricted rooms, multiple rooms and mapped no-go/virtual-wall bounding-box intersections. This is not a collision or navigation guarantee. The robot's own safety restrictions remain authoritative. No automatic replay, including on timeout. Supervise the first test; choose clear floor, away from stairs and hazards. Active rectangular tasks reported by the robot are outlined and locked against editing. Existing room plans, history and trajectory behavior are retained. Multi-zone starts, move/resize handles, named/scheduled zones, other cleaning modes, irregular clipping and other map formats are deferred.

## v0.19.0 — Native live cleaning trajectory

- Decodes packed float X/Y coordinate arrays in full map field 13 and live display-map field 2, verified using a Flow 2 cloud capture. All 155 live windows contained 30 points, and their exact overlapping coordinates reconstructed the final 1,794-point path from the 1,654-point initial map.
- Recover the earlier active-job path after HA restart/reconnect by correlating a fresh full map with a live trajectory window. No persistent trajectory history or raw payload storage. Keep up to 12,000 native points in memory, clear on job/map boundary or MQTT reconnect, suppress duplicate windows, and break lines at unmatched windows, out-of-map points and large jumps. Earlier paths are not guessed if correlation fails; use observed position samples when native trajectory is unavailable.
- The bundled card labels native versus observed trails, retains the existing Cleaning trail toggle and supports paths longer than the previous 600-point UI limit. PNG map remains the existing static/sampled map; native trajectory is drawn on the interactive vector map. Live map attributes remain excluded from Recorder.
- The existing current-task cloud request was verified on the capture (three ordered room IDs returned). No completion markers inferred from robot motion. Cleaned-area grid encoding, room-completion semantics, historical map detail retrieval and floor switching remain unverified and are not enabled by this release.
- Tests: actual private capture replay and coordinate projection, exact trajectory reconstruction, restart correlation, malformed payload rejection, overlap/gap/reset behavior, current-task and existing pause/resume/history browser regressions. Capture data is not distributed. Installed HA runtime and new live card performance still need verification.

## v0.18.1 — Compact history and active cleaning controls

- Task records scroll within a two-record viewport (the remaining records are retained).
- Active cleaning shows Pause and Stop; when paused, Resume replaces Pause. Resume uses a dedicated guarded command when maps are enabled, never starts a new job.
- Experimental read-only `clean/current_clean_task/get` polls only during a fresh active cleaning task (30-second successful refresh, 120-second failure backoff, five-second timeout). It uses the documented Flow 2 response shape and accepts only a matching map and explicit ordered room IDs. No raw task payload is stored. Existing integration-requested room assignment remains the fallback; otherwise only the reported current room is shown. Live cloud compatibility is not yet confirmed. No command format for starting cleaning has changed.

# v0.18.0 — Native cloud cleaning history (bundled card v0.13.0)

- Uses two read-only GET routes verified on a Flow 2 Compact Station account: `work_record/all` (v2) and `robot-journey/getAllData` (v2). Uses existing authentication. No MQTT or physical control changes.
- The existing **Enable cleaning history (cloud and local fallback)** option activates sync on startup, every 15 minutes, and approximately 60 seconds after an observed cleaning end. Live status is required as before. Existing observed history sensors retain their meaning and entity IDs; native history is exposed separately as attributes on the observed sessions sensor, excluded from Recorder attributes. No YAML changes required.
- The card uses native aggregate totals and daily summaries for calendar charts, separately from native detailed records. It never adds observed and native history together. If cloud history is unavailable before the first successful sync, the card uses locally observed history. Cached successful results remain visible during later sync failures, with timestamps and a warning.
- The server returned 15 records for the tested list request despite the page-size parameter of 10. Pagination and total detail retention are not verified; this release fetches only the verified first request and deduplicates up to 200 cached records. The statistics response can cover older days (up to 730 cached daily summaries). The cloud's date labels are retained as supplied; detailed sessions use HA calendar dates for filtering. Native data is stored in entry-specific HA storage; removing the integration removes the cache. Do not share history attributes if room names or cleaning times are private.
- Records retain reported area, cleaning duration, start/end and elapsed time, assigned room names when present, and raw record/error codes. A zero error code is not yet proof of successful completion. No new completion automation semantics, historical map retrieval, or native schedule writes are introduced.
- API verification is currently Flow 2 only. Other models may fall back to observed history. The history API is not officially documented; availability may change.

# v0.17.1 — schedule recovery and focused cleaning view (bundled card v0.12.1)

- Per-plan weekly schedule policies: **Allow cleaning during mop drying**, **Retry if robot is busy**, and **Recover missed schedule**. New schedules allow explicitly reported mop drying by default; existing plans retain their previous idle-only behavior until edited. Both recovery windows default to Skip and offer 15, 30, or 60 minutes measured from the scheduled local time. Manual shortcut starts retain their existing drying behavior. Washing, dust collection, unknown parallel tasks, paused/undocked state, mismatched maps, restricted rooms, and abnormal water tanks for mop modes still block the applicable start checks.
- The local scheduler checks every 10 seconds and uses bounded recovery after Home Assistant or MQTT downtime. A pending occurrence is saved before waiting, with its original slot and deadline. An actual start attempt is still persisted and verified before the command is sent. Only a known pre-send busy guard permits deferral after an attempt begins. Rejected, failed, timed-out, cancelled, or otherwise unconfirmed physical start attempts are never replayed. Overlapping due plans are not queued; only the earliest eligible occurrence is considered and the others are skipped. Editing, pausing, deleting or manually running a pending plan cancels/consumes that occurrence. Creation/edit/enable does not recover a previous occurrence. Repeated DST wall-clock slots are deduplicated; nonexistent DST times are skipped. This is not a cloud schedule and HA must be online to initiate a job.
- Clean page removes duplicate individual room chips. Select rooms directly on the vector map or raster fallback pins; a compact text summary shows ordered room names, with All rooms and Clear retained. The plan editor still has its own room selector.
- During an observed clean/return or acknowledged start, the Clean page highlights requested rooms for starts acknowledged through this integration, clears draft room selection, locks selection and preferences, prevents floor preview/refresh, and presents Stop as the primary control when the existing fresh-state guard permits it. Paused jobs retain Resume; read-only navigation and map layer toggles remain available. Stop is not enabled for states the existing Narwal guard cannot safely stop. External app jobs, integration restarts/reconnects and ambiguous task transitions fall back to the reported current room when available; full task room lists and task identity are not exposed by the currently decoded protocol. The acknowledged request room list is runtime-only, not proof each room was cleaned; it is discarded when correlation becomes uncertain. No physical command permission is expanded except the opt-in scheduled drying start using the existing normal start command.
- Cumulative from v0.17.0; existing plan IDs, shortcut entity IDs, user settings and YAML retained. Old stored plans are migrated on read with conservative defaults, no storage version bump. New fields are not understood by older versions, so back up plan storage before downgrading. Focused Python mocked-storage/transport tests covered migration, drying guard, persisted busy retries, connection recovery, catch-up, expiry, unknown-outcome no replay, overlapping slots, edit suppression, midnight/DST and runtime job tracking. Chromium tests covered compact selection, active room highlighting, locked controls, Stop service, reported-room fallback and saving new policy fields. Python/JS syntax and ZIP integrity checked. Actual Narwal hardware and HA runtime, firmware behavior when interrupting drying, and job identity through intermediate dock operations still require live verification.

# v0.17.0 — performance and reliability (bundled card v0.12.0)

- MQTT recovery uses a 5-second initial reconnect delay, exponential backoff capped at 15 minutes, and resets the backoff after 30 seconds of confirmed connectivity. After prolonged status silence (past the existing 12-minute freshness limit and at least three failed requests), rebuild the MQTT connection once per silence episode; subsequent failed status requests continue to back off until data returns. Sleeping robots may not answer immediately. The mapped MQTT regions and freshness/cache thresholds are unchanged.
- Adaptive status polling: active cleaning/returning/mapping 5 seconds, washing/emptying 15 seconds, drying 30 seconds, idle/paused/unknown 60 seconds, fully charged idle 120 seconds. These are minimum intervals when no fresh base-status push has arrived; outstanding polls and control-channel activity suppress additional polls. Missing replies use 30–300 second bounded backoff (or longer initial interval for fully charged idle). These intervals are more responsive than the previous fixed 300-second fallback and can increase cloud traffic if push updates are absent. Maintenance REST polling and map refresh intervals are unchanged.
- Serialize REST authentication refreshes across maintenance and MQTT users of the same CloudClient. Concurrent failures for an older token reuse a newer successful login. MQTT auth rejections request renewal. No physical action is automatically retried; all existing fresh-state and map checks remain. Reject overlapping duplicate physical actions (same command, setting, counter, or room-start operation) rather than queueing duplicates. Distinct actions still use the serialized command channel and are validated before sending.
- New native diagnostic **Connection health** sensor and redacted diagnostic health fields: connection and last login state, last observed base status, last correlated status-poll round-trip time and smoothed average, uptime, reconnect attempts, silent recoveries, poll mode/interval, estimated next poll, status request failures, in-flight action count, and render-cache counters. Values are process-local and reset on integration reload; estimates can change with push updates or control activity. Authentication state describes the last login attempt, not a continuously verified token lifetime. No credentials, tokens, or private maps included.
- Cache one exact decoded static map render per robot (including overlays, selection-independent geometry, active room and sampled trail); reuse PNG and vector metadata on identical input, skip redundant map cache writes, invalidate on changed inputs. Live display-map position samples notify image listeners only instead of all entities. Static map requests and validation still run; no assumption about map versions or furniture changes.
- Card partial updates for cosmetic telemetry (battery, progress, drying timers, and same-room position/trail overlays). Static SVG paths, interaction controls and animation nodes stay mounted when structural state is unchanged. Actual room/activity/capability, control availability, map metadata or configuration changes still trigger the existing full render path with scroll protection. Map layers persist in browser localStorage per vacuum entity; settings are browser-specific, not synced across devices, and storage failures fall back to defaults. Existing motion/accessibility and command checks preserved.
- Cumulative from v0.16.2; existing entity IDs, cleaning plans, options and automations are retained. Tested with simulated MQTT/REST transport, policy and correlation checks, duplicate-action guard, map cache, prior backend/Chromium regressions, partial-render DOM identity and simulated browser storage. Real Home Assistant, live Narwal authentication/outage recovery, cloud-rate behavior, and cross-browser storage still require field testing. No private map captures or test credentials are packaged.

# v0.16.2 — directional furniture rotation (bundled card v0.11.2)

- Correct the angle sign for bed and sofa families in both active and saved-map decoding. A second Flow 2 capture with a 90-degree sofa and approximately 270-degree double bed exposed the ambiguity left by the original 0/180-degree examples. Preserve the reported center, dimensions and full fractional angle; other furniture families (including the previously verified toilet) retain their existing convention. Related bed/sofa types and arbitrary diagonal angles still require physical verification.
- Cached maps generated by earlier versions keep their old geometry until refreshed. Allow the automatic current-map and saved-floor refresh to complete, or use the two map refresh icons when the robot is idle. No manual furniture mappings or YAML changes are required.
- Cumulative from v0.16.1. No changes to cleaning commands, automation entities, stored plans or cloud polling. No private capture files are included.

# v0.16.1 — shortcut cleanup and continuous activity animation (bundled card v0.11.1)

- Permanently deleting a local plan also removes its generated button from Home Assistant's entity registry. Startup reconciles stale buttons left by earlier releases, including disabled entries, only for the current config entry and robot. Missing or unreadable plan storage suppresses cleanup until a successful load or write. Other buttons and surviving plan IDs are unchanged. Automations and dashboard references to deleted buttons are not rewritten; remove or update those references yourself.
- Keep the activity icon and halo mounted while the activity type and icon are unchanged, so telemetry no longer resets their CSS animations. Status text, progress and other card content still update. Actual activity changes start the corresponding new animation; reduced-motion behavior is retained.
- Cumulative from v0.16.0. No new cloud calls or changes to physical cleaning commands.

# v0.16.0 — capability-driven multi-model groundwork (bundled card v0.11.0)

- Use the cloud-discovered product ID as the Home Assistant device model; expose a diagnostic **Product ID** sensor even if no timed maintenance counters are returned. Successful empty counter lists are accepted; malformed responses, auth failures and endpoint errors still fail. For new empty-counter setups, read-only MQTT status is enabled in the currently mapped broker regions (US, EU, IL, CN). No physical controls are enabled automatically.
- Per-device runtime compatibility profile uses recognized tank/bag telemetry, observed washing/drying/emptying activity and existing feature flags. Missing fields are unknown, not proof of absence. New optional live sensors, preference selectors and station buttons are added as evidence arrives; previously registered entities retain their IDs and user-disabled status. No registry deletion or automatic reload. Restart re-discovers evidence; registry entries persist. Optional drying timers are unknown until drying evidence is present. Station button discovery indicates potential support, not verified physical command compatibility.
- The card offers vacuum-only room cleaning until both tank status codes have been recognized, then offers the existing four modes. Native start/segment commands without an explicit mode choose vacuum-and-mop if tank telemetry was recognized, otherwise vacuum; existing explicit plans/commands are not rewritten. All existing fresh-state, map, tank and command checks remain in force. Explicitly negative standalone-drying and multi-map flags prevent corresponding commands; manual saved-floor refresh also respects the multi-map flag. Single-floor map access is unaffected.
- Diagnostics expose model profile, observed status field names, capability flags, product ID and last decoded map format, not raw map geometry or credentials. Existing configuration, storage, automations and unique IDs remain intact. No extra feature-discovery polling or experimental probing added. Model names, other regional MQTT broker mappings, newer map formats, alternative task/control schemas and model-specific suction ranges are not inferred or guaranteed.
- Simulated vacuum-only and mop-capable profiles, omitted/unspecified fields, explicit denials, empty/malformed consumable responses, dynamic entity discovery and prior Chromium/backend regressions tested. Flow 2 is the only robot with prior real-device validation. This release needs live HA/robot verification and redacted diagnostics from owners of other models before listing those models as verified.

# v0.15.3 — furniture orientation correction (bundled card v0.10.3)

- Correct headboard/backrest orientation for beds and sofas and tank orientation for toilets by aligning original SVG art with the appropriate local footprint edge. Preserve footprint, size, center and robot-reported rotation. Compare types 2, 14 and 28 against official-app screenshots and captured map geometry; related types use the same convention provisionally. Other furniture types are unchanged pending evidence. No manual assignment or extra cloud calls. Live alignment and other models still need verification.
- Cumulative update from v0.15.2; plan registration, automations and other backend behavior are unchanged.

# v0.15.2 — automatic furniture classification (bundled card v0.10.2)

- Interpret furniture type codes from the robot's VisionData furniture records using the documented Narwal enum (see THIRD_PARTY_NOTICES.md). Draw original SVG symbols at the reported location, size and rotation. No manual mapping, app assets, or new network requests required. Unknown codes retain a neutral footprint. The previous `furniture_types` overrides are ignored; the editor no longer offers them. `show_furniture` and the map layer toggle remain supported.
- Works on active or saved maps that actually include furniture records. Saved and active responses may differ; no stale furniture is copied between maps. Geometry/rotation and model coverage still require real-device verification. No private map data is bundled.
- Retains v0.15.1 shortcut registration changes.

# v0.15.1 — immediate shortcut entity registration and furniture drawings (bundled card v0.10.1)

- Saved plans reconcile button entities on the captured Home Assistant button platform and await additions after persistence. Verify platform membership and retry unsuccessful registrations on the existing 10-second local scheduler loop. Respect disabled registry entries. No integration reload is requested; unique IDs are unchanged. Failed entity registration does not undo a saved plan or change scheduling/cleaning safeguards. Deleted plans cannot execute; old registry entries remain for manual cleanup.
- Furniture footprints now display by default on vector maps. The visual card editor offers optional type-code assignments for sofa, bed, table, chair and cabinet drawings, preserving detected positions, dimensions and rotations. Unknown object types retain a generic vector footprint; codes and angle conventions are still experimental. The assignments affect drawing only and apply to all objects of the same code. Use Map layers to hide furniture, or set `show_furniture: false` to hide it by default. No floor-map data is bundled.
- Live Home Assistant registration and visual alignment on real robots still require verification.

# v0.15.0 — automation support, map-layer motion, scroll stability (bundled card v0.10.0)

- With live MQTT enabled, native event entities expose **Cleaning events** and **Robot and dock error events**. With local plans enabled, **Cleaning plan events** is also exposed. A native sensor, **Last observed cleaning result**, reports the last observed end and its timestamp/partial flag. This result is runtime-local; when local history is enabled, a restart can fall back to the last retained observed session, with its outcome unverified.
- Each saved local plan gets a native **Run <plan name>** button with a stable unique ID tied to its plan ID. New plans appear without reload; editing a plan retains its ID. Deleted plans cannot execute; their old button becomes unavailable and is not recreated on reload. The registry entry can be removed manually if desired. Availability depends on current status, map and room validity. Button presses use the same guarded local plan command as the card. No new schedules or automations are created and existing schedules retain their idle-only rule.
- The event bus event `narwal_maintenance_event` contains `entry_id`, `event_type`, and event-specific data. Use Developer Tools → Events to inspect the actual payload, then use an event trigger in an automation. Native event entities provide the same event types as attributes. No raw geometry, authentication details or device serials are emitted.

| Event type | Additional data | Meaning |
|---|---|---|
| `cleaning_started` | `task_code` | Observed transition from a known non-cleaning baseline to cleaning; not replayed at startup mid-clean |
| `cleaning_ended` | `outcome`, `ended_at`, `partial` | Observed return to idle after a cleaning session; **not verified successful completion** |
| `cleaning_interruption_requested` | `command` | Stop or dock command acknowledged during cleaning; not proof of interruption |
| `error_reported` / `error_cleared` | `code`, `level` | Changes in decoded robot-reported error codes; dock/robot source and descriptions are not verified |
| `plan_result` | `plan_id`, `plan_name`, `status`, `scheduled`, `at` | Persisted attempt/acknowledgment/failure/skip; acknowledgment does not mean cleaning completed |

Plan result statuses: `attempting`, `acknowledged`, `failed_or_unconfirmed`, `skipped_overlap`, `skipped_busy`. Filter by `scheduled: true` for automatic runs. Plan names are intentionally available to local automations. No cloud history import or retrospective events. Partial sessions may be reported after disconnects; no successful completion inferred from idle. An end event can be delayed until the robot returns to idle, including after station tasks. Do not use observed ends as proof of successful cleaning. Unobserved events during downtime cannot be recovered.

Example notification trigger (use the actual entry_id from your own event payload):

```yaml
triggers:
  - trigger: event
    event_type: narwal_maintenance_event
    event_data:
      entry_id: YOUR_ENTRY_ID
      event_type: plan_result
      scheduled: true
      status: failed_or_unconfirmed
```

Frontend: Map layers opens and closes using a 260 ms measured-height animation, rotating chevron and reduced-motion support. Telemetry redraws are deferred during animations, coalesced to at most roughly one per 300 ms, preserve the outer card element and restore ancestor scroll offsets synchronously. This addresses a plausible cause of desktop scroll jumps; actual HA dashboard behavior still requires live testing. All card configs and stored plans remain compatible; no YAML changes required.

Tests: Python/JS syntax, simulated event routing/observed status/error transitions, plan button create/edit/delete/press and stale-map guards, scheduler persistence/deduplication/failure, Chromium rapid telemetry/scroll offsets/animations/reduced motion. These are simulations, not a live Home Assistant or hardware test. No private map data included.

# v0.14.2 — explicit legacy button cleanup (bundled card v0.9.2)

- Older cards: open the visual editor, click **Remove saved action button references**, then Save. The action is available even when entity registry discovery fails. It removes the six optional button fields and per-part reset references, including custom overrides, while retaining the rest of the configuration.
- No dashboard files are rewritten automatically. New auto-filled cards continue to omit button references. Native button states are unchanged. Other cards and automations may still reference buttons.

# v0.14.1 — automatic maps, refined map controls, trail and preference motion (bundled card v0.9.1)

With **Automatically refresh floor maps and saved floors** enabled, the integration loads the current map on the first fresh eligible robot status, refreshes it during active cleaning/return (30-second interval) and idle (15-minute interval), and refreshes after a reported map ID change. Saved floors are discovered automatically while idle, after map changes (five-minute minimum between attempts), and every 30 minutes. Requests are read-only, skip conflicting tasks/command locks and do not send a wake command. Failed requests retain the previous data. Explicitly disabled auto-refresh options are respected; new unset defaults are enabled. Manual refresh remains available as two compact icon buttons with accessible labels. Inactive floor previews remain read-only.

The vector map uses a two-column collapsible Map layers panel. Cleaning trail is now a thin white line with a subtle outer stroke connecting nearby observed positions. Live map broadcasts are sampled at most once a second, retained up to 600 samples, and broken across time gaps above 10 seconds or spatial gaps above 12 grid units. Static fallback is sparse; it does not represent the exact firmware cleaning trajectory. No trajectory decoding is claimed. Preferences animate both ways, with a starting height set before animating and telemetry-driven rerenders deferred until the transition completes. Reduced-motion preference is respected.

For existing cards, open the visual card editor and save the card again. Matching same-device legacy action button IDs (including resets) are removed automatically after registry discovery. Custom overrides are preserved unless explicitly removed using **Use automatic action buttons**. New card configs already use dynamic discovery. Repeat for each saved card instance, then reparse Watchman. References elsewhere (including other custom cards, scripts, automations and intentional overrides) are not modified. Normal HA button `unknown` states are not changed. No Watchman ignore settings are required for automatically discovered references.

Tests: Python/JS syntax, existing map/capability-independent rendering and registry regression tests, scheduler simulations (startup/idle/active/map-change/throttling/unsupported), Chromium map controls, trail gaps, opening/closing and rapid telemetry animation, reduced motion, safe editor migration. Actual Home Assistant/Watchman and robot behavior need live verification. No private geometry included.

# v0.13.4 — Watchman-friendly action discovery and animated cleaning preferences (bundled card v0.8.4)

The vacuum publishes a `card_buttons` attribute containing registered action button IDs for this exact device. The bundled card resolves station, map refresh, settings refresh and consumable reset buttons at runtime. New auto-filled dashboard configurations no longer save these IDs. Native button entities remain unchanged: `unknown` before their first press is normal and the card now permits these buttons, while `unavailable` or absent buttons remain disabled. Existing explicit button overrides remain supported. To migrate an existing dashboard card, open its visual editor, select **Use automatic action buttons**, then save. This removes saved action-button overrides (including reset buttons), while retaining other settings, maintenance sensor selections, labels and icons. Use the code editor to reinstate any intentional custom button override if needed. Repeat for each saved card. Reparse Watchman afterwards. Other references in dashboards or automations may still be reported; the integration neither alters Watchman settings nor falsifies entity states. No change to backend command validation or existing entity IDs.

The Clean tab animates the preferences panel height over 260 ms on first selection, collapse/expand and deselection; repeated state updates continue the transition and the system reduced-motion preference bypasses animation. Existing cleaning and schedule safeguards remain unchanged.

Tests: Python/JavaScript syntax checks, mocked registry isolation/disabled entity handling, Chromium dynamic action discovery and calls for unknown buttons, unavailable guard, preferences expansion/collapse/clear and reduced motion. Actual Home Assistant runtime and Watchman rescans still need validation.

# v0.13.3 — start cleaning during mop drying (bundled card v0.8.3)

Manual starts (selected rooms, native vacuum Start, manual saved plan runs and external HA calls) can now be attempted while the robot is docked and explicitly reports mop drying as its primary or legacy parallel task. The integration sends the existing `clean/start_clean` command once, not a force-stop or an automatic restart-drying command. Whether the robot accepts the command and resumes drying afterwards is firmware-dependent and has not been physically verified. The card indicates that drying may be interrupted and retains the v0.13.2 transient notifications and blocking explanations. Fresh status is required before and after map retrieval; mismatched map IDs, restricted rooms, abnormal water tanks for mopping, washing, dust collection, station-bag drying, paused/unknown/conflicting reported tasks and undocked states still block starts. Newer opaque task-list fields are not decoded. Persistent settings, maintenance resets and station actions retain their original guards. Internally scheduled weekly runs remain idle-only until hardware behavior is confirmed; external automations invoking manual actions use the same new start guard as the card. No entity IDs, plan storage, YAML or configuration options change. Test an attended manual room clean during drying before relying on it.

# v0.13.2 — cleaning readiness and transient messages (bundled card v0.8.2)

The Clean tab explains why starting selected rooms is blocked (fresh status, current map, dock contact or conflicting task). Selected-room preferences remain editable during dock maintenance, but starts still require a fresh idle/docked robot and pass all existing server-side validation. Routine request feedback disappears after 3.5 seconds; errors stay visible until dismissed. No change to existing cleaning commands, schedules or stored plans.

# v0.13.1 — compact Clean tab (bundled card v0.8.1)

Cleaning preferences are hidden until a room is selected, expand on first selection, and can be collapsed to a summary. Clearing selection or changing the map resets the panel. Preferences are hidden while the robot is not idle; existing cleaning commands, plans, options and entity IDs are unchanged. No new YAML or separate card installation is required.

# v0.13.0 — local cleaning plans (bundled card v0.8.0)

Enable **Enable local cleaning shortcuts and schedules (Home Assistant runs enabled schedules)** in the integration options. Requires live MQTT, experimental vacuum controls, and map/room cleaning. The new **Plans** tab automatically appears on the bundled card. Refresh the map first. Existing card YAML and entity IDs are retained; no separate frontend installation is needed.

Create up to 20 plans per robot. Select rooms in cleaning order, choose cleaning mode, suction, mop humidity and 1 or 2 passes. Save as a manual shortcut, or choose one or more weekdays and a local time (24-hour HH:MM). Weekly schedules default to disabled and must be explicitly enabled. Run, edit, pause/enable or delete plans from the card. Saving or enabling a plan in its scheduled minute will not immediately start it. Acknowledged means the start command was accepted, not that the clean completed.

The scheduler runs on Home Assistant, not in the Narwal app. It checks the current local minute, persists and verifies each attempt before issuing a start, and does not catch up or retry missed/failed/unconfirmed occurrences. Same-minute overlapping schedules are skipped after the first saved plan; a command already in progress causes the scheduled attempt to be skipped. Repeated daylight-saving minutes do not run twice. HA must be running and MQTT reachable; all starts reuse the existing fresh idle/docked, current map ID, eligible room and water-tank checks. The stored plans are retained across restarts and while the option is disabled; re-enabling the option resumes any previously enabled schedules. Removing the integration removes its plan storage. Disable equivalent official Narwal app schedules if migrating to avoid duplicate cleans. Plan metadata (including room IDs and names) is visible in vacuum entity attributes and may be recorded by HA or included in backups; it is not added to downloadable integration diagnostics.

### Automation/script example

Use the actual vacuum entity ID and plan ID (from the `local_plans` attribute in Developer Tools > States). A disabled weekly schedule remains runnable manually or from an HA automation. This uses the existing `vacuum.send_command` action and the same guarded start path as the card.

```yaml
action: vacuum.send_command
target:
  entity_id: vacuum.your_narwal_cloud_vacuum
data:
  command: run_plan
  params:
    id: YOUR_PLAN_ID
```

The other supported commands are `save_plan` (params `plan` and optional `id`), `enable_plan` (params `id`, `enabled` boolean), and `delete_plan` (params `id`). Save payloads contain `name`, `map_id`, ordered `rooms` (integer IDs), `mode` (Vacuum, Mop, Vacuum and mop, Vacuum then mop), `fan` (1–5), `humidity` (1–3), `passes` (1 or 2), `days` (0 Monday to 6 Sunday), `time` (HH:MM or null), `enabled` (boolean). Manual plans use empty days, null time and false enabled. The backend validates and persists these values; arbitrary MQTT is not exposed.

This release does not import official Narwal shortcuts/schedules, run when HA is offline, create native HA automation entities, change floors automatically, or retry failed starts. Python/JS syntax, mocked schedule lifecycle, validation, same-minute overlap, repeated DST minute, duplicate prevention after reload, busy lock, no catch-up and disk-write failure tests passed. Chromium tested create/edit/pause/enable/run/delete and service payloads using simulated HA states. No real HA runtime or physical scheduled clean was tested. Start with a manual plan and then one near-term schedule while supervising the robot.

---

## v0.12.0 — experimental advanced settings (bundled card v0.7.0)

Based on a successful read-only `config/get` test on Flow 2 Compact Station. Enable **Enable experimental robot and dock settings** in the integration options (requires live MQTT). A fresh configuration read automatically discovers up to 21 native switch, select and number entities, grouped into Dock, Robot and Carpet settings in the bundled card. Existing card YAML works without new settings entity mappings; optionally use the card editor's auto-fill to configure the Refresh robot settings button. Settings refresh every 15 minutes when fresh robot status and an MQTT response subscription are available, or manually via the button. No configuration changes are sent automatically.

Changes require fresh idle/docked robot status, no conflicting known or unknown parallel task, an allowlisted value and distinct verified protocol read/write field mappings. One `config/set` request is sent and followed by `config/get` read-back. If the requested value is missing or different, the change is reported as unverified rather than assumed successful. Some firmware may omit default false or zero values: these remain unknown, not false. After a restart a setting that is never returned will not be newly discovered until the robot reports it; existing entity registry entries are not deleted. Settings may be temporarily unavailable after MQTT disconnection or expiry. Child lock, do-not-disturb, obstacle avoidance and ambiguous/safety-related fields are not writable in this release. No schedule or official history import changes.

Validation: Python/JS syntax, 128 synthetic protocol/action assertions, Chromium settings UI and five simulated Home Assistant service payload checks. No full Home Assistant runtime or physical configuration writes tested. Test voice volume first while idle and docked, then check the official app before testing other settings. This release preserves entity IDs and bundles the frontend as in v0.11.0.

# Narwal - Cloud v0.10.0 — capability discovery

With live MQTT enabled, the integration reads `common/get_feature_list` once fresh status is available. It refreshes every six hours after success, and retries failed discovery no more often than every 15 minutes while fresh status is available. No wake or physical command is sent. A timeout retains previously observed flags for the current runtime. Missing fields mean unknown. The new diagnostic sensor **Detected capabilities** exposes flags, field numbers, last success and last error; vacuum attributes also expose the flags. Explicit `single_dry_mop: false` disables the standalone dry button/command. Existing entities and opt-in settings are retained. Other flags are informational until verified; feature flags do not establish compatibility with every command or model. Maintenance counters expose semantic part icons; numeric part codes are not guessed.

Schedule retrieval and official history import remain deferred. No full HA or physical test is implied.

---

# Narwal - Cloud v0.9.2 — room names and map styling

Room labels prefer a user override scoped to the current map ID, then the reported custom name, then a known Narwal built-in room type (including its instance index). Unknown types retain `Room <id>`. Refresh the map after updating. This does not rename anything in Narwal's app.

Optional room overrides are entered in the integration options as JSON, for example `{"77":{"1":"Kitchen","2":"Dining room"}}`. Replace 77 with your actual map_id from the Floor map image attributes. Overrides are omitted from diagnostics. Existing saved maps retain old labels until refreshed. The renderer uses a softer blue/lavender/green palette and room outlines. Vacuum attributes expose fresh drying progress/remaining seconds and station contact/tank information for the dashboard. No new command permissions or entity IDs are introduced. Physical runtime and Flow 2 room-type values still require verification.

---

# Narwal - Cloud

**Release: v0.9.1**

Independent Home Assistant custom integration for Narwal cloud consumable counters and diagnostics. Tested by the initial user on a Narwal Flow 2 in Home Assistant. Other models, long-running polling and recovery have not yet been broadly verified. This is an unofficial community integration.

The integration was previously named Narwal Maintenance. Its internal domain remains `narwal_maintenance` to preserve configuration and entity identifiers.

## What's new in v0.9.1 — enhanced floor map

- The v0.9.0 static map was verified on the initial user's Flow 2. v0.9.1 adds room labels (custom name or room ID), colored active room highlighting when matching telemetry is available, red restricted rooms and supported region polygons, reported dock/robot markers, and higher-resolution nearest-neighbor rendering. The raw map orientation is unchanged. Position and region coordinates still need to be checked on Flow 2; missing or out-of-bounds coordinates are omitted. No map edits are sent.
- Enable **Automatically refresh map during cleaning (every 30 seconds)** to request a read-only snapshot while the robot is actively cleaning or returning. It skips busy command locks, paused and idle tasks; there is no automatic wake. Failed refreshes keep the previous map. The purple trail is a bounded set of observed robot position samples (not an exact continuous route). It resets for a new observed cleaning task or a changed map geometry. Manual refresh remains available.
- Enable **Keep last floor map on disk (private home layout)** to persist the last rendered PNG and room metadata in Home Assistant's local storage. Both options default off. A restored map is marked cached and retains its original timestamp; turning caching or maps off, or removing the config entry, removes this stored copy. Home Assistant's Recorder and backups may retain earlier map metadata independently. The raw compressed map is not saved or included in shared diagnostics. Fresh map and status validation remain required for every new room clean.
- Image attributes now expose normalized room label centers for a separate custom card (`Narwal Cloud Card` v0.1.0), along with map timestamp, optional robot/dock positions and cached state. Existing unique IDs, HACS root layout, history and controls remain unchanged. Pillow is required for map rendering.
- Test the enhanced renderer and room selection manually. Offline validation uses synthetic map data; physical robot positions, active room, and commands are not confirmed by the new code yet.

## What's new in v0.9.0 (combined v0.7–0.9 milestones)

All new features are opt-in, require live MQTT, and preserve existing unique IDs. This is a regular release, but the new commands and map decoding are experimental and not live-tested on Flow 2. Keep a backup and test manually before automation.

### Maintenance reset (experimental)
- Enable **experimental maintenance reset buttons**. Buttons are created only for timed cloud consumables that advertise reset support and have an exact recognized English part name with an unambiguous MQTT replacement enum: station bag, dust-bin filter, side brush or main/roller brush (specific aliases in `advanced_protocol.py`). Unsupported or ambiguous names do not get a reset button; no guessed crawler-mop, detergent or station-filter mappings.
- Press only after physically replacing the matching part. This permanently changes maintenance records; HA button presses do not provide a confirmation dialog. Configure dashboard confirmation if exposing them. Fresh idle/docked status and current nonzero cloud counter required. Sends one `consumable/reset_consumable_info` request, never retries the mutation. A correlated reply alone does not prove reset success; a new cloud read must show the matching usage counter decreased. If verification fails, check the app before retrying. Cloud synchronization and MQTT versus REST reset semantics remain unverified on Flow 2.

### Static map and room cleaning (experimental)
- Enable **experimental map and room cleaning**. Press **Refresh floor map** while the robot is awake. The Floor map image entity renders a bounded compressed grid when recognized. It is a static, raw-orientation room-color preview, not a live trajectory or exact app map. No pose markers, map editor, room-name overlays, or polygon no-go visualization. Room restrictions are respected in the start payload, and actual robot firmware must enforce no-go polygons. The image and room metadata are kept in memory only and excluded from shared diagnostics. If the map format is unsupported, room metadata may still be available while image is unavailable. No background map polling.
- Enable **experimental vacuum controls** as well to start cleaning. Native Start resumes a paused clean, otherwise starts eligible rooms in Vacuum and mop mode using current reported suction/humidity, one pass. **This changes Start behavior only when map controls are enabled.** Verify intended rooms and mode before pressing Start. Whole-room restrictions are excluded conservatively across modes; unknown restriction encoding, unavailable/mismatched map ID, unknown preferences, or non-idle/non-docked state block new starts. Mopping also requires normal water tanks. A new map and fresh base status are requested before each start; no command retries or optimistic task changes.
- HA versions supporting native `vacuum.clean_area` can map HA areas to Narwal segments (map-qualified IDs). Reconfigure area mapping if rooms are changed. Alternatively, `vacuum.send_command` with command `clean_rooms` takes `params.rooms` (list of actual integer room IDs), `params.map_id` (current map ID), optional `mode` (Vacuum, Mop, Vacuum and mop, Vacuum then mop), `fan` (1–5), `humidity` (1–3), `passes` (1 or 2). Read room IDs and map ID from vacuum attributes after pressing Refresh floor map; never guess. Example using placeholders that must be replaced:

```yaml
action: vacuum.send_command
target:
  entity_id: vacuum.your_cloud_vacuum
data:
  command: clean_rooms
  params:
    map_id: 123  # replace with current map_id
    rooms: [4]  # replace with actual permitted room IDs
    mode: Vacuum
    fan: 3
    passes: 1
```

### Local cleaning history
- Enable **local observed cleaning history**. Four sensors report observed cleaning sessions, summed observed area and elapsed cleaning duration for retained records, and last observed cleaning end. Most recent 10 records appear in the observed sessions sensor attributes; up to 100 records persist in HA storage across restarts. Removing the integration removes its stored records. No app/cloud history import.
- Sessions are inferred from received task transitions. A record finalizes when idle is observed after a cleaning task; this does not establish that a job was successful. Area and duration are maximum observed robot counters, not estimated wall time. Missed telemetry or counter resets can undercount; partial sessions are flagged, and active sessions are not persisted during restart. No background commands are required. Totals cover retained records, not all-time robot usage.

### Verification
Offline syntax/JSON checks and synthetic protocol/history tests; no live runtime or new physical command tests. Reference: `nadavbau/narwal-integration` (MIT). Existing release notes below describe historical behavior; where different, v0.9.1 behavior above takes precedence.

## What's new in v0.6.0

- Optional cleaning preference dropdowns: **Suction preference** (Quiet, Normal, Strong, Deep, Max) and **Mop humidity preference** (Dry, Normal, Wet). Enable **experimental cleaning preferences** in Configure with live MQTT enabled. Native vacuum fan-speed control is also exposed if vacuum controls are enabled. Existing read-only sensors remain separate.
- Commands use the upstream `clean/set_fan_level` and `clean/set_mop_humidity` protobuf schemas. Each change requires a freshly requested status, an active compatible unpaused, undocked cleaning task, a recognized current preference, and a matching correlated acknowledgment. A subsequent read-only request checks the new setting. Values are never optimistically overwritten. No action is sent if the requested value is already reported. Rejected or unconfirmed changes raise a Home Assistant error; do not blindly retry.
- Dropdowns intentionally become unavailable when idle, docked, paused, or telemetry is stale, and on incompatible cleaning modes (vacuum-only for mop humidity, mop-only for suction). The read-only status sensors continue to show reported values. No preference is queued for a future run; no settings are sent on startup. Smart cleaning or multi-phase jobs may override or reject preferences. Flow 2 setting changes are not live-verified; compare with the official app before automating. No additional configuration writes, start-clean, map, reset or firmware commands added.
- Existing options, unique IDs, root-level HACS layout, and branding preserved. Two new select entities when enabled; native fan-speed feature does not add an entity.

## What's new in v0.5.0

- Optional base station buttons: Wash mop, Dry mop, Wash and dry mop, Empty dustbin. Enable **experimental base station controls** independently of vacuum controls, with live MQTT status enabled. Buttons send a single command only when pressed. A fresh status check requires a docked, idle primary task with no reported conflicting legacy parallel task. Washing requires both tanks to report normal. Newer opaque task-list fields are not decoded. The bag status field is unreliable on the tested Flow 2, so check the bag is installed before pressing Empty dustbin; codes 3/4 block the action. No automatic wake or retry. A timeout is an unknown outcome; check the app before retrying. Physical commands have not yet been live-tested on Flow 2.
- New sensors: station activity (primary task), detergent status, heavy detergent status and remaining percentage (if reported), robot/station raw error codes and levels, current cleaning area/time/progress/remaining time. The cleaning metrics use upstream field mappings; the progress scale uses the upstream 0–1 versus 0–100 heuristic and is not yet verified on Flow 2. Active tasks require fresh working status; known inactive tasks display zero. Independent concurrent station tasks are not fully decoded. Error codes are reported numerically, not translated into unsupported fault meanings.
- MQTT freshness: base readings are retained in memory for up to 30 minutes from the last valid base update during brief connection interruptions or quiet periods. Diagnostics show Fresh/Cached/Unavailable, last base status timestamp, reconnect attempts; cached sensor attributes indicate freshness. Active timers and vacuum control state require fresh telemetry. No cached status can authorize a command. Reconnect backoff increases up to 15 minutes after repeated short sessions; login refreshes on broker authentication failure. No new background physical actions or wake messages.
- Existing entity identifiers, branding, maintenance interval and options preserved. New controls default off. Optional sensors without supported data remain unavailable. Root-level HACS layout retained.
- Test manually before automating; compare sensor values with the official app. This release has offline tests, not live Home Assistant validation.

## What's new in v0.4.2

- Drying metrics now show zero whenever fresh primary task telemetry reports a recognized non-mop-drying state (including cleaning, returning to dock, idle, or washing). Missing/unknown task status, lost connection, and stale data remain unavailable; active drying still requires fresh working counters. Concurrent station drying independent of the primary task is not yet decoded. No changes to MQTT polling or controls.

## What's new in v0.4.1

- Station bag status now displays the protocol label (0 Unspecified, 1 Installed, 2 Not installed, 3 Replacement suggested, 4 Abnormal). The original entity unique ID is unchanged; `raw_code` is available as an attribute. Unknown values display as `Unknown (code)`. These labels are not verified as physical bag detection on Flow 2 and should not be used as a definitive installation warning. Automations comparing the old numeric state must be updated.
- All four drying metrics show zero when fresh base status confirms idle, even if no working-status messages are arriving. During drying, real counters still require fresh working status. Other tasks, missing counters and stale or disconnected telemetry remain unavailable. No changes to polling, availability timeouts or controls.

## What's new in v0.4.0

- Optional native Home Assistant vacuum entity. Enable both live MQTT status and experimental vacuum controls in Configure. Controls are off by default.
- Locate, pause, resume, stop and return-to-dock via the existing correlated MQTT connection. Start resumes a paused cleaning job only; starting a new job is not implemented because map/room selection has not been verified on Flow 2.
- Fresh read-only status is required before every command. Controls are restricted to idle/cleaning states and blocked during drying, washing or unknown tasks. Commands are never automatically retried or sent on startup. A timeout means the outcome is unknown; verify in the app before retrying.
- Existing maintenance and live sensor unique IDs unchanged. Drying duration sensors suggest minutes for display, while retaining native seconds.
- Physical control actions and Home Assistant runtime behavior in this release are not yet live-verified. Test manually with the official app available before automating.
- This repository uses HACS `content_in_root: true`; upload the contents of this ZIP into the repository root, preserving `brand/` and `translations/`.

## What's new in v0.3.0

- Optional live cloud MQTT sensors (enable in the integration's Configure/Options dialog; off by default).
- Battery, robot activity, station contact, charging, water tanks, dust box, suction and mop humidity, raw station bag status, four mop-drying metrics, and MQTT connection status.
- TLS MQTT v5 subscriptions, correlated read-only status requests, automatic reconnect with backoff and stale-state handling. Status is requested at startup and at most once per five minutes during a connection if no recent base-status push is received.
- Maintenance REST polling remains independent. Existing IDs are unchanged.
- Updated high-contrast wordmark branding.

Live status has been confirmed using standalone probes on a US Flow 2. The v0.3 live sensors were verified on the initial user's Flow 2 in Home Assistant; extended reconnect behavior and other robot models are not yet live-tested. MQTT broker mappings are available for US, EU, IL and CN; other regions retain maintenance functionality. No wake, start, stop, dock or settings commands are sent. Drying metrics use fresh working status during reported mop drying and show zero during recognized non-drying primary tasks. If the robot sleeps or stops broadcasting, live values may become unavailable. The station bag protocol label and raw code are not verified as physical fullness or replacement signals on Flow 2. Review redacted diagnostics when troubleshooting.

## What's new in v0.2.1

- Corrected options-flow compatibility with Home Assistant 2025.12 and newer.
- Added correctly sized PNG branding using the Narwal wordmark.

## What's new in v0.2.0

- Added bundled branding assets for Home Assistant / HACS.
- Added a configurable refresh interval via the integration **Options** dialog.
- Added downloadable, redacted diagnostics.
- Added coordinator metadata such as last successful refresh and last error to entity attributes.

## Installation

### HACS (custom repository)

1. Open HACS, then the three-dot menu and **Custom repositories**.
2. Add this project's GitHub repository URL and choose **Integration**.
3. Download Narwal - Cloud and restart Home Assistant.
4. In **Settings > Devices & services**, add Narwal - Cloud and enter your Narwal account credentials locally. Choose your region and the login endpoint that works for your account (`idass` first, then `app` if needed). Select your robot if prompted.
5. To change the polling cadence later, open the integration and choose **Configure** / **Options**.

If you already installed this component manually or via HACS, keep its existing configuration entry and entity IDs. Do not delete the separate local Narwal integration.

### Manual installation

1. Extract this ZIP on your PC.
2. Copy the integration files and `brand/` and `translations/` directories into Home Assistant's `/config/custom_components/narwal_maintenance/` (do not copy the entire ZIP to `/config/custom_components/`).
3. Restart Home Assistant.
4. Add **Narwal - Cloud** from **Settings > Devices & services**.
5. If desired, adjust the refresh interval under the integration's **Options**.

## Features

- Remaining life percentage for timed consumables.
- Remaining hours for timed consumables.
- Used hours for timed consumables.
- Scheduled maintenance due binary sensors.
- Configurable refresh interval (default 360 minutes / 6 hours).
- Downloadable redacted diagnostics.
- Bundled branding assets.

## Notes

- The integration is read-only unless experimental vacuum, station controls or cleaning preferences are explicitly enabled.
- Polling too aggressively may not provide additional value for maintenance counters; a longer interval is usually recommended.
- Credentials are stored in Home Assistant's config entry. Protect your HA backups.

## Protocol references

- https://github.com/sjmotew/NarwalIntegration/pull/65 — cloud consumables API and counters.
- https://github.com/nadavbau/narwal-integration — device discovery and authentication API.

Both projects use MIT licensing. This implementation is adapted from the standalone API probe and these public protocol references. No complete upstream integration is bundled.

License: MIT. See LICENSE for retained upstream notices. No affiliation with Narwal or Home Assistant.

### v0.9.3
- Tighter map crop with normalized overlay coordinates, lighter obstacle shading and cleaner labels. Refresh map to regenerate saved images.
- Vacuum attributes include charging status and drying duration. Recognizes explicitly decoded parallel mop-drying tasks; unknown timer values remain unavailable.
- Works with the v0.3.0 visual card editor. No entity IDs changed.

### v0.9.4 — vector maps and history charts
- Floor map image still returns the PNG for ordinary HA dashboards. The card can use the new `vector_map` attribute (version 1) to render exact closed room outlines, including holes and disconnected regions. The bounded decoder falls back to PNG if geometry is too complex. Refresh the floor map once after upgrading, including when restoring a cached older map.
- Room restrictions, labels, dock and robot positions, sampled trail and supported no-go polygons share the cropped coordinate space. Vector geometry is not a new source of furniture, carpet or live route information.
- Existing observed-session sensor exposes compact `chart_sessions` containing up to 100 retained locally observed records. Existing history storage is unchanged; no past Narwal app records are imported. Large vector and chart attributes are excluded from Recorder attribute history to avoid duplicating them.
- Compatible with card v0.4.0 and earlier PNG cards. No new entity IDs or options required; enable existing local observed history option for charts.

## v0.11.0 — bundled card v0.6.0 and advanced map discovery

Install/update the integration through Marketplace, restart Core, remove the old manually registered `/local/narwal-cloud-card.js?...` resource (or standalone card resource), then refresh the browser. The integration serves the JS at `/narwal-cloud/narwal-cloud-card.js?v=0.11.0` and registers it via the frontend module API once per Core process. Existing `custom:narwal-cloud-card` YAML is unchanged. Do not load both copies. For manual fallback, register that same URL as a JavaScript module if automatic registration fails. Browser/app cache may require a hard refresh. No credentials or map data are served by the static JS endpoint.

When automatic map refresh is enabled, optionally listen for `map/display_map` updates. Display samples are associated with the current static map only while matching recent base status reports the same map ID; DisplayMap itself has no map ID. No physical actions are sent. Positions and sample dots appear in the vector card, not in the static PNG between refreshes. Stale samples fall back to static snapshot; exact trajectory bytes remain undecoded. Supports explicit virtual walls and no-carpet-area polygons if present and valid. No-carpet areas are not detected carpet. Furniture/carpet/trajectory binary fields remain opaque; diagnostics report field counts and byte lengths only, without raw geometry. Actual hardware broadcasts, overlay coordinate semantics and frontend auto-registration require live testing.

## v0.14.0 — Advanced map management (bundled card v0.9.0)

Refresh the current floor map after upgrading. In the Clean tab, choose Discover floors (or Refresh floors) to retrieve the saved-map list using `map/get_all_reduced_maps`. It is an explicit read-only request and is not part of every map poll or scheduled clean. The list is held in memory until Core restarts; it is not stored in diagnostics or cached to disk. If other floors are returned, use the floor selector to browse their reduced room outlines. Browsing does not switch the active robot map. Switch floors in the official Narwal app and refresh the current floor map before cleaning. The preview is not a full navigation map and omits restrictions, positions and trails. Room selection/cleaning is disabled in an inactive preview; existing server-side map checks remain intact. Local plans remain associated with their original map ID and cannot automatically switch floors.

The current map and saved previews can decode observed signed grid-coordinate carpet boundaries from field 26. The vector card shows carpets by default. Vision-data field 32 includes candidate rectangular footprints (center, dimensions, optional angle), displayed only when Furniture (experimental) is enabled in Map layers. Exact object labels, orientation semantics and support across models are not yet verified; generic rectangles are used instead of invented furniture icons. Map layers can be toggled during the current card session. Raster fallback includes carpet outlines but does not have interactive layer toggles or furniture footprints. Invalid/unsupported shapes are skipped; absence of an overlay does not prove absence of an object. Saved map metadata and preview geometry are excluded from Recorder attributes, and diagnostics contain only counts. Current map caching follows the existing map cache option.

Tested offline against a real captured Flow 2 saved-map response (one map, nine room contours, four carpet outlines, five candidate vision footprints), synthetic current-map grid/overlays, and simulated Chromium card interaction including inactive-floor cleaning guards and v0.13.4 regression checks. No captured private geometry, credentials or raw diagnostic payloads are bundled. Actual Home Assistant runtime, overlay alignment against the official app, multi-floor hardware and map switching remain unverified. No new entity IDs or YAML migration are required.
