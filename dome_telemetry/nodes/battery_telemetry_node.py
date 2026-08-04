#!/usr/bin/env python3
# battery_telemetry_node — ROS2 node: read INA219 UPS, publish /telemetry/battery
# Author: Pito Salas and Claude Code
# Open Source Under MIT license
"""Feature F20 standalone battery telemetry node.

Opens the INA219 once at startup (fail-soft: logs a warning and stays up with
no publishes if the device is absent, matching dome_control's TelemetryNode
pattern). On a single 60s timer, reads UPS stats and publishes a stamped
BatteryStats on /telemetry/battery. No CSV logging, no other timers, no other
topics -- designed for near-zero robot impact.
"""
import rclpy
from rclpy.node import Node

from dome_telemetry.ups_status import SocEstimator, read_ups_stats
from dome_telemetry_msgs.msg import BatteryStats

PUBLISH_INTERVAL_S = 60.0


def build_battery_stats(ups, clock):
    """Map a UpsStats snapshot onto a stamped BatteryStats msg."""
    msg = BatteryStats()
    msg.header.stamp = clock.now().to_msg()
    msg.bus_voltage_v = float(ups.bus_voltage_v)
    msg.current_a = float(ups.current_a)
    msg.power_w = float(ups.power_w)
    msg.percent = float(ups.percent)
    return msg


class BatteryTelemetryNode(Node):
    """Read the INA219 UPS on a 60s timer and publish /telemetry/battery."""

    def __init__(self):
        super().__init__("battery_telemetry")
        self.pub = self.create_publisher(BatteryStats, "/telemetry/battery", 10)
        self.estimator = SocEstimator()
        self.ina = None
        try:
            from dome_telemetry.ups_status import INA219
            self.ina = INA219(addr=0x41)
            self.get_logger().info("UPS INA219 opened")
        except Exception as exc:  # noqa: BLE001 -- hardware optional
            self.get_logger().warn(f"UPS telemetry unavailable: {exc}")

        self.timer = self.create_timer(PUBLISH_INTERVAL_S, self.tick)

    def tick(self):
        if self.ina is None:
            return
        try:
            stats = read_ups_stats(self.ina, self.estimator)
        except Exception as exc:  # noqa: BLE001
            self.get_logger().warn(f"UPS read failed: {exc}")
            return
        self.pub.publish(build_battery_stats(stats, self.get_clock()))


def main(args=None):
    rclpy.init(args=args)
    node = BatteryTelemetryNode()
    rclpy.spin(node)
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()


if __name__ == "__main__":
    main()
