# dome_telemetry — Current Session Handoff

## Open

- **F02 is done** (see `02-doc/history.md`). It confirmed that the Pi's
  5V rail browns out at around 12 W. **Open hardware question:** fix the
  5V supply (buck converter rating, cable, or a separate rail for the
  OAK-D). That isn't a software task yet.
- **Review notes from the 2026-10-22 checkpoint (not blocking, for a
  later decision):**
  - `append_tick` returns early when the INA219 is absent or a read
    fails, so the Pi power fields are lost too — the very case F02 is
    meant to diagnose. A failed UPS read also leaves `ext5v_min_v`
    unreset, so the next record's min covers two windows.
  - At the 0.5 s publish interval, a failing Pi power reader warns twice
    a second, and `vcgencmd` is forked twice a second.
- **Tooling:** `ruff` isn't installed on the robot. Checkpoints run it
  from a scratchpad venv. Also, `.githooks/` doesn't exist in this clone,
  so the pre-commit header stamping isn't active.
- **Next software candidate:** fix the two `append_tick` bugs above, as a
  chore with regression tests or as a small feature. Not started.
