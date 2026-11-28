# Step 4 brief: extract what the synthetic-telemetry model needs

Context: the user models a data center hall in SkySpark (Project Haystack), with every rack-PDU outlet as a point. A separate generator will
produce synthetic telemetry for that hall, including planted faults. Your job is to measure, from REAL data, the parameters that make that
synthetic data believable. Report numbers with how they were computed; never invent values. If something cannot be measured, say so.

## Inputs (read-only; never modify)
Root: /home/user/obc/datacenter-catalog/acquired/
- ntu-tdc2/TDC2.zip (1.52 GB, 129,922 members). Read members directly with zipfile; do NOT extract everything. Members:
  `TDC2.0 Dataset/<Rxxxx-PA|PB|SensorGW-n>/<YYYY-MM>/<CODE>-YYYY-MM-DD.csv`, headerless TAB, first field "YYYY-MM-DD HH:MM:SS" (Singapore local, UTC+8 assumed).
  rPDU outlet files PM01..PM24 and PDU total PM-Rxxxx-Px: Power kW, Voltage V, Current A, PF (fraction), Energy kWh; 30 s.
  THFT/THFM/THFB (front) THBT/THBM/THBB (back): Temp °C, Humidity %. Note PA folders hold THF* + THBB, PB folders hold THBM/THBT.
  SensorGW-1: SAAV1/2 (m/s), SAT1 (°C). SensorGW-2: SATH1/2, RATH1/2, OATH1/2 (Temp, Humidity), DPS1-3 (unit not stated).
  SensorGW-3 (PCU-4) and SensorGW-4 (PCU-5): T-SL/T-DL/T-LL/T-EL (°C), PS-SL/PS-DL/PS-LL/PS-EL (PSI).
  SensorGW-5: PCU-4/5-P-CF (single phase: Power W, V, A, PF %, Energy kWh); PCU-4/5-P-CM, -CP1, -CP2, -EF (three phase: Power W, L1 V, L2 V, L3 V, Energy kWh); DEHUM01 (single phase).
  Legend: PCU = precision cooling unit (DX CRAC); CM main, CP1/CP2 compressors, EF evaporator fan, CF condenser fans; SL suction, DL discharge, LL liquid, EL expansion line.
  Months 2022-09..2023-02. Setpoint experiments: ntu-tdc2/docs/TDC2.0 Dataset/test-plan.xlsx (sheets Temperature-Control-Test, RH-Control-Test, Airflow-Control-Test, Longterm Reliability Test; start times, setpoints).
- orfeo/pdu_power_*.parquet (timestamp UTC, pdu, port, outlet_num, connected_device, value_W; 195 outlets, 30 s, 2026-03-02..03-29) and orfeo/energy_meter_*.parquet (timestamp, unit, value, description). Site: Trieste, Italy (Europe/Rome).
- cineca-m100/<21-06|22-01>/<yy-mm>__<plugin>__<metric>.parquet; columns timestamp (UTC), value, plus device (vertiv: cdz1..cdz6) / panel (schneider: Q101, Q102) / panel+device (logics). Plugin docs with units: cineca-m100/docs/*.md. Schneider values are scaled integers (see docs). Site Bologna area (Europe/Rome). weather_pub has outdoor temp etc (10 min).
- lrz-hpc-oda/rack0..2/rackN.<sensor>.csv: columns Time (Unix ns, UTC), Value; 10 s; 2019-12-14..31; Munich (Europe/Berlin). Units undocumented: temps look x1e5 °C, valve x100 %, pressures x100 bar (inferred).
- kasetsart/power_test.csv.gz: Timestamp DD/MM/YYYY HH:MM:SS, dev_name in {ADB1_CRAC3, ADB1_CRAC4, UDB1_ULC_5, UDB2_ULC_6}, 58 electrical columns (Active_Threephase_Power kW inferred, currents A, voltages V, PF, energy). Bangkok (Asia/Bangkok). 2018-05-16..07-10, ~15 s.
- frontier/frontier2023.xlsx sheet Frontier2023: row 1 headers, row 2 units, then 10-min data for 2023 (Oak Ridge, US/Eastern assumed).
- google-powerdata-2019/*.csv.gz: time (µs from trace start), cell, pdu, measured_power_util, production_power_util, bad_* flags; 5 min, May 2019; machine_to_pdu_mapping.csv.gz. Check the trace start/timezone in google/cluster-data docs (raw.githubusercontent.com/google/cluster-data/master/PowerData2019.md) before computing hour-of-day.
- inl-c3/c3.xlsx: strict OOXML (pandas fails). Parse xl/worksheets/sheet1.xml directly: col A ISO timestamp (with float jitter, round to the hour), col B "IF-692 ... DC HPC Energy" (unit not stated; hourly). 2020-07..2026-01. Idaho Falls (US/Mountain assumed).
- csiro-ahu-faults/AHU9.parquet (30 s, 2013-05-01..2015-05-22, 17 cols, index = datetime) and fault-experiments.parquet (391 rows: AHU, Duration, Magnitude, Fault Type, Fault Name, Start/End Datetime). Office AHUs (not a DC): use only as fault-shape templates.
- Point meanings and Haystack tags: /home/user/obc/datacenter-catalog/haystack-crosswalk.csv.

## Resources
4 CPUs and 15 GB RAM shared by THREE agents running at once: keep your peak memory under 4 GB and use at most 2 processes.
Prefer subsets that answer the question (e.g., 4 weeks incl. weekends) over reading everything. No network needed except the Google doc above.

## Outputs (write as you go)
- Scripts: /home/user/obc/datacenter-catalog/tools/step4/<area>/ (re-runnable, read-only on inputs, `python3 -I script.py`).
- Parameters: /home/user/obc/datacenter-catalog/synthetic-params/<area>/*.json. Each parameter is an object:
  `{"name", "value", "unit", "source", "points" (native names), "period", "n", "method", "notes"}`; value may be a number, list or dict.
- Curves for charts: CSV files in the same folder (tidy: one row per x value; columns named with units). List each in
  synthetic-params/<area>/charts.json as `{"file", "title", "x", "y" (list), "group" (optional column), "kind": "line|step|hist|scatter", "note"}`.
  Do NOT draw charts; the lead draws them centrally.
- Data quirks for every source/point class YOU read, in /home/user/obc/datacenter-catalog/synthetic-params/quirks/<source>__<pointclass>.json with keys:
  nominal_interval_s, dt_percentiles_s {p1,p50,p99}, gap_count (dt > 3x nominal), gap_length_s {p50,p90,max}, duplicate_timestamps,
  value_resolution (smallest nonzero step between distinct values), noise_rel_std (std of x - rolling-median(5) divided by median |x|),
  stuck_runs {max_run_samples, fraction_in_runs_ge_20}, counter_resets (for energy/hours counters), outliers (method + count), period_examined, n, notes.
- Findings: synthetic-params/<area>/FINDINGS.md: what you measured, key numbers in tables, caveats, and what the generator should do with them.
- Final reply (<= 300 words): headline numbers, files written, anything you could not measure.

Conventions: keep native point names; state timezones used; local time for daily/weekly shapes; weekday = Mon-Fri; holidays: note any in the window.
