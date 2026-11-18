# dome_telemetry — Spec

Standalone ROS2 package for battery telemetry on the DOME robot. Split out
of `dome_control` (feature F20) so that reading the UPS has near-zero impact
on, and no dependency on, the rest of the robot's software stack.

## Scope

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
- No other sensor sources, no dependency on the control/vision/voice stack
  being up.
- Fail-soft: if the INA219 cannot be opened (device absent, I2C not wired)
  or a read fails, the node logs a warning and stays alive with no
  publishes. File appends continue as **power-only records** (no battery
  keys) as long as a Pi power source is available; readers must treat the
  battery keys as optional. With no source at all, nothing is appended.

## Non-Goals

- Any telemetry source other than the UPS battery and the Pi's own 5V
  rail health (F02).
- 5V sampling faster than the publish tick — the sticky undervoltage bit
  already catches sub-sample dips (F03).
- Combining with other robot telemetry — that's `dome_control`'s
  `TelemetryNode`, which subscribes to `/telemetry/battery` for its
  combined `/telemetry` topic.
- Configurable I2C address — still a fixed constant; add only if a real
  need arises.

## Launch

Launched as dome2's `battery` subsystem
(`bl dome2 robot.launch.py --options "d b"`), not tied to
`dome_control`/`dome_vision`/`dome_voice` launch files. Can also be
launched standalone via `dome_telemetry/launch/robot.launch.py`.

## Dependencies

`rclpy`, `dome_telemetry_msgs` (message package, its own repo at
`ros2_ws/src/dome_telemetry_msgs`), `ament_index_python`, `std_msgs`.
