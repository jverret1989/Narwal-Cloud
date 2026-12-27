# Troubleshooting & reporting issues

[← Project overview](../README.md)

| Symptom | What to check |
| --- | --- |
| Cannot find integration | Confirm HACS custom repository category is Integration, downloaded successfully, and HA restarted. |
| Login failed / no devices | Check official app account, region, internet access and login endpoint (`idass`, then `app`). Avoid repeated login attempts. |
| Narwal emails a sign-in code | Use the Narwal app's account ID or password recovery option to set a password if offered. Enter that password in Home Assistant. One-time codes are unsupported. |
| No Cloud vacuum entity | Enable live MQTT and experimental vacuum controls; check that the entity is not disabled. Other models/regions may not report supported status. |
| Card not in picker / custom element missing | Restart HA and hard-refresh the browser. Remove duplicate old standalone card resources if present. |
| No map | Enable map controls, select correct Cloud vacuum/map entities, refresh while idle and check fresh MQTT status. Unsupported map formats may not render. |
| Missing Dock, Parts, History, Settings or Plans tab | Enable the relevant options, wait for entities, and auto-fill the visual card editor again. Features depend on detected model support. |
| Rooms named Room 1, etc. | Refresh the map, confirm names in the app and optionally set room-name overrides using the actual map/room IDs. |
| Zones unavailable | Verify active vector grid, map match, reported mop/tank capability and fresh readiness. Saved-floor previews cannot start cleaning. |
| Start or maintenance control disabled | Check connection freshness, robot idle/docked status, tanks, map and current task. Do not bypass readiness checks. |
| Map loads but Start only resumes | On models without a verified cleaning profile, start a new job in the Narwal app. A working map alone does not enable room starts, zones, preferences or plans. Include the Product ID sensor value and firmware version in compatibility reports. |
| Empty dustbin returns result 27 | The [protocol result](https://github.com/nadavbau/narwal-integration/blob/01fda8680f6af9fa6fd90542051b5750a78e7d2c/custom_components/narwal/narwal_client/schema.py#L857) indicates that the station does not detect its dust bag. Check the bag seating. If the app can empty the bin under the same conditions, report the product ID, firmware and station bag status. |
| Command timed out | Outcome may be unknown. Check the robot and official app before retrying. |
| Cached or unavailable entities | Check HA internet connectivity and Connection health/data freshness sensors. Allow bounded reconnect attempts; inspect logs if persistent. |
| Settings missing or disabled | Refresh configuration while idle/docked; only supported, reported settings are writable. |
| History empty | Enable history, allow cloud sync or observe a session; room pass history needs a supported fresh timeline. Recent maps also need disk cache. |
| Schedule did not run | Confirm HA was running, plan enabled, correct local time/day and valid map/rooms. Inspect last dispatch/execution results and recovery options. |
| Watchman missing button warnings | Use card editor's Remove saved action button references, then Save; intentional manual overrides need separate review. |

## Paused while docked

After a Home Assistant restart, the robot may still report a paused cleaning job even though it is on the dock. That job blocks new starts. Return to base cannot clear it because the robot is already docked.

- Choose **Resume** on the Clean tab to continue the existing job.
- To abandon it, choose **Clear paused job** and confirm. The job cannot be resumed afterward. The integration checks that the robot is still paused and docked, sends one stop without requesting a return to base, then checks for Idle. Nothing is cleared automatically on restart.
- If the button is missing, refresh the dashboard and check for fresh status and enabled vacuum controls. As a fallback, verify the intended job is still paused and use **Developer Tools → Actions → Vacuum: Stop** (`vacuum.stop`) on that robot. This action can also stop active cleaning.
- Wait for **Idle** before starting another clean. If the command times out or Idle is unconfirmed, check the robot and Narwal app before retrying. If drying, washing or disinfection is running, let it finish.

Thanks to [@noanflaherty for reporting this behavior on the Freo X Ultra](https://github.com/jverret1989/Narwal-Cloud/pull/5#issuecomment-8128217716).

## Download diagnostics

Open **Settings → Devices & services → Narwal – Cloud**, then use the integration entry's menu to download diagnostics (menu location can vary with HA version). Diagnostics include connection/polling health, model/product information, recognized capabilities and consumable information. Credentials, device identifiers and room overrides are intentionally redacted or omitted in the diagnostic exporter, but always inspect the downloaded file and any logs/screenshots before sharing. Never post passwords, tokens, emails, device serial numbers, exact addresses or private floor maps.

## Open a useful issue

Visit [GitHub Issues](https://github.com/jverret1989/Narwal-Cloud/issues). Search existing reports first. Include:

- Robot model, firmware and dock type; account region (not account identity).
- HA Core version and Narwal – Cloud release; browser/app if dashboard-related.
- Enabled integration options and whether the feature works in the official Narwal app.
- Expected result, actual result and reproducible steps.
- Relevant sanitized logs, diagnostic export and screenshot if helpful.

For a model compatibility report, note separately whether login, consumables, MQTT, map, basic cleaning and optional commands worked. Test one supervised action at a time. A supported model cannot be inferred from login success alone.
