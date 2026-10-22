# dome_telemetry — Current Session Handoff

## Open

- **F02 (Pi 5V power health in the telemetry file) — in progress.**
  TF02.0–TF02.2 and TF02.4 are done: `pi_power.py` plus node wiring add
  `throttled_raw`, `is_undervoltage_now`, `has_undervoltage_since_boot`,
  `ext5v_v`, and `ext5v_min_v` to each JSON-lines record. 35/35 tests
  pass, and the real readers return correct values on the Pi 5.
  Motivation: the 2026-10-22 16:37 hard reset, preceded by 7 kernel
  `Undervoltage detected!` events that the battery-only telemetry could
  not show.
- **Next step: TF02.3, on-robot verification.** `colcon build
  --packages-select dome_telemetry`, relaunch, wait 60 s, then
  `tail -1 ~/.dome/telemetry/$(date +%m-%d)-telemetry`. Repeat under
  OAK-D load and compare `ext5v_min_v` against
  `journalctl -k | grep -i undervoltage`.
- **Review notes from the 2026-10-22 checkpoint (not blocking, for a
  later decision):**
  - `append_tick` returns early when the INA219 is absent or a read
    fails, so the Pi power fields are lost too — the very case F02 is
    meant to diagnose. A failed UPS read also leaves `ext5v_min_v`
    unreset, so the next record's min covers two windows.
  - At the 0.5 s publish interval, a failing Pi power reader warns twice
    a second, and `vcgencmd` is forked twice a second.
- **Tooling:** `ruff` isn't installed on the robot (a checkpoint used a
  scratchpad venv), and `.githooks/` doesn't exist in this clone, so the
  pre-commit header stamping isn't active.
