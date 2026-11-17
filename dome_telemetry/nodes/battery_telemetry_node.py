#!/usr/bin/env python3
# battery_telemetry_node — ROS2 node: read INA219 UPS, publish /telemetry/battery
# Author: Pito Salas and Claude Code
# Open Source Under MIT license
"""Feature F01/F20 standalone battery telemetry node.

Opens the INA219 once at startup (fail-soft: logs a warning and stays up with
no publishes if the device is absent, matching dome_control's TelemetryNode
pattern). Runs two independent timers: a publish timer (default 0.5s) that
publishes a stamped BatteryStats on /telemetry/battery, and a file-append
timer (default 10s since F03) that appends one JSON-lines record to a daily telemetry
file under DOME_HOME. Each timer reads the UPS on its own -- no cached
reading is shared between them.

F02 adds the Pi's own 5V rail health (see pi_power) to each file record. Each
source is probed once at startup and left out if unavailable. The publish
tick also samples the 5V reading so the record's ext5v_min_v catches sags
shorter than the append interval; the min resets after every append.

F03 makes the record survive a brownout: appends default to every 10s and are
fsynced, and the power fields are written even when the UPS is absent or a
read fails (battery keys are then left out). The publish tick also folds each
UPS reading into window peaks (bus_min_v, peak_discharge_a), reset on append
like ext5v_min_v, and puts the 5V rail on the topic.
"""

import json
import math
import os
import subprocess
import time

import rclpy
from dome_telemetry_msgs.msg import BatteryStats
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from dome_telemetry import pi_power
from dome_telemetry.ups_status import SocEstimator, read_ups_stats

DEFAULT_PUBLISH_INTERVAL_S = 0.5
DEFAULT_FILE_APPEND_INTERVAL_S = 10.0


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


def build_battery_stats(ups, clock, ext5v_v, throttle):
    """Map a UpsStats snapshot plus Pi 5V health onto a stamped BatteryStats msg.

    An unavailable 5V reading is published as NaN and an unavailable throttle
    state as is_undervoltage_now=False, as documented in BatteryStats.msg.
    """
    msg = BatteryStats()
    msg.header.stamp = clock.now().to_msg()
    msg.bus_voltage_v = float(ups.bus_voltage_v)
    msg.current_a = float(ups.current_a)
    msg.power_w = float(ups.power_w)
    msg.percent = float(ups.percent)
    msg.ext5v_v = math.nan if ext5v_v is None else float(ext5v_v)
    msg.is_undervoltage_now = throttle is not None and throttle.is_undervoltage_now
    return msg


def build_telemetry_record(ups, clock, power_fields: dict) -> str:
    """Return one JSON line for a UpsStats snapshot plus power fields.

    ups may be None (UPS absent or read failed); the battery keys are then
    left out and the record carries only the timestamp and power_fields.
    """
    stamp = clock.now().to_msg()
    record = {"timestamp": {"sec": stamp.sec, "nanosec": stamp.nanosec}}
    if ups is not None:
        record.update(
            bus_voltage_v=float(ups.bus_voltage_v),
            current_a=float(ups.current_a),
            power_w=float(ups.power_w),
            percent=float(ups.percent),
        )
    record.update(power_fields)
    return json.dumps(record)


def append_durably(path: str, line: str):
    """Append one line and fsync, so it survives a sudden power loss."""
    with open(path, "a") as telemetry_file:
        telemetry_file.write(line + "\n")
        telemetry_file.flush()
        os.fsync(telemetry_file.fileno())


def min_or_first(current_min: float | None, value: float) -> float:
    return value if current_min is None else min(current_min, value)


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
        self.reset_window()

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
            self.ext5v_min_v = min_or_first(self.ext5v_min_v, ext5v_v)
        return ext5v_v

    def read_ups(self):
        """Read the UPS and fold it into the window peaks, or None if unavailable."""
        if self.ina is None:
            return None
        try:
            stats = read_ups_stats(self.ina, self.estimator)
        except Exception as exc:  # noqa: BLE001
            self.get_logger().warn(f"UPS read failed: {exc}")
            return None
        self.bus_min_v = min_or_first(self.bus_min_v, stats.bus_voltage_v)
        # current_a is negative when discharging; charging counts as 0 A drawn
        discharge_a = max(0.0, -stats.current_a)
        self.peak_discharge_a = max(self.peak_discharge_a or 0.0, discharge_a)
        return stats

    def reset_window(self):
        self.ext5v_min_v = None
        self.bus_min_v = None
        self.peak_discharge_a = None

    def window_fields(self) -> dict:
        """Return the F03 battery window peaks, omitting them if no UPS reading."""
        if self.bus_min_v is None:
            return {}
        return {"bus_min_v": self.bus_min_v, "peak_discharge_a": self.peak_discharge_a}

    def publish_tick(self):
        ext5v_v = self.sample_ext5v()
        stats = self.read_ups()
        if stats is None:
            return
        throttle = self.try_read(self.read_throttled, "Pi throttle flags")
        self.pub.publish(
            build_battery_stats(stats, self.get_clock(), ext5v_v, throttle)
        )

    def append_tick(self):
        stats = self.read_ups()
        power_fields = pi_power.power_health_fields(
            self.try_read(self.read_throttled, "Pi throttle flags"),
            self.sample_ext5v(),
            self.ext5v_min_v,
        )
        power_fields.update(self.window_fields())
        self.reset_window()
        if stats is None and not power_fields:
            return
        record = build_telemetry_record(stats, self.get_clock(), power_fields)
        append_durably(telemetry_file_path(), record)


def main(args=None):
    rclpy.init(args=args)
    node = BatteryTelemetryNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass  # Ctrl-C or the launcher's SIGTERM: a normal stop
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
