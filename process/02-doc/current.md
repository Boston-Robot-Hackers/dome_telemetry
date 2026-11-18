# dome_telemetry — Current Session Handoff

## Open

### Pick up here (2026-11-18)

- **F05 (in dome2):** `launch/robot.launch.py` follows dome2's launch
  conventions.
  - It now has the standard header, usage lines and docstrings.
  - Its docstring and the README now give the real intervals: publish every
    0.5 s, file append every 10 s. They had said 60 s.
- **Moved to the j3 layout:** the docs are now under `process/`, `.claude` is
  synced from `~/j3`, and `.githooks/pre-commit` is installed and active.
- **`d b` re-test (2026-11-18):** the node starts and stops cleanly. The UPS
  I2C isn't connected yet, so it publishes nothing, as designed. Re-check
  `/telemetry/battery` once the UPS is connected.

### Open

- **The Pi's 5V rail browns out at around 12 W** (found in F02). Fixing the
  supply is a hardware question: the buck converter rating, the cable, or a
  separate rail for the OAK-D. It isn't a software task yet.
- **Not yet seen:** a record surviving a real brownout (F03).

### Review notes (not blocking)

- At the 0.5 s publish interval, a failing Pi power reader warns twice a
  second, and `vcgencmd` is forked twice a second.

### Caveats

- `uv` and `ruff` aren't installed on the robot. Use `/usr/bin/python3 -m
  pytest test/`, and `~/ros2_ws/src/dome_vision/.ruff-venv/bin/ruff`.
