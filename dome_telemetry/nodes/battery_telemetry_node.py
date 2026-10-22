#!/usr/bin/env python3
# battery_telemetry_node — ROS2 node: read INA219 UPS, publish /telemetry/battery
# Author: Pito Salas and Claude Code
# Open Source Under MIT license
"""Feature F01/F20 standalone battery telemetry node.

Opens the INA219 once at startup (fail-soft: logs a warning and stays up with
no publishes if the device is absent, matching dome_control's TelemetryNode
pattern). Runs two independent timers: a publish timer (default 0.5s) that
publishes a stamped BatteryStats on /telemetry/battery, and a file-append
timer (default 60s) that appends one JSON-lines record to a daily telemetry
file under DOME_HOME. Each timer reads the UPS on its own -- no cached
reading is shared between them.

F02 adds the Pi's own 5V rail health (see pi_power) to each file record. Each
source is probed once at startup and left out if unavailable. The publish
tick also samples the 5V reading so the record's ext5v_min_v catches sags
shorter than the append interval; the min resets after every append.
"""

import json
import os
import subprocess
import time

import rclpy
from dome_telemetry_msgs.msg import BatteryStats
from rclpy.node import Node

from dome_telemetry import pi_power
from dome_telemetry.ups_status import SocEstimator, read_ups_stats

DEFAULT_PUBLISH_INTERVAL_S = 0.5
DEFAULT_FILE_APPEND_INTERVAL_S = 60.0


def dome_home() -> str:
    """Return DOME_HOME path, expanding ~ if needed. Default: ~/.dome."""
    return os.path.expanduser(os.environ.get("DOME_HOME", "~/.dome"))


def telemetry_file_path(now_fn=time.localtime) -> str:
    """Return today's telemetry file path, creating telemetry/ if missing.

    Re-derives the mm-dd date from now_fn() on every call, so callers that
    invoke this once per append tick get automatic midnight rollover.
    now_fn defaults to time.localtime (wall-clock calendar date) rather than
    the node's ROS clock, since sim time has no fixed relationship to the
    calendar date a telemetry file should roll over on. Injectable for tests.
    """
    telemetry_dir = os.path.join(dome_home(), "telemetry")
    os.makedirs(telemetry_dir, exist_ok=True)
    date_str = time.strftime("%m-%d", now_fn())
    return os.path.join(telemetry_dir, f"{date_str}-telemetry")


def build_battery_stats(ups, clock):
    """Map a UpsStats snapshot onto a stamped BatteryStats msg."""
    msg = BatteryStats()
    msg.header.stamp = clock.now().to_msg()
    msg.bus_voltage_v = float(ups.bus_voltage_v)
    msg.current_a = float(ups.current_a)
    msg.power_w = float(ups.power_w)
    msg.percent = float(ups.percent)
    return msg


def build_telemetry_record(ups, clock, power_fields: dict) -> str:
    """Return one JSON line for a UpsStats snapshot plus F02 power fields."""
    stamp = clock.now().to_msg()
    record = {
        "timestamp": {"sec": stamp.sec, "nanosec": stamp.nanosec},
        "bus_voltage_v": float(ups.bus_voltage_v),
        "current_a": float(ups.current_a),
        "power_w": float(ups.power_w),
        "percent": float(ups.percent),
        **power_fields,
    }
    return json.dumps(record)


class BatteryTelemetryNode(Node):
    """Read the INA219 UPS on two independent timers: publish and file-append."""

    def __init__(self):
        super().__init__("battery_telemetry")
        self.declare_parameter("publish_interval_s", DEFAULT_PUBLISH_INTERVAL_S)
        self.declare_parameter("file_append_interval_s", DEFAULT_FILE_APPEND_INTERVAL_S)
        self.publish_interval_s = self.get_parameter("publish_interval_s").value
        self.file_append_interval_s = self.get_parameter("file_append_interval_s").value

        self.pub = self.create_publisher(BatteryStats, "/telemetry/battery", 10)
        self.estimator = SocEstimator()
        self.ina = None
        try:
            from dome_telemetry.ups_status import INA219

            self.ina = INA219(addr=0x41)
            self.get_logger().info("UPS INA219 opened")
        except Exception as exc:  # noqa: BLE001 -- hardware optional
            self.get_logger().warn(f"UPS telemetry unavailable: {exc}")

        self.read_throttled = self.probe_source(
            pi_power.read_throttled, "Pi throttle flags"
        )
        self.read_ext5v_v = self.probe_source(pi_power.read_ext5v_v, "Pi 5V reading")
        self.ext5v_min_v = None

        self.publish_timer = self.create_timer(
            self.publish_interval_s, self.publish_tick
        )
        self.append_timer = self.create_timer(
            self.file_append_interval_s, self.append_tick
        )

    def try_read(self, reader, label):
        """Call reader, or return None (with a warning) if it is absent or fails."""
        if reader is None:
            return None
        try:
            return reader()
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            self.get_logger().warn(f"{label} read failed: {exc}")
            return None

    def probe_source(self, reader, label):
        """Return reader if one trial read succeeds at startup, else None."""
        if self.try_read(reader, label) is None:
            self.get_logger().warn(f"{label} unavailable; omitted from telemetry")
            return None
        return reader

    def sample_ext5v(self):
        """Read the 5V rail now and fold it into the since-last-append min."""
        ext5v_v = self.try_read(self.read_ext5v_v, "Pi 5V reading")
        if ext5v_v is not None:
            self.ext5v_min_v = (
                ext5v_v if self.ext5v_min_v is None else min(self.ext5v_min_v, ext5v_v)
            )
        return ext5v_v

    def publish_tick(self):
        self.sample_ext5v()
        if self.ina is None:
            return
        try:
            stats = read_ups_stats(self.ina, self.estimator)
        except Exception as exc:  # noqa: BLE001
            self.get_logger().warn(f"UPS read failed: {exc}")
            return
        self.pub.publish(build_battery_stats(stats, self.get_clock()))

    def append_tick(self):
        if self.ina is None:
            return
        try:
            stats = read_ups_stats(self.ina, self.estimator)
        except Exception as exc:  # noqa: BLE001
            self.get_logger().warn(f"UPS read failed: {exc}")
            return
        power_fields = pi_power.power_health_fields(
            self.try_read(self.read_throttled, "Pi throttle flags"),
            self.sample_ext5v(),
            self.ext5v_min_v,
        )
        self.ext5v_min_v = None
        record = build_telemetry_record(stats, self.get_clock(), power_fields)
        with open(telemetry_file_path(), "a") as telemetry_file:
            telemetry_file.write(record + "\n")


def main(args=None):
    rclpy.init(args=args)
    node = BatteryTelemetryNode()
    rclpy.spin(node)
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()


if __name__ == "__main__":
    main()
