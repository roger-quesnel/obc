# Step 4 / faults: fault templates and natural anomalies

Scripts are in `tools/step4/faults/` (`csiro_faults.py`, `dc_natural_anomalies.py`).
- Outputs: `csiro_faults.json`, `csiro_fault_events.csv`, `csiro_fault_response_summary.csv`, 10 trace files `csiro_fault_trace_*.csv`, `fault_mapping_csiro_to_dc.csv`, `dc_natural_anomalies.csv` / `.json` (built from the `dc_anomalies_*.csv` files), and `charts.json`.

**Scope.**
- Telemetry: CSIRO AHU9 (30 s, 2013-05-01 to 2015-05-22, only 09:00–17:00 each day).
- Fault log: fault-experiments rows with AHU == 9 (198 rows).
- AHU10 (103 rows) and AHU15 (90 rows) have no telemetry in our copy, so they are not analysed.
- 22 AHU9 rows precede the start of the telemetry; 3 rows have no fault type (kept as "untyped").

**Data defects.** AHU9ahuMaTemp is identical to AHU9ahuSaTemp in every row. 21 rows are all zero.

**Event counts.** An event is usable when its pre-fault window is at least 10 min long, at least 50 % covered, and no other fault overlaps it. That leaves 93 usable events.

| Fault type | Logged / in range / usable | Duration p50 [range] | Magnitudes |
|---|---|---|---|
| CHW Valve Proxy Stuck Open | 10 / 9 / 3 | 60 [1–61] min | 20–90 % |
| HW Valve Proxy Stuck Open | 34 / 34 / 21 | 60 [30–420] min | 10–68 % (mostly 40 %) |
| HW Valve Stuck Open | 11 / 4 / 4 | 60 [0.3–120] min | 10 % ×6, 40 % ×3, 90 % ×1 |
| OA Damper Stuck Open | 30 / 28 / 1 | 60 [1–189] min | 12–100 % |
| RA Damper Stuck Open | 36 / 31 / 19 | 60 [18–420] min | 17–85 % |
| SA Fan Belt Slip | 32 / 30 / 26 | 60 [50–421] min | 20 % ×18, 25 % ×7 |
| Zone Average Temp Drift | 28 / 28 / 9 | 60 [30–240] min | −2 °C ×20 |
| Zone Temp Drift | 13 / 8 / 7 | 53 [5–360] min | 10–30 °C |
| SA Duct Leakage | 1 / 1 / 1 | 66 min | randomised 1-min steps |

**Responses.** Each value is the median shift (mean during the fault minus mean of the hour before), followed by z (shift in multiples of the pre-fault std), then the time to reach 63 % of the shift and the time to recover after the fault ends.

| Fault type | Responses |
|---|---|
| HW Valve Proxy Stuck Open | SaTemp +2.1 °C (z 3.1; 8.5 min onset; 3 min recovery). CcValve +62 % (z 30; 17 / 6.5 min). HcValve command −11.5 %. Zone average +0.57 °C (8.5 min) |
| HW Valve Stuck Open | SaTemp +5.0 °C (z 13.6; 2.8 / 1.9 min). CcValve +71 % (5.4 / 5.8 min) |
| CHW Valve Proxy Stuck Open | SaTemp −0.25 °C (z −2.6; 7 / 4 min). CcValve command unchanged |
| RA Damper Stuck Open | SaTemp −1.3 °C (19 / 29 min). RaTemp +0.56 °C (z 5.2; 14 / 10 min). Zone average +0.51 °C (16 min). RaDamper command unchanged |
| SA Fan Belt Slip | SaFanSpeed command +2.7 % (the controller compensates; 28 / 71 min). SaPressure −0.5. RaTemp +0.57 °C (8 / 5 min). Zone average +0.52 °C (16 / 38 min) |
| Zone Average Temp Drift | AvgZoneTemp −1.4 °C (z −8.5; 0.6 / 0.6 min, i.e. a step). CcValve −12 % (3.3 / 8.9 min). SaTemp +2.1 °C (14 / 30 min) |
| Zone Temp Drift | ZoneTemp +0.4 °C. CcValve +4.9 % (7 min) |
| OA Damper Stuck Open | Only 1 usable event (CcValve +15 %) |
| SA Duct Leakage | Only 1 usable event (SaTemp −3.9 °C, CcValve +18 %) |

**Normal-drift band.** The same shift statistic applied to 2389 one-hour pseudo-faults on fault-free days gives these p5–p95 bands:
- SaTemp −3.9 to +1.4 °C
- Zone average −0.4 to +0.9 °C
- RaTemp −0.6 to +0.8 °C
- CcValve −12 to +30 %
- SaFanSpeed −5 to +11 %
- SaPressure −1.75 to +2.4

Clearly outside these bands: HW valve faults (supply temperature and cooling-valve fight) and zone-sensor drift. Belt-slip and RA-damper effects (about +0.5 °C) are only marginally outside.

**Key point for the generator.** The logged BMS points are commands. Under a "proxy" fault the faulted point stays normal or moves the opposite way (the controller backs off), while the other actuator and the temperatures carry the fault signature. So plant the physical effect plus the controller reaction; do not just freeze the logged point (unless the fault being modelled is a stuck feedback signal).

**Traces.** `csiro_fault_trace_<type>.csv` cover −60 to +120 min at 1-min resolution, with columns `<point>_delta_<unit>`, `n_events` and `frac_events_still_in_fault`.

**Mapping to data-centre faults** (`fault_mapping_csiro_to_dc.csv`):

| CSIRO fault | DC fault | DC baseline signals |
|---|---|---|
| CHW Valve Proxy Stuck Open | CRAH chilled-water / free-cooling valve stuck | vertiv Free_Cooling_Valve_Open_Position + Supply_Air_Temperature; schneider Pos_valvola1 / Posizione_ty141 + Temp_mandata; LRZ cool-valve |
| HW Valve (Proxy) Stuck Open | Reheat / hot-gas valve stuck open | vertiv Hot_Water___Hot_Gas_Valve_Open_Position, Reheat_Utilization (both 0 normally), Compressor_Utilization; NTU CP1 power |
| OA Damper Stuck Open | Economiser damper or free-cooling valve stuck | vertiv FC valve and status vs weather temp; Ext_Air_Sensor_C |
| RA Damper Stuck Open | Mixing damper stuck or containment breach (recirculation) | NTU THF*, RATH, SATH |
| SA Fan Belt Slip | CRAC fan degradation | vertiv Fan_Speed, Filter_Pressure_Drop; NTU EF power (cube law) and SAAV velocity |
| Zone (Average) Temp Drift | Rack-inlet or return-air sensor drift | NTU THF*, SAT1 vs SATH1/2; vertiv Return_Air_Temperature vs Ext_Air_Sensor_A; LRZ secInletTemp |
| SA Duct Leakage | Plenum leakage / bypass airflow | NTU DPS1–3 (CINECA Underflow_Static_Pressure is always 0) |

## Natural anomalies in the data-centre data
`dc_natural_anomalies.csv` has 478 rows; the time zone is given per row.

CINECA:
- Operator setpoint change 2022-01-27 15:47 UTC.
- vertiv collector gaps: 2021-06-25 14:18 (148 min), 2022-01-15 23:53 (14 min), 2022-01-20 18:16 (598 min).
- 141 Free_Cooling_Status NaN stretches of at least 1 h.
- 42 return-air jumps of 1.5–2.6 °C within one minute.
- logics Tot_cdz / Tot_ict zero readings: 2021-06-14 and 2022-01-20.
- 9 schneider alarm runs (3 episodes, see cooling/FINDINGS.md §2).
- 122 scheduled pump rotations and 58 panel switch-overs.

NTU:
- 26 weekly duty-unit swaps.
- 7 stretches of at least 1 h where PCU-5 PS-SL-1 reads 0 while the unit runs.
- Gap 2022-10-03 15:00–16:23 local on SensorGW-5.
- Refrigerant glitch spikes (40–90 per day per probe) are counted in the quirks files, not listed individually.

LRZ:
- 27 zero-flow dropouts.
- Two gaps on all racks: 2019-12-14 19:48 (190 s) and 2019-12-18 06:31 (160 s).

CSIRO:
- 21 all-zero rows.
- MaTemp duplicates SaTemp.

Further real fault templates found by the electrical area (dead energy register, frozen meter with catch-up jump, duplicated PDU stream, register-shifted rows, PF placeholder/sentinel) are in `electrical/FINDINGS.md` §7.
