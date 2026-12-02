# F04 — `domelog`: offline telemetry analyzer (stage 1)

**Priority**: High

**Date Created:** 2026-12-02

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: One command-line tool that reads the telemetry, ROS log and
`sar` files a robot run leaves behind and answers "what happened, and when"
without hand-joining them. This is stage 1 of
`process/02-doc/design-telemetry.md`: it works on **today's files as they
are**; no writer changes.

Companion: `dome_nav` F43 supplies the exploration commands as a plug-in.

## What it does

- **`domelog runs`** lists the runs found in the telemetry folder.
- **`domelog timeline <run>`** prints every source merged in time order,
  with `--from`/`--to` to narrow it and `--logs`/`--sar` to add ROS logs and
  a `sar` file.
- **`domelog check`** reports files that break the convention: empty files,
  more than one `session_end`, stamps without an offset.
- **Plug-in commands** from other packages appear beside these when the
  package can be imported. `dome_nav` adds `report`, `filters` and `replay`.
- **After a plug-in's `report`,** `domelog` adds the battery summary for the
  run's time window.

## Decisions

- **Lives in `tools/domelog.py`,** a thin entry point; the logic is in
  a pure module in the `dome_telemetry` package, tested without ROS.
- **Files only.** No ROS imports, no `ros2` calls, so it runs on another
  machine from copied folders.
- **Plug-ins never import `dome_telemetry` in stage 1.** `domelog` imports the plug-in, not the
  other way round, so `dome_nav` gains no dependency.
- **A missing plug-in is said plainly,** not hidden: `report` without
  `dome_nav` importable names the package that provides it.
- **A run, for now, is an explore file plus everything in its time window.**
  Run identifiers come in stage 3.
- **Time:** every source is converted to epoch seconds on read. A stamp with
  no offset is read as local time and the output says so once.

## Sources read

| Source | Path | Time format |
|---|---|---|
| Explore and slam rows | `~/.dome/telemetry/{explore,slam}-*.jsonl` | ISO `stamp`, no offset |
| Battery | `~/.dome/telemetry/MM-DD-telemetry` | `{sec, nanosec}` epoch; year from the file's date |
| ROS logs | `~/.ros/log/*.log` | `%%LEVEL%%epoch%%node%%message` |
| `sar` | a file given with `--sar` | `HH:MM:SS`, date in the header |

## Out of scope

- Any change to what is written (stages 2–6).
- The CSV files from `dome_control`.
- Bags.

## How to Demo

**Setup**: the files from run `f41full3-3` in `~/.dome/telemetry/`,
`~/.ros/log/` and `~/.dome/sar/sar-2026-12-02-f41full3.log`; `dome_nav` F43
built for steps 4 and 5.

**Steps**:
1. `python3 tools/domelog.py runs`
2. `python3 tools/domelog.py timeline explore-2026-12-02-f41full3-3 --from 07:06:15 --to 07:07:01 --logs ~/.ros/log --sar ~/.dome/sar/sar-2026-12-02-f41full3.log`
3. `python3 tools/domelog.py check`
4. `python3 tools/domelog.py report explore-2026-12-02-f41full3-3`
5. `python3 tools/domelog.py filters explore-2026-12-02-f41full3-3 --goal 11`

**Expected output**:
1. One line per run; the 2026-12-02 run shows map `f41full3`, 11 goals,
   7 reached, `NO_TARGETS_BLOCKED`.
2. The lines of prototype B in TF04.0: goal 4 sent and stuck, the
   `follow_path` error, the ACK timeout and the 07:07:00 packet burst, in
   time order.
3. `explore-2026-12-02-f41full3-3.jsonl` flagged for three `session_end`
   rows and for stamps without an offset.
4. The per-goal table of prototype A, followed by the battery summary.
5. The per-cluster table of prototype C.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
