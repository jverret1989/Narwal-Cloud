# Installation & configuration

[← Project overview](../README.md)

## Install

Follow the [HACS installation steps](../README.md#installation). HACS is preferred for updates. If installing manually, download the release ZIP, extract it, and copy the integration files and runtime directories (`brand/`, `frontend_assets/`, `translations/`) to `/config/custom_components/narwal_maintenance/`. Restart HA and add Narwal - Cloud under Devices & services. Do not nest an additional repository directory inside `narwal_maintenance`.

The internal domain remains `narwal_maintenance` for compatibility with earlier installations. Keep your existing config entry when upgrading. If you also use a separate local Narwal integration, distinguish its vacuum entity from the Cloud vacuum; do not delete it just to install this component.

## Account & region

Enter the account credentials used by the official Narwal app, choose the robot's account region, and select `idass` initially; `app` is an alternate login endpoint. Available setup regions: `us`, `eu`, `de`, `cn`, `au`, `jp`, `kr`, `sg`, `il`. Live MQTT mappings are currently known for `us`, `eu`, `il`, `cn`; REST connectivity does not establish MQTT compatibility. If no timed consumables are returned for a supported region, live read-only status may be enabled automatically. Write controls remain off by default.

## Options and prerequisites

Open the integration's Configure/Options screen. The [overview table](../README.md#2-enable-the-capabilities-you-want) lists the available options. Enable live MQTT before map, history, reset, preference, station or robot settings features. Plans additionally require vacuum and map controls; map auto-refresh and disk cache require maps. Save the options, wait for entities to initialize, and use the visual card editor to auto-fill related sensors again. The maintenance interval is 15–1440 minutes; default 360. It does not set the live telemetry frequency.

If reported room names are missing or incorrect, optional room name overrides accept a JSON object mapping map IDs to room IDs and display names. Use actual IDs from the vacuum/map attributes; do not guess.

```json
{"123": {"4": "Kitchen", "5": "Living room"}}
```

## Dashboard configuration

The bundled module registers automatically at `/narwal-cloud/narwal-cloud-card.js?v=0.26.1`. Do not also load an older standalone card. Prefer the visual editor's entity discovery. The following is illustrative YAML; each entity must be replaced with your real entity ID or omitted if unsupported.

```yaml
type: custom:narwal-cloud-card
name: My Narwal
entity: vacuum.your_narwal_cloud_vacuum
map_entity: image.your_floor_map
history_entity: sensor.your_cleaning_history
battery_entity: sensor.your_battery
charging_entity: sensor.your_charging_status
drying_progress_entity: sensor.your_drying_progress
drying_remaining_entity: sensor.your_drying_remaining
history_area_unit: ft2
show_furniture: true
maintenance:
  - entity: sensor.your_dust_bag_remaining_percent
    name: Base station dust bag
  - entity: sensor.your_filter_remaining_percent
    name: Dust bin filter
```

Use `history_area_unit: m2` for square meters, `ft2` for square feet, or omit it to follow the HA unit system. Map layer choices are remembered in the browser. Action buttons are automatically resolved from the same device, including supported maintenance resets. Optional manual button overrides are supported but not needed for normal installations.

For old dashboards with Watchman warnings, open the card editor, choose **Remove saved action button references**, and save. This removes saved button overrides from that card so automatic discovery can work; it does not change existing automations. Re-add intentional overrides only if needed.

## Updating

Update through HACS, restart Home Assistant and hard-refresh your dashboard or reload the companion app/webview. Keep the config entry and entity IDs. Review the [changelog](../CHANGELOG.md) for behavior changes, particularly cached vs live sensor availability and experimental controls. If a new tab is missing, check the integration options and re-run auto-fill.

## Removing the integration

Disable any scheduled plans and related automations first. Remove the integration config entry and uninstall through HACS or remove the manual component files, then restart. Remove dashboard cards that reference it. Integration-owned plan/history/map storage is removed with the config entry; historical Recorder data and backups may remain separately.
