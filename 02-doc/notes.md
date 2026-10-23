# Notes

- `dome_telemetry_msgs` (the message package for `BatteryStats`/`OakStats`)
  is its own repo at `ros2_ws/src/dome_telemetry_msgs` (extracted from
  `dome_vision`). F03 added `ext5v_v`/`is_undervoltage_now` to
  `BatteryStats`; consumers (`dome_control`'s `TelemetryNode`,
  `dome_vision`'s `power_stress_test.py`) read fields by name, so additive
  fields need only a rebuild.
- The INA219 I2C address is hardcoded (`0x41`), matching `dome_control`'s
  prior default — not a launch parameter.
- Two ROS parameters set the timing (since F01):

  - `publish_interval_s` — default 0.5 s
  - `file_append_interval_s` — default 10 s (60 s before F03)

  Their defaults are the `DEFAULT_*_INTERVAL_S` constants in
  `battery_telemetry_node`.
