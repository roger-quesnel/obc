# Step 4 / load: IT and facility load shapes, seasonality, load steps

All numbers come from the scripts in `tools/step4/load/`. Rerun everything with `python3 -I tools/step4/load/run_all.py`; it takes about 45 s, and the NTU zip read is cached in the scratchpad.
- Parameters are in `*_load_params.json`, each a list of `{name, value, unit, source, points, period, n, method, notes}`.
- Curves are the CSVs listed in `charts.json` (43 entries).
- Quirks files are in `../quirks/`.

## Definitions
- **Local time** drives every daily and weekly shape:

  | source | time zone |
  |---|---|
  | ORFEO | Europe/Rome |
  | NTU | Asia/Singapore (UTC+8 assumed) |
  | Google | America/Los_Angeles |
  | CINECA | Europe/Rome |
  | LRZ | Europe/Berlin |
  | INL | America/Denver (MST/MDT read from the cell style) |
  | Frontier | America/New_York (assumed) |

- **Hourly series**: means of hourly bins. A bin counts only if it holds at least 50% of its expected native samples. The **period mean** is the mean of the hourly means.
- **Hour-of-week (HOW) profile**: the mean of (hourly mean / period mean) for each weekday and hour; hour 0 is Monday 00:00 local. The p5/p95 envelope per bin comes from 10-min means normalised the same way (hourly values for INL).
- **Weekday/weekend ratio**: mean of the normalised hourly means Mon–Fri, holidays excluded, divided by the Sat–Sun mean.
- **Daily CV**: std/mean of local-day means, using only days with at least 90% coverage.
- **Autocorrelation**: Pearson autocorrelation of the hourly series at lags 1, 24 and 168 h.
- **Idle floor**: p1/max of 10-min means.
- **Steps**: dP/P = (P_k − P_{k−1})/P_{k−1} between consecutive bin means. Steps where P_{k−1} is below 5% of the mean are skipped. Rates per day are the count divided by the covered days.
- **Holidays excluded from the weekday group**:

  | source | holidays |
  |---|---|
  | NTU | 2023-01-23, 2023-01-24 (Chinese New Year) |
  | Google | 2019-05-27 (Memorial Day) |
  | CINECA | 2021-06-02, 2022-01-06 |
  | LRZ | 12-24, 12-25, 12-26, 12-31 (23 Dec – 6 Jan is a university break) |
  | Frontier | the 11 US federal holidays of 2023 |
  | ORFEO | none in the window |
  | INL | none excluded |

## Headline comparison
Files: `load_summary_by_series.csv`, `load_how_headline.csv`.

**Load shape:**

| series | wkday/wkend | peak/mean 1h | p5–p95 (1h) | daily CV | hourly CV | AC 1h/24h/168h | diurnal ampl. |
|---|---|---|---|---|---|---|---|
| ORFEO hall total, 195 outlets, 4 wk Mar 2026, 39.4 kW | 0.966 | 1.17 | 0.91–1.09 | 0.037 | 0.056 | 0.89/0.36/0.06 | 0.081 (peak 16 h) |
| NTU IT total, 24 PDUs, longterm test 6 wk, 14.0 kW | 1.002 | 1.03 | 0.98–1.01 | 0.006 | 0.008 | 0.94/0.86/0.62 | 0.017 |
| Google pooled, 57 domains, May 2019, util 0.69 | 1.017 | 1.06 | 0.95–1.05 | 0.019 | 0.032 | 0.96/0.83/0.72 | 0.062 (peak 11 h) |
| CINECA Tot_ict, Jun 2021, 841 kW | 0.989 | 1.27 | 0.92–1.11 | 0.049 | 0.070 | 0.87/0.24/−0.31 | 0.048 |
| CINECA Tot_ict, Jan 2022, 801 kW | 0.986 | 1.15 | 0.91–1.07 | 0.035 | 0.060 | 0.93/−0.05/−0.15 | 0.050 |
| LRZ 3 racks, 18 d Dec 2019, 24.0 kW (W assumed) | 0.946 | 1.32 | 0.78–1.24 | 0.102 | 0.119 | 0.92/0.26/0.00 | 0.089 (peak 23 h) |
| INL C3, 2025, 2259 kW | 1.026 | 1.74 | 0.72–1.24 | 0.149 | 0.170 | 0.97/0.68/0.33 | 0.063 |
| Frontier compute, 2023, 11.6 MW | 0.958 | 2.31 | 0.70–1.45 | 0.158 | 0.254 | 0.68/0.21/0.08 | 0.106 (peak 03 h) |

**Idle floor and steps:**

| series | idle floor | 10-min dP/P std | 10-min >20%/day | 1-h >20%/day |
|---|---|---|---|---|
| ORFEO hall total | 74.8% | 0.017 | 0 | 0 |
| NTU IT total | 95.0% | 0.003 | 0 | 0 |
| Google pooled | 87.5% | 0.004 | 0 | 0 |
| CINECA Jun 2021 | 58.4% | 0.023 | 0.03 | 0.07 |
| CINECA Jan 2022 | 61.7% | 0.015 | 0.07 | 0.03 |
| LRZ 3 racks | 51.5% | 0.029 | 0.45 | 0.22 |
| INL 2025 | 29.7% (hourly) | n/a | n/a | 0.19 |
| Frontier compute | 24.8% | 0.137 | 14.0 | 5.1 |

**What this shows:**
- There is no strong weekday/weekend effect anywhere. HPC halls are slightly busier at weekends; Google and INL slightly busier on weekdays.
- The diurnal amplitude is 2–11%. The 24-h autocorrelation is below 0.4 at the HPC sites and above 0.8 only at Google and NTU.
- Variability does not fall with scale: Frontier is the most variable source.

## 1. Per-source shapes

### ORFEO
**Hall total:** weekday/weekend 0.966. The HOW profile runs from 0.93 (Mon 08:00) to 1.08 (Sun 16:00). Daily means range 36.5–41.8 kW.

**By device class:**

| class | share of power | hourly CV | wkday/wkend | peak/mean 1h | idle floor |
|---|---|---|---|---|---|
| gpu | 32% | 0.148 | 0.88 | 1.43 | 51% |
| cpu | 23% | 0.108 | 1.03 | 1.42 | 54% |
| storage | 32% | 0.009 | 1.00 | 1.05 | 92% |
| network | 6% | 0.005 | 1.00 | 1.01 | 98% |
| infra/virt | 7% | 0.005 | 1.00 | 1.02 | 97% |

**By outlet** (`orfeo_per_outlet_stats.csv`):

| category | rule | outlets | share of outlets | share of power |
|---|---|---|---|---|
| near-zero | <5 W | 45 | 23% | 0.3% |
| flat | hourly CV <2% | 58 | 30% | 34% |
| mild | CV 2–10% | 28 | 14% | 22% |
| variable | CV ≥10% | 64 | 33% | 43% |

- Medians over active outlets: 255 W, hourly CV 0.064, peak/mean 1.38, weekday/weekend 1.00.
- The weekday/weekend ratio of single outlets spreads widely (p5 0.76, p95 2.36), but this cancels out in the hall total.
- Pairwise correlation of 10-min means between outlets has a median of 0.04 (p90 0.26).
- 44 devices draw from two or more active outlets. The median correlation between their feeds is 0.34 (p10 −0.75: some PSU pairs shift load between them). The larger feed carries a median share of 0.55.

### NTU
- 20 of 24 PDUs are active. R0501-PB and R0601-PB read 0 throughout; R0501-PA and R0601-PA read about 7 W.
- **Longterm Reliability Test** (2023-01-16 11:40 to 02-28; setpoint 29 °C, fan 0.7) — the load is flat:
  - weekday/weekend 1.002, hourly CV 0.8%, daily CV 0.6%, HOW range 0.988–1.009, idle floor 95%;
  - per PDU, hourly CV 0.04–3.4% and native peak/mean 1.01–1.25;
  - there is a small daily cycle of 1.7%; its cause was not tested.
- **IT load vs cooling setpoint:**
  - Across 41 phase means: 0.050 kW/°C, about 0.35%/°C (r 0.72).
  - By test: temperature test 0.049 (r 0.93), RH test 0.062 (r 0.86), airflow test 0.056 (r 0.86).
  - At setpoint boundaries, the change in IT load vs the change in setpoint gives 0.050 kW/°C (r 0.82, n 39). For example, going from 32 to 21 °C dropped IT load by 0.64 kW.
  - Time to 63% of the change: median 60 min, IQR 29–108 min (n 14).
  - This fits server fans responding to temperature; the workload looks constant.

### Google
- Time base: the trace starts 2019-05-01 00:00 PT; `time` is µs since 600 s before the start; each value is the 5-min mean beginning at `time`. Values are utilisation and include floor cooling.
- Spread across the 57 domains:

  | statistic | min / median / max |
  |---|---|
  | mean utilisation | 0.52 / 0.70 / 0.78 |
  | weekday/weekend | 0.99 / 1.02 / 1.05 (75% of domains >1) |
  | peak/mean 1h | 1.05 / 1.10 / 1.20 |
  | hourly CV | 0.022 / 0.053 / 0.108 |
  | daily CV | 0.016 / 0.030 / 0.095 |
  | diurnal amplitude | 0.03 / 0.09 / 0.21 |
  | AC 24 h | 0.13 / 0.61 / 0.93 |
  | AC 168 h | 0.16 / 0.40 / 0.86 |
  | idle floor | 0.64 / 0.78 / 0.89 |

- The weekday peak hour ranges 06–22 (median 12).
- Domains in the same cell move together (r 0.96); domains in different cells do not (r 0.22).
- Production power is about 0.87 of the measured power.

### CINECA
- Tot_ict in June: 841 kW, peak/mean 1.27, AC 24 h 0.24. In January: 801 kW, peak/mean 1.15, AC 24 h −0.05.
- The diurnal amplitude is about 5% in both months.
- One January dropout (a zero) was removed. The Tot series has 12 such samples in January.

### LRZ
- Rack power is the sum of the 15 `powerXnn` channels, about 8 kW per rack.
- The HOW range of 0.82–1.13 is noisy, because each bin has only 2–3 samples. Load peaks around 22–23 h.
- Per channel: 390–637 W, hourly CV 0.10–0.19, idle floor 36–54%.
- Correlation within a rack is 0.84, 0.67 and 0.46 for racks 0, 1 and 2; between racks it is 0.68–0.81.

### INL
- The unit is taken from the cell number format `0.0"kW"`. An hourly kWh value would be numerically equal.
- Detrended over the full period (centred 168-h mean): weekday/weekend 1.007, AC 24 h 0.29.

### Frontier
- The weekday peak is at 03 h and the trough at 10 h.
- The idle floor is 25%; the minimum is 2.8% of the maximum.

## 2. Seasonality

### Frontier 2023 monthly means
Source: `frontier_monthly.csv`. The workbook has no outdoor weather, so the coolant supply temperature is the only proxy.

| month | supply °C | avg return °C | flow gpm | waste heat MW | compute MW | accessory MW | PUE (energy-wtd) |
|---|---|---|---|---|---|---|---|
| 1 | 14.7 | 28.9 | 3092 | 10.2 | 12.7 | 0.612 | 1.048 |
| 2 | 15.9 | 27.3 | 3100 | 8.2 | 10.2 | 0.564 | 1.055 |
| 3 | 15.7 | 28.7 | 3136 | 9.4 | 11.8 | 0.577 | 1.049 |
| 4 | 18.2 | 31.5 | 2872 | 8.6 | 10.7 | 0.577 | 1.054 |
| 5* | 22.5 | 30.5 | 5050 | 8.8 | 11.1 | 0.645 | 1.058 |
| 6* | 25.0 | 32.0 | 5267 | 8.5 | 11.6 | 0.645 | 1.055 |
| 7 | 27.1 | 34.2 | 5460 | 8.9 | 11.5 | 0.622 | 1.054 |
| 8 | 26.6 | 34.0 | 5536 | 9.4 | 12.2 | 0.626 | 1.051 |
| 9 | 23.7 | 32.4 | 4454 | 8.7 | 11.0 | 0.571 | 1.052 |
| 10 | 19.9 | 32.6 | 3380 | 9.8 | 12.8 | 0.614 | 1.048 |
| 11 | 16.3 | 31.5 | 2676 | 9.3 | 12.0 | 0.575 | 1.048 |
| 12 | 15.8 | 30.6 | 2623 | 8.9 | 11.5 | 0.570 | 1.050 |

\* May and June have about 73–75% coverage.

- Supply temperature amplitude is 12.4 K.
- Return-minus-supply ΔT is 11–15 K in winter and about 7 K in summer, when flow is about 1.8× higher.
- SubLoop3 carries about half the flow. Its return temperature varies only 5 K and is highest in winter.
- PUE stays flat across the year (annual 1.052).
- Accessory power: 0.325 + 0.0186·compute + 0.0029·supply-T (R² 0.60).
- PUE: 1.021 + 0.302/compute + 0.00027·supply-T (R² 0.78).
- Waste heat is 0.78 of compute power (slope 0.80, r 0.87).

### CINECA, June vs January

| month | outdoor °C, mean (p5–p95) | Tot_ict kW | Tot kW | PUE | cdz/ict | chiller/ict | qpompe/ict |
|---|---|---|---|---|---|---|---|
| Jun 2021 | 24.3 (17.4–32.4) | 841 | 1235 | 1.469 | 0.056 | 0.382 | 0.027 |
| Jan 2022 | 4.6 (−0.1–10.4) | 801 | 981 | 1.226 | 0.027 | 0.166 | 0.028 |

- The reported PUE equals Tot/Tot_ict (median difference 0.0001).
- Pooled over both months, hourly:
  - PUE = 1.173 + 0.0121·T_out (r 0.98);
  - chiller/ict = 0.122 + 0.0105·T_out (r 0.97);
  - CRAC/ict is about 0.026 below 19 °C and rises to about 0.078 above 27 °C (`cineca_overhead_vs_outdoor_temp.csv`).
- Within June the PUE slope is 0.0129/°C (r 0.91); within January it is 0.0059/°C.
- Pump power is flat at about 23 kW. IT load does not depend on outdoor temperature (r 0.05).

### INL
- **Month of year** (ratio to a centred 2×12-month moving average): 0.97–1.05 in every month except October (0.87) and November (0.94).
- Those two months are pulled down by the maintenance and outage episodes. With the episodes masked, the range is 0.92–1.05. So there is no real seasonality.
- **Annual means, 2021–25:** 1356 / 1336 / 1434 / 1623 / 2259 kW.
- **Year-over-year change:** +2.8%, −1.5%, +7.3%, +13.2%, +39.2%. CAGR 13.6%.
- January 2026 averaged 2360 kW. Trailing-12-month growth was about 40% by January 2026.

## 3. Steps, events, idle floor
Files: `*_step_hist.csv` (±0.2, tails clipped), `*_step_ccdf.csv`, `load_step_ccdf_10min_headline.csv`.

**Steps by type of site:**
- **Google and NTU:** no 10-min step above 5%; 10-min std 0.3–0.4%.
- **ORFEO, CINECA, LRZ halls:**
  - 10-min std 1.5–2.9%;
  - steps >10% occur 0.1–2.7/day; steps >20% at most 0.45/day (LRZ);
  - ORFEO classes are spikier than the hall: GPU >20% at 0.89/day, CPU at 0.45/day.
- **Frontier:**
  - 10-min std 0.137, but the MAD-scaled spread is only 0.015, so the tails are heavy;
  - steps >20% occur 14/day; grouped into 1-h clusters that is 37 per week (median size 0.37, p90 0.71);
  - steps >50% occur 1.9/day;
  - on 30-min bins, which avoid the 15-min hold artefact, steps >20% occur 9.0/day;
  - the rate falls through the year, from 24/day in January to 2.7/day in December.
- **INL (hourly):** std 0.038; steps >20% at 0.11/day, >50% at 0.017/day; 68% of the >20% steps are upward.

**INL events:**
- **Dip episodes** (`inl_dip_episodes.csv`):
  - Rule: an episode starts when load falls below 0.7× the trailing 7-day median for at least 3 h, and ends after 24 h at or above 0.9× that baseline.
  - 22 episodes, about 4 per year, covering 6.4% of hours.
  - Duration: median 76 h, p90 363 h, max 422 h. Minimum level: median 0.41 of baseline.
  - Episodes of at least 72 h happen every October–November from 2020 to 2025, plus in April 2021, May–June 2022, April 2024 and February 2025.
  - In April 2021 the load fell to about 3% of baseline.
- **Level steps** (`inl_level_steps.csv`):
  - Rule: dips masked, 42-day medians compared before and after, 10% threshold.
  - 7 steps: 6 up and 1 down (2022-03-29, −15%). Median size 15%; the largest was +39% on 2025-02-07.
  - The 10–90% rise took 1–53 h.

**Idle floor (p1/max):**

| source | idle floor |
|---|---|
| NTU | 95% |
| Google pooled | 87% (domains 64–89%) |
| ORFEO hall | 75% (outlet medians: CPU 44%, GPU 33%) |
| CINECA | 58–62% |
| LRZ | 52% |
| INL | 30% |
| Frontier | 25% |

## 4. Quirks written
- **NTU PDU totals** (`ntu-tdc2__pdu_total_*`):
  - n 12.5 M; dt p1/p50/p99 = 29/30/31 s; no duplicates.
  - 121 gaps; the longest is 39 h on R0606-PA, from 2022-09-10 18:08 to 09-12 09:20.
  - Resolution: 0.001 kW, 0.1 V, 0.01 A, 0.01 PF, 0.1 kWh.
  - Power noise_rel_std 0.013. No energy counter resets. Two PDUs are constant at 0.
- **CINECA logics totals** (`cineca-m100__logics_*`):
  - dt about 61 s (60–66 s); rows are unordered; resolution 0.1 kW (0.0001 for PUE).
  - Gaps up to 10 h. Tot_qpompe has 3777 gaps, mostly 4–6 min holes.
  - Glitches include a PUE value of 565 and zeros in January 2022.
- **Google** (`google-powerdata-2019__*`):
  - Exactly 300 s, no gaps, resolution 0.001, noise 0.003; rows are unordered.
  - 24 rows have bad_measurement set. 23% of rows have bad_production set.
- **INL** (`inl-c3__dc_hpc_power`):
  - Hourly. 1303 empty cells; the longest empty run is 309 h. Timestamp jitter is under a microsecond.
  - Six DST-end hours appear twice in wall-clock time (MDT and MST); there are no duplicates in UTC.
- **Frontier** (`frontier__*`):
  - 49,869 rows against 52,560 expected. 38 gaps longer than 30 min (median 9 h, max 64 h), mostly in May–June. One 70-min gap at the DST change, where the repeated hour is missing.
  - 574 timestamps carry millisecond jitter.
  - The four power columns repeat the previous value 1/3 of the time, almost never at :00 or :30: they look like a 15-min source held onto the 10-min grid.
  - Total and PUE are derived from the other columns.

ORFEO and LRZ quirks are left to the areas that own them.

## 5. Generator guidance
1. **Outlet archetypes.** Use ORFEO's mix: 23% near-zero, 30% flat, 14% mild, 33% variable.
   - Compute outlets: hourly CV 0.1–0.3, peak/mean 1.4–2, idle floor 30–55%.
   - Draw from `orfeo.outlet.stat_distribution`.
   - Keep outlets of different devices nearly independent (r about 0.05). Correlate the feeds of one device, and allow some anti-correlated PSU pairs.
2. **Weekly and daily shape.** Use a weak HOW multiplier: amplitude 2–11%, weekday/weekend 0.95–1.03, from the ORFEO or Google `mean_norm` profile. Holidays can be ignored.
3. **Persistence.** AC(1 h) is about 0.9 at hall level and about 0.7 for Frontier. Use AR(1) noise with 10-min innovation std of 0.2–0.4% for flat classes, 3–5% for compute classes and 1.7–2.9% for a hall.
4. **Job steps.** Model them as a Poisson process with symmetric sign.
   - Small or medium hall: steps >10% at 1–3/day, >20% at 0.1–0.9/day.
   - A large system like Frontier: 30–40 clusters of >20% steps per week.
5. **Cooling to IT coupling.** Add +0.35% of IT power per °C of supply temperature, with a lag of about 1 h.
6. **Facility overhead.**
   - Chilled-water plant: PUE ≈ 1.17 + 0.012·T_out; chiller share 0.12 + 0.0105·T_out; CRAC share 0.026, rising to 0.078 above 27 °C; pump power constant.
   - Warm-water plant: PUE about 1.05, with accessory power = 0.32 MW + 0.019·compute.
7. **Long run** (from INL): growth of 0–40% per year; about 1.3 level steps per year of 10–40%; about 4 dip episodes per year (median 3 days at about 40% of baseline, with an autumn window of 1–2 weeks).
8. **Reproduce the quirks.**
   - Jittered polling with holes, as at CINECA.
   - Unordered rows.
   - A 15-min source held on a 10-min grid, as at Frontier.
   - DST duplicates or missing hours.
   - PDUs stuck at zero.

## 6. Caveats
- Frontier and INL have no outdoor data. Frontier relations use the coolant supply temperature as a proxy.
- CINECA seasonality rests on two months, so season and temperature are confounded.
- LRZ covers 18 days including Christmas; its 168-h autocorrelation rests on about 11 days of overlap.
- Some units and time zones are assumed:
  - LRZ power assumed to be in W;
  - INL unit inferred from the number format;
  - Frontier and NTU time zones assumed.
- Google values are utilisation, not kW, and the pooled mean weights every domain equally.
- The INL dip and level-step detectors depend on the thresholds stated in each parameter's `method` field. The causes of the events are undocumented.
- The NTU setpoint slope comes from a ~14 kW testbed with constant load.
- ORFEO covers March only, and the weekday/weekend ratio of low-mean outlets is unstable.
