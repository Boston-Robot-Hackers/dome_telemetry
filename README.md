# dome_telemetry

Telemetry for the DOME stack. Built today: standalone battery telemetry
(F20), which reads the INA219 UPS and the Pi's own power state. Planned: the
shared telemetry library, a sampler node and the offline analyzer `domelog`
(`process/02-doc/design-telemetry.md`).

- **Publishes** `dome_telemetry_msgs/BatteryStats` on `/telemetry/battery`
  every 0.5 s (`publish_interval_s`).
- **Appends** a JSON-lines record to a daily file under `$DOME_HOME` (default
  `~/.dome`) every 10 s (`file_append_interval_s`).
- **With no UPS** the node stays up and publishes nothing.

dome2 starts it as its own `battery` subsystem, apart from the
control/vision/voice stack, so it runs whether or not the rest of the
robot's stack is up.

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
# Via dome2's "battery" subsystem:
bl dome2 robot.launch.py --options "d b"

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
