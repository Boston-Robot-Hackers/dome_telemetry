# dome_telemetry — Spec

Standalone ROS2 package for battery telemetry on the DOME robot. Split out
of `dome_control` (feature F20) so that reading the UPS has near-zero impact
on, and no dependency on, the rest of the robot's software stack.

## Scope

- Read the INA219 UPS (current/power monitor) over I2C.
- Publish `dome_telemetry_msgs/BatteryStats` (header + `bus_voltage_v`,
  `current_a`, `power_w`, `percent`) on `/telemetry/battery` once every 60
  seconds.
- Nothing else: no CSV logging, no other sensor sources, no dependency on
  the control/vision/voice stack being up.
- Fail-soft: if the INA219 cannot be opened (device absent, I2C not wired),
  the node logs a warning and stays alive with no publishes.

## Non-Goals

- Any telemetry source other than the UPS battery.
- Combining with other robot telemetry — that's `dome_control`'s
  `TelemetryNode`, which subscribes to `/telemetry/battery` for its
  combined `/telemetry` topic.
- Configurable publish interval or I2C address — currently fixed constants;
  add only if a real need arises.

## Launch

Launched via `dome2/launch/gendrv.launch.py` (hardware driver bringup), not
tied to `dome_control`/`dome_vision`/`dome_voice` launch files. Can also be
launched standalone via `dome_telemetry/launch/robot.launch.py`.

## Dependencies

`rclpy`, `dome_telemetry_msgs` (message package, currently hosted in the
`dome_vision` repo), `ament_index_python`, `std_msgs`.
