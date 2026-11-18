# TF01 Description for Feature F01
**Date Created:** 2026-08-05

## TF01.0 — Add `dome_home()` path helper and JSON-line record builder
**Status**: done
**Description**: In `battery_telemetry_node.py` (or a small new
`telemetry_file.py` module), add:
- `dome_home() -> str` — `os.path.expanduser(os.environ.get("DOME_HOME", "~/.dome"))`,
  matching `dome_nav/utils.py`'s helper but implemented locally (no
  cross-package dependency).
- `telemetry_file_path(clock) -> str` — returns
  `{dome_home()}/telemetry/{mm-dd}-telemetry` for the current date, using
  the node's clock (not `datetime.now()` directly, so it's testable with a
  fake clock). Ensures the `telemetry/` directory exists (`os.makedirs(...,
  exist_ok=True)`).
- `build_telemetry_record(ups: UpsStats, clock) -> str` — one JSON object
  as a single line (timestamp + `bus_voltage_v`, `current_a`, `power_w`,
  `percent`).
Test: given a fixed fake date/clock, `telemetry_file_path` returns the
expected path and creates the directory; `build_telemetry_record` returns
valid single-line JSON with the expected fields.

## TF01.1 — Add `publish_interval_s` and `file_append_interval_s` params
**Status**: done
**Description**: Replace the single `PUBLISH_INTERVAL_S = 60.0` constant
with two ROS2 node parameters, declared in `__init__`:
- `publish_interval_s` (double, default `10.0`)
- `file_append_interval_s` (double, default `60.0`)
Read via `self.get_parameter(...).value` and used to create two separate
`self.create_timer(...)` calls instead of one.
Test: node constructed with parameter overrides exposes the configured
values (e.g. via the timer's period, or by storing the read values on
`self` and asserting them directly).

## TF01.2 — Split `tick()` into `publish_tick()` and `append_tick()`
**Status**: done
**Description**: Rename the existing `tick()` (publish-only) to
`publish_tick()`, unchanged in behavior. Add `append_tick()`: guarded by
the same `if self.ina is None: return` fail-soft check as `publish_tick`,
reads UPS stats independently (its own `read_ups_stats(self.ina,
self.estimator)` call — no cache shared with `publish_tick`), and appends
one line from `build_telemetry_record` to the path from
`telemetry_file_path`, opening the file in append mode.
Wire both timers in `__init__`: `self.create_timer(publish_interval_s,
self.publish_tick)` and `self.create_timer(file_append_interval_s,
self.append_tick)`.
Test: with INA219 mocked to a fixed reading, calling `append_tick()`
appends exactly one well-formed JSON line to the target file; calling it
twice appends two lines; `append_tick()` is a no-op (no file write) when
`self.ina is None`, matching the existing fail-soft test pattern for
`tick()`/`publish_tick()`.

## TF01.3 — Update literate docs and existing tests
**Status**: done
**Description**: Update `test_battery_telemetry_node.py` for the renamed
`tick()` -> `publish_tick()` (if any test references the old name).
Regenerate `process/01-literate/03-battery_telemetry_node.md` per
`.claude/literate.md`'s prompt to reflect the two-timer design.
Test: full `test/` suite passes.

## TF01.4 — Write remaining tests and confirm full suite passes
**Status**: done
**Description**: Fill any test gaps left by TF01.0-TF01.3 so the feature's test
suite is complete: midnight rollover (fake clock crossing a day boundary
produces a new file path), directory auto-creation when `telemetry/`
doesn't yet exist, and default parameter values when no override is given.
Run the full `test/` suite and confirm all pass before moving F01/TF01 to
`done/`.
