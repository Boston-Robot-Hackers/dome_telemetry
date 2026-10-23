"""Tests for BatteryTelemetryNode (features F01/F02/F03/F20).

Covers the pure UpsStats->BatteryStats / telemetry-record mapping, the
fail-soft INA219-open path (both timers), the file-append/path helpers, and
the F02 Pi power-health fields, and the F03 durability/window fields. The pi_power hardware readers are stubbed by
an autouse fixture so the suite never touches sysfs or vcgencmd.
The real timer periods and real hardware reads are exercised manually (see
feature How to Demo).
"""

import json
import math
import os
import subprocess
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from dome_telemetry.nodes.battery_telemetry_node import (
    BatteryTelemetryNode,
    build_battery_stats,
    build_telemetry_record,
    dome_home,
    telemetry_file_path,
)
from dome_telemetry.pi_power import ThrottleState
from dome_telemetry.ups_status import UpsStats

STATS = UpsStats(bus_voltage_v=12.0, current_a=0.5, power_w=6.0, percent=83.3)
BATTERY_RECORD_KEYS = {"timestamp", "bus_voltage_v", "current_a", "power_w", "percent"}
WINDOW_KEYS = {"bus_min_v", "peak_discharge_a"}


def raise_no_device():
    raise OSError("no such device")


@pytest.fixture(autouse=True)
def no_pi_power_hardware(monkeypatch):
    monkeypatch.setattr("dome_telemetry.pi_power.read_throttled", raise_no_device)
    monkeypatch.setattr("dome_telemetry.pi_power.read_ext5v_v", raise_no_device)


class FakeClock:
    def now(self):
        return SimpleNamespace(to_msg=lambda: SimpleNamespace(sec=42, nanosec=7))


def test_build_battery_stats_maps_fields():
    ups = UpsStats(bus_voltage_v=12.0, current_a=0.5, power_w=6.0, percent=83.3)
    throttle = ThrottleState(0x50005, True, True)
    msg = build_battery_stats(ups, FakeClock(), 4.91, throttle)
    assert msg.bus_voltage_v == 12.0
    assert msg.current_a == 0.5
    assert msg.power_w == 6.0
    assert msg.percent == 83.3
    assert msg.header.stamp.sec == 42
    assert msg.ext5v_v == 4.91
    assert msg.is_undervoltage_now is True


def test_build_telemetry_record_is_valid_single_line_json():
    ups = UpsStats(bus_voltage_v=12.0, current_a=0.5, power_w=6.0, percent=83.3)
    line = build_telemetry_record(ups, FakeClock(), {})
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

    assert node.publish_interval_s == 0.5
    assert node.file_append_interval_s == 10.0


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


def make_node_with_ups(monkeypatch, tmp_path, throttled_reader, ext5v_reader):
    """Build a node with stubbed UPS and pi_power readers, writing under tmp_path."""
    monkeypatch.setenv("DOME_HOME", str(tmp_path))
    monkeypatch.setattr("dome_telemetry.pi_power.read_throttled", throttled_reader)
    monkeypatch.setattr("dome_telemetry.pi_power.read_ext5v_v", ext5v_reader)
    monkeypatch.setattr(
        "dome_telemetry.nodes.battery_telemetry_node.read_ups_stats",
        lambda ina, estimator: STATS,
    )
    with patch(
        "dome_telemetry.ups_status.INA219", side_effect=OSError("no I2C device")
    ):
        node = BatteryTelemetryNode()
    node.ina = object()
    node.get_clock = FakeClock
    return node


def read_records():
    with open(telemetry_file_path()) as telemetry_file:
        return [json.loads(line) for line in telemetry_file]


def readings_from(values):
    iterator = iter(values)
    return lambda: next(iterator)


def test_record_includes_power_fields_and_min_since_last_append(monkeypatch, tmp_path):
    # startup probe, three publish ticks, then the append-time read
    ext5v = readings_from([5.0, 4.95, 4.71, 4.9, 4.93])
    throttle = ThrottleState(0x50005, True, True)
    node = make_node_with_ups(monkeypatch, tmp_path, lambda: throttle, ext5v)

    for _ in range(3):
        node.publish_tick()
    node.append_tick()

    record = read_records()[0]
    assert record["throttled_raw"] == 0x50005
    assert record["is_undervoltage_now"] is True
    assert record["has_undervoltage_since_boot"] is True
    assert record["ext5v_v"] == 4.93
    assert record["ext5v_min_v"] == 4.71


def test_min_resets_after_each_append(monkeypatch, tmp_path):
    ext5v = readings_from([5.0, 4.6, 4.9, 5.05, 5.02])
    node = make_node_with_ups(monkeypatch, tmp_path, raise_no_device, ext5v)

    node.publish_tick()
    node.append_tick()
    node.publish_tick()
    node.append_tick()

    first, second = read_records()
    assert first["ext5v_min_v"] == 4.6
    assert second["ext5v_min_v"] == 5.02


def test_unavailable_sources_are_omitted_and_battery_keys_unchanged(
    monkeypatch, tmp_path
):
    node = make_node_with_ups(monkeypatch, tmp_path, raise_no_device, raise_no_device)
    assert node.read_throttled is None
    assert node.read_ext5v_v is None

    node.publish_tick()
    node.append_tick()

    record = read_records()[0]
    assert set(record) == BATTERY_RECORD_KEYS | WINDOW_KEYS
    assert record["bus_voltage_v"] == 12.0


def test_read_failure_mid_run_warns_and_keeps_logging(monkeypatch, tmp_path):
    def flaky_ext5v():
        flaky_ext5v.calls += 1
        if flaky_ext5v.calls == 1:
            return 5.0
        raise subprocess.TimeoutExpired("vcgencmd", 1.0)

    flaky_ext5v.calls = 0
    throttle = ThrottleState(0, False, False)
    node = make_node_with_ups(monkeypatch, tmp_path, lambda: throttle, flaky_ext5v)

    node.publish_tick()
    node.append_tick()

    record = read_records()[0]
    assert "ext5v_v" not in record
    assert "ext5v_min_v" not in record
    assert record["throttled_raw"] == 0
    assert BATTERY_RECORD_KEYS <= set(record)


def test_build_battery_stats_marks_unavailable_power_sources():
    msg = build_battery_stats(STATS, FakeClock(), None, None)
    assert math.isnan(msg.ext5v_v)
    assert msg.is_undervoltage_now is False


def test_build_telemetry_record_without_ups_has_no_battery_keys():
    record = json.loads(build_telemetry_record(None, FakeClock(), {"ext5v_v": 4.9}))
    assert record == {"timestamp": {"sec": 42, "nanosec": 7}, "ext5v_v": 4.9}


def test_append_fsyncs_the_telemetry_file(monkeypatch, tmp_path):
    node = make_node_with_ups(monkeypatch, tmp_path, raise_no_device, raise_no_device)
    with patch("dome_telemetry.nodes.battery_telemetry_node.os.fsync") as fsync:
        node.append_tick()
    fsync.assert_called_once()
    assert len(read_records()) == 1


def test_publish_tick_puts_5v_rail_on_topic(monkeypatch, tmp_path):
    throttle = ThrottleState(0x1, True, False)
    node = make_node_with_ups(
        monkeypatch, tmp_path, lambda: throttle, readings_from([5.0, 4.72])
    )
    node.publish_tick()
    msg = node.pub.publish.call_args.args[0]
    assert msg.ext5v_v == 4.72
    assert msg.is_undervoltage_now is True


def make_node_without_ups(monkeypatch, tmp_path, ext5v_reader):
    """Build a node whose INA219 failed to open, with a stubbed 5V reader."""
    monkeypatch.setenv("DOME_HOME", str(tmp_path))
    monkeypatch.setattr("dome_telemetry.pi_power.read_ext5v_v", ext5v_reader)
    with patch(
        "dome_telemetry.ups_status.INA219", side_effect=OSError("no I2C device")
    ):
        node = BatteryTelemetryNode()
    node.get_clock = FakeClock
    return node


def test_power_fields_written_when_ina219_absent(monkeypatch, tmp_path):
    node = make_node_without_ups(monkeypatch, tmp_path, readings_from([5.0, 4.8, 4.9]))
    node.publish_tick()
    node.append_tick()

    record = read_records()[0]
    assert record == {
        "timestamp": {"sec": 42, "nanosec": 7},
        "ext5v_v": 4.9,
        "ext5v_min_v": 4.8,
    }


def test_power_fields_written_and_min_reset_when_ups_read_fails(monkeypatch, tmp_path):
    def failing_ups(ina, estimator):
        raise OSError("I2C read error")

    ext5v = readings_from([5.0, 4.6, 4.9, 5.05, 5.02])
    node = make_node_with_ups(monkeypatch, tmp_path, raise_no_device, ext5v)
    monkeypatch.setattr(
        "dome_telemetry.nodes.battery_telemetry_node.read_ups_stats", failing_ups
    )

    node.publish_tick()
    node.append_tick()
    node.publish_tick()
    node.append_tick()

    first, second = read_records()
    assert not (BATTERY_RECORD_KEYS - {"timestamp"}) & set(first)
    assert not WINDOW_KEYS & set(first)
    assert first["ext5v_min_v"] == 4.6
    assert second["ext5v_min_v"] == 5.02


def ups_reading(bus_voltage_v, current_a):
    return UpsStats(
        bus_voltage_v=bus_voltage_v, current_a=current_a, power_w=0.0, percent=50.0
    )


def test_window_tracks_bus_min_and_peak_discharge_then_resets(monkeypatch, tmp_path):
    node = make_node_with_ups(monkeypatch, tmp_path, raise_no_device, raise_no_device)
    readings = iter(
        [
            ups_reading(10.6, -0.7),
            ups_reading(10.4, -1.2),
            ups_reading(10.5, -0.9),
            ups_reading(11.0, -0.6),
            ups_reading(11.1, 0.3),
            ups_reading(11.2, 0.4),
        ]
    )
    monkeypatch.setattr(
        "dome_telemetry.nodes.battery_telemetry_node.read_ups_stats",
        lambda ina, estimator: next(readings),
    )

    node.publish_tick()
    node.publish_tick()
    node.append_tick()
    node.publish_tick()
    node.publish_tick()
    node.append_tick()

    first, second = read_records()
    assert first["bus_min_v"] == 10.4
    assert first["peak_discharge_a"] == 1.2
    assert second["bus_min_v"] == 11.0
    assert second["peak_discharge_a"] == 0.6


def test_charging_only_window_reports_zero_discharge(monkeypatch, tmp_path):
    node = make_node_with_ups(monkeypatch, tmp_path, raise_no_device, raise_no_device)
    node.publish_tick()
    node.append_tick()
    assert read_records()[0]["peak_discharge_a"] == 0.0
