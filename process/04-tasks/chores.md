# Chores

Simple bug fixes and refactors (no spec/behavior change). Each entry is one
line: `- [ ] <what and why>`, flipped to `- [x]` when applied.

- [x] Changed `DEFAULT_PUBLISH_INTERVAL_S` in `battery_telemetry_node.py` from
      10.0s to 0.5s so `/telemetry/battery` publishes fast enough to correlate
      with `dome_vision/examples/power_stress_test.py`'s 0.5s voltage polling
      when diagnosing the OAK-D USB undervoltage brownout. This is a real
      behavior change (20x more INA219 reads/publishes during normal
      operation, not a bug fix) — logged as a chore rather than a
      feature/task at the user's explicit direction. `publish_interval_s`
      remains overridable at launch time via the existing ROS param if a
      slower rate is ever wanted again. Updated `test_node_default_params`
      in `test/test_battery_telemetry_node.py` to match; full suite (18/18)
      passes.

- [x] ~~Fixed inverted current sign in `INA219.getCurrent_mA()`~~ — **REVERTED,
      see next entry.** First pass wrongly negated the raw register value,
      based on matching the majority of existing (incorrect) comments in the
      code rather than verifying against physical hardware behavior first.

- [x] Corrected the current-sign convention properly, the other direction
      from the entry above. Cross-checked against data already collected in
      this session: a `dome_vision` power-stress-test CSV run on battery
      power only, charger physically unplugged for the whole session — bus
      voltage fell steadily throughout (12.132V → 12.096V, unambiguous real
      discharge) while the **raw, unmodified** `getCurrent_mA()` read
      negative the entire time, in every stage. That means the original,
      untouched driver was already correct — negative = discharging on this
      board — and it was the surrounding code's comments that were wrong:
      `getCurrent_mA()`'s own comment, `BatteryStats.msg`, `read_ups_stats()`'s
      docstring, `SocEstimator`'s docstring, and `test_negative_current_is_charging`
      (misleadingly named) all claimed "positive=discharging". Reverted the
      negation in `getCurrent_mA()`, fixed all of the above comments/msg to
      state "negative=discharging, positive=charging", and flipped
      `SocEstimator.estimate()`'s r_int sag-correction from
      `voltage + current*r_int` to `voltage - current*r_int` to match (still
      a no-op today since `r_int` defaults to 0.0, but now correct if ever
      tuned). Renamed the misleading test to
      `test_negative_current_is_discharging`, fixed `test_r_int_correction`'s
      polarity, and renamed/fixed the driver-level regression test to
      `test_ina219_getCurrent_mA_negative_on_discharge`
      (asserts `-50.0`, not `50.0`). Updated `process/01-literate/01-ups_status.md`
      to match (it had independently documented the wrong convention before
      this session too, dated 2026-08-04 — this bug predates any change made
      here). Full suite (19/19) passes.

- [x] Recalibrated the INA219 driver for this board's **0.01 Ω** shunt. The
      old driver used `set_calibration_32V_2A` (0.1 Ω), which on a 0.01 Ω
      board under-reports current and power by 10x while leaving bus voltage
      correct — a silent, plausible-looking error. `ups_status.py` now carries
      both calibration methods, with `__init__` selecting
      `set_calibration_16V_5A` (cal 26868, current LSB 152.4 µA/bit, power LSB
      3.048 mW/bit, gain ÷2 80 mV, bus range 16 V). Driver logic taken from
      the vendor's newer sample; two stale comments in it were corrected
      (`0.1524` was labelled "100uA per bit", and the derivation said
      "Cal = 13434" while the code sets 26868 — 26868 is right for 0.01 Ω).
      The project wrappers (`UpsStats`, `SocEstimator`, `read_ups_stats`) are
      preserved unchanged, since `battery_telemetry_node.py` and both test
      files import them. The previous driver is kept verbatim as
      `ups_old_status.py`; nothing imports it. `getCurrent_mA` follows the
      vendor sample and does **not** rewrite the calibration register before
      reading, unlike the other getters — deliberate, at the user's
      direction. `test_ina219_getCurrent_mA_negative_on_discharge` updated:
      the same raw register now decodes to -76.2 mA under the new LSB rather
      than -50.0. Calibration confirmed correct against hardware.
      `process/01-literate/01-ups_status.md` regenerated at v1.1. 19/19 pass.

- [x] Ruff cleanup (2026-10-22 checkpoint): chmod +x on shebang'd modules (EXE001), auto-fixed import sort / f-strings, merged nested `with` in `test_pi_power.py`, `ruff format` across the package — no behavior change.
- [x] Renamed literate `02-battery_telemetry_node.md` → `03-` so the new `02-pi_power.md` reads before the node that uses it; gitignored `.claude/settings.local.json` (machine-local).
- [ ] Migrate the battery telemetry writer (`MM-DD-telemetry`) to the DOME telemetry convention: `~/.dome/telemetry/battery-<YYYY-MM-DD>[-N].jsonl`, each line with `source`, `event`, `stamp`, `ts` (see dome_nav `process/02-doc/notes.md`, *Telemetry convention*, F38).
