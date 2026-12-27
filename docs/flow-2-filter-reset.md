# Flow 2 Compact Station filter reset investigation

The app most likely updates the Base Station Replaceable Cleaning Filter timer through a cloud service. The write request remains unverified. Use the Narwal app for the cloud reset. **Reset in HA** adjusts only the local reminder.

## Device evidence

| Action | Cloud usage for `NE8GfnsbR9` | Robot observation |
| --- | --- | --- |
| First app reset | 57,370 s to 0 s | Maintenance IDs 4, 6, 8, 10 and replacement ID 20 unchanged |
| HA Wash Ribs trial | 1,764 s before and after | Only maintenance ID 4 cleared |
| Second app reset | Last known 1,764 s, then 0 s | Five-minute listener reported No request observed |

The second listener started at 03:32:08 UTC on December 27, 2026. The cloud read at 03:35:02 UTC confirmed zero. That read did not query the robot. The top-level before and after fields still describe the first reset. The listener covered only the known MQTT reset topic, so silence cannot establish the transport by itself.

The Android app (2.13.90, US) logged navigation to the consumables list and detail screens. Those entries contained no filter code or Narwal request path. The reset takes effect immediately, so opening the detail screen was the only action tested during log collection.

## Cloud evidence

The [integration client](../cloud.py) reads counters using POST to `{region}-app.narwaltech.com/consumables-management-app-server/v3/consumables/list` with deviceId and productId. The [community cloud protocol notes](https://github.com/mk0000001/ha-narwal-cloud/blob/e773f8fcfae84c3c68eb4626f71fa2f855f8c60a/docs/protocol_yjcc012.md#L149-L155) document the same read. The list response does not identify a reset request.

An [independent Flow AX12 capture](https://github.com/sjmotew/NarwalIntegration/issues/205#issuecomment-7801407374) associated a Sensors reset with HTTPS traffic to `de-app-sweeper.narwaltech.com`. A repeat across eight items showed no local command or corresponding MQTT activity. This is a different model and region-specific host. The capture does not establish a Flow 2 URL, method or body.

## Before adding a cloud reset

Obtain a vendor reference or a sanitized app diagnostic entry identifying the reset method, host, path, part selector and response semantics. Keep credentials, account and device identifiers out of shared records. Do not assume the list code is a write selector or substitute another MQTT ID.

For a verified write, require explicit confirmation, send once and reconcile through a fresh list read even on timeout. Both `_read` and `_app` can replay requests, so avoid those retry paths for the write. Verify the intended counter went from positive usage to zero and no other counter fell.
