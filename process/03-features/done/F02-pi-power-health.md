# Feature description for feature F02

## F02 — Pi 5V power health in the telemetry file
**Priority**: High
**Date Created:** 2026-10-22
**Done:** yes
**Tasks File Created:** yes
**Tests Written:** yes
**Test Passing:** yes
**Description**: On 2026-10-22 the Pi hard-reset at 16:37:37 during an
OAK-D session. The kernel journal showed 7 `Undervoltage detected!` events
in the final ~2 minutes, but the telemetry file only had battery-side
numbers (10.74 V, 54.6%), so it could not show that the **Pi's 5 V rail**
was failing. This feature records that rail next to the battery data.

## What gets recorded

Each JSON-lines record in `$DOME_HOME/telemetry/mm-dd-telemetry` gains:

- `throttled_raw` — the firmware throttle bitmask, read from sysfs
  `/sys/devices/platform/soc/soc:firmware/get_throttled` (hex text, no
  subprocess, no special group).
- `is_undervoltage_now` / `has_undervoltage_since_boot` — bits 0 and 16
  decoded, so the file reads without a bit-table.
- `ext5v_v` — the Pi's actual 5 V input voltage at append time, from
  `vcgencmd pmic_read_adc EXT5V_V` (Pi 5 PMIC, ~5 ms per call).
- `ext5v_min_v` — the **lowest** 5 V reading seen since the previous
  append. Sampled on the existing 0.5 s publish tick, so a short sag
  between 60 s appends is still caught.

## Decisions

- **File record only — `BatteryStats.msg` is not changed.** That keeps the
  change inside this package and away from `dome_telemetry_msgs`.
- **Fail-soft per source**, same as the INA219: if a source is missing
  (not a Pi 5, no `vcgencmd`), log one warning at startup and leave those
  fields out. Battery logging is unaffected.
- **Persisted-format change is additive.** The new keys are optional, and
  old files stay valid.

## How to Demo
**Setup**: The node is running on the robot.

**Steps**:
1. Wait 60 s or more, then `tail -1 ~/.dome/telemetry/$(date +%m-%d)-telemetry`.
2. Check that the new fields are present, and that `ext5v_v` is about 4.9-5.1 V.
3. Under OAK-D load, compare `ext5v_min_v` with `journalctl -k | grep -i undervoltage`.

**Expected output**: Each record shows the 5 V rail and the throttle flags.
An undervoltage in the journal lines up with
`has_undervoltage_since_boot: true` and a low `ext5v_min_v`.

## Process Gate
After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
