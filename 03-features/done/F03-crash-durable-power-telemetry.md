# Feature description for feature F03

## F03 — Crash-durable power telemetry
**Priority**: High
**Date Created:** 2026-10-22
**Done:** yes
**Tasks File Created:** yes
**Tests Written:** yes
**Test Passing:** yes
**Description**: F02 put the Pi's 5 V rail in the telemetry file, and it
showed the 17:20 brownout on 2026-10-22 clearly. But the **19:57 crash
that day left no record at all**: the node had started ~60 s earlier, and
the robot died before its first once-a-minute append.

This feature makes the record survive a brownout, keeps the power fields
when the battery monitor fails, captures load peaks between appends, and
puts the 5 V rail on the live topic.

## Why

- **Appends are too rare for a crash.** At 60 s, up to a minute of the most
  important data — the seconds before a brownout — is never written.
- **Writes aren't forced to disk.** A record sitting in the OS write cache
  is lost on sudden power loss.
- **`append_tick` drops the power fields when the INA219 is absent or a read
  fails** (found in the 2026-10-22 checkpoint review). A failed read also
  leaves `ext5v_min_v` unreset, so the next record's min spans two windows.
- **Load spikes are invisible.** The OAK-D's startup surge falls between
  appends; only the 5 V minimum is tracked, not the matching current.
- **The 5 V rail is file-only.** It can't be plotted live against battery
  current in Foxglove.

## What changes

**File record** (`$DOME_HOME/telemetry/mm-dd-telemetry`):

- **Append every 10 s by default** (was 60 s). ~2 MB/day.
- **Each append is flushed and `fsync`ed.**
- **Power fields are written even when the UPS is absent or a read fails.**
  Battery keys are then left out of that record.
- **Two new window fields**, sampled on the publish tick, reset on append:
  - `bus_min_v` — lowest battery bus voltage since the last append.
  - `peak_discharge_a` — highest discharge current since the last append,
    as a positive number.

**Topic** (`/telemetry/battery`, `BatteryStats`):

- **Add `ext5v_v` and `is_undervoltage_now`.** This reverses F02's file-only
  decision. It means editing `dome_telemetry_msgs`, which is its own repo
  (`ros2_ws/src/dome_telemetry_msgs`), and rebuilding its consumers (`dome_control`'s
  `TelemetryNode`, `dome_vision`'s `power_stress_test.py`). Both read
  fields by name, so additive fields don't break them.

## Decisions

- **Persisted-format changes are additive.** Old files stay valid. The only
  new shape is a power-only record (no battery keys) when the UPS is
  unavailable — readers must treat battery keys as optional.
- **Spec change**: today the node writes nothing when the INA219 is absent.
  With F03 it still appends power-only records.
- **No faster 5 V sampling.** The sticky undervoltage bit already catches
  sub-sample dips; `ext5v_min_v` shows the trend. Revisit only if a crash
  record turns out to need it.
- **No second current sensor on the 5 V converter output.** A multimeter
  test answers that question without hardware or code.

## How to Demo
**Setup**: The node is running on the robot, with the rebuilt
`dome_telemetry_msgs`.

**Steps**:
1. `ros2 topic echo /telemetry/battery` — `ext5v_v` and
   `is_undervoltage_now` are present.
2. Start the OAK-D. Within 10 s, `tail -1` of today's telemetry file shows
   a higher `peak_discharge_a`, a lower `bus_min_v` and a lower
   `ext5v_min_v`.
3. After the next real brownout reboot, the file's last record is within
   ~10 s of the journal's last line for that boot
   (`journalctl -b -1 | tail -1`).

**Expected output**: The record shows the load spike and the 5 V sag, and
the last seconds before a crash are on disk.

## Process Gate
After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
