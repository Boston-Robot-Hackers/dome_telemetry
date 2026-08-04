# History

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
