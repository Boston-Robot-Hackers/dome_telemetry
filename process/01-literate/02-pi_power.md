---
version: "1.0"
generated: "2026-10-22"
---

# pi_power: The Pi's Own View of Its 5V Supply

`pi_power.py` answers one question the battery telemetry could not: **was
the Raspberry Pi itself starved for power?** It reads two sources that are
independent of the INA219 UPS monitor and turns them into a handful of
flat fields for the daily telemetry file (feature F02).

## Why It Exists

On 2026-10-22 at 16:37 the robot hard-reset. The kernel log showed seven
`Undervoltage detected!` events beforehand, but the telemetry file — which
only carried INA219 battery readings — looked healthy.

The battery pack and the Pi's 5V input are **different points in the power
path**. A healthy 12V pack says nothing about a sagging buck converter,
a thin USB-C cable, or a current spike from the OAK-D camera. To see those,
you have to ask the Pi.

## Two Sources

```mermaid
graph LR
    FW[VideoCore firmware] -->|sysfs get_throttled| RT[read_throttled]
    PMIC[Pi 5 PMIC ADC] -->|vcgencmd pmic_read_adc EXT5V_V| RE[read_ext5v_v]
    RT --> DT[decode_throttled]
    RE --> PE[parse_ext5v]
    DT --> PHF[power_health_fields]
    PE --> PHF
    PHF --> REC[telemetry record]
```

- **Throttle bitmask** — the firmware's summary of power and thermal
  trouble, exposed as hex text in sysfs. Cheap: one file read.
- **EXT5V_V** — the Pi 5 PMIC's actual measurement of the 5V input, in
  volts. Costs a `vcgencmd` subprocess (~5 ms).

The first is *binary but sticky*; the second is *analog but instantaneous*.
Together they cover both "did it ever happen" and "how bad was it".

## Decoding the Throttle Bitmask

The `get_throttled` value packs current-state flags in the low bits and
**sticky "has occurred since boot"** flags 16 bits higher. F02 cares about
one pair:

| Bit | Meaning | Field |
|---|---|---|
| 0 | undervoltage *right now* | `is_undervoltage_now` |
| 16 | undervoltage *at any time since boot* | `has_undervoltage_since_boot` |

The sticky bit is the load-bearing one. Records are appended every 60s, so
a 200 ms brownout between appends would be invisible to bit 0 — but bit 16
latches it until the next reboot.

```python
def decode_throttled(raw_text: str) -> ThrottleState:
    try:
        raw = int(raw_text.strip(), 16)
    except ValueError as exc:
        raise ValueError(f"unparseable get_throttled value {raw_text!r}") from exc
    return ThrottleState(
        raw=raw,
        is_undervoltage_now=bool(raw & UNDERVOLTAGE_NOW_BIT),
        has_undervoltage_since_boot=bool(raw & UNDERVOLTAGE_SINCE_BOOT_BIT),
    )
```

The full `raw` integer is kept too. The other bits (frequency capping,
throttling, soft temperature limit) are free to decode later from old
files without a format change.

## Parsing the PMIC Reading

`vcgencmd pmic_read_adc EXT5V_V` prints something like
`EXT5V_V volt(24)=4.92986000V`. A single regex pulls out the number:

```python
EXT5V_PATTERN = re.compile(r"EXT5V_V volt\(\d+\)=([0-9.]+)V")
```

If the output doesn't match — a firmware change, a Pi 4 without the PMIC —
`parse_ext5v` **raises rather than guessing**. The caller decides what an
unavailable source means; the parser never invents a value.

## Pure Parsers, Thin Readers

The module splits cleanly into two layers:

- **Pure parsers** (`decode_throttled`, `parse_ext5v`) — text in, values
  out, no I/O. Unit-tested against literal strings.
- **Thin readers** (`read_throttled`, `read_ext5v_v`) — open the file or run
  the command, then hand the text to a parser.

```python
def read_ext5v_v() -> float:
    result = subprocess.run(
        ["vcgencmd", "pmic_read_adc", "EXT5V_V"],
        capture_output=True,
        text=True,
        check=True,
        timeout=VCGENCMD_TIMEOUT_S,
    )
    return parse_ext5v(result.stdout)
```

`check=True` and a 1s `timeout` turn a failing or hung `vcgencmd` into a
`SubprocessError` instead of a silent empty string or a stalled timer
callback. This is the *functional core, imperative shell* pattern at the
smallest possible scale.

## Shaping the Record Fields

`power_health_fields` builds the dict that gets spliced into each JSON
line. Its one rule: **an unavailable source is omitted, not nulled**.

```python
fields = {}
if throttle is not None:
    fields["throttled_raw"] = throttle.raw
    ...
if ext5v_v is not None:
    fields["ext5v_v"] = ext5v_v
if ext5v_min_v is not None:
    fields["ext5v_min_v"] = ext5v_min_v
```

Omission keeps old consumers working (the battery keys are untouched) and
means a reader can tell "not measured" from "measured as zero" by key
presence alone.

## Observations and Possible Improvements

- **Only two of the throttle bits are named.** Frequency capping (bit 1/17)
  and throttling (bit 2/18) often accompany undervoltage and are already in
  `throttled_raw`; naming them would make the file easier to grep.
- **Hardcoded sysfs path.** `THROTTLED_PATH` is the Pi 5 location; it is
  a parameter of `read_throttled` but not exposed further up.
- **Subprocess per sample.** At a 0.5s publish interval the node spawns
  `vcgencmd` twice a second. Fine on a Pi 5, but reading the PMIC through
  the mailbox interface directly would avoid the fork.
