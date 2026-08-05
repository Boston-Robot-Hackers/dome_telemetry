# dome_telemetry — Current Session Handoff

## Open

- Nothing open. F20 (standalone `dome_telemetry` package for battery
  telemetry) is done — on-robot verification passed 2026-08-04. F01
  (configurable publish interval + telemetry file append) is done —
  implemented and unit-tested 2026-08-05, not yet verified on-robot. See
  `02-doc/history.md`.
- Next possible step: on-robot verification of F01 (confirm
  `/telemetry/battery` publishes at the new default 10s rate, and
  `~/.dome/telemetry/mm-dd-telemetry` accumulates JSON lines at the 60s
  file-append rate).
