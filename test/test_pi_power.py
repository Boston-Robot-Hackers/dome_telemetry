"""Tests for pi_power (feature F02): throttle/EXT5V parsers, readers, field map."""

import subprocess
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from dome_telemetry.pi_power import (
    ThrottleState,
    decode_throttled,
    parse_ext5v,
    power_health_fields,
    read_ext5v_v,
    read_throttled,
)


def test_decode_throttled_zero_is_healthy():
    assert decode_throttled("0\n") == ThrottleState(0, False, False)


def test_decode_throttled_undervoltage_now_and_since_boot():
    state = decode_throttled("50005")
    assert state.raw == 0x50005
    assert state.is_undervoltage_now is True
    assert state.has_undervoltage_since_boot is True


def test_decode_throttled_sticky_bit_only():
    state = decode_throttled("10000")
    assert state.is_undervoltage_now is False
    assert state.has_undervoltage_since_boot is True


def test_decode_throttled_rejects_garbage():
    with pytest.raises(ValueError, match="get_throttled"):
        decode_throttled("throttled=0x0")


def test_parse_ext5v_reads_volts():
    assert parse_ext5v("     EXT5V_V volt(24)=4.92986000V\n") == 4.92986


def test_parse_ext5v_rejects_missing_channel():
    with pytest.raises(ValueError, match="EXT5V_V"):
        parse_ext5v('error=1 error_msg="Command not registered"')


def test_read_throttled_reads_file(tmp_path):
    throttled_file = tmp_path / "get_throttled"
    throttled_file.write_text("50000\n")
    state = read_throttled(str(throttled_file))
    assert state.has_undervoltage_since_boot is True
    assert state.is_undervoltage_now is False


def test_read_throttled_missing_file_raises_oserror(tmp_path):
    with pytest.raises(OSError):
        read_throttled(str(tmp_path / "absent"))


def test_read_ext5v_v_parses_vcgencmd_stdout():
    completed = SimpleNamespace(stdout="EXT5V_V volt(24)=5.01000000V\n")
    with patch("dome_telemetry.pi_power.subprocess.run", return_value=completed) as run:
        assert read_ext5v_v() == 5.01
    assert run.call_args.args[0] == ["vcgencmd", "pmic_read_adc", "EXT5V_V"]


def test_read_ext5v_v_propagates_command_failure():
    error = subprocess.CalledProcessError(1, "vcgencmd")
    with (
        patch("dome_telemetry.pi_power.subprocess.run", side_effect=error),
        pytest.raises(subprocess.SubprocessError),
    ):
        read_ext5v_v()


def test_power_health_fields_all_sources():
    fields = power_health_fields(ThrottleState(0x50005, True, True), 4.9, 4.7)
    assert fields == {
        "throttled_raw": 0x50005,
        "is_undervoltage_now": True,
        "has_undervoltage_since_boot": True,
        "ext5v_v": 4.9,
        "ext5v_min_v": 4.7,
    }


def test_power_health_fields_omits_unavailable_sources():
    assert power_health_fields(None, None, None) == {}
    assert power_health_fields(None, 5.0, 5.0) == {"ext5v_v": 5.0, "ext5v_min_v": 5.0}
