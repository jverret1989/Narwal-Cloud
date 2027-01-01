<div align="center">
  <img src="brand/icon@2x.png" width="112" alt="Narwal Cloud integration icon">
  <h1>Narwal – Cloud</h1>
  <p><strong>Bring your Narwal robot vacuum into Home Assistant.</strong></p>
  <p>Interactive maps · Room &amp; zone cleaning · Dock controls · Maintenance · History · Schedules</p>
  <a href="https://github.com/jverret1989/Narwal-Cloud/releases"><img alt="GitHub release" src="https://img.shields.io/github/v/release/jverret1989/Narwal-Cloud?label=release&color=626fe8"></a>
  <img alt="HACS custom integration" src="https://img.shields.io/badge/HACS-Custom-41BDF5">
  <img alt="License MIT" src="https://img.shields.io/badge/License-MIT-green">
  <img alt="Development status" src="https://img.shields.io/badge/status-early%20testing-orange">
  <br><br>
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=jverret1989&repository=Narwal-Cloud&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open repository in HACS"></a>
  <p><a href="#installation">Installation</a> · <a href="#dashboard-walkthrough">Dashboard</a> · <a href="#compatibility">Compatibility</a> · <a href="docs/automations.md">Automations</a> · <a href="docs/troubleshooting.md">Troubleshooting</a></p>
</div>

## Overview

**Narwal – Cloud** is an independent, unofficial custom integration for Home Assistant. It connects to the Narwal cloud using your own Narwal account and exposes robot telemetry, consumable life, optional robot commands, cleaning history and settings as Home Assistant entities. The included dashboard brings these capabilities together in an app-style interface designed for phones, tablets and desktops.

Unlike a dashboard that only starts and stops a vacuum, Narwal – Cloud aims to make day-to-day cleaning management available directly inside Home Assistant. Use the interactive map to pick rooms, configure cleaning preferences, see reported progress, create reusable cleaning plans, and build automations around robot activity and maintenance.

<table>
<tr><td align="center"><strong>Ready to clean</strong></td><td align="center"><strong>Active cleaning</strong></td></tr>
<tr><td align="center"><img src="docs/images/clean-idle.png" width="320" alt="Idle cleaning dashboard with interactive floor map"></td><td align="center"><img src="docs/images/clean-active.png" width="320" alt="Active cleaning dashboard with progress, path, room assignment and controls"></td></tr>
</table>

*Dashboard previews in this guide are rendered from the actual v0.26.1 card with fictional robot telemetry and a sample floor plan. Home Assistant icons and theme are approximated in the preview environment; your device and dashboard may look different.*

> [!IMPORTANT]
> This is an early-stage community project, not an official Narwal integration. The Narwal Flow 2 is the development device; advanced commands and newer releases have varying levels of physical-device validation. Other models need testers. Physical controls are opt-in. Check the model notes for community-tested features and experimental commands. Test each new command while supervising the robot before using it unattended.

## Features at a glance

| Capability | What you can do |
| --- | --- |
| **Live status** | Monitor activity, battery, charging, tanks, connection freshness and reported cleaning/drying progress. |
| **Interactive maps** | View supported raster/vector maps, room names, robot/dock positions, furniture, carpets, restrictions and reported paths. |
| **Room cleaning** | Select rooms in order; choose vacuum, mop, vacuum and mop, or vacuum then mop when supported. |
| **Individual room preferences** | On Flow 2, customize each room in a shared vacuum-and-mop job. On Freo Z Ultra, choose Vacuum or Mop per room, set suction or humidity, and select 1–3 cycles and Standard or Intensive coverage. |
| **Zone cleaning** | Draw, move and resize up to two separate rectangular zones on supported active maps. |
| **Robot controls** | Pause, resume, stop, dock and locate where supported; use [Clear paused job](docs/troubleshooting.md#paused-while-docked) to end a paused clean at the dock. |
| **Base station** | View tank and contact status, wash/dry mop and empty dustbin where supported. |
| **Maintenance** | Track timed consumable life, remaining/used hours and maintenance due; check experimental replacement resets against cloud usage. |
| **Cleaning history** | Native cloud records and statistics, period charts, locally observed fallback, room pass activity and recent locally captured maps. |
| **Advanced settings** | Model-dependent dock, robot and carpet settings. |
| **Cleaning plans** | Up to 20 reusable shortcuts or weekly schedules per robot, managed by Home Assistant. |
| **Automations** | Native entities, plan buttons, guarded commands, timestamps and events for custom HA workflows. |
| **Reliability** | Bounded reconnect and read-only retry logic, freshness indicators and downloadable redacted diagnostics. |

Features depend on the model, firmware, account region, reported capabilities and enabled integration options. Since v0.28.0, detailed cleaning preferences are supplied by a per-product profile. Flow 2 supports configured whole-home cleaning. Freo Z Ultra and Freo X Ultra have separate room controls. Unknown products can report telemetry, maps and existing guarded basic controls where available, but configured room/zone starts, schedules and live preference writes are blocked until verified. See [compatibility](#compatibility) and the [detailed feature guide](docs/features.md).

## Compatibility

In the card, open Settings → About Narwal – Cloud to see the product ID, active profile, and integration/card versions. Download Home Assistant diagnostics to report capability evidence (review before sharing).

| Robot | Status |
| --- | --- |
| Narwal Flow 2 | Development model; partial real-device validation, ongoing testing |
| Narwal Flow | Not verified; testers welcome |
| Freo Z Ultra (`hEA7OEshlx`) | **Community-tested** [room cleaning](docs/features.md#freo-z-ultra-room-cleaning), Assist vacuuming and [individual settings](docs/features.md#individual-room-settings). Tests include 3× vacuuming, Standard and Intensive coverage, mixed Vacuum and Mop rooms, and manual and scheduled plans. A [tester](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8256673035) reported successful single-room and mixed-mode multi-room [manual Freo Mind runs](docs/features.md#freo-mind-manual-trial). [Saved Freo Mind plans and schedules](docs/features.md#freo-mind-plans-and-schedules-experimental) are experimental. [Assist mopping via the blueprint](docs/features.md#explicit-mopping-by-voice) is also community-tested. [Maintenance resets](docs/features.md#freo-z-ultra-maintenance) remain experimental. Ordinary Start remains resume-only. |
| Freo X Ultra (`EHf6cRNRGT`) | [Community report #3](https://github.com/jverret1989/Narwal-Cloud/issues/3) confirms US login, consumables, telemetry, errors, maps, history and settings reads. [@noanflaherty tested single-room Vacuum and Vacuum and mop](https://github.com/jverret1989/Narwal-Cloud/pull/5). |
| Freo X Plus (`3rIGshGNAj`) | [Two US units](https://github.com/jverret1989/Narwal-Cloud/issues/6) reported maps, room lists, basic status and consumables. The [single-room vacuum trial](docs/features.md#freo-x-plus-vacuum-trial) is off by default. Live update recovery needs hardware testing. Charging status may be unavailable. |
| Freo Z, Z10 series and Freo X | Not verified. Testers welcome. |
| Other Narwal models | Unknown; testers welcome |

A successful login does **not** guarantee that maps, station controls or advanced commands work on a particular robot. Capabilities are discovered from the cloud and reported telemetry; missing fields are not interpreted as supported features. REST account setup lists several regions; live MQTT broker mappings are currently known for `us`, `eu`, `il`, and `cn`. Other regions may have limited or unavailable live functionality.

### Flow 2 starts during mop drying

The [Flow 2 drying check](docs/features.md#flow-2-starts-during-mop-drying) now recognizes a paused background task 19 alongside confirmed mop drying. The robot decides whether to accept the start. Scheduled jobs still follow their drying policy.

### Freo X Ultra testing

For product ID `EHf6cRNRGT`, the optional [room cleaning and Assist trial](docs/features.md#freo-x-ultra-room-cleaning-and-assist) offers independent dashboard and Home Assistant area controls. Both default off. Assist testing is still needed. Freo Pro requires separate identification and verification.

On firmware `v01.09.01.00`, the [issue #3 tester](https://github.com/jverret1989/Narwal-Cloud/issues/3) reported **Vacuum and mop** and **Vacuum then mop**, each with Freo Mind or Custom settings. Custom offers Noise Reduction, Standard, Turbo and Max suction, plus Slightly dry, Standard and High mop humidity.

[Issue #3](https://github.com/jverret1989/Narwal-Cloud/issues/3#issuecomment-8165854093) confirms multi-room Vacuum and mop. The suction reading can take a couple of minutes to update. Try [optional suction and humidity, local plans and mapped voice mopping](docs/features.md#freo-x-ultra-room-cleaning-and-assist) under supervision. Check room IDs before starting, especially when app names are missing.

## Installation

### 1. Install through HACS (recommended)

Requirements: a running Home Assistant installation, HACS, internet access, and a Narwal account with a robot already configured in the official app. Use an up-to-date Home Assistant version; a minimum Core version has not yet been formally validated.

1. Open HACS and select **Custom repositories** in the three-dot menu.
2. Add `https://github.com/jverret1989/Narwal-Cloud` as an **Integration** (or use the HACS button at the top).
3. Download **Narwal – Cloud** and restart Home Assistant.
4. Open **Settings → Devices & services → Add integration** and search for **Narwal - Cloud**.
5. Enter your Narwal account email and password, select the account region, and start with the `idass` login endpoint. If login fails after verifying credentials and region, try `app`.
6. Select your robot if prompted.

**Usually sign in with an email code?** This integration requires a reusable password. In the Narwal app, tap your account ID and look for a password option, or use **Forgot password** if available. Complete email verification in the app. See [account setup reports](https://github.com/jverret1989/Narwal-Cloud/issues/1).

### 2. Enable the capabilities you want

The initial setup focuses on consumable monitoring. For the full dashboard, open **Settings → Devices & services → Narwal – Cloud → Configure**.

| Integration option | Enable for |
| --- | --- |
| Live MQTT status | Live telemetry; prerequisite for optional controls |
| Experimental vacuum controls | Vacuum entity and robot actions; required for the custom card |
| Experimental map and room cleaning | Maps, room selection and supported zones; pair with vacuum controls for cleaning |
| Automatically refresh floor maps and saved floors | Automatic map updates; requires map access |
| Experimental base station controls | Wash/dry/empty controls |
| Experimental cleaning preferences | Live preference selectors where supported |
| Cleaning history (cloud and local fallback) | History tab and relevant automation events |
| Keep last floor map on disk | Cached maps and, with history enabled, up to three recent captured paths; stores private floor geometry locally |
| Experimental maintenance reset buttons | Opt-in replacement commands with cloud verification and local HA reminders |
| Experimental robot and dock settings | Settings tab and supported configuration entities |
| Local cleaning shortcuts and schedules | Plans tab; requires live MQTT, vacuum and map controls |

The maintenance polling interval defaults to six hours (360 minutes). Live status uses MQTT rather than this maintenance interval. Start with monitoring and enable experimental write controls gradually.

### 3. Add the included dashboard card

No separate HACS frontend download is required. The integration serves and registers its own card JavaScript.

1. Open a Home Assistant dashboard and select **Edit dashboard → Add card**.
2. Search for **Narwal Cloud Card** in the card picker.
3. Choose the Narwal **Cloud vacuum** entity in the visual editor.
4. Related entities are automatically populated. Use **Auto-fill all related entities** after enabling additional integration features.
5. Save the card. Refresh the floor map while the robot is idle if it is not visible yet.

For a minimal manual card configuration:

```yaml
type: custom:narwal-cloud-card
entity: vacuum.your_narwal_cloud_vacuum
```

Replace the placeholder with your real entity. This minimal example shows only basic functionality; use the visual editor to discover the actual map, history and maintenance entities. For full manual configuration, see [setup and configuration](docs/setup.md).

## Dashboard walkthrough

**v0.28.1:** The Home Assistant Add Card picker shows a sample dashboard with a fictional map before a vacuum is configured. All v0.28.0 model-specific controls and safeguards are retained.

**v0.27.4:** Edit saved plans inline, inside the selected schedule card. **v0.27.3 (experimental):** Explicit AI Smart Cleaning (Freo Mind) flags for custom vacuum-and-mop room tasks. Off by default; mapping is unverified on Flow 2. Test supervised before scheduling. **v0.27.2:** Compact saved plan cards with single-row actions and expandable details. **v0.27.1:** Interactive schedule map, compact preference icons and four selectable Flow 2 suction levels. **v0.27.0:** Flow 2 app labels, 1–3 vacuum-and-mop room cycles and Standard/Intensive coverage precision (experimental). See the [feature reference](docs/features.md#cleaning-rooms). The screenshots below are from v0.26.1; the preference controls have since been updated.

### Clean — interactive maps and cleaning

<table><tr><td width="48%"><img src="docs/images/room-selection.png" width="320" alt="Selected rooms and expanded cleaning preferences"></td><td valign="top">
<strong>Start a room clean</strong><br><br>
1. Open <b>Clean</b> and choose <b>Rooms</b>.<br>
2. Tap rooms on the current map in the desired cleaning order, or choose <b>All rooms</b>.<br>
3. Open <b>Cleaning preferences</b> and choose the settings supported by your model.<br>
4. On Flow 2, use <b>Individual rooms</b> in vacuum-and-mop mode. On Freo Z Ultra, choose <b>Room settings → Individual · 3× &amp; coverage</b> to customize each room.<br>
5. Press <b>Start selected rooms</b> and confirm.<br><br>
During a clean, reported area, time, progress and room assignments appear. They disappear when idle to keep the card compact. Use Pause, Resume or Stop &amp; dock when available.
</td></tr></table>

**Freo Z Ultra plans.** The [individual room controls](docs/features.md#individual-room-settings) are also available in **Plans**. In [@panste13’s v0.28.25 test](https://github.com/jverret1989/Narwal-Cloud/issues/4#issuecomment-8198505324), a saved plan retained two Standard vacuum passes in one room and one Intensive mop pass in another. The tester reported matching results for manual and scheduled runs. Try your plan manually and check the room order in the Narwal app before enabling a schedule.

**Zone cleaning:** choose **Zones**, drag a rectangle inside an unrestricted room, then move or resize it as needed. Add a second nonoverlapping rectangle if supported. On Flow 2, choose Vacuum, Mop, Vacuum then mop, or Vacuum and mop for both rectangles. Test each new mode before scheduling. Supervise the first run. Use **Save zone as plan** to reuse a verified zone.

**Map layers:** expand Map layers to toggle room names, furniture, carpets, restrictions, cleaning trail and robot/dock markers. Saved floors can be viewed when available; switch the robot's actual floor in the official Narwal app before cleaning. This integration does not edit maps or activate another floor.

### Dock — base station

<table><tr><td width="48%"><img src="docs/images/dock.png" width="320" alt="Base station status, water tanks and maintenance actions"></td><td valign="top">
Monitor station activity, charging contact and clean/dirty water tanks. Supported actions include <b>Wash mop</b>, <b>Dry mop</b>, <b>Wash &amp; dry</b> and <b>Empty dustbin</b>. The card displays a confirmation before sending an action.<br><br>Controls depend on fresh robot status and station readiness. Check the physical tanks and dust bag before running maintenance. Drying progress and remaining time are shown when the robot reports them.
</td></tr></table>

### Parts — maintenance and consumables

<table><tr><td width="48%"><img src="docs/images/parts.png" width="320" alt="Remaining life bars for consumable parts"></td><td valign="top">
See the remaining percentage and hours of cloud-reported timed consumables, such as filters, brushes, mop components and station bags. Actual parts vary by robot.<br><br>Supported reset buttons appear only when the option is enabled and the component has a recognized reset mapping. <b>Replace the physical part first</b>, then reset its counter and verify the new value in the official app. A missing reset button is intentional for unsupported parts.<br><br>Use maintenance entities in HA to create low-life notifications.
</td></tr></table>

#### Experimental replacement resets

Where supported, the Dust Bin Filter, Side Brush, Main/Roller Brush and Station Bag buttons send one replacement command. On Freo Z Ultra, reset the main brush in the Narwal app after replacement. **Consumable reset diagnostics** shows the cloud readings before and after the attempt. Check the Narwal app to confirm the result on your robot. If the result is unconfirmed or another counter changed, do not repeat the command. See [how verification works](docs/features.md#consumable-reset-diagnostics).

#### Flow 2 station filter

After servicing the Base Station Replaceable Cleaning Filter, use **Reset in HA** to restart the local Home Assistant reminder. This leaves the Narwal app timer and robot reminders unchanged. To reset the cloud timer, use **Parts and Consumables** in the Narwal app, then press **Refresh cloud consumables** in Home Assistant to verify the reading.

The experimental Wash Ribs button was removed in v0.28.12. On the Flow 2 Compact Station it cleared maintenance ID 4 while filter usage stayed at 1,764 seconds. See the [station filter findings](docs/flow-2-filter-reset.md).

### History — statistics and recent activity

<table><tr><td width="48%"><img src="docs/images/history.png" width="320" alt="Cleaning history totals, period chart and expandable details"></td><td valign="top">
See reported total area, cleaning time and session counts, and switch between week, month and year views. Browse earlier periods with the chart navigation.<br><br>Expand <b>Latest cleaning record</b>, <b>Room cleaning activity</b>, <b>Recent cleaning maps</b> or <b>Task records</b> when available. Native cloud history takes precedence over locally observed fallback records.<br><br>Recent cleaning maps require local map caching and history; they are paths captured by Home Assistant, not imported historical cloud maps or proof of coverage.
</td></tr></table>

### Settings — robot, dock and carpet

<table><tr><td width="48%"><img src="docs/images/settings.png" width="320" alt="Expandable robot, dock and carpet settings"></td><td valign="top">
Expand the settings group you want to use. Depending on the robot, options can include mop drying intensity, washing frequency, automatic detergent, dust collection, voice volume, dirt detection and carpet behavior.<br><br>Settings are discovered from reported values rather than assumed for every model. Writes require appropriate idle/docked status and read-back verification. Use <b>Refresh settings</b> to request the latest configuration.
</td></tr></table>

### Plans — shortcuts and weekly schedules

<table><tr><td width="48%"><img src="docs/images/plans.png" width="320" alt="Scheduled cleaning plan and manual shortcut with action buttons"></td><td valign="top">
1. Open <b>Plans → New cleaning plan</b>.<br>
2. Name the plan, tap rooms on the interactive floor map in cleaning order and configure preferences. If map geometry is unavailable, a room list is provided. For a zone, create it from the Clean tab instead.<br>
3. Save it as a manual shortcut, or add a weekly schedule with days and local time.<br>
4. Run manually and verify the behavior before checking <b>Enable schedule</b>.<br><br>Run, edit, pause/enable or delete saved plans. Each plan can be exposed as an HA button for automations. Optional busy/missed recovery applies only when a command is known not to have been sent.
</td></tr></table>

Plans run in Home Assistant, not in the Narwal app. Home Assistant must be running; equivalent official-app schedules should be disabled if migrating to avoid duplicate jobs. Acknowledgment, reported pass end and observed task end do not establish successful cleaning.

## Home Assistant automations

Because the integration exposes native Home Assistant entities, you can create automations for low consumable life, robot activity, status changes and cleaning plans. For example, to run a saved plan by its stable ID:

```yaml
action: vacuum.send_command
target:
  entity_id: vacuum.your_narwal_cloud_vacuum
data:
  command: run_plan
  params:
    id: YOUR_PLAN_ID
```

Find the plan ID in the vacuum entity's `local_plans` attribute in **Developer tools → States**. Replace both placeholders with your values. Test manually before scheduling. See [automation examples and event semantics](docs/automations.md) for room cleaning, plan execution and error notifications.

## Privacy and reliability

- Uses Narwal cloud authentication, cloud API requests and MQTT; this is not a local-only integration and internet/cloud availability matters.
- Account credentials are stored in Home Assistant's configuration entry. Protect your backups and never include credentials or tokens in issue reports.
- Map caching is opt-in. Private floor geometry and room metadata may be present in HA storage, Recorder or backups. Review any logs, screenshots and diagnostics before sharing.
- Brief interruptions can retain bounded cached readings; live activity and charging require fresh telemetry. Commands are gated by current state. Unknown physical-command outcomes are not automatically retried.
- No automatic camera access, native schedule import, automatic floor switching or verified cleaned-area coverage is included.

## Help, feedback and development

- [Installation and configuration guide](docs/setup.md)
- [Full feature and usage reference](docs/features.md)
- [Home Assistant automation examples](docs/automations.md)
- [Troubleshooting and diagnostics](docs/troubleshooting.md)
- [Release history](CHANGELOG.md)
- [Report a bug or request a feature](https://github.com/jverret1989/Narwal-Cloud/issues)
- [Download releases](https://github.com/jverret1989/Narwal-Cloud/releases)

Feedback from other robot models is especially valuable. Include the model, firmware, HA Core version, integration version, account region, enabled options, expected behavior and sanitized diagnostics if relevant. Do not post private floor layouts or account details.

If the project is useful to you, consider starring the repository to help other Narwal owners discover it.

## Credits and license

Distributed under the [MIT license](LICENSE). See [third-party notices](THIRD_PARTY_NOTICES.md) for protocol and implementation references. Narwal and Home Assistant are separate projects and their names belong to their respective owners. This integration is independent and is not endorsed by either.
