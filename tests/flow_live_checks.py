"""Replay synthetic Flow 2 status and position packets without a robot."""
import struct
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import freo_z_checks as harness
from integration.advanced_protocol import blob, pb_int
from integration.live import DISPLAY_TOPIC, TOPICS


def number(field, value):
    return bytes([field * 8 + 5]) + struct.pack("<f", value)


class FlowLiveChecks(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.clock = self.enterContext(patch("integration.live.time"))
        self.clock.monotonic.return_value = 100
        fixture = harness.FreoZChecks()
        fixture.robot(harness.FLOW2_PRODUCT_ID)
        self.live = live = fixture.live
        live.connected = live.ready = True
        live.client = object()
        live.map_snapshot = dict(fixture.map, vector_map={"view_box": [0, 0, 100, 100]})
        live.display_grid = (100, 100, 0, 0)
        self.base = dict(fixture.base, robot_task_status_fields={"1": [5]}, station_contact_code=1)
        live._store_base(self.base)

    def work(self, data):
        self.live._message(self.live.client, TOPICS[1], data, None)

    def pose(self, x, path=b""):
        data = blob(1, blob(1, number(1, x) + number(2, 30)))
        self.live._message(self.live.client, DISPLAY_TOPIC, data + path, None)

    def test_sparse_fields_and_independent_expiry(self):
        self.work(number(1, .32) + number(2, 18) + pb_int(3, 720))
        self.clock.monotonic.return_value = 110
        self.work(pb_int(6, 8))
        self.live._store_base(dict(self.base, robot_task_status_fields={"1": [5], "12": [0]}))
        values = self.live.values()
        self.assertEqual([values[k] for k in ("cleaning_progress", "cleaning_area", "cleaning_elapsed")],
                         [32, 18, 720])
        self.clock.monotonic.return_value = 221
        self.work(pb_int(3, 841))
        self.assertNotIn("cleaning_area", self.live.values())
        self.assertNotIn("cleaning_progress", self.live.values())
        self.assertEqual(self.live.values()["cleaning_elapsed"], 841)
        self.assertEqual(self.live.current_job_room(), 8)

    def test_task_and_floor_boundaries(self):
        self.work(pb_int(3, 720))
        self.live._store_base(dict(self.base, robot_task_status_fields={"1": [1]}))
        self.live._store_base(self.base)
        self.assertNotIn("cleaning_elapsed", self.live.values())
        self.work(pb_int(3, 10))
        self.pose(20)
        self.live._store_base(dict(self.base, map_id=10))
        self.assertNotIn("cleaning_elapsed", self.live.values())
        self.assertIsNone(self.live.display_overlay())

    def test_connection_health_separates_status_and_position(self):
        cloud = self.live.cloud
        cloud.auth_state, cloud.last_auth_at = "Authenticated", None
        cloud.auth_failures = cloud.read_retries = 0
        self.work(pb_int(3, 720))
        self.clock.monotonic.return_value = 105
        self.pose(20)
        health = self.live.connection_health()
        self.assertEqual(health["working_fields"], ["elapsed_seconds"])
        self.assertEqual(health["working_status_messages"], 1)
        self.assertEqual(health["working_age_seconds"], 5)
        self.assertEqual(health["display_map_messages"], 1)
        self.assertEqual(health["live_position_age_seconds"], 0)
        self.assertEqual(health["observed_trail_points"], 1)
        self.assertEqual(health["native_trail_points"], 0)

    def test_moving_marker_with_incomplete_native_path(self):
        path = blob(2, blob(1, struct.pack("<f", 20)) + blob(2, struct.pack("<f", 30)))
        self.pose(20, path)
        self.clock.monotonic.return_value = 102
        self.pose(22)
        overlay = self.live.display_overlay()
        self.assertEqual(overlay["trajectory_source"], "observed")
        self.assertEqual(overlay["trail"], [[.205, .695], [.225, .695]])
        self.clock.monotonic.return_value = 118
        self.assertIsNone(self.live.display_overlay()["position"])
        self.assertEqual(self.live.display_overlay()["trail"], overlay["trail"])

    def test_stalled_path_and_recovery(self):
        path = blob(2, blob(1, struct.pack("<4f", 18, 19, 20, 21)) +
                    blob(2, struct.pack("<4f", 30, 30, 30, 30)))
        self.pose(21, path)
        self.assertEqual(self.live.display_overlay()["trajectory_source"], "native")
        for i in range(1, 10):
            self.clock.monotonic.return_value = 100 + i * 2
            self.pose(21 + i, path)
        self.assertEqual(self.live.display_overlay()["trajectory_source"], "observed")
        self.clock.monotonic.return_value = 120
        self.pose(31, blob(2, blob(1, struct.pack("<4f", 28, 29, 30, 31)) +
                           blob(2, struct.pack("<4f", 30, 30, 30, 30))))
        self.assertEqual(self.live.display_overlay()["trajectory_source"], "native")


if __name__ == "__main__":
    unittest.main()
