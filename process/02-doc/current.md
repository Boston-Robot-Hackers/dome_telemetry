# dome_telemetry — Current Session Handoff

## Open

### Status when we left off (2026-12-17)

- **`dome_home()` now comes from the new package `dome_common`** (dome2's TF23.3).
  Build it with this package, or base's battery node does not start. Not yet run
  on the robot.

### Where the work stands (2026-12-02): scope widened to stack telemetry

- **Scope widened** (`spec.md`, `CLAUDE.md`): this is now the DOME stack's
  telemetry package. Built: the battery node. Planned: a telemetry library
  every package writes through, `config/telemetry.yaml`, a sampler node, and
  the offline analyzer `domelog`.
- **Design:** `process/02-doc/design-telemetry.md`, settled with the owner
  on 2026-12-02. Six stages; only stage 1 is filed.
- **F04 (`domelog`, stage 1) is filed and not approved.** It reads today's
  files as they are; no writer changes. Companion: `dome_nav` F43, the
  `report`, `filters` and `replay` plug-in.
- **Rule from the design:** this package imports no other DOME package, except
  `dome_common` and the message packages.

**Next:** on "go", TF04.0: agree the output prototypes (`timeline` and the
battery summary are in the task file; `runs` and `check` still to mock up).

### Open

- **The Pi's 5V rail browns out at around 12 W** (found in F02). Fixing the
  supply is a hardware question: the buck converter rating, the cable, or a
  separate rail for the OAK-D. It isn't a software task yet.
- **Not yet seen:** a record surviving a real brownout (F03).

- **`d b` re-check:** confirm `/telemetry/battery` publishes now the UPS is
  connected. Today's `12-02-telemetry` file has battery readings, so the
  file side works.
- **Stages 2–6 of the telemetry design** are not filed.
- **`setup.py` has no `Author:` line,** so the pre-commit hook skips it.

### Review notes (not blocking)

- At the 0.5 s publish interval, a failing Pi power reader warns twice a
  second, and `vcgencmd` is forked twice a second.

### Caveats

- `uv` and `ruff` aren't installed on the robot. Use `/usr/bin/python3 -m
  pytest test/`, and `~/ros2_ws/src/dome_vision/.ruff-venv/bin/ruff`.
