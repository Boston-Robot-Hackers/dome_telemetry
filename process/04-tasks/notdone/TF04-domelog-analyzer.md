# TF04 `domelog`: offline telemetry analyzer, stage 1 (F04)

**Date Created:** 2026-12-02

## Status

| Step | Title | Status |
|---|---|---|
| TF04.0 | Settle the output prototypes | not done (A, B, C shown; `runs` and `check` not yet) |
| TF04.1 | Readers: each source to timed rows | not done |
| TF04.2 | Find runs; `runs` command | not done |
| TF04.3 | `timeline` command | not done |
| TF04.4 | `check` command | not done |
| TF04.5 | Plug-in loading and the battery summary | not done |
| TF04.6 | Tests | not done |
| TF04.7 | Spec, notes and stack docs | not done (scope widened 2026-12-02) |

## TF04.0 — Settle the output prototypes

**Description**: Agree each command's output with the owner before any code,
from real data of run `f41full3-3`. Prototypes A and C belong to `dome_nav`
F43 and are kept there (TF43.0); B is below. Still to prototype by hand:
`runs` and `check`.

**Test**: none; an agreement.

### Prototype B: `timeline … --from 07:06:15 --to 07:07:01`

```
07:06:15.370 explore  goal_result #3 reached 20.2 s
07:06:16.136 explore  goal_sent   #4 (-2.20, 4.90) dist 1.12 timeout 41.2
07:06:19     battery  11.94 V -0.92 A
07:06:39     battery  11.95 V -0.80 A
07:06:40     sar      load1 5.23  lo 134 pck/s  wlan0 tx 160 pck/s
07:06:43.959 explore  goal_result #4 stuck 27.8 s robot (-2.01, 3.90)
07:06:43.990 log ERR  bt_navigator_navigate_to_pose: Failed to get result for follow_path in node halt!
07:06:45     sar      load1 4.97  lo 155 pck/s  wlan0 tx 174 pck/s
07:06:45.150 explore  goal_sent   #5 (-2.53, 5.32) dist 1.51 timeout 45.1
07:06:56.552 log ERR  ekf_filter_node: Failed to meet update rate! Took 0.061 s
07:06:58.941 log WARN controller_server: Control loop missed 20 Hz, running 18.49 Hz
07:06:59     battery  11.90 V -1.04 A
07:06:59.520 log WARN bt_navigator: Timed out waiting for compute_path_to_pose to acknowledge goal
07:07:00     sar      load1 4.33  lo 9648 pck/s  wlan0 rx 7473 pck/s
07:07:00.069 log WARN planner_server: Planner loop missed 20 Hz, running 1.85 Hz
```

### Battery summary added after a plug-in's `report`

```
battery (12-02-telemetry, 37 samples in window)
  bus 11.86-12.01 V   peak discharge 1.18 A   5 V rail min 5.12 V   percent 90.8-93.7   undervoltage: none
```

## TF04.1 — Readers: each source to timed rows

**Description**: A pure module in the `dome_telemetry` package with one reader per
source in F04's *Sources read* table. Each yields rows of epoch time, source
name and the fields or text. A malformed line raises with the file and line
number; it is not skipped.

**Test will check**: each reader on a few real lines copied from the
`f41full3-3` files gives the expected epoch and fields; a `stamp` without an
offset is read as local time; the battery reader takes the year from the
file's date; the `sar` reader takes the date from the header; a malformed
line raises.

## TF04.2 — Find runs; `runs` command

**Description**: A run is one explore file: its start and end stamps, map,
goal counts and outcome. `runs` lists them, newest first. An explore file
with no `session_start` is listed as empty, not dropped.

**Test will check**: a folder with two explore files and unrelated files
gives two runs with the right counts and outcome; a zero-byte file is listed
as empty.

## TF04.3 — `timeline` command

**Description**: Merge the run's explore and slam rows, the battery samples
in its time window, and, when given, ROS log lines (`--logs DIR`) and a
`sar` file (`--sar FILE`), sorted by time. `--from` and `--to` take
`HH:MM:SS`. One short line per row, formatted per source as in prototype B.

**Test will check**: rows from four small fixture sources come out in time
order; `--from`/`--to` keep only the window; rows outside the run's window
are left out; with no `--logs` or `--sar` the command still works.

## TF04.4 — `check` command

**Description**: Walk the telemetry folder and report, per file: zero bytes;
a row missing `source`, `event` or `stamp`; more than one `session_end` per
`session_start`; stamps with no UTC offset. Exit status is non-zero when
anything is reported.

**Test will check**: one fixture file per fault is reported with its fault;
a clean file is not reported; the exit status follows.

## TF04.5 — Plug-in loading and the battery summary

**Description**: `domelog` knows a short list of plug-in modules by name
(first entry: `dome_nav.domelog_plugin`). Each exposes its commands as name,
help line and a function from the run's file paths and options to text. A
plug-in that cannot be imported leaves its commands listed as unavailable,
naming the package. After a plug-in's `report`, `domelog` prints the battery
summary for the run's window.

**Test will check**: a fake plug-in module's command is listed and called
with the run's paths; with the module absent, asking for its command prints
the package name and exits non-zero; the battery summary's minimum, maximum
and sample count match a small fixture.

## TF04.6 — Tests

**Description**: Write the tests named in TF04.1–TF04.5 once the outputs
have settled. Run with `/usr/bin/python3 -m pytest` (`uv` is not installed
on the robot).

## TF04.7 — Spec, notes and stack docs

**Description**: The scope was widened on 2026-12-02 (`spec.md`,
`CLAUDE.md`, `package.xml`, `setup.py`, `README.md`, and `dome2`'s package
table). Still to do here: move `domelog` in `spec.md` from planned to built
with its commands. Note in
`process/02-doc/notes.md` how to copy the folders to another machine and run
it there. Update `dome2`'s stack docs where they describe this package.

**Test**: none; documentation.
