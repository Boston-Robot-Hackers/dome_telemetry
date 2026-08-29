---
version: "1.1"
generated: "2026-08-29"
---

# ups_status: INA219 UPS Driver and Battery SoC Estimator

`ups_status.py` is the low-level driver for the robot's UPS, an **INA219**
current/power monitor read over I2C. It provides both a raw register driver
and a clean data-returning API used by `BatteryTelemetryNode` (feature F20).
The battery State of Charge (SoC) is estimated via a session-peak voltage
model rather than a fixed linear mapping.

This module moved here from `dome_control` as part of F20: battery telemetry
is now a standalone package, launched with hardware driver bringup
(`gendrv.launch.py`) instead of the control/vision/voice stack, so that
reading the UPS has near-zero impact on the rest of the robot.

## The INA219 Driver

The `INA219` class is a thin register-level driver. The chip exposes exactly
six registers (config, shunt voltage, bus voltage, power, current,
calibration); the driver maps each. Most reads rewrite the calibration
register first, because the chip can lose it on certain bus events.

### Calibration is a hardware fact, not a preference

Two calibration methods ship, and **the shunt resistor on the board decides
which one is correct** — this is not a tuning knob:

| | `set_calibration_32V_2A` | `set_calibration_16V_5A` |
|---|---|---|
| assumed shunt | 0.1 Ω | **0.01 Ω** ← this board |
| `_cal_value` | 4096 | 26868 |
| current LSB | 100 µA/bit | 152.4 µA/bit |
| power LSB | 2 mW/bit | 3.048 mW/bit |
| gain / bus range | ÷8 320 mV, 32 V | ÷2 80 mV, 16 V |

`__init__` selects **16V/5A**, matching this board's 0.01 Ω shunt.

Why it matters: the chip computes `Current_reg = Vshunt_reg × cal / 4096`,
and the shunt register's LSB is 10 µV. Working that through, the 32V/2A
settings report `Vshunt × 1e4` mA and the 16V/5A settings report
`Vshunt × 1e5` mA. On a 0.01 Ω board the former under-reports **current and
power by a factor of ten**, silently — bus voltage is unaffected, since its
4 mV LSB is the same either way and the 16V vs 32V range only moves the
overflow flag. A plausible-looking voltage next to a 10×-wrong current is
exactly the kind of failure that survives a casual glance.

The previous driver, calibrated for 32V/2A, is kept verbatim as
`ups_old_status.py` for reference. Nothing imports it.

| Reader | Returns | Notes |
|--------|---------|-------|
| `getBusVoltage_V` | load-side voltage (V) | first read discarded, then `>>3 * 0.004` |
| `getShuntVoltage_mV` | shunt drop (mV) | signed |
| `getCurrent_mA` | current (mA) | **negative = discharging, positive = charging** |
| `getPower_W` | power (W) | |

## Design Decision: Return Data, Never Print

The original module only printed in a `while True` loop. A clean, testable
API returns data and is decoupled from any I/O loop:

- `UpsStats` — a dataclass snapshot: `bus_voltage_v`, `current_a`, `power_w`, `percent`.
- `read_ups_stats(ina, estimator)` — reads an existing `INA219` handle, converts
  mA → A, delegates SoC to the estimator. Opens no device and prints nothing.

The legacy `__main__` print loop is preserved for manual hardware checks; it
drives off `read_ups_stats` so the demo and the node share one code path.

## Battery SoC: Session-Peak Voltage Model

A fixed linear map (9.0 V = 0%, 12.6 V = 100%) is unreliable: the true 100%
voltage varies across charge cycles, and voltage continues to rise for 1–2
hours after the charger disconnects (surface-charge relaxation). A hardcoded
`v_full` is therefore an unreliable anchor.

`SocEstimator` solves this by tracking the **session-peak voltage** as a
running proxy for full charge:

```python
class SocEstimator:
    def estimate(self, voltage: float, current: float = 0.0) -> float:
        self.v_full = max(self.v_full, voltage)
        v_corrected = voltage - current * self.r_int
        soc = (v_corrected - self.v_empty) / (self.v_full - self.v_empty) * 100
        return max(0.0, min(100.0, round(soc, 1)))
```

Key parameters and their defaults:

| Parameter | Default | Source |
|-----------|---------|--------|
| `v_empty` | 9.0 V | observed in telemetry when `ups_percent` hit 0 |
| `v_full_initial` | 12.18 V | peak from telemetry070626.csv |
| `r_int` | 0.0 Ω | wired, disabled; set >0 to correct for load sag |

### Sign Convention for R_INT

The INA219 on this board returns **negative current when discharging**,
confirmed against a real unplugged-battery session: bus voltage fell
steadily over the run (unambiguous discharge) while `current_a` stayed
negative throughout. Under discharge, the measured bus voltage sags below
the true open-circuit voltage by `I × R_int`. Since `current` is negative
during discharge, *subtracting* it recovers the open-circuit voltage:

```
v_corrected = voltage - current * r_int
```

The `r_int=0.0` default makes the distinction moot until hardware
measurements justify tuning it.

### Ownership and Lifecycle

`BatteryTelemetryNode` creates one `SocEstimator` at startup. It persists
across every 60s read tick, accumulating the session peak. No state is
shared between nodes or test runs.

```
BatteryTelemetryNode.__init__
  └─ self.estimator = SocEstimator()
  └─ self.ina = INA219(...)          (fail-soft: None if open fails)

BatteryTelemetryNode.tick()   (every 60s)
  └─ read_ups_stats(self.ina, self.estimator)
       └─ estimator.estimate(bus_v, current_a)
            └─ updates self.v_full, returns SoC
```

## Observations and Possible Improvements

- **Non-linear curve**: Lead-acid and LiFePO4 discharge curves are strongly
  nonlinear. A lookup table (voltage → SoC) per chemistry would be more
  accurate than a linear model once the battery chemistry is confirmed.
- **R_INT calibration**: Internal resistance could be auto-estimated from
  paired open-circuit and loaded voltage readings. Currently it requires
  manual tuning.
- **Session-peak drift**: If the robot is never fully charged during a
  session, `v_full` stays at `v_full_initial`. A persisted `v_full` across
  reboots would remove that cold-start bias.
- **Chemistry mismatch**: The current header comment says "3S LiPo (9V dead,
  12.6V full)" but observed telemetry may indicate a different pack.
  Aligning the comment with confirmed hardware would reduce confusion.
