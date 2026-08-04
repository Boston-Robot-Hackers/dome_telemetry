# Notes

- `dome_telemetry_msgs` (the message package for `BatteryStats`/`OakStats`)
  is physically hosted in the `dome_vision` repo, not here or in its own
  repo. That predates this package (created originally just for `OakStats`)
  and wasn't in F20's scope to relocate.
- The INA219 I2C address is hardcoded (`0x41`), matching `dome_control`'s
  prior default — not a launch parameter.
- 60-second publish interval is a module constant
  (`battery_telemetry_node.PUBLISH_INTERVAL_S`), not configurable.
