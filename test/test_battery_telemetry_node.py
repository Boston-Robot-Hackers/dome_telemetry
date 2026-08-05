"""Tests for BatteryTelemetryNode (feature F01/F20).

Covers the pure UpsStats->BatteryStats / telemetry-record mapping, the
fail-soft INA219-open path (both timers), and the file-append/path helpers.
The real timer periods and real hardware reads are exercised manually (see
feature How to Demo).
"""

import json
import os
from types import SimpleNamespace
from unittest.mock import patch

from dome_telemetry.nodes.battery_telemetry_node import (
    BatteryTelemetryNode,
    build_battery_stats,
    build_telemetry_record,
    dome_home,
    telemetry_file_path,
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


def test_build_telemetry_record_is_valid_single_line_json():
    ups = UpsStats(bus_voltage_v=12.0, current_a=0.5, power_w=6.0, percent=83.3)
    line = build_telemetry_record(ups, FakeClock())
    assert "\n" not in line
    record = json.loads(line)
    assert record == {
        "timestamp": {"sec": 42, "nanosec": 7},
        "bus_voltage_v": 12.0,
        "current_a": 0.5,
        "power_w": 6.0,
        "percent": 83.3,
    }


def test_dome_home_defaults_to_dot_dome(monkeypatch):
    monkeypatch.delenv("DOME_HOME", raising=False)
    assert dome_home() == os.path.expanduser("~/.dome")


def test_dome_home_honors_env_override(monkeypatch, tmp_path):
    monkeypatch.setenv("DOME_HOME", str(tmp_path))
    assert dome_home() == str(tmp_path)


def test_telemetry_file_path_creates_dir_and_uses_mm_dd(monkeypatch, tmp_path):
    monkeypatch.setenv("DOME_HOME", str(tmp_path))
    path = telemetry_file_path(now_fn=lambda: (2026, 8, 5, 0, 0, 0, 0, 0, 0))
    assert path == str(tmp_path / "telemetry" / "08-05-telemetry")
    assert os.path.isdir(tmp_path / "telemetry")


def test_telemetry_file_path_rolls_over_at_midnight(monkeypatch, tmp_path):
    monkeypatch.setenv("DOME_HOME", str(tmp_path))
    day1 = telemetry_file_path(now_fn=lambda: (2026, 8, 5, 23, 59, 0, 0, 0, 0))
    day2 = telemetry_file_path(now_fn=lambda: (2026, 8, 6, 0, 1, 0, 0, 0, 0))
    assert day1 != day2
    assert day1.endswith("08-05-telemetry")
    assert day2.endswith("08-06-telemetry")


def test_node_default_params():
    with patch(
        "dome_telemetry.ups_status.INA219", side_effect=OSError("no I2C device")
    ):
        node = BatteryTelemetryNode()

    assert node.publish_interval_s == 10.0
    assert node.file_append_interval_s == 60.0


def test_node_stays_up_and_does_not_publish_when_ina219_open_fails():
    with patch(
        "dome_telemetry.ups_status.INA219", side_effect=OSError("no I2C device")
    ):
        node = BatteryTelemetryNode()

    assert node.ina is None
    node.publish_tick()
    node.pub.publish.assert_not_called()


def test_node_append_tick_writes_nothing_when_ina219_open_fails(monkeypatch, tmp_path):
    monkeypatch.setenv("DOME_HOME", str(tmp_path))
    with patch(
        "dome_telemetry.ups_status.INA219", side_effect=OSError("no I2C device")
    ):
        node = BatteryTelemetryNode()

    node.append_tick()
    assert not (tmp_path / "telemetry").exists()


def test_node_append_tick_appends_one_json_line_per_call(monkeypatch, tmp_path):
    monkeypatch.setenv("DOME_HOME", str(tmp_path))
    stats = UpsStats(bus_voltage_v=12.0, current_a=0.5, power_w=6.0, percent=83.3)
    with patch(
        "dome_telemetry.ups_status.INA219", side_effect=OSError("no I2C device")
    ):
        node = BatteryTelemetryNode()
    node.ina = object()  # any non-None sentinel; read_ups_stats is mocked below
    node.get_clock = FakeClock

    with patch(
        "dome_telemetry.nodes.battery_telemetry_node.read_ups_stats",
        return_value=stats,
    ):
        node.append_tick()
        node.append_tick()

    path = telemetry_file_path()
    with open(path) as telemetry_file:
        lines = telemetry_file.readlines()
    assert len(lines) == 2
    for line in lines:
        record = json.loads(line)
        assert record["bus_voltage_v"] == 12.0
