# dome_telemetry

Standalone battery telemetry for the DOME robot (F20). Reads the INA219 UPS
and publishes `dome_telemetry_msgs/BatteryStats` on `/telemetry/battery` once
every 60 seconds. Launched with hardware driver bringup
(`dome2/launch/gendrv.launch.py`) rather than the control/vision/voice stack,
so it has near-zero impact and runs independently of whether the rest of the
robot's stack is up: one node, one 60s timer, no CSV logging, no other
sensor sources.

`dome_control`'s combined `/telemetry` topic subscribes to
`/telemetry/battery` for its `ups_*` fields, the same pattern already used
for OAK stats (subscribed from `/telemetry/oak` rather than opened
directly) — a hardware device has one owner.

## Installation

```bash
git clone <repo url>
cd dome_telemetry
colcon build --packages-select dome_telemetry
```

## Usage

```bash
# Launched automatically with hardware driver bringup:
bl dome2 gendrv.launch.py

# Or standalone:
bl dome_telemetry robot.launch.py

ros2 topic echo /telemetry/battery
```

## Development

```bash
python3 -m pytest test/
```

## License

MIT — see [LICENSE](LICENSE)
