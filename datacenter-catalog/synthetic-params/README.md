# Step 4: what the synthetic-telemetry generator needs, measured from real data

Built 2026-11-28 from the acquired datasets (`../ACQUIRED.md`). Every number here was measured, with method, window and sample size recorded alongside it in the JSON next to each finding.

| Area | Findings | Parameters and curves |
|---|---|---|
| Load shapes, seasonality, load steps | [`load/FINDINGS.md`](load/FINDINGS.md) | `load/*_load_params.json`, 43 curves |
| Outlet / feed / PDU / phase / line relationships | [`electrical/FINDINGS.md`](electrical/FINDINGS.md) | `electrical/*.json`, 40 curves |
| Cooling control: lags, deadbands, cycling, staging, step responses | [`cooling/FINDINGS.md`](cooling/FINDINGS.md) | `cooling/*.json`, 22 curves |
| Fault templates and natural anomalies | [`faults/FINDINGS.md`](faults/FINDINGS.md) | `faults/*.json`, 10 event-aligned traces, DC fault mapping |
| Data quirks per source and point class | `quirks/*.json` (one file each, common schema) | |

Scripts to rerun everything are in `../tools/step4/` (one folder per area, plus `charts.py`). Each chart below names the CSV holding its exact values.

## Rule for the generator: how to instantiate the model
Always instantiate through the equip template with `{graph, useSlotSpec}`, never through a bare point spec. Points then take the slot qname as their `spec` (for example `com.example.dchall::RdhxLoopPump.points.fault`); the crosswalk's `xeto_slot` column gives that qname for each source point. Woolly confirmed against the live SkySpark that this instantiates and validates with 0 errors, including for slots whose type is abstract (`AlarmSensor`). Details are in `../haystack-crosswalk.md`.

## Headline parameters for the generator

### Load
- **Weak weekly and daily shape.** Weekday/weekend ratio 0.95–1.03 and diurnal amplitude 2–11 % at every source. Holidays barely matter.
- **Persistence.** Hourly autocorrelation is about 0.9 at hall level. Model 10-minute noise as AR(1) with innovation std of 0.2–0.4 % for flat hardware, 3–5 % for compute and 1.7–2.9 % for a whole hall.
- **Steps.** In a small or medium hall, 10-minute steps above 20 % occur 0.1–0.9 times a day. A large HPC system like Frontier has 30–40 clusters of them per week.
- **Idle floor (p1/max).** Google 87 %, ORFEO 75 %, CINECA about 60 %, Frontier 25 %.
- **Long run (INL).** Growth of 0–40 % a year, about 1.3 level steps a year, and about 4 maintenance dips a year, with an autumn outage of 1–2 weeks.

![weekly shape](charts/01_hour_of_week_profiles.png)
![load steps](charts/02_load_step_tail.png)

### Outlets and PDUs (the Haystack outlet points)
- **Outlet mix (NTU).** 68 % unused, which still report V = PDU voltage, I = 0, PF = 0 and a frozen energy reading; 3 % standby at 1–9 W; 29 % active, median 72 W. At ORFEO about 24 % are standby PSUs at 2–7 W.
- **PSU behaviour (ORFEO).**
  - Active/standby: the idle PSU reads about 3 W.
  - Hot spare: the idle PSU wakes near 840 W, then the two share 50/50.
  - Load sharing: the larger PSU carries 0.51–0.59, and some pairs are anti-correlated.
  - NTU servers split 50/50 between feeds, with a fixed per-server bias of ±5 %.
- **PDU consistency.** P_total = ΣP + about 1 % noise. I_total = ΣI exactly. One voltage per PDU, copied to every outlet. PF_total = P/(V·I).
- **Outlet power factor rises with load** (chart 3). Current = 1000·P/(V·PF), rounded to 0.01 A. The energy counter runs 1–2 % above integrated power, in 0.1 kWh steps.
- **Three-phase balance.** Building line about 2 % imbalance, CRAC panels 9–10 %, single-phase rack load centres 45–60 % with L1 heavy. Neutral current = vector sum × 1.1–1.6.

![PF vs load](charts/03_outlet_pf_vs_load.png)
![PSU wake](charts/04_psu_hot_spare_wake.png)

### Cooling
- **CRAC control (CINECA, 6 Vertiv units).**
  - Each unit holds return air at its own fixed offset from setpoint (−1 to +4 °C), not in a tight band.
  - Compressors run in 25 % steps or modulate, with a minimum on-time of about 2.7 min.
  - Fans sit at a 60 % floor.
  - One lead unit runs every day; the number of units running rises with outdoor temperature.
- **DX step response (NTU).** Supply air: dead time 3 min, τ about 7 min, 14 % overshoot. Rack inlets: τ about 23 min, settling about 2 °C above setpoint. Cooling-down steps are 2–4× slower than warming-up steps. CRAC power falls about 0.3 kW per °C of higher setpoint.
- **Lags behind IT load.** Return air 1–2 min, CRAC power 3–4 min, chillers 5–8 min (CINECA). Liquid loops respond in 1.5–2.5 min (LRZ).
- **Liquid loops.** Supply water held to ±0.1–0.2 °C. Removed heat is 0.82–0.87 of IT power on CINECA's rear doors, 0.93–1.0 at LRZ and about 0.8 at Frontier. Two of four pumps run at once, rotating in 24 h stints.
- **Facility overhead.**
  - Chilled-water hall: PUE ≈ 1.17 + 0.012·T_out (chart 6).
  - Warm-water plant: PUE about 1.05, flat all year, while coolant supply temperature swings 12 K over the year (chart 9).
- **Coupling back to IT.** IT power rises about 0.35 % per °C of cooling setpoint, about 1 h later, as server fans respond.

![CRAC step response](charts/05_crac_step_response.png)
![PUE vs outdoor](charts/06_pue_vs_outdoor.png)
![compressor runs](charts/07_compressor_run_durations.png)
![seasonal coolant](charts/09_seasonal_coolant_temps.png)

### Faults
- **Templates.** 93 usable real fault events on an office AHU (CSIRO), covering stuck valves and dampers, fan-belt slip, sensor drift and duct leakage. Each comes as an event-aligned average trace, with onset and recovery times and a normal-drift band to beat.
  - Plant the physical effect plus the controller's reaction. Under a stuck-actuator fault the logged command often stays normal, and the other actuator and the temperatures carry the signature (chart 8).
  - `faults/fault_mapping_csiro_to_dc.csv` maps each template to a data-centre fault and to real DC signals that give the normal baseline.
- **Faults seen in the DC data itself:**
  - a dead outlet energy register;
  - a line meter frozen for 17 days, then catching up with a 26.6 MWh jump;
  - one PDU's data stream duplicated under another PDU's name;
  - register-shifted rows;
  - a PF placeholder of 1.00 and a sentinel value of 21474840;
  - refrigerant probe glitch spikes (40–90 a day);
  - collector gaps;
  - pumps failing to start;
  - an operator setpoint change.

![fault template](charts/08_fault_template_valve_stuck.png)

### Data quirks to reproduce
- Jittered polling with holes, rows out of order, and each metric on its own clock (CINECA).
- A 15-min source held on a 10-min grid (Frontier).
- DST duplicates or missing hours (INL, Frontier).
- Integer or 0.1-step quantisation.
- PDUs stuck at zero, and outlets with long runs of identical values (74 % of NTU outlet samples).

Per-source values are in `quirks/*.json`.

## Corrections fed back into the catalog and crosswalk
- **Kasetsart:** polls every 30–46 s per meter, not ~15 s. Its per-phase apparent and reactive power columns are in VA and var, and `Cos_Lx` in %.
- **LRZ:** cool-flow ×0.01 m³/h and cool-power ×10 W, confirmed by a heat balance. cs1/cs2 are computed sums of the other channels, and the pb channels are not phase totals.
- **CINECA:**
  - `Ext_Air_Sensor_C` tracks outdoor air and `Ext_Air_Sensor_B` is empty.
  - `Ore_lavoro_p10x` counts minutes, not hours.
  - The qe-cdz-1/2 panels are cooling-like loads outside `Tot_cdz`.
- **NTU:** refrigerant pressures documented as PSI read 9–24, implausibly low, so the unit is unresolved.
- **ORFEO:** no day is missing. PDU 3 and PDU 4 are one duplicated data stream.

## Not measurable from these sources
- The lag from rack power to exhaust temperature (NTU IT load is too flat).
- Seasonality at CINECA beyond June vs January.
- Outdoor weather for Frontier and INL (none in the data).
- Telemetry for CSIRO AHU10/15, which our copy lacks.
