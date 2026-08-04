# dome_telemetry — Current Session Handoff

## Open

- **F20 hardware verification**: implementation + unit tests are done (see
  `02-doc/history.md`), but the on-robot demo steps have not been run yet —
  `bl dome2 gendrv.launch.py`, then `ros2 topic echo /telemetry/battery`
  (expect a message every ~60s with plausible `bus_voltage_v`/`percent`),
  and confirm `dome_control`'s `/telemetry` still carries `ups_*` fields
  when both are running.
