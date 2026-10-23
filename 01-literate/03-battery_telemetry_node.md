---
version: "1.3"
generated: "2026-10-22"
---

# battery_telemetry_node: Standalone Battery Publisher + Logger

`battery_telemetry_node.py` is the entire runtime surface of the
`dome_telemetry` package (features F20, F01, F02, F03): one node, two independent
timers, one topic, one daily log file. It exists to pull battery telemetry
out of `dome_control`'s combined `/telemetry` collector and give it its own
hardware owner, launched independently of the control/vision/voice stack.

## Why a Separate Package

Before F20, `dome_control`'s `TelemetryNode` opened the INA219 directly and
read it on every publish tick. That coupled UPS availability to the control
stack's uptime.

`dome_telemetry` is launched with `gendrv.launch.py` (hardware driver
bringup), so it starts whenever the robot's drivers start, regardless of
whether `dome_control`, `dome_vision`, or `dome_voice` are up.

```mermaid
graph LR
    INA219[INA219 UPS] -->|owns| BTN[BatteryTelemetryNode]
    BTN -->|/telemetry/battery, publish_interval_s| TN[dome_control TelemetryNode]
    BTN -->|append, file_append_interval_s| FILE[DOME_HOME/telemetry/mm-dd-telemetry]
    TN -->|/telemetry, publish_rate_hz| Foxglove
```

## Fail-Soft Startup

The node follows the same fail-soft pattern as `dome_control`'s old
`UpsReader`: opening the INA219 is attempted once at construction time, and
if it raises (device absent, I2C bus not wired), the node logs a warning and
stays alive with `self.ina = None`. With no UPS the publish timer sends
nothing, but since F03 the append timer still writes **power-only records**
(Pi 5V health, no battery keys) — the battery monitor failing is exactly
when the Pi-side data matters most.

```python
self.ina = None
try:
    from dome_telemetry.ups_status import INA219

    self.ina = INA219(addr=0x41)
    self.get_logger().info("UPS INA219 opened")
except Exception as exc:  # noqa: BLE001 -- hardware optional
    self.get_logger().warn(f"UPS telemetry unavailable: {exc}")
```

## Two Independent Timers

`BatteryTelemetryNode` runs two `create_timer` calls, each with its own
configurable interval and its own UPS read — neither shares a cached
reading with the other, so a slow file-append tick can't delay or skip a
publish tick and vice versa.

```python
self.declare_parameter("publish_interval_s", DEFAULT_PUBLISH_INTERVAL_S)  # 0.5
self.declare_parameter("file_append_interval_s", DEFAULT_FILE_APPEND_INTERVAL_S)  # 10.0
...
self.publish_timer = self.create_timer(self.publish_interval_s, self.publish_tick)
self.append_timer = self.create_timer(self.file_append_interval_s, self.append_tick)
```

- `publish_tick()` — samples the Pi's 5V rail (see below), then reads the
  UPS and publishes a stamped `BatteryStats` on `/telemetry/battery`,
  including `ext5v_v` and `is_undervoltage_now`.
- `append_tick()` — reads the UPS independently, appends one JSON-lines
  record (battery + Pi power health + window peaks) to today's telemetry
  file, durably.

Both go through one `read_ups()` helper, so the "absent or failed → `None`,
warn" handling lives in one place.

This replaces the earlier "one timer, one message" minimalism (F20's
original design) now that a real need — persistent battery history for
diagnosis — justified the added surface area.

## The Pure Mapping Functions

`build_battery_stats(ups, clock, ext5v_v, throttle)` and
`build_telemetry_record(ups, clock, power_fields)` are both pure functions
taking a `UpsStats` snapshot and a clock. Keeping
them outside the node class means the field mapping can be unit-tested
without constructing a real `rclpy.Node` or touching hardware.

```python
def build_telemetry_record(ups, clock, power_fields: dict) -> str:
    stamp = clock.now().to_msg()
    record = {"timestamp": {"sec": stamp.sec, "nanosec": stamp.nanosec}}
    if ups is not None:
        record.update(bus_voltage_v=..., current_a=..., power_w=..., percent=...)
    record.update(power_fields)
    return json.dumps(record)
```

- **The battery keys are unchanged when present**, so old files and old
  readers stay compatible.
- **`ups=None` produces a power-only record.** Readers must treat the
  battery keys as optional — the one new record shape F03 introduces.

On the topic side, `build_battery_stats` can't omit fields — a ROS message
always has every field. So an unavailable 5V reading is published as
**NaN** (which plots as a gap in Foxglove rather than a fake 0 V) and an
unavailable throttle state as `is_undervoltage_now: false`, both documented
in `BatteryStats.msg`.

## Pi Power Health (F02)

The battery monitor sits on the pack; it cannot see the Pi's own 5V input
sag. F02 adds the two `pi_power` sources to every file record:
`throttled_raw`, `is_undervoltage_now`, `has_undervoltage_since_boot`,
`ext5v_v`, and `ext5v_min_v`.

### Probe once, then trust the reader

Each source is tried once at startup. If the trial read fails — no sysfs
file, no `vcgencmd`, not a Pi 5 — the reader is replaced by `None` and the
fields are simply omitted for the node's lifetime.

```python
def probe_source(self, reader, label):
    if self.try_read(reader, label) is None:
        self.get_logger().warn(f"{label} unavailable; omitted from telemetry")
        return None
    return reader
```

`try_read` is the single place that catches reader failures, and only the
three exception families the readers can actually raise
(`OSError`, `ValueError`, `SubprocessError`). A failure mid-run warns and
yields `None` for that one record rather than crashing the node.

### A running minimum between appends

An append interval of several seconds would miss a short brownout if it
only recorded the instantaneous voltage. So the **fast publish tick also samples EXT5V** and
folds it into a running minimum:

```python
def sample_ext5v(self):
    ext5v_v = self.try_read(self.read_ext5v_v, "Pi 5V reading")
    if ext5v_v is not None:
        self.ext5v_min_v = min_or_first(self.ext5v_min_v, ext5v_v)
    return ext5v_v
```

Each append writes `ext5v_min_v` and then resets it — **unconditionally**,
even when the UPS read fails — so every record's minimum covers exactly the
window since the previous record.

```mermaid
sequenceDiagram
    participant P as publish_tick (0.5s)
    participant N as node state
    participant A as append_tick (10s)
    P->>N: sample_ext5v -> min(ext5v_min_v, v)
    P->>N: sample_ext5v -> min(...)
    A->>N: sample_ext5v, read_throttled
    A->>A: write record with ext5v_min_v
    A->>N: reset_window()
```

Note that sampling happens **before** the UPS read in `publish_tick`, so the
minimum tracks even when the UPS is absent.

## Surviving a Brownout (F03)

F02's data showed one brownout clearly, but missed the next one entirely:
the node had started less than a minute before the crash, and appends were
once a minute. F03 targets that gap.

### Write often, and force it to disk

The default append interval dropped from 60 s to **10 s**, and every append
is **flushed and `fsync`ed**:

```python
def append_durably(path: str, line: str):
    with open(path, "a") as telemetry_file:
        telemetry_file.write(line + "\n")
        telemetry_file.flush()
        os.fsync(telemetry_file.fileno())
```

- `flush()` moves Python's buffer into the kernel.
- `fsync()` makes the kernel push its **page cache** to the SD card. Without
  it, a "written" line can sit in RAM for seconds and vanish on power loss.
- Cost: one small synchronous write every 10 s — about 2 MB/day, negligible.

### Window peaks for the battery side

The 5V minimum tells you the rail sagged; it doesn't tell you **what load
caused it**. So `read_ups()` folds every UPS reading (on both ticks) into
two more window aggregates:

```python
self.bus_min_v = min_or_first(self.bus_min_v, stats.bus_voltage_v)
# current_a is negative when discharging; charging counts as 0 A drawn
discharge_a = max(0.0, -stats.current_a)
self.peak_discharge_a = max(self.peak_discharge_a or 0.0, discharge_a)
```

- **`bus_min_v`** — the pack's lowest voltage in the window (battery sag).
- **`peak_discharge_a`** — the highest current drawn, as a positive number.
  Flipping the INA219's sign convention here means a reader doesn't have to
  remember that "more negative" means "more load".

`window_fields()` omits both when no UPS reading succeeded in the window,
and `reset_window()` clears all three aggregates together after each
append. This is the classic *tumbling-window* aggregate: fixed,
non-overlapping windows, each summarized by an O(1) running min/max rather
than by storing samples.

## Telemetry File Path and Rollover

`telemetry_file_path(now_fn=time.localtime)` returns
`{DOME_HOME}/telemetry/{mm-dd}-telemetry`, creating the `telemetry/`
directory if missing. `DOME_HOME` defaults to `~/.dome`, matching the
`dome_home()` convention used elsewhere in the DOME stack (e.g.
`dome_nav/utils.py`), reimplemented locally here to avoid a cross-package
dependency for one two-line helper.

The date is deliberately taken from `time.localtime` (wall-clock calendar
time), not the node's ROS clock — ROS/sim time has no fixed relationship to
the calendar date a log file should roll over on. `now_fn` is injectable so
tests can pin the date without mocking global time. Because the path is
re-derived from the current date on every `append_tick()` call rather than
cached at startup, the file rolls over to a new day's name automatically at
midnight with no restart needed.

```python
def telemetry_file_path(now_fn=time.localtime) -> str:
    telemetry_dir = os.path.join(dome_home(), "telemetry")
    os.makedirs(telemetry_dir, exist_ok=True)
    date_str = time.strftime("%m-%d", now_fn())
    return os.path.join(telemetry_dir, f"{date_str}-telemetry")
```

## Downstream: dome_control Subscribes

`dome_control`'s `TelemetryNode` still subscribes to `/telemetry/battery`
rather than owning the INA219, unaffected by this change other than the
publish cadence now defaulting to 0.5s instead of 60s. F03's two new
`BatteryStats` fields are additive; `TelemetryNode` reads fields by name,
so it needs only a rebuild.

## Observations and Possible Improvements

- **Single INA219 address**: the I2C address (`0x41`) is still hardcoded.
  A launch parameter would be needed to support a different address
  without a code change.
- **No reconnect retry**: if the INA219 open fails at startup, the node
  never retries — it stays in the "no hardware" state for its whole
  lifetime. A robot that boots before the UPS is wired would need a node
  restart to recover.
- **Peaks are only as fast as the publish tick.** The window min/max sample
  at 0.5 s, so a surge or dip shorter than that is missed. The sticky
  undervoltage bit catches the 5V event itself; a faster dedicated sampler
  would be needed to measure it.
- **`is_undervoltage_now: false` is ambiguous on the topic** — it can mean
  "fine" or "unknown". A separate availability flag would remove that.
- **Per-tick warnings.** If a Pi power reader starts failing mid-run,
  `try_read` warns on every 0.5s publish tick; a throttled logger would
  keep the log readable.
- **No file rotation/cleanup**: telemetry files accumulate indefinitely
  under `DOME_HOME/telemetry/`, one per calendar day, with no automatic
  pruning. Not required by the current spec, but worth watching on
  long-running deployments.
