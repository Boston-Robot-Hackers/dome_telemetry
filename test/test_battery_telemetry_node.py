"""Tests for BatteryTelemetryNode (feature F20, task TF20-T04).

Only the pure UpsStats->BatteryStats mapping and the fail-soft INA219-open
path are unit-tested. The 60s timer and real hardware reads are exercised
manually (see feature How to Demo).
"""
from types import SimpleNamespace
from unittest.mock import patch

from dome_telemetry.nodes.battery_telemetry_node import (
    BatteryTelemetryNode,
    build_battery_stats,
)
from dome_telemetry.ups_status import UpsStats


class FakeClock:
    def now(self):
        return SimpleNamespace(to_msg=lambda: SimpleNamespace(sec=42, nanosec=7))


def test_build_battery_stats_maps_fields():
    ups = UpsStats(bus_voltage_v=12.0, current_a=0.5, power_w=6.0, percent=83.3)
    msg = build_battery_stats(ups, FakeClock())
    assert msg.bus_voltage_v == 12.0
    assert msg.current_a == 0.5
    assert msg.power_w == 6.0
    assert msg.percent == 83.3
    assert msg.header.stamp.sec == 42


def test_node_stays_up_and_does_not_publish_when_ina219_open_fails():
    with patch(
        "dome_telemetry.ups_status.INA219", side_effect=OSError("no I2C device")
    ):
        node = BatteryTelemetryNode()

    assert node.ina is None
    node.tick()
    node.pub.publish.assert_not_called()
