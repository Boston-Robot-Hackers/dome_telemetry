# dome_telemetry — Spec

The DOME stack's telemetry package. It has two parts:

- **Battery telemetry** (built): a standalone node that reads the UPS. Split
  out of `dome_control` (feature F20) so that reading the UPS has near-zero
  impact on, and no dependency on, the rest of the robot's software stack.
- **Stack telemetry** (scope widened 2026-12-02; stage 1 filed as F04, the
  rest not filed): what every DOME package uses to write telemetry, and the
  tool that reads it. Design: `process/02-doc/design-telemetry.md`.

**This package depends on no other DOME package** except
`dome_telemetry_msgs` and `dome_common`. Other packages depend on it, never the reverse.

## Scope: stack telemetry

Planned, in the stages of the design note. Nothing here is built yet.

- **Analyzer `domelog`** (`tools/domelog.py`, F04): an offline command-line
  tool that reads telemetry, ROS log and `sar` files and joins them on time.
  Files only: no ROS imports, so it runs on any machine with a checkout.
  Other packages add their own commands as plug-ins; `domelog` imports the
  plug-in, the plug-in never imports this package's analyzer.
- **Telemetry library:** one pure-Python module every node writes rows
  through. It owns file naming, the row schema (`source`, `event`, `stamp`,
  and `run` on run streams), the run identifier, sidecar files for large
  payloads, and automatic pruning of old files.
- **Configuration:** `config/telemetry.yaml` holds the defaults for what is
  collected; an optional `$DOME_HOME/config/telemetry.yaml` overrides them
  per machine.
- **Sampler node:** battery, host figures (load, CPU temperature, packet
  rates) and topics listed in the YAML, written as daily files.
- **General by design:** a new kind of telemetry is one library call in a
  node or one YAML entry, with no schema change.

## Scope: battery telemetry

- Read the INA219 UPS (current/power monitor) over I2C.
- Publish `dome_telemetry_msgs/BatteryStats` (header + `bus_voltage_v`,
  `current_a`, `power_w`, `percent`, plus the Pi's `ext5v_v` and
  `is_undervoltage_now` since F03) on `/telemetry/battery` on a
  configurable timer, default 0.5 seconds (`publish_interval_s` param).
  An unavailable 5V reading is published as NaN, an unavailable throttle
  state as `is_undervoltage_now: false`.
- Append each reading as one JSON-lines record to
  `$DOME_HOME/telemetry/mm-dd-telemetry` on a second, independent
  configurable timer, default 10 seconds (`file_append_interval_s` param;
  60 s before F03). Each append is flushed and `fsync`ed so the last
  records before a brownout survive a sudden power loss.
  The publish and append timers each read the UPS independently — they do
  not share a cached reading. `$DOME_HOME` defaults to `~/.dome`, matching
  the `dome_home()` helper convention in `dome_nav/utils.py`. The
  `telemetry/` directory is created if missing. The filename is re-derived
  from the current date on every append tick, so it rolls over to a new
  file automatically at midnight.
- Record the Pi's own 5V rail health in each file record (F02), so a
  brownout shows up next to the battery data:
  - `throttled_raw`, `is_undervoltage_now`, `has_undervoltage_since_boot` —
    the firmware throttle bitmask from sysfs `get_throttled` (bit 0 and the
    sticky bit 16).
  - `ext5v_v` — Pi 5 PMIC 5V input voltage at append time
    (`vcgencmd pmic_read_adc EXT5V_V`).
  - `ext5v_min_v` — lowest 5V reading since the previous append, sampled on
    the publish tick and reset after each append.

  Each source is probed once at startup and **omitted from records** if
  unavailable.
- Record battery-side window peaks in each file record (F03), sampled on
  the publish tick and reset after each append:
  - `bus_min_v` — lowest battery bus voltage since the previous append.
  - `peak_discharge_a` — highest discharge current since the previous
    append, positive amps; 0 when the window was only charging.

  Both are omitted when no UPS reading succeeded in the window.
- The battery node reads no other sensor source and does not depend on the
  control/vision/voice stack being up.
- Fail-soft: if the INA219 cannot be opened (device absent, I2C not wired)
  or a read fails, the node logs a warning and stays alive with no
  publishes. File appends continue as **power-only records** (no battery
  keys) as long as a Pi power source is available; readers must treat the
  battery keys as optional. With no source at all, nothing is appended.

## Non-Goals

- A recorder node that subscribes to other packages' event topics and
  writes their rows for them. Each node writes its own rows through the
  library (design note, *Decisions*).
- Importing any other DOME package, `dome_nav` included. Package-specific
  analysis lives in that package as a `domelog` plug-in.
- In the battery node: any source other than the UPS battery and the Pi's
  own 5V rail health (F02). Other sources belong to the sampler node.
- 5V sampling faster than the publish tick — the sticky undervoltage bit
  already catches sub-sample dips (F03).
- A combined live `/telemetry` topic — that's `dome_control`'s
  `TelemetryNode`, which subscribes to `/telemetry/battery`. Its CSV file
  logger is to be retired (design note, stage 6).
- Configurable I2C address — still a fixed constant; add only if a real
  need arises.

## Launch

Launched by dome2's `base.launch.py`, with the drivers
(`bl dome2 base.launch.py`), not tied to
`dome_control`/`dome_vision`/`dome_voice` launch files. Can also be
launched standalone via `dome_telemetry/launch/robot.launch.py`.

## Dependencies

`rclpy`, `dome_telemetry_msgs` (message package, its own repo at
`ros2_ws/src/dome_telemetry_msgs`), `ament_index_python`, `std_msgs`.
