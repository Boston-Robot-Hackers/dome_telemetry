# TF03 Crash-durable power telemetry, for Feature F03
**Date Created:** 2026-10-22

## TF03.0 — durable appends
**Status**: done
**Description**: Change `DEFAULT_FILE_APPEND_INTERVAL_S` from 60 to 10. In
`append_tick`, `flush()` and `os.fsync()` the file after each write.

**Test**: unit test that an append calls `fsync` on the telemetry file
(with `os.fsync` mocked) and that the default interval is 10 s.

## TF03.1 — power fields independent of the UPS
**Status**: done
**Description**: Restructure `append_tick` so a missing INA219 or a failed
UPS read only drops the battery keys. The power fields are still written,
and `ext5v_min_v` is reset after every append either way.
`build_telemetry_record` accepts no UPS snapshot.

**Test**: unit tests for INA219 absent, UPS read failure, and the min
resetting in both cases.

## TF03.2 — window peaks for battery bus and current
**Status**: done
**Description**: On each publish tick, fold the UPS reading into
`bus_min_v` (lowest bus voltage) and `peak_discharge_a` (highest discharge
current, positive). Write both on append, then reset. Leave them out when
no UPS reading occurred in the window.

**Test**: unit tests with injected UPS readings covering min/peak
tracking, sign handling (charging current doesn't count), reset, and
omission.

## TF03.3 — 5 V rail on the topic
**Status**: done
**Description**: Add `float32 ext5v_v` and `bool is_undervoltage_now` to
`dome_telemetry_msgs/BatteryStats.msg` (its own repo, `ros2_ws/src/dome_telemetry_msgs`).
`build_battery_stats` fills them from the publish tick's readings. When a
source is unavailable, publish NaN and `false`, and document that in the
`.msg` comments.

Rebuild `dome_telemetry_msgs`, `dome_telemetry` and `dome_control`.

**Test**: unit test that `build_battery_stats` sets both fields, including
the unavailable case.

## TF03.4 — write remaining tests and confirm the full suite passes
**Status**: done
**Description**: Fill the gaps left by TF03.0–TF03.3:

- the existing record keys are unchanged when everything is available
  (old files stay compatible)
- a power-only record parses as valid JSON with no battery keys
- `dome_control`'s telemetry tests still pass against the new message

Then run the full `test/` suite.

**Test**: this step is the test task.

## TF03.5 — on-robot verification
**Status**: done
**Description**: Run the F03 demo on the Pi 5 under OAK-D load.

**Test**: manual (hardware-only), so it is not in the plain test run.

**Manual test record (2026-10-22, dome-R1):**

- **Command**: `colcon build --packages-select dome_telemetry_msgs
  dome_telemetry dome_control`, `ros2 launch dome_telemetry
  robot.launch.py`, then after ~30 s `bl dome_vision_ros
  dome_vision_ros.launch.py --config "$DOME_VISION_CONFIG" --depth true`.
  Checked with `ros2 topic echo --once /telemetry/battery` and the day's
  telemetry file.
- **Setup**: battery only, freshly charged (11.97 V, 89%).
- **Expected**: topic carries `ext5v_v`/`is_undervoltage_now`; records
  every 10 s with `bus_min_v`/`peak_discharge_a`; OAK-D start shows as a
  current peak and a 5 V dip.
- **Actual**: **Pass.**
  - Topic: `ext5v_v: 4.99`, `is_undervoltage_now: false`.
  - Records every 10 s from 20:43:10, all with the new fields.
  - OAK-D start (20:43:40–50): `peak_discharge_a` 0.6 → 1.0–1.14 A, power
    6.8 → 11 W, `ext5v_v` 5.06 → ~4.96 V, `ext5v_min_v` down to 4.875 V.
    `throttled` stayed `0x0`; no kernel undervoltage events.
- **Not observed**: the post-brownout check (demo step 3) — no brownout
  happened. Check it at the next real one.

## TF03.6 — project docs
**Status**: done
**Description**: Update `process/02-doc/spec.md` (10 s default, fsync, power-only
records, new fields, topic fields), `process/02-doc/notes.md` (interval default)
and `process/02-doc/current.md`. Remove the two `append_tick` review notes that
TF03.1 resolves.

**Test**: n/a (docs).
