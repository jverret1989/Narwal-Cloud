"""Replay synthetic Flow 2 status and position packets without a robot."""
import struct
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import freo_z_checks as harness
from integration.advanced_protocol import blob, pb_int
from integration.live import DISPLAY_TOPIC, PUBLISH_TOPIC, RESPONSE, TOPICS
from integration.live_protocol import fields, unframe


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

    def stream_setup(self):
        self.enterContext(patch("integration.live.PacketTypes", PUBLISH=3))
        self.enterContext(patch("integration.live.mqtt.MQTT_ERR_SUCCESS", 0, create=True))
        self.live.cloud.user_uuid = "fixture"
        self.live.client = Mock()
        self.live.client.publish.return_value.rc = 0
        self.live.display_subscribed = True
        self.live._recover_cleaning_stream(100)

    def tick(self, now):
        self.clock.monotonic.return_value = now
        self.live._store_base(dict(self.base))
        self.live._recover_cleaning_stream(now)

    def test_kitchen_dock_stops_and_drying(self):
        self.stream_setup()
        live = self.live
        live._robot_job = {"map_id": 7, "rooms": [8], "source": "robot_current_task"}
        for start, percent, elapsed, hold, contact in (
                (100, 46, 865, 235, 3), (400, 50, 986, 205, 3), (700, 99, 1800, 480, 2)):
            self.base["station_contact_code"] = 1
            self.tick(start)
            self.work(number(1, percent / 100) + number(2, 11) + pb_int(3, elapsed) + pb_int(6, 8))
            self.assertNotIn("last_known_cleaning_fields", live.values())
            self.pose(20)
            self.clock.monotonic.return_value = start + 2
            self.pose(22)
            live.native_trail.points = [(20, 30), (21, 30)] * 630
            live._native_advanced_at = start - 20
            self.base["station_contact_code"] = contact
            live.client.publish.reset_mock()
            self.tick(start + 4)
            self.tick(start + hold)
            live.client.publish.assert_not_called()
            self.assertFalse(live._fresh_working(start + hold))
            values = live.values()
            self.assertEqual(values["cleaning_progress"], percent)
            self.assertEqual(values["cleaning_elapsed"], elapsed)
            self.assertEqual(values["cleaning_area"], 11)
            self.assertEqual(len(values["last_known_cleaning_fields"]), 3)
            self.assertTrue(values["last_known_room"])
            self.assertEqual(live.current_job_room(), 8)
            self.assertIsNone(live.current_job_room(allow_last_known=False))
            self.assertEqual(live.active_job_info()["rooms"], [8])
            overlay = live.display_overlay()
            self.assertEqual(overlay["trajectory_source"], "native")
            self.assertEqual(len(overlay["trail"]), 1260)
            self.assertIsNone(overlay["position"])
            if percent != 99:
                self.base["station_contact_code"] = 1
                self.tick(start + hold + 2)
                self.work(pb_int(3, elapsed + 5))
                self.assertEqual(live.values()["last_known_cleaning_fields"],
                                 ["cleaning_area", "cleaning_progress"])
                self.assertEqual(live.values()["cleaning_elapsed"], elapsed + 5)
        self.base["robot_task_status_fields"] = {"1": [14], "12": [4]}
        self.tick(1200)
        self.assertNotIn("last_known_cleaning_fields", live.values())
        self.assertEqual(live.values()["cleaning_progress"], 0)
        self.assertIsNone(live.active_job_info())
        self.assertIsNone(live.current_job_room())
        self.assertIsNone(live.display_overlay())
        live.client.publish.assert_not_called()

    def test_held_values_cannot_cross_floor_or_disconnect(self):
        for boundary in ("floor", "disconnect"):
            self.live._store_base(self.base)
            self.work(pb_int(3, 240) + pb_int(6, 8))
            self.live._store_base(dict(self.base, station_contact_code=2))
            self.assertTrue(self.live.values()["last_known_room"])
            if boundary == "floor":
                self.live._store_base(dict(self.base, map_id=10))
            else:
                self.live._clear_working()
            self.assertNotIn("cleaning_elapsed", self.live.values())
            self.assertNotIn("last_known_room", self.live.values())

    def test_renew_only_confirmed_stream(self):
        self.stream_setup()
        self.tick(115)
        self.clock.monotonic.return_value = 155
        self.work(pb_int(3, 100))
        self.tick(159)
        self.assertEqual(self.live.client.publish.call_count, 1)
        self.tick(160)
        self.assertEqual(self.live.client.publish.call_count, 2)
        self.assertEqual(self.live._stream_check, "Renewal attempted")
        self.work(pb_int(3, 105))
        self.base["station_contact_code"] = 3
        self.tick(206)
        self.assertEqual(self.live.client.publish.call_count, 2)
        self.base["station_contact_code"] = 1
        self.tick(207)
        self.assertEqual(self.live.client.publish.call_count, 2)

    def test_other_model_does_not_hold_expired_metrics(self):
        self.live.profile.product_id = "other"
        self.work(pb_int(3, 60))
        self.base["station_contact_code"] = 3
        self.tick(250)
        self.assertNotIn("cleaning_elapsed", self.live.values())

    def test_missing_metrics_recovery_and_backoff(self):
        self.stream_setup()
        self.tick(110)
        self.work(pb_int(6, 8))
        self.live.client.publish.assert_not_called()
        self.tick(115)
        topic, data = self.live.client.publish.call_args.args
        self.assertEqual(topic, self.live.prefix + PUBLISH_TOPIC)
        request = fields(unframe(data))
        self.assertEqual(request[2], [(0, 60000)])
        self.assertEqual(fields(request[1][0][1]), {i: [(0, 2000)] for i in (1, 2, 3)})
        self.tick(135)
        self.assertEqual(self.live.client.publish.call_count, 1)
        self.tick(140)
        self.tick(165)
        self.assertEqual(self.live.client.publish.call_count, 2)
        self.work(number(1, .35) + number(2, 20) + pb_int(3, 900) + pb_int(6, 9))
        self.tick(175)
        self.assertEqual(self.live.client.publish.call_count, 2)
        self.assertEqual(self.live.current_job_room(), 9)
        self.assertEqual(self.live.values()["cleaning_progress"], 35)
        self.assertEqual(self.live._stream_result, "Metrics received")

    def test_fresh_poll_with_both_live_feeds_stalled(self):
        self.stream_setup()
        live = self.live
        live.cloud.auth_state, live.cloud.last_auth_at = "Authenticated", None
        live.cloud.auth_failures = live.cloud.read_retries = 0
        for _ in range(27):
            self.work(number(1, .12) + number(2, 4) + pb_int(3, 131) + pb_int(6, 8))
            self.pose(20)
        live.native_trail.points = [(20, 30), (21, 30)] * 1373
        self.tick(1194)
        health = live.connection_health()
        self.assertEqual(health["base_age_seconds"], 0)
        for key in ("working_status_messages", "display_map_messages"):
            self.assertEqual(health[key], 27)
        for key in ("working_age_seconds", "live_position_age_seconds"):
            self.assertEqual(health[key], 1094)
        self.assertEqual(health["working_fields"], [])
        self.assertEqual(len(live.display_overlay()["trail"]), 2746)
        self.assertIsNone(live.current_job_room())
        self.assertNotIn("cleaning_elapsed", live.values())
        live.client.publish.assert_called_once()
        topic, data = live.client.publish.call_args.args
        self.assertEqual(topic, live.prefix + PUBLISH_TOPIC)
        self.assertEqual(set(fields(fields(unframe(data))[1][0][1])), {1, 2, 3})
        self.work(number(1, .8) + number(2, 44) + pb_int(3, 1225) + pb_int(6, 9))
        self.pose(33)
        self.assertEqual(live.current_job_room(), 9)
        self.assertEqual(live.values()["cleaning_progress"], 80)
        self.assertEqual(live.connection_health()["live_position_age_seconds"], 0)

    def test_no_map_request_when_auto_refresh_is_off(self):
        self.live.map_auto = False
        self.stream_setup()
        self.tick(115)
        self.live.client.publish.assert_called_once()
        _, data = self.live.client.publish.call_args.args
        self.assertEqual(set(fields(fields(unframe(data))[1][0][1])), {1, 3})

    def test_healthy_metrics_need_no_recovery(self):
        self.stream_setup()
        for now in range(110, 190, 10):
            self.tick(now)
            self.work(pb_int(3, now))
        self.live.client.publish.assert_not_called()

    def test_busy_poll_rechecks_on_matching_reply(self):
        self.stream_setup()
        live = self.live
        live.pending = b"poll"
        self.tick(115)
        self.assertEqual(live._stream_check, "Request in progress")
        reply = {"result_code": 1, "base_status": self.base}
        with patch("integration.live.decode_response", return_value=reply):
            live._message(live.client, RESPONSE, b"", b"other")
            live.client.publish.assert_not_called()
            live._message(live.client, RESPONSE, b"", b"poll")
        live.client.publish.assert_called_once()
        self.tick(116)
        self.assertEqual(live._stream_check, "Retry delay")
        live.client.publish.assert_called_once()

    def test_active_polling_can_mean_returning(self):
        self.stream_setup()
        live = self.live
        live.cloud.auth_state, live.cloud.last_auth_at = "Authenticated", None
        live.cloud.auth_failures = live.cloud.read_retries = 0
        self.base["robot_task_status_fields"] = {"1": [10]}
        self.tick(240)
        health = live.connection_health()
        self.assertEqual(health["polling_mode"], "Active")
        self.assertEqual(health["robot_task_code"], 10)
        self.assertEqual(health["stream_last_check"], "Outside cleaning task")
        self.assertFalse(health["map_image_available"])
        live.client.publish.assert_not_called()

    def test_x_plus_stalled_stream_without_charging_field(self):
        self.live.profile.product_id = "3rIGshGNAj"
        self.base["robot_task_status_fields"] = {"1": [2]}
        self.base.pop("charging_status_code", None)
        self.live._store_base(self.base)
        self.stream_setup()
        self.work(number(1, .25) + pb_int(3, 60))
        self.tick(454)
        self.live.client.publish.assert_called_once()
        self.assertEqual(self.live.client.publish.call_args.args[0], self.live.prefix + PUBLISH_TOPIC)
        self.assertIsNone(self.live.values()["charging_status"])
        self.work(number(1, .55))
        self.assertEqual(self.live.values()["cleaning_progress"], 55)
        self.assertEqual(self.live._stream_result, "Metrics received")

    def test_recovery_guards(self):
        self.stream_setup()
        self.live._recover_cleaning_stream(130)  # stale base
        for status in ({"1": [1]}, {"1": [5], "2": [1]}, {"1": [10]}):
            self.base["robot_task_status_fields"] = status
            self.tick(140)
            self.tick(160)
        self.base["robot_task_status_fields"] = {"1": [5]}
        self.base["station_contact_code"] = 2
        self.tick(180)
        self.tick(205)
        self.base["station_contact_code"] = 1
        self.tick(210)
        self.live.pending = b"busy"
        self.tick(230)
        self.live.pending = None
        self.live.profile.product_id = "other"
        self.tick(240)
        self.tick(265)
        self.live.client.publish.assert_not_called()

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
