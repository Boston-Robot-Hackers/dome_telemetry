---
version: "1.0"
generated: "2026-08-04"
---

# battery_telemetry_node: Standalone Battery Publisher

`battery_telemetry_node.py` is the entire runtime surface of the
`dome_telemetry` package (feature F20): one node, one 60-second timer, one
topic. It exists to pull battery telemetry out of `dome_control`'s combined
`/telemetry` collector and give it its own hardware owner, launched
independently of the control/vision/voice stack.

## Why a Separate Package

Before F20, `dome_control`'s `TelemetryNode` opened the INA219 directly and
read it on every publish tick (default 1 Hz). That coupled UPS availability
to the control stack's uptime, and re-read a value that barely changes
between ticks — a 3S LiPo's charge state does not move meaningfully faster
than once a minute.

`dome_telemetry` is launched with `gendrv.launch.py` (hardware driver
bringup), so it starts whenever the robot's drivers start, regardless of
whether `dome_control`, `dome_vision`, or `dome_voice` are up. This mirrors
the existing pattern for OAK stats: a hardware device has exactly one owner,
and other consumers subscribe to that owner's topic rather than opening the
device themselves.

```mermaid
graph LR
    INA219[INA219 UPS] -->|owns| BTN[BatteryTelemetryNode]
    BTN -->|/telemetry/battery, 60s| TN[dome_control TelemetryNode]
    TN -->|/telemetry, publish_rate_hz| Foxglove
```

## Fail-Soft Startup

The node follows the same fail-soft pattern as `dome_control`'s old
`UpsReader`: opening the INA219 is attempted once at construction time, and
if it raises (device absent, I2C bus not wired), the node logs a warning and
stays alive with `self.ina = None`. No exception propagates and no publish
occurs until — potentially never — the hardware becomes available in a
future run.

```python
self.ina = None
try:
    from dome_telemetry.ups_status import INA219
    self.ina = INA219(addr=0x41)
    self.get_logger().info("UPS INA219 opened")
except Exception as exc:  # noqa: BLE001 -- hardware optional
    self.get_logger().warn(f"UPS telemetry unavailable: {exc}")
```

`tick()` mirrors this: it returns early if `self.ina is None`, and catches
read failures the same way, so a transient I2C error on one tick does not
crash the node or stop future 60s attempts.

## One Timer, One Message

Unlike `dome_control`'s `TelemetryNode` — which runs a publish timer and a
separate CSV-logging timer — `BatteryTelemetryNode` has exactly one timer at
a fixed 60-second interval. There is no configuration file, no CSV logging,
and no other topics. This is a deliberate minimalism: the feature spec calls
for "near-zero robot impact," and every additional timer, file write, or
config parameter is another thing that can go wrong on hardware that should
be a background utility.

```python
PUBLISH_INTERVAL_S = 60.0
...
self.timer = self.create_timer(PUBLISH_INTERVAL_S, self.tick)
```

## The Pure Mapping Function

`build_battery_stats(ups, clock)` mirrors the design of `dome_control`'s
`build_message`: it is a pure function taking a `UpsStats` snapshot and a
clock, returning a stamped `BatteryStats` message. Keeping this outside the
node class means the field mapping can be unit-tested without constructing a
real `rclpy.Node` or touching hardware — the test suite verifies the mapping
and the fail-soft open path, and leaves the 60s timer and real I2C reads to
manual on-hardware verification (see the feature's How to Demo section).

```python
def build_battery_stats(ups, clock):
    msg = BatteryStats()
    msg.header.stamp = clock.now().to_msg()
    msg.bus_voltage_v = float(ups.bus_voltage_v)
    msg.current_a = float(ups.current_a)
    msg.power_w = float(ups.power_w)
    msg.percent = float(ups.percent)
    return msg
```

## Downstream: dome_control Subscribes

`dome_control`'s `TelemetryNode` no longer owns any hardware. It subscribes
to `/telemetry/battery` the same way it already subscribed to
`/telemetry/oak`, caching the latest `BatteryStats` message and mapping it
onto the combined `Telemetry` message's `ups_*` fields on its own publish
tick. Because the UPS timer runs at 60s and the combined telemetry tick runs
faster (default 1 Hz), the `ups_*` fields in `/telemetry` now refresh once a
minute instead of once a second — an accepted tradeoff given how slowly
battery voltage actually changes.

## Observations and Possible Improvements

- **Fixed 60s interval**: the interval is a module constant, not a
  parameter. If a future package needs a different cadence (e.g. faster
  during active charging), this would need to become configurable — not
  required by the current spec.
- **Single INA219 address**: the I2C address (`0x41`) is hardcoded, matching
  `dome_control`'s prior default. A launch parameter would be needed to
  support a different address without a code change.
- **No reconnect retry**: if the INA219 open fails at startup, the node never
  retries — it stays in the "no hardware" state for its whole lifetime. A
  robot that boots before the UPS is wired would need a node restart to
  recover.
