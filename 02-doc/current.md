# dome_telemetry — Current Session Handoff

## Open

- **F02 is done** (see `02-doc/history.md`). It confirmed that the Pi's
  5V rail browns out at around 12 W. **Open hardware question:** fix the
  5V supply (buck converter rating, cable, or a separate rail for the
  OAK-D). That isn't a software task yet.
- **F03 (crash-durable power telemetry) is done** (2026-10-22): 10 s
  fsynced appends, power fields kept when the UPS fails, `bus_min_v`/
  `peak_discharge_a` window peaks, `ext5v_v`/`is_undervoltage_now` on
  `/telemetry/battery`. Verified on the robot. Not committed (this repo and
  `dome_telemetry_msgs`). Still unobserved: a record surviving a real
  brownout.
- **Review note (not blocking):** at the 0.5 s publish interval, a failing
  Pi power reader warns twice a second, and `vcgencmd` is forked twice a
  second.
- **Tooling:** `ruff` isn't installed on the robot. Checkpoints run it
  from a scratchpad venv. Also, `.githooks/` doesn't exist in this clone,
  so the pre-commit header stamping isn't active.
- **Next:** no software task queued; the 5 V supply fix is hardware.
