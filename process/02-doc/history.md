# History

## 2026-12-02 — scope widened; telemetry design; F04 filed

- **Scope** widened from battery telemetry to the stack's telemetry
  (`spec.md`, `CLAUDE.md`, `package.xml`, `setup.py`, `README.md`).
- **Design note** `design-telemetry.md` written from an architect analysis
  and the owner's decisions.
- **F04 / TF04** (`domelog` analyzer, stage 1) filed, not approved.

## 2026-11-18 — launch conventions, j3 layout, `d b` re-test

- **F05 (in dome2):** `launch/robot.launch.py` follows dome2's launch
  conventions; its docstring and the README give the real intervals (0.5 s
  publish, 10 s append).
- **Moved to the j3 layout:** docs under `process/`, `.claude` synced,
  `.githooks/pre-commit` active.
- **`d b` re-test:** the node starts and stops cleanly; the UPS I2C was not
  yet connected.

## 2026-08-04 — F20: package created

Package scaffolded and implemented as part of `dome_control`'s F20 (move
battery telemetry out of `dome_control` into a standalone package). All 7
tasks (T01–T07) done:

- `BatteryStats.msg` added to `dome_telemetry_msgs` (hosted in `dome_vision`).
- `dome_telemetry` ament_python package scaffolded, `.claude/` kit copied
  from `~/j3`.
- `ups_status.py` (INA219 driver, `SocEstimator`, `read_ups_stats`) moved
  here from `dome_control`.
- `BatteryTelemetryNode` implemented: fail-soft INA219 open, single 60s
  timer, publishes `/telemetry/battery`.
- `dome_control`'s `TelemetryNode` switched to subscribe to
  `/telemetry/battery` instead of owning the INA219.
- `dome_telemetry/launch/robot.launch.py` added, included from `dome2`'s
  `gendrv.launch.py`.
- Docs: literate docs for `ups_status.py` and `battery_telemetry_node.py`,
  `dome_control`'s `02-doc/current.md` and `01-literate/27-telemetry_node.md`
  updated.

Unit tests: 10/10 passing (`test/`).

## 2026-08-04 — F20: on-robot verification passed

Two install-time bugs found and fixed before the demo succeeded:

- `setup.py`'s `data_files` never installed `launch/robot.launch.py`, so
  `bl.include("dome_telemetry", "robot.launch.py")` from `gendrv.launch.py`
  failed with "Could not find file or directory". Fixed by adding the
  `launch/*.launch.py` glob (matching the `dome_mission`/`dome_nav`
  convention).
- After that fix, `battery_telemetry_node` failed to import `BatteryStats`
  from `dome_telemetry_msgs` — a stale install missing the message. Fixed
  with a clean rebuild of `dome_telemetry_msgs`.

Re-run confirmed on the live robot: `/telemetry/battery` publishes with
plausible values, and `dome_control`'s combined `/telemetry` still carries
`ups_*` fields sourced from it. F20 and TF20 (in `dome_control`) moved to
`done/`.

## 2026-08-05 — F01: configurable publish interval + telemetry file append

`BatteryTelemetryNode` split its single 60s timer into two independent
timers, each with its own configurable interval:

- **Publish timer** (`publish_interval_s`, default 10s) — unchanged
  behavior, renamed `tick()` -> `publish_tick()`.
- **File append timer** (`file_append_interval_s`, default 60s) — new
  `append_tick()`, reads the UPS independently (no cache shared with the
  publish timer) and appends one JSON-lines record to
  `$DOME_HOME/telemetry/mm-dd-telemetry`. `$DOME_HOME` defaults to
  `~/.dome`. The `telemetry/` directory is auto-created; the filename is
  re-derived from the current date on every append tick, so the file rolls
  over automatically at midnight with no restart.

Both timers stay fail-soft (no publish, no append when the INA219 is
unavailable), matching the existing `self.ina is None` guard.

Spec updated: the old "fixed 60s, no CSV/file logging" constraint and
"configurable interval only if a real need arises" non-goal were replaced
— both intervals are now first-class params and file logging is in scope.

Unit tests: 18/18 passing (`test/`), including midnight rollover and
directory auto-creation. Literate doc `process/01-literate/02-battery_telemetry_node.md`
regenerated for the two-timer design. F01 and TF01 moved to `done/`.

## 2026-10-22 — F02: Pi 5V power health in the telemetry file

The 16:37 hard reset came after 7 kernel `Undervoltage detected!` events,
but the battery-only telemetry looked healthy (10.74 V, 54.6%). The battery
pack and the Pi's 5V input are different points in the power path.

New `pi_power.py` reads two sources:

- the firmware `get_throttled` bitmask, from sysfs
- the Pi 5 PMIC `EXT5V_V` reading, via `vcgencmd`

`BatteryTelemetryNode` adds five fields to each record: `throttled_raw`,
`is_undervoltage_now`, `has_undervoltage_since_boot`, `ext5v_v`, and
`ext5v_min_v`. The minimum is sampled on the 0.5 s publish tick. The
format change is additive, so old files stay valid. 35/35 unit tests pass.

**On-robot verification passed**, also on 2026-10-22:

- **Idle (~7 W):** no throttle flags; `ext5v_min_v` between 4.87 and
  5.00 V.
- **Pre-crash load (~12 W):** `throttled_raw` `0x50000` (undervoltage and
  throttling since boot) and `ext5v_min_v` 4.756 V. These line up with 9
  kernel undervoltage events from 17:18:11 to 17:19:29.

**Finding:** the 5V supply can't hold up at about 12 W. The brownouts are
shorter than the 0.5 s sampling interval, so the sticky flag is the
reliable signal and `ext5v_min_v` shows the trend.

F02 and TF02 moved to `done/`.

## 2026-10-22 — F03 crash-durable power telemetry

**Why:** the 19:57 brownout left no record. The node had started under a
minute earlier, and appends were once a minute.

**What changed:**

- Appends every 10 s (was 60 s), each flushed and `fsync`ed.
- Power fields are written even when the UPS is absent or a read fails;
  `ext5v_min_v` resets on every append. This fixes both `append_tick`
  review bugs.
- New `bus_min_v`/`peak_discharge_a` window fields in each record.
- `ext5v_v`/`is_undervoltage_now` added to `BatteryStats` (in
  `dome_telemetry_msgs`) and published on `/telemetry/battery`.
- 43/43 unit tests pass; `dome_control`'s telemetry tests pass.

**On-robot verification passed** on a full pack (11.97 V). The OAK-D start
showed as a current peak of 0.6 → ~1.1 A and a 5 V dip to 4.875 V, with no
undervoltage. A record surviving a real brownout hasn't been observed yet.

F03 and TF03 moved to `done/`.
