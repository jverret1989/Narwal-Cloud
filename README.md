# Narwal - Cloud

**Release: v0.4.2**

Independent Home Assistant custom integration for Narwal cloud consumable counters and diagnostics. Tested by the initial user on a Narwal Flow 2 in Home Assistant. Other models, long-running polling and recovery have not yet been broadly verified. This is an unofficial community integration.

The integration was previously named Narwal Maintenance. Its internal domain remains `narwal_maintenance` to preserve configuration and entity identifiers.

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

- The integration is read-only unless experimental vacuum controls are explicitly enabled.
- Polling too aggressively may not provide additional value for maintenance counters; a longer interval is usually recommended.
- Credentials are stored in Home Assistant's config entry. Protect your HA backups.

## Protocol references

- https://github.com/sjmotew/NarwalIntegration/pull/65 — cloud consumables API and counters.
- https://github.com/nadavbau/narwal-integration — device discovery and authentication API.

Both projects use MIT licensing. This implementation is adapted from the standalone API probe and these public protocol references. No complete upstream integration is bundled.

License: MIT. See LICENSE for retained upstream notices. No affiliation with Narwal or Home Assistant.
