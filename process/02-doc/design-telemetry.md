# Design: unified telemetry and the `domelog` analyzer

**Date Created:** 2026-12-02

**Status:** design settled with the owner on 2026-12-02. Stage 1 is filed
(dome_telemetry F04, dome_nav F43). Stages 2–6 are not filed.

Source: an architect analysis of 2026-12-02, revised with the owner's
decisions in the same session. It followed the robot run `f41full3-3`, whose
analysis had to be done by hand (`dome_nav/process/04-tasks/results/TF41-results.md`,
*Fourth result*).

## Why

Telemetry in `~/.dome/telemetry/` comes from three packages in three formats.

| File | Writer | Format |
|---|---|---|
| `explore-<date>-<map>[-N].jsonl` | `dome_nav` explorer | JSON lines, `stamp` local with no offset, `ts` boot-relative |
| `explore-….decisions.jsonl` | `dome_nav` | JSON lines with the map, one row per goal |
| `slam-<date>-<map>[-N].jsonl` | `dome_nav` SLAM manager | as explore |
| `MM-DD-telemetry` | `dome_telemetry` battery node | JSON lines, epoch `{sec, nanosec}`, no year in the name |
| `telemetryDDMMYY.csv` | `dome_control` telemetry node | CSV; re-records `/telemetry/battery` and `/telemetry/oak`, adds Pi host figures |

Answering "why did the robot stall and why did the run end" meant joining
these by hand with Nav2 log lines (epoch) and a `sar` log (`HH:MM:SS`).

Gaps found in that run:

- **Costmap-rejected goal candidates are not recorded.** `no_frontier` says
  `reason="filtered"` whether the algorithm found nothing or all 8 candidates
  failed the costmap checks.
- **The costmap is never recorded.**
- **The explorer keeps ticking after `session_end`,** which is then written
  more than once.
- **Aborted launches leave empty files:** the explorer opens its file in the
  node constructor.
- **Nothing ties one run's files together.**

## Decisions

- **Central library, not a recorder node.** Every node writes its own rows
  through one shared module. A recorder node would lose rows while it is
  down, add DDS traffic on the Pi (I19), and need maps published over DDS.
- **The library, its YAML and the sampler node live in `dome_telemetry`.**
  `dome_nav` gains a dependency on `dome_telemetry`.
- **A YAML file says what is collected:** `dome_telemetry/config/telemetry.yaml`
  holds the defaults; an optional `$DOME_HOME/config/telemetry.yaml`
  overrides them per machine, so a run can be reconfigured without a rebuild.
- **Telemetry is general.** Adding something later is one `emit` call in a
  node, or one YAML entry naming a topic to sample. No schema change.
- **One launch is one run.** Explore sessions are `session_start` to
  `session_end` pairs inside it.
- **`dome_telemetry` samples the host** (load, CPU temperature, packet
  rates), replacing the hand-run `sar`.
- **Costmap snapshots are configurable:** `failures` (default), `all`, `off`.
- **Old files are pruned automatically,** by the library, from settings in
  the YAML.
- **The analyzer lives in `dome_telemetry/tools`,** beside the library
  that defines the files it reads. Package-specific commands are plug-ins
  in their own package: `dome_nav` will depend on `dome_telemetry`, so the
  reverse import is not allowed.
- **`dome_telemetry`'s scope widens** from battery telemetry to the
  stack's telemetry: library, YAML, sampler and analyzer. `dome2` only
  generates the run identifier at launch.
- **Clocks on the robot and the remote host are synchronised** (owner,
  2026-12-02), so files from both join on `stamp`.

## Unified telemetry

### Files

- **Run streams** (explore, slam, later mission): `<source>-<run>.jsonl`,
  one per run.
- **Samplers** (battery, system): `<source>-<YYYY-MM-DD>.jsonl`, one per
  day, no `run` field; joined to runs by time.
- **Sidecars** for large payloads: `<stem>.<kind>.jsonl`, keyed by a field
  in the main row, as the decisions file is today.

### Rows

- **Required:** `source`, `event`, `stamp`. Run streams add `run`.
- **`stamp`** is ISO-8601 with milliseconds and a UTC offset, e.g.
  `2026-12-02T07:05:18.017-05:00`.
- **`ts`** stays as an optional `dome_nav` field so the existing report
  keeps working. Nothing joins on it.
- Sampler rows use `event: "sample"`.
- Fields are only added. Existing event names and `reason` values stay.

### Run identifier

- `run` is `<YYYY-MM-DD>-<HHMM>-<map>`, e.g. `2026-12-02-0705-f41full3`.
- `dome2`'s launcher generates it and passes it down as a launch argument,
  as `map_name` travels today.
- A node started without one builds its own from start time and map.

### Library (`dome_telemetry`)

- One call, along the lines of `emit(source, event, **fields)`, plus a
  sidecar write.
- Owns file naming, `stamp`, the run identifier, opening a file on first
  write, reading the YAML, and pruning.
- `dome_nav`'s `TelemetryWriter` is replaced by it.

### YAML

Per stream: on or off, and its options. Known settings so far:

- `explore.costmap_snapshots: failures | all | off`
- the system sampler's period and the topics it samples
- retention (age and/or total size) for pruning

### Record inputs, compute offline

Store the map and costmap; work out per-filter counts in the analyzer. This
keeps CPU off the Pi during a run.

### New data from `dome_nav`

- A `rejected` list on `goal_sent` and `no_frontier` rows: candidate, why
  (`lethal` or `outside_costmap`), and the cost.
- A snapshot (map plus global costmap) on a goal that was not reached and on
  the first and last tick of a no-target streak, per the YAML setting.
- Two fixes: one `session_end` per session with no ticking after it; the
  file opened on first write.

### Loggers that change

- **Battery** becomes `battery-<date>.jsonl` in convention rows.
- **`dome_control`'s CSV logger is retired.** Its unique columns (OAK, Pi
  host) move to the sampler node.

## Analyzer: `domelog`

Offline, files only, runnable on another machine from copied
`~/.dome/telemetry`, `~/.ros/log` and checkouts.

| Command | Where | What it does |
|---|---|---|
| `runs` | `dome_telemetry` | List runs: date, map, goals, outcome |
| `timeline <run>` | `dome_telemetry` | Telemetry, ROS log lines and samplers merged in time order |
| `check` | `dome_telemetry` | Validate files against the convention |
| `report <run>` | `dome_nav` plug-in | Per-goal table: movement, clearances, flags |
| `filters <run> --goal N` | `dome_nav` plug-in | Which filter rejected each cluster's cells |
| `replay <run>` | `dome_nav` plug-in | Re-run recorded picks with other scorers |

- **Joining on time:** every source is converted to epoch seconds on read.
  A `stamp` without an offset is read as local time, with a printed note.
- **Plug-ins never import `dome_telemetry` in stage 1.** A plug-in returns its own output;
  `domelog` adds stack-wide parts such as the battery summary for the run's
  time window.
- **Until run identifiers exist,** a run is an explore file plus everything
  inside its time window.
- `explore_report.py` and `explore_replay.py` stay as thin entry points.

The output prototypes are in F04's task file (TF04.0).

## Stages

| Stage | What | Packages | Filed |
|---|---|---|---|
| 1 | Analyzer on today's files; no writer changes | `dome_telemetry`, `dome_nav` | F04, `dome_nav` F43 |
| 2 | Two explorer fixes, with tests | `dome_nav` | `dome_nav` F45 (built 2026-12-02) |
| 3 | Library, YAML, pruning; `dome_nav` moved onto it; run identifier; offset stamps | `dome_telemetry`, `dome2`, `dome_nav` | no |
| 4 | Rejected candidates and configurable costmap snapshots | `dome_nav` | `dome_nav` F45 (built 2026-12-02), ahead of stage 3 with a ROS parameter |
| 5 | Sampler node: battery to the convention, host figures, topic sampling | `dome_telemetry`, `dome_viz` (one path) | no |
| 6 | Retire the CSV logger | `dome_control` | no |

## Alternatives rejected

- **A recorder node subscribing to event topics:** see *Decisions*.
- **No shared library** (two writers kept in step by a written convention):
  the architect's first recommendation; the owner chose centralisation.
- **Epoch float as the time field:** easiest to join, unreadable when
  tailing a file.
- **A directory per run:** does not suit daily samplers.

## Unverified

- Whether `dome_control`'s telemetry node still runs. The newest CSV is
  from 2026-11-22.
- The compressed size of a global costmap snapshot.
