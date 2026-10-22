# Feature description for feature F01

## F01 — Configurable publish interval + telemetry file append
**Priority**: Medium
**Date Created:** 2026-08-05
**Done:** yes
**Tasks File Created:** yes
**Tests Written:** yes
**Test Passing:** yes
**Description**: `BatteryTelemetryNode` currently only publishes
`/telemetry/battery` on a single fixed 60s timer. This feature adds a second
responsibility — appending each reading to a daily telemetry file — on its
own independent interval, and makes both intervals configurable.

Two independent timers:
- **Publish timer** — reads the UPS and publishes `BatteryStats` on
  `/telemetry/battery`. Interval: `publish_interval_s` param, default 10.
- **File append timer** — reads the UPS (independently, not from a cache)
  and appends one JSON-lines record to
  `$DOME_HOME/telemetry/mm-dd-telemetry`. Interval:
  `file_append_interval_s` param, default 60. `$DOME_HOME` defaults to
  `~/.dome` (same convention as `dome_nav/utils.py`'s `dome_home()`, but
  implemented locally to avoid a cross-package dependency). Creates
  `telemetry/` if missing. The filename is re-derived from the current
  date on every append tick, so it rolls over at midnight without a
  restart.

Both timers stay fail-soft: if the INA219 is unavailable, both are inert
(no publish, no append), matching the existing `self.ina is None` guard.

## How to Demo
**Setup**: Run `battery_telemetry_node` on hardware with the INA219 wired
(or note the fail-soft path if not).

**Steps**:
1. Launch the node with default params.
2. `ros2 topic hz /telemetry/battery` — confirm ~10s interval.
3. Wait 60s+, then check `~/.dome/telemetry/mm-dd-telemetry` exists and has
   one JSON line per append tick.
4. Relaunch with `-p publish_interval_s:=5.0 -p file_append_interval_s:=20.0`
   and confirm both intervals change accordingly.

**Expected output**: Topic publishes at the configured rate; file grows
with one valid JSON object per line at the configured rate; file rolls to a
new day's filename after midnight.
