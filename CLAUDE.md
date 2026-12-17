# CLAUDE.md

This file provides guidance to Claude Code when working with code in this repository.

Read and follow all rules in the `.claude/` folder:
- @.claude/process.md — development workflow, feature/task tracking rules, and
  agent model selection
- `process/02-doc/current.md` — session handoff; only the `## Open` section
  matters for new work, see `process/02-doc/history.md` for the completed-work
  log
- `process/02-doc/notes.md` — semi-permanent project notes

Before writing or reviewing code, read and follow `.claude/style_guide.md`
(coding standards, style rules, and review checklist) — apply it yourself
before committing; do not substitute a generic/plugin review for it.

We are developing a ROS2 package called dome_telemetry: the DOME stack's
telemetry package. Built today: standalone battery telemetry, which dome2
starts with the drivers
(`bl dome2 base.launch.py`), apart from the
control/vision/voice stack. Planned (scope widened 2026-12-02,
`process/02-doc/design-telemetry.md`): the telemetry library and YAML every
DOME package writes through, a sampler node, and the offline analyzer
`domelog`. This package depends on no other DOME package except
`dome_telemetry_msgs` and `dome_common`.

All process files live under `process/`: literate docs in
`process/01-literate/`, project docs in `process/02-doc/`, features in
`process/03-features/`, tasks in `process/04-tasks/`, issues in
`process/05-issues/`, and the spec at `process/02-doc/spec.md`.

## Larger project

This repo is part of the DOME larger project; **dome2 is the lead repo**.
The rank file is the only ranking of open work across the DOME packages.
Only the user changes it: propose a change and wait.

- **Rank file:** `~/ros2_ws/src/dome2/stack/backlog-rank.md`
- **Backlog command:** `make -C ~/ros2_ws/src/dome2 backlog`
