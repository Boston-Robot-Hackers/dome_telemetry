# TF02 Pi 5V power health in the telemetry file, for Feature F02
**Date Created:** 2026-10-22

## TF02.0 — pure power-health module
**Status**: done
**Description**: Add `dome_telemetry/pi_power.py` with pure parsers:

- `decode_throttled(raw_text) -> (raw_int, is_undervoltage_now, has_undervoltage_since_boot)`
- `parse_ext5v(vcgencmd_output) -> float`

Parse errors raise with context. Thin readers for the sysfs file and
`vcgencmd` are kept separate from the parsers.

**Test**: parser unit tests for known strings (`"0"`, `"50005"`,
`"EXT5V_V volt(24)=4.92986000V"`) and malformed input.

## TF02.1 — wire into BatteryTelemetryNode
**Status**: done
**Description**: At startup, probe each source once and warn if it is
unavailable. On each publish tick, sample `ext5v_v` and track the min
since the last append. On each append tick, add the F02 fields to the
record and reset the min. `build_telemetry_record` takes the power-health
snapshot.

**Test**: node unit tests with injected fake readers, covering field
presence and min tracking.

## TF02.2 — write remaining tests and confirm the full suite passes
**Status**: done
**Description**: Fill the gaps left by TF02.0-TF02.1:

- fields are left out when a source is unavailable
- min resets after each append
- the existing record keys are unchanged (old files stay compatible)
- a read failure mid-run warns and does not crash

Then run the full `test/` suite.

**Test**: this step is the test task.

## TF02.3 — on-robot verification
**Status**: done
**Description**: Run the F02 demo on the Pi 5 under OAK-D load.

**Test**: manual (hardware-only), so it is not in the plain test run.

**Manual test record (2026-10-22, dome-R1):**

- **Command**: `colcon build --packages-select dome_telemetry`, then
  `ros2 launch dome_telemetry robot.launch.py`. After that, `tail -1` of
  the day's telemetry file each minute, and
  `journalctl -k --since 17:13 | grep -i undervoltage`.
- **Setup**: the node was relaunched at 17:13:55, idle at first, then the
  robot was brought back to the pre-crash load (~12 W).
- **Expected**: the F02 fields appear in every record, and an
  undervoltage in the journal lines up with
  `has_undervoltage_since_boot: true` and a low `ext5v_min_v`.
- **Actual**: all five fields were present from the first append, and
  both sources probed fine.
  - Idle (~7 W): `throttled_raw` was 0. `ext5v_min_v` ranged from 4.87 to
    5.00 V.
  - Under load (11.8 W), the 17:18:55 record had `throttled_raw` 327680
    (`0x50000`: bits 16 and 18, undervoltage and throttling since boot),
    `has_undervoltage_since_boot: true`, and `ext5v_min_v` 4.756 V.
  - The kernel logged 9 `Undervoltage detected!` events, 17:18:11–17:19:29,
    the first 16 s after the last clean record. **Pass.**
- **Observation**: the lowest sampled voltage (4.756 V) stayed above the
  ~4.63 V undervoltage threshold. The dips are shorter than the 0.5 s
  sampling interval, so `ext5v_min_v` shows the trend and the sticky
  flag catches the event itself.

## TF02.4 — project docs
**Status**: done
**Description**: Record the new record fields in `process/02-doc/spec.md` and
update `process/02-doc/current.md`.

**Test**: n/a (docs).
