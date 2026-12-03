# Narwal - Cloud

**Early release: v0.1.1**

Independent Home Assistant custom integration for read-only cloud consumable counters. Tested by the initial user on a Narwal Flow 2 in Home Assistant. Other models, long-running polling and recovery have not yet been verified. This is an unofficial community integration.

The integration was previously named Narwal Maintenance. Its internal domain remains `narwal_maintenance` to preserve configuration and entity identifiers. Existing device and entry titles may still include Maintenance. Version 0.1.1 is a display-name and repository-metadata update; the Python code is unchanged.

## Installation

### HACS (custom repository)

1. Open HACS, then the three-dot menu and **Custom repositories**.
2. Add this project's GitHub repository URL and choose **Integration**.
3. Download Narwal - Cloud and restart Home Assistant.
4. In Settings > Devices & services, add Narwal - Cloud and enter your Narwal account credentials locally. Choose your region and the login endpoint that works for your account (try `idass` first, then `app` if necessary). Select your robot if prompted.

If you already installed this component manually, keep its existing configuration entry and entity IDs. HACS downloads the same component domain. Do not delete the separate local Narwal integration.

### Manual installation

1. Back up Home Assistant. Extract this ZIP on your PC.
2. Copy `custom_components/narwal_maintenance` into Home Assistant's `/config/custom_components/` using Samba or another file transfer method. Do not change `custom_components/narwal`.
3. Restart Home Assistant. Open Settings > Devices & services > Add integration > Narwal - Cloud.
4. Choose your account region and login endpoint (try `idass` first, then `app` if necessary), and enter your Narwal credentials directly in Home Assistant. Choose the robot if prompted.
5. Open the new maintenance device and look under Diagnostics. Expect four entities per timed component (28 for the seven counters in the test): life percentage, remaining hours, used hours, scheduled maintenance due.

Polls every six hours. Invalid/missing values do not become zero; a failed refresh makes the sensors unavailable. Maintenance due is a timer threshold, not a physical fullness measurement. The integration does not reset counters or control the robot. Credentials are stored in Home Assistant's config entry (not encrypted by this component); protect your configuration and backups. Tokens are held in memory and login is retried once on recognized token errors. If login changes, remove and re-add this test integration.

To force a refresh, reload the integration. If setup fails, check Settings > System > Logs for `custom_components.narwal_maintenance`; redact credentials, tokens and device IDs before sharing. To uninstall, remove its config entry, delete only the `narwal_maintenance` directory, then restart.

## Protocol references

- https://github.com/sjmotew/NarwalIntegration/pull/65 — cloud consumables API and counters.
- https://github.com/nadavbau/narwal-integration — device discovery and authentication API.

Both projects use MIT licensing. This test implementation is adapted from the standalone API probe and these public protocol references. No complete upstream integration is bundled.

License: MIT. See LICENSE for retained upstream notices. No affiliation with Narwal or Home Assistant. Custom repository installation does not imply listing in the default HACS catalog.
