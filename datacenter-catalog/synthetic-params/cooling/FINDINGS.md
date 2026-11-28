# Step 4 / cooling: lags, deadbands, cycling, staging, step responses

Scripts are in `tools/step4/cooling/` (`common.py`, `ntu_load.py`, `cineca_vertiv.py`, `cineca_schneider.py`, `ntu_quirks.py`, `ntu_pcu.py`, `lrz_cooling.py`, `frontier_wasteheat.py`); all run with `python3 -I`.
- Outputs: `cineca_vertiv.json`, `cineca_schneider.json`, `ntu_pcu.json`, `lrz_cooling.json`, `frontier_wasteheat.json`, 20 curve CSVs plus `ntu_step_response_fits.csv` and `ntu_refrigerant_ranges.csv`, and `charts.json`.
- Time zones: CINECA and LRZ timestamps are UTC; CINECA local-day groupings use Europe/Rome. NTU timestamps are Singapore local, and the test-plan times are assumed to be on the same clock.

## 1. CINECA CRACs cdz1..cdz6 (10 s, June 2021 and January 2022)
**Setup.**
- cdz1–4 have DX plus free cooling; cdz5–6 are DX only.
- Return-air setpoint: 27 °C in June. In January it was 25 °C (cdz1–4) and 24 °C (cdz5–6) until an operator change on 2022-01-27 15:47 UTC: cdz1–4 went to 24 °C and cdz5–6 to 27 °C.
- Supply-air setpoint is a constant 15 °C (cdz1–4) or 18 °C (cdz5–6). Idle units never reach it.

| Item | June 2021 | Jan 2022 |
|---|---|---|
| Return error (RAT−SP), pooled p5/p50/p95 | −1.3 / +0.3 / +4.0 °C, std 1.50 | −1.6 / +0.1 / +0.9 °C, std 0.79 |
| Per-unit median error | cdz1 −0.9, cdz2 −0.3, cdz3 +0.4, cdz4 +3.6, cdz5 +0.8, cdz6 +0.1 °C | −1.0 to +0.8 °C |
| Return error when the compressor switches on / off | +0.3..+0.9 / −1.0..+0.5 °C | +0.3..+0.9 / 0.0..+0.8 °C |
| Effective hysteresis | 0.1–1.3 °C (mostly 0.1–0.5) | 0.1–0.5 °C |
| Compressor-on fraction | cdz5 0.98, cdz1 0.55, cdz2 0.28, cdz6 0.25, cdz3 0.03, cdz4 0.01 | cdz5 0.83, cdz6 0.17, cdz2 0.07, others <0.01 |
| Compressor cycles per hour | cdz2 1.22; cdz3, cdz6 0.24; others ≤0.10 | cdz2 1.46, cdz5 0.16, cdz6 0.11 |
| Median on-time | cdz2 4.7, cdz3 3.3, cdz6 25, cdz1 59 min | cdz2 2.8, cdz5 34, cdz6 26 min |
| Shortest on run | 2.67–2.83 min on every unit (looks like a ~160 s timer) | same |
| Shortest off run | 10 s to 4 min (no off-timer visible) | 30 s to 9 min |
| Capacity levels | cdz1/5/6 in 25 % steps; cdz2–4 modulate 12–100 % | same |
| Fan_Speed | floor 60 %; at 60 % for 87–99 % of the time (cdz1 46 %); steps of 1–2 %; slope 3.5–22 % per °C of error | at 60 % for 93–100 %; slope 4–37 % per °C |
| Supply minus return, median | −1.0 to −8.8 °C | −0.8 to −12.9 °C |

**Staging.**
- June, units with compressor on: 0 → 1.4 %, 1 → 39.6 %, 2 → 26.1 %, 3 → 16.1 %, 4 → 14.2 %, 5 → 1.9 %, 6 → 0.8 % of the time.
- June, units actively cooling (compressor or free cooling): 2 to 5 units for 96 % of the time.
- January: one compressor running 68 % of the time, none 13 %, two 15 %.
- cdz5 is the lead unit on every day of both months. The lead moved to cdz2 only after the operator setpoint change on 2022-01-27.
- The set of running compressors changes about 84–89 times a day. There is no timed lead/lag rotation within a month.

**Free cooling (FC) against outdoor temperature (weather_pub `temp`).**

| | June | January |
|---|---|---|
| FC valve open, fraction of time (cdz1–4) | 0.30 | 0.37 (cdz4 1.00) |
| Mean FC valve position | 9.4 % | 11.6 % |
| Mean compressor utilisation | 19.4 % | 4.8 % |
| corr(FC valve, outdoor T) | −0.58 | +0.35 |
| corr(compressor, outdoor T) | +0.68 | −0.07 |

**Lags behind Tot_ict** (1-min means, 3 h high-pass):

| Target | June | January |
|---|---|---|
| Mean return-air temperature | +1 min (r 0.50) | +2 min (r 0.33) |
| Compressor sum | +2 min (0.32) | +3 min |
| Tot_cdz | +3 min (0.35) | +4 min |
| Tot_chiller | +5 min | +8 min |

**Regression (June, hourly):** Tot_cdz = −199 + 0.197·Tot_ict + 3.32·T_out (R² 0.69, 719 h). The January fit is poor (R² 0.14).

**Operator setpoint change, 2022-01-27.**
- cdz1–4 (25 → 24 °C): return air fell 0.4–0.8 °C and the FC valves opened further (cdz4 went from 39 % to 62 %).
- cdz5–6 (24 → 27 °C): compressors stopped; return air rose 0.26–0.55 °C.
- First-order fits are noisy because all units share one room (dead time 0–12 min, τ 1–80 min).

**Generator guidance.**
- Give each unit a fixed return-air offset plus slow drift rather than a tight control band.
- Use 25 % compressor steps or modulation as listed, with a 2.7 min minimum on-time.
- Keep fans at the 60 % floor with 1–2 % steps.
- Use one lead unit and make the number of running units depend on outdoor temperature.

**Quirks found.**
- Ext_Air_Sensor_C_Temperature is effectively an outdoor probe (r 0.82–0.90 with weather), not "exit air" as documented.
- Ext_Air_Sensor_B is all NaN.
- Five points are constant 0 (dehumidifier, humidifier, reheat, hot-gas valve, underfloor pressure).
- Free_Cooling_Status has NaN stretches.

## 2. CINECA RDHx loop (Schneider, 20 s, documented scaling)
Two loops: three-way valves hold supply water (Temp_mandata) at Set_temperatura (18.0 °C in June, 16.0 °C in January). Inverter pumps hold the water delta-T at Delta_temp, which is a constant 6.0 °C target, not a measurement.

| Item | June | January |
|---|---|---|
| Supply-water error p1/p50/p99 | −0.1 / 0 / +0.1 °C, std 0.06; 99.4 % within ±0.2 °C | −0.2 / 0 / +0.6 °C, std 0.22; 94.7 % within ±0.2 °C |
| Delta-T error p5/p95 | ±0.1 °C, std 0.07 | −0.1 / +0.9 °C, std 0.35 |
| Valve position p5/p50/p95 | 69.8 / 72.0 / 75.5 % | 76 / 85 / 98 % |
| Valve dynamics | about 120 tiny moves per hour (typically 0.01 %, p99 0.8–1.3 %); autocorrelation 1/e time 175–330 min | same |
| Command → position lag | 1 min | 1–2 min |
| Flow p5/p50/p95 | 91 / 98.9 / 110 m³/h | 87 / 98.9 / 108 m³/h |
| Heat removed, median | 690 kW = 0.82 × Tot_ict | 694 kW = 0.87 × Tot_ict |
| Flow vs pump reference | 0.84 m³/h per % (r 0.996) | r −0.25 |

**Pumps.**
- Exactly 2 of 4 pumps run at all times.
- Each pump runs in about 24 h stints.
- The running pair changes twice a day (around 03:16 and 11:19 UTC); the switch times drift about −40 s per day.

**Panels.**
- June: Q101 is active throughout.
- January: Q102 is active 96 % of the time. Q101 takes over for about 1 h each day, and that hour starts about 1 h later each day.

**Alarms (all "pump did not start").**
- 2021-06-17 11:07 UTC, 1 min (p102)
- 2021-06-26 11:02 UTC, 29 min (p101)
- 2022-01-05 20:56 UTC, 666 min (p104, Q102)

**Quirk:** Ore_lavoro_p10x is documented as hours but counts minutes; it equals Min_lavoro_p10x.

## 3. NTU PCU-4/5 DX CRACs (30 s, 2022-09 to 2023-02)
One unit runs at a time and the duty unit swaps every Monday (26 swaps). A component counts as "on" above 1 kW; idle meters read 40–300 W.

| Item | Value |
|---|---|
| CP1 | Runs continuously while its unit is on duty; modulates 2.3–6.5 kW (p5–p95) |
| CP2 | On/off at 4.5–4.6 kW; 1.09–1.10 cycles per duty hour; on-time p50 3.0 min (p25 and p75 also 3.0); off-time p50 4.0–4.5 min; never runs without CP1 |
| Compressor staging while on duty | 1 compressor 90 % of the time, 2 compressors 9.6–9.8 % |
| Evaporator fan | 3.55 kW at 85 % speed, 2.03 kW at 70 %; ratio 0.571 vs 0.559 from the cube law |
| Condenser fans | 390 W median (350–455) on duty, 130–150 W idle; r 0.81–0.84 with outdoor temperature; +45 W while CP2 runs; no on/off cycling |
| Discharge temperature T-DL | Off ≈ room (30–32 °C); CP1 only 50–52 °C; both 53–58 °C. T-DL-2 caps at 60.0 °C |
| Suction pressure PS-SL-1 | Off 9.4–9.8; CP1 only 13.3–13.5; both 9.4–10.4. These values are implausibly low for psi; the unit is unresolved |
| Discharge pressure PS-DL | Off 17–18; CP1 only 21; both 23.5 |

**Step responses.** 33 setpoint steps with a known previous setpoint were fitted (first order plus dead time). The medians below use the Temperature, Airflow and Longterm tests (18 steps with |Δy| > 0.3 °C).

| Sensor | Dead time | τ (p25–p75) | τ up / down | Overshoot | Settling | Steady-state error |
|---|---|---|---|---|---|---|
| SATH1 (supply) | 3 min | 7 (3–18) min | 5.5 / 24 min | 14 % | 50 min | +0.55 °C |
| SATH2 (supply) | 3 min | 12 min | 9 / 38 min | 13 % | 54 min | +0.40 °C |
| SAT1 (supply) | 2 min | 3.5 min | | 15 % | | −1.8 °C |
| RATH1/2 (return) | 6–7 min | 23–24 min | | 8–12 % | 57–98 min | +1.2 / +2.6 °C |
| THF_mean (rack inlet, 36 sensors) | 3 min | 23 (13–34) min | 22 / 42 min | 9 % | 80 min | +2.0 °C (p10–p90 1.7–2.4) |
| THFB / THFT (bottom / top) | | 18 / 30 min | | | | +1.4 / +2.4 °C |

Gain (response / setpoint change) is 0.95–1.0. Cooling-down steps are 2–4 times slower than warming-up steps. Steps during the RH test show 23–36 % overshoot.

**CRAC power vs setpoint** (12 h plateaus; IT load stayed at 13.7–14.8 kW):

| Test | Slope | r |
|---|---|---|
| Temperature test | −0.32 kW per °C (12.5 kW at 20 °C, 7.2 kW at 32 °C) | −0.86 |
| RH test | −0.36 kW per °C | |
| Airflow test (fan 70 %) | −0.15 kW per °C | −0.43 |

A pooled regression gives −0.60 kW per °C of setpoint and +0.18 kW per °C of outdoor temperature (R² 0.70). Its IT coefficient is not reliable because IT load barely varied.

**Quirks found.**
- Refrigerant probes show 40–90 glitch spikes per day, about 80–110 units above the true value.
- SAAV2 is missing ("-") in 30 % of samples.
- PCU-5 PS-SL-1 reads 0 for long stretches while the unit runs.

## 4. LRZ rack cooling units (10 s, 2019-12-14 to 2019-12-31)
**Inferred units.**
- Temperatures ×1e-5 °C; valve ×0.01 %; pressure ×0.01 bar.
- cool-flow ×0.01 m³/h (primary side); cool-power ×10 W.
- Check: cool-power = 1.15 × flow × primary delta-T on all three racks, which matches water at 45 °C.

| Item | rack0 / rack1 / rack2 |
|---|---|
| secInletTemp − setTemp (45.0 °C), p5/p95 | about −0.2 / +0.2–0.3 °C; std 0.16–0.30; 72–77 % within ±0.1 °C |
| Removed heat / rack power | 0.99 / 0.93 / 1.00 |
| Regression of removed heat on rack power | 0.86–0.90 × P + 0.6–0.8 kW (r 0.93–0.95) |
| Valve p50 | 56–60 % (rack0 at 100 % for 2.5 % of the time); 3.0–6.6 % per kW |
| Delta-T, primary / secondary | 5.3–5.9 / 1.6–2.6 °C |

**Lags behind rack power.**
- Cross-correlation: secReturnTemp +20 s, valve +40–50 s, cool-power +80 s, flow +110–160 s.
- From 134 load steps (>1 kW): dead time 1.5 min for valve and secReturnTemp, 2.5 min for cool-power and flow; τ 0.5–1.5 min.
- Response per kW of load step: cool-power 0.86 kW, valve 3.2 %, flow 0.11 m³/h, secReturnTemp 0.25 °C.

## 5. Frontier (10 min, 2023)
Waste heat ≈ 0.81 × compute power (p10–p90 0.58–0.94); regression 0.76·P + 0.27 MW (r 0.81). The best lag is 0 at 10-min resolution (high-pass r 0.73).

## Caveats
- CINECA covers only June and January.
- CINECA units appear to run on a shared room demand rather than each on its own sensor.
- In the NTU tests, the setpoint before the first step of each test block is unknown, so those steps are excluded.
- LRZ scales are inferred.
