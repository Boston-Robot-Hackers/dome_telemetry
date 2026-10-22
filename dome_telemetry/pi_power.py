#!/usr/bin/env python3
# pi_power — Raspberry Pi 5V rail health: firmware throttle flags and PMIC 5V reading
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-10-22
# Updated: 2026-10-22
# Open Source Under MIT license
"""Read and decode the Pi's own view of its 5V supply (feature F02).

Two sources, both independent of the INA219 battery monitor:

- Firmware throttle bitmask from sysfs (`get_throttled`), hex text. Bit 0 is
  "undervoltage right now"; bit 16 is the sticky "undervoltage has occurred
  since boot", which survives between 60s file appends.
- The Pi 5 PMIC's EXT5V_V ADC channel via `vcgencmd pmic_read_adc EXT5V_V`,
  the actual 5V input voltage (~5ms per call).

Parsers are pure and raise ValueError on unexpected text; the readers are
thin I/O wrappers around them.
"""

import re
import subprocess
from dataclasses import dataclass

THROTTLED_PATH = "/sys/devices/platform/soc/soc:firmware/get_throttled"
UNDERVOLTAGE_NOW_BIT = 1 << 0
UNDERVOLTAGE_SINCE_BOOT_BIT = 1 << 16
EXT5V_PATTERN = re.compile(r"EXT5V_V volt\(\d+\)=([0-9.]+)V")
VCGENCMD_TIMEOUT_S = 1.0


@dataclass
class ThrottleState:
    raw: int
    is_undervoltage_now: bool
    has_undervoltage_since_boot: bool


def decode_throttled(raw_text: str) -> ThrottleState:
    """Decode the hex `get_throttled` text (e.g. "50005") into named flags."""
    try:
        raw = int(raw_text.strip(), 16)
    except ValueError as exc:
        raise ValueError(f"unparseable get_throttled value {raw_text!r}") from exc
    return ThrottleState(
        raw=raw,
        is_undervoltage_now=bool(raw & UNDERVOLTAGE_NOW_BIT),
        has_undervoltage_since_boot=bool(raw & UNDERVOLTAGE_SINCE_BOOT_BIT),
    )


def parse_ext5v(vcgencmd_output: str) -> float:
    """Extract volts from `vcgencmd pmic_read_adc EXT5V_V` output."""
    match = EXT5V_PATTERN.search(vcgencmd_output)
    if match is None:
        raise ValueError(f"no EXT5V_V reading in {vcgencmd_output!r}")
    return float(match.group(1))


def read_throttled(path: str = THROTTLED_PATH) -> ThrottleState:
    with open(path) as throttled_file:
        return decode_throttled(throttled_file.read())


def read_ext5v_v() -> float:
    result = subprocess.run(
        ["vcgencmd", "pmic_read_adc", "EXT5V_V"],
        capture_output=True,
        text=True,
        check=True,
        timeout=VCGENCMD_TIMEOUT_S,
    )
    return parse_ext5v(result.stdout)


def power_health_fields(
    throttle: ThrottleState | None,
    ext5v_v: float | None,
    ext5v_min_v: float | None,
) -> dict:
    """Return the F02 telemetry-record fields, omitting any unavailable source."""
    fields = {}
    if throttle is not None:
        fields["throttled_raw"] = throttle.raw
        fields["is_undervoltage_now"] = throttle.is_undervoltage_now
        fields["has_undervoltage_since_boot"] = throttle.has_undervoltage_since_boot
    if ext5v_v is not None:
        fields["ext5v_v"] = ext5v_v
    if ext5v_min_v is not None:
        fields["ext5v_min_v"] = ext5v_min_v
    return fields
