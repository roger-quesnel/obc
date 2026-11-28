# Step 4 / electrical: how outlet, feed, PDU, phase and line readings relate

What was measured: how outlet, PSU/feed, PDU, phase, panel and line readings relate, so a generator can produce outlet-level data that is internally consistent.
- All numbers come from the scripts in `tools/step4/electrical/` (re-runnable with `python3 -I <script>.py`, read-only on `acquired/`; run `ntu_load.py` before `ntu_analysis.py`, which uses its scratch cache).
- Parameters are in the `*.json` files next to this one (one object per parameter, with method and period). Curves are in `*.csv`, listed in `charts.json`. Data quirks are in `../quirks/`.

| Source | Window used | Time zone | Script |
|---|---|---|---|
| NTU TDC2.0, all 12 racks × 2 rPDUs × 24 outlets + PDU totals + 6 rack T/RH sensors | 2023-01-17 00:00 to 2023-02-14 00:00 (28 days inside the Longterm Reliability Test, start 2023-01-16 11:40, cold setpoint 29 °C, CRAC fan 0.7, no containment) | Asia/Singapore (UTC+8 assumed) | ntu_load.py, ntu_analysis.py |
| NTU, 4 racks (R0503, R0504, R0506, R0602), PDU totals + T sensors | full dataset 2022-09-01..2023-02-28 | local | ntu_thermal_events.py |
| ORFEO pdu_power (195 outlets) + energy_meter | 2026-03-02 to 2026-03-29 UTC; line meter live only from 2026-03-19 10:04 UTC | UTC (Europe/Rome = UTC+1 throughout) | orfeo_analysis.py |
| Kasetsart power_test (4 meters) | 2018-05-16 14:41 to 2018-07-10 10:21 | Asia/Bangkok local | kasetsart_analysis.py |
| CINECA M100 logics per-breaker | June 2021, January 2022 | UTC | cineca_logics_analysis.py |
| LRZ HPC-ODA racks 0-2, 21 power channels each | 2019-12-14 to 2019-12-31 | UTC | lrz_power_analysis.py |

**Window notes.**
- **Holidays:** Singapore Chinese New Year falls on 2023-01-22 and 01-23, with 01-24 as a day in lieu, all inside the NTU window. NTU loads are flat, so there is no weekday split. There is no Italian holiday in the ORFEO window.
- **Resources:** peak RSS per script was 0.3–3.3 GB, with at most 2 processes at once.

## 1. NTU TDC2.0

### 1.1 Outlet census (ntu_outlets.json, ntu_outlet_census.csv)
| Quantity | Value | How |
|---|---|---|
| unused / low / active | 68.2 % / 2.8 % / 29.0 % (393/16/167 of 576) | unused = all 30 s Power 0.000; low = mean < 0.010 kW; active ≥ 0.010 kW |
| active outlets per rPDU | mean 8.35, range 2–12; R0501 and R0601 (both feeds) empty | count |
| active 28-day mean | p10 25 W, p50 72 W, p90 136 W, max 455 W | per outlet |
| CV (30 s) | p10 0.009, p50 0.033, p90 0.12 | std/mean |
| idle floor p1/mean | median 0.95 (p10 0.81, p90 0.99) | |
| p99/p1 | median 1.16, p90 1.62, max 2.49 | |
| low outlets | 0.1–9 W, median 6 W | |

Unused outlets are not blank. They report V = the PDU voltage, I = 0.00, PF = 0.00 and a frozen E (0.0 or e.g. 0.2 kWh). Distributions are in ntu_outlet_power_hist.csv and ntu_outlet_mean_hist.csv.

### 1.2 A vs B feed, same outlet number (ntu_ab_pairs.csv, ntu_ab_split_hist.csv)
- **Position counts:** 66 dual-fed, 17 A-only, 9 B-only, 13 mixed-low, 183 unused.
- **Share of feed A, P_A/(P_A+P_B):** the median of the per-position medians is 0.50. Across positions, p10–p90 is 0.44–0.56 (std 0.054). Pooled 30 s samples give p5–p95 0.42–0.58.
- **Stability:** the share's std over time within one position is 0.012.
- **Correlation of P_A and P_B:** median 0.28 on 30 s samples and 0.50 on 5 min means (p10 −0.07, p90 0.93). 14 positions are negative, e.g. R0505 PM04 at −0.89.
- **CV:** 0.036 for A, 0.038 for B and 0.035 for A+B.
- **Caveat:** pairing by outlet number is an assumption. It is supported by r > 0.8 wherever the load varies.

### 1.3 Sum of outlets vs PDU total (ntu_sum_outlets_vs_pdu_total.csv)
- **Residual (total minus outlet sum):** median mean −2.4 W (−0.32 %, range −1.05..+0.02 %), median std 7.5 W (1.06 %). Only 6 % of samples match exactly.
- **Current:** total minus summed outlet currents is 0.00 A, so the total current is the arithmetic sum. PF_total = P/(V·I) is therefore current-weighted: 0.83–0.91, below the large outlets (0.93–0.97).
- **Energy:** dE(total) / sum dE(outlets) is 1.00, except on R0502 (1.18 and 1.28, caused by the dead registers in 1.6).
- **Zero-power PDUs still count energy:** R0501-PB and R0601-PB read 0 kW but gain 1.4 and 2.1 kWh. That is about 2 W below the power display threshold.

### 1.4 Voltage (ntu_voltage_*.csv)
- **One reading per rPDU:** voltage is identical on all 24 outlets and the total (max difference 0.0 V).
- **Levels:** feed A averages 230.6 V (PDU means 229.97–231.20), feed B 230.7 V (229.57–231.25).
- **30 s noise:** std 0.30 V (A) and 0.33 V (B) at 0.1 V resolution. The lowest p1 is 229.0 V (A) and 226.0 V (B).
- **Correlation across PDUs:** about 0 at 30 s and 5 min, except same-feed A at 5 min (0.30). Hourly means: same-feed A 0.81, same-feed B 0.03, A vs B −0.10.
- **Sag vs own load:** −0.77 V/kW pooled; per-PDU median −0.36 V/kW (p10 −1.27, p90 +0.01), r about −0.05. This is weakly identified because loads vary by only 0.03–0.1 kW. Method: own V minus the median V of the other same-feed PDUs, 5 min means.

### 1.5 PF and current (ntu_pf_vs_kw.csv, ntu_current_consistency_vs_kw.csv)
| outlet kW | 0.015 | 0.03 | 0.045 | 0.065 | 0.085 | 0.10 | 0.12 | 0.15 | 0.20 | 0.25+ |
|---|---|---|---|---|---|---|---|---|---|---|
| PF p50 | 0.48 | 0.54 | 0.81 | 0.89 | 0.93 | 0.95 | 0.97 | 0.97 | 0.97 | 0.98 |
| p10–p90 | 0.41–0.86 | 0.40–0.86 | 0.73–0.87 | 0.84–0.94 | 0.89–0.99 | 0.91–0.99 | 0.94–0.98 | 0.96–0.99 | 0.96–0.98 | 0.97–0.98 |

- **Fit:** PF = 1.356 + 0.186 ln(P_kW), capped at 0.99 (rmse 0.10). Use the binned curve for the shape.
- **PDU totals:** PF 0.82–0.84 at 0.1–0.7 kW and 0.84–0.91 at 0.7–1.2 kW.
- **Current check (I vs 1000 P/(V·PF)):** relative residual median +0.0002, p5–p95 −0.008..+0.012, std 0.0022 above 0.1 kW. The spread is display rounding (P 1 W, I 0.01 A, PF 0.01).

### 1.6 Energy counters
- **Format:** 0.1 kWh resolution, cumulative from unknown offsets, no resets.
- **Drift vs integrated power:** active outlets +1.37 % median (p10 −0.01 %, p90 +3.3 %); outlets of at least 0.1 kW +0.90 %; PDU totals +1.75 % (0.88–3.62 %).
- **Dead registers:** R0502-PA/PM10 (69 W) and R0502-PB/PM10 (94 W) keep E = 0.0 for the whole window.

### 1.7 Rack thermal (ntu_rack_*.csv, ntu_dT_vs_rack_kw.csv, ntu_thermal_xcorr.csv, ntuevt_*.csv)
- **Definitions:** rack kW = PA total + PB total (0.3–2.0 kW). dT = mean(THBT, THBM, THBB) − mean(THFT, THFM, THFB).
- **Front/back means:** 31.4 °C front, 35.5 °C back.
- **dT per rack:** 2.5–5.3 °C on loaded racks, 7.0 °C on R0606, 1.5–2.6 °C on the empty racks.
- **dT vs kW across racks:** slope −0.11 °C/kW, r −0.05.
- **dT vs kW within a rack (hourly):** median slope +1.4 °C/kW, median r 0.06.
- **Power-to-exhaust lag (high-passed 1 min series):** best lag 2–9 min at 9 of 10 racks, but peak r is only 0.01–0.13.
- **Vertical gradient:** front top is 1.5 °C above bottom (median; range −2.2..+4.5); middle is 1.3 °C above bottom. At the back, top minus bottom is +0.02 °C (range −1.7..+2.8).
- **Why the lag cannot be measured:** the Longterm window has 10 min steps under 0.1 kW at p99.9. Over the full dataset, with 191–326 events per rack, the largest power steps move the inlet as much as the exhaust. Front rises 0.9–2.2 °C per kW of step, back 0.9–2.4 °C/kW, and dT only −0.31..+0.65 °C/kW. So these steps are inlet-driven (setpoints, CRAC cycling, plausibly server fans), not IT-load steps.
- **R0504:** power rises with inlet temperature, from 1.68 kW at 22–29 °C to 1.93–2.08 kW at 33–35 °C (ntuevt_rack_kw_vs_inlet.csv).

## 2. ORFEO

### 2.1 Device types and outlets
Types are inferred from names only:
- **gpu_node:** gpu*, dgx*/DGX*
- **cpu_compute_node:** genoa*, epyc*, thin*, fat*
- **storage:** ceph*, nfs01, Powervault, Disk Enclosures
- **network:** inband*, outband*, infiniband*, pfsense*
- **service_virtualisation:** pve*, kdevel*, k01-03, kub*, ondemand

| type | active outlets | outlet mean W p10/p50/p90 | CV p50 (p90) | p1/mean | p99/mean | device total W median (range, n) |
|---|---|---|---|---|---|---|
| cpu_compute_node | 47 | 12/150/414 | 0.23 (4.2) | 0.82 | 2.03 | 437 (244–462, 19) |
| gpu_node | 28 | 337/428/548 | 0.30 (0.44) | 0.67 | 1.89 | 1087 (331–3310, 9) |
| storage | 35 | 208/369/460 | 0.017 (0.16) | 0.98 | 1.06 | 443 (187–1025, 29) |
| service_virtualisation | 13 | 163/205/252 | 0.022 | 0.98 | 1.06 | 205 (13) |
| network | 25 | 47/82/175 | 0.009 | 0.98 | 1.01 | 160 (10) |

Outlet classes: 76 % active, 23.6 % standby (2.0–6.7 W, median 2.9 W) and 1 outlet always 0.

### 2.2 PSU modes (orfeo_device_psu.csv, orfeo_psu_*.csv)
Each device's mode comes from f, the fraction of samples in which its smaller PSU reads < 10 W.
- **active_standby (f > 0.99), 43 devices:** one PSU carries the load and the idle one reads 3 W (2–4 W; 0 W = unplugged). Includes most ceph, all pve/k/kub, gpu001–004, fat001 and thin007/008.
- **hot_spare_wake (0.05 < f ≤ 0.99), 16 devices:** genoa001–013 except 004, fat002, thin002 and ceph11/12. When the idle PSU wakes, the two share about 50/50.
  - The probability that it is awake is < 0.05 below 400 W, 0.03–0.38 at 400–850 W, 0.87 at 850–900 W and about 1 above 900 W.
  - Per-device thresholds: genoa 800–850 W (median 837 W), fat002 475 W, thin002 300 W.
- **sharing (f ≤ 0.05), 21 devices including DGX:** the larger PSU carries 0.51–0.59 (median 0.54) with std 0.005 over time. The 5 min correlation between PSUs has median −0.10 and ranges −0.99..+1.00. Switches such as inband09/10 (r −0.99) move load between PSUs at a flat total.
- **DGX:** each PSU carries 1/n of the device (0.33 or 0.165–0.178), except dgx001 (0.30) and dgx002 (0.275) on one PSU. PSUs correlate at r 0.98–1.00.
- **Duplicate stream:** 3-PDU-DX-Array1-Rack02 and 4-PDU-SX-Array1-Rack02 have 96.7–100 % equal samples (other pairs ≤ 0.6 %). PDU 4 is excluded from the PSU statistics.

### 2.3 Outlets vs line meter (live 9.6 days, 15 min means)
- **Coverage:** outlet sum / P. attiva = 0.74 (p5–p95 0.70–0.78), or 0.69 without PDU 4.
- **Remainder:** 14.4 kW, std 1.9 (17.1 kW without PDU 4).
- **Correlation:** r 0.82; differences r 0.60.
- **Lag:** best lag 3 min, but r is only 0.10 because the meter refreshes about every 4 min.

### 2.4 Phase balance and meter identities
- **Current imbalance:** p50 1.8 %, p95 2.6 %, max 3.9 %. Phase shares 0.334 / 0.338 / 0.328.
- **Voltage L-N:** 237.1 / 237.0 / 237.4 V. Spread p50 0.9 V, p95 1.7 V; unbalance p50 0.23 %, p95 0.41 %.
- **cos φ:** −0.987 (p5 −0.992, p95 −0.984), negative together with negative Q, i.e. capacitive. It is flat over 45–65 kW.
- **Identities:** C. trifase = √3 × mean phase current. T. stellata and T. concatenata are the mean L-N and L-L voltages. P = √3·V_LL·I·|cos φ| within ±1 %.
- **Totaliser:** −0.12 % vs integrated P over the live period.

## 3. Kasetsart (clean rows 97.3–97.7 %; "on" = P > 1 kW)
| meter | P kW p50 (p5–p95) | I imbalance p50 (p95) | shares L1/L2/L3 | abs PF p50 | V THD | I THD L1/L2/L3 | I_N p50 A | I_N/vector sum |
|---|---|---|---|---|---|---|---|---|
| ADB1_CRAC3 | 4.8 (0.2–28.3), off 50 % | 9.1 % (13.5) | .365/.319/.315 | 0.97 | 0.15 | 0.88/0.96/1.04 | 7.6 | 1.36 |
| ADB1_CRAC4 | 19.6 (0.1–29.8), off 48 % | 9.7 % (12.2) | .366/.318/.316 | 0.93 | 0.15 | 0.95/1.06/1.13 | 8.0 | 1.57 |
| UDB1_ULC_5 | 7.16 (7.08–7.32) | 59.7 % (61.8) | .533/.223/.245 | 0.93, sign negative | 0.08 | 1.15/2.44/2.40 | 11.7 | 1.17 |
| UDB2_ULC_6 | 7.16 (7.04–7.28) | 46.8 % (48.9) | .490/.237/.273 | 0.93, sign negative | 0.08 | 1.22/2.42/2.33 | 8.9 | 1.13 |

- **Vector sum:** the fundamental neutral current, √(I1²+I2²+I3²−I1I2−I2I3−I3I1). Measured neutral correlates with it at r 0.92–0.94.
- **Voltage unbalance:** 0.07–0.09 % on the ULCs and 0.39–0.46 % on the CRAC panels.
- **Energy vs integrated P:** −0.24..−0.51 %.
- **Frequency:** 49.89–50.08 Hz (p1–p99).
- **Units:** the THD unit is undocumented (probably %).

## 4. CINECA logics per-breaker
Each facility total matched a breaker group (5 min means, ratio of means, r June/January):

| group | total | ratio | r |
|---|---|---|---|
| qe-cdz-f cdz1..cdz6 (Vertiv CRAC names) | Tot_cdz | 0.98 / 0.93 | 0.997 / 0.982 |
| chillers f-a + f-c | Tot_chiller | 1.00 / 1.00 | 0.993 / 0.995 |
| qe-pc-a1/a2 pompe | Tot_qpompe | 0.995 / 0.995 | 0.977 / 0.971 |
| qe-pc-a1 + a2 generale | Tot_ict | 1.09 / 1.06 | 0.960 / 0.993 |
| qe-cdz-1 + qe-cdz-2 (28 breakers) | none | 0.69/0.60 of Tot_ict; 12×/23× Tot_cdz | Tot_ict 0.09/0.04; Tot_cdz 0.54/0.00 |

**qe-cdz-1/2 are cooling-like loads outside Tot_cdz.** Their sum (577 kW in June, 484 kW in January) follows outdoor temperature (r 0.80 in June, +7.6 kW/°C; r 0.33 in January). The daily range is 95 kW in June vs 22 kW in January. This fits cooling equipment outside the Tot_cdz set ("cdz" = condizionamento), not IT racks; the exact equipment is undocumented.

Per class (classes are name-based guesses unless proven above):
- **qe-cdz breakers:** 7.3 / 18.4 / 32.3 kW (p10/p50/p90), max 51 kW, CV 0.28. PF reads exactly 1.00 in > 99.9 % of rows (placeholder). Current imbalance 4.4 % (p95 6.1 %).
- **Vertiv CRAC feeders:** 2–17 kW, PF 0.82–0.98. Currents are integer amps, so their imbalance values are quantised.
- **Chillers:** 24–122 kW, PF 0.79–0.94.
- **Pumps:** 11 kW, PF 0.70, imbalance 2.8 %.
- **Incomers / transformers / UPS:** p50 365 kW, PF 0.985, imbalance 9 %.
- **Room panels:** p50 34 kW, PF 0.97.
- **smartlink single-phase breakers:** p50 0.42 kW, PF 0.47.
- **Spare feeders:** some "scorta" feeders carry load (e.g. scorta-cabina-b-1, about 345 kW).

## 5. LRZ
- **cs1:** = powerA01–03 + B01–03 + C01–03. Residual std 0.56 / 6.7 / 0 W in racks 0 / 1 / 2.
- **cs2:** = A04–05 + B04–05 + C04–05 + pb-powerA/B/C + rcu-power. The residual is under 1e-12 W, so cs1 and cs2 are computed (virtual) points.
- **NNLS check:** weights are about 1 on exactly these channels and about 0 elsewhere (R² > 0.9999).
- **Letters vs numbers:** the same unit number across letters correlates at r 0.992–0.9999; the same letter across numbers only at 0.41–0.82. This suggests letter = phase and number = one of 5 units (an inference). Phase sums are balanced within about 2 %.
- **pb channels:** about 320 W each with std < 1 W, roughly 9× smaller than the phase sums and uncorrelated with them, so they are not phase totals. All are 0 in rack1.
- **Cooling:** the rack total correlates with cool-power at r 0.93–0.95.

## 6. Quirks files
- **ntu-tdc2__rpdu_outlet:** 30 s ± 1 s, no gaps. Resolutions: P 1 W, V 0.1 V (shared per PDU), I 0.01 A, PF 0.01, E 0.1 kWh. 73.7 % of P samples sit in runs of at least 20 equal values. 4 PF values fall outside [0,1].
- **ntu-tdc2__rack_temp_humidity:** T 0.1 °C, RH 1 %. Noise 0.0008 (T) and 0.003 (RH).
- **orfeo__pdu_power:** dt 29.4–30.6 s (p1–p99), two common outages of 2220 s, integer W, PDU 3/4 duplicate stream.
- **orfeo__energy_meter:** frozen for 17.4 days, then a 26.6 MWh totaliser jump. Refresh about every 240 s (p10 120, p90 420), with 30 s rows holding the last value.
- **kasetsart__<dev_name> (4 files):** dt 30–31 s or 45–46 s per meter. 2.3–2.7 % of rows are register-shifted. Energy is split into kWh and Wh registers. Units differ between per-phase columns (VA, var, Cos in %) and three-phase columns (kVA, kvar, PF fraction). Clean-row noise is in `noise_rel_std_clean_rows`.
- **cineca-m100__logics_breaker:** about 61 s, gaps p50 307 s and max 1 day. Each metric has its own timestamps. PF holds the sentinel 21474840 and the value 2.00. The Energia counter drops 101 times.
- **lrz-hpc-oda__power_channels:** 10 s, integers. pb channels are near-constant; cs1/cs2 are derived sums.
- **NTU PDU totals:** their quirks are owned by the load area (`ntu-tdc2__pdu_total_*`).

## 7. Generator guidance
1. **Outlet mix:** about 68 % unused (P = I = PF = 0, V = PDU V, E frozen), 3 % standby (1–9 W), the rest active. Steady hardware has 30 s CV of 1–4 %; compute and GPU nodes 20–40 %.
2. **PSUs:** NTU-like halls share 50/50 with a fixed per-server share drawn from N(0.50, 0.05) and jitter 0.01. ORFEO-like halls mix active-standby (idle PSU 2–4 W), hot-spare with the wake probability curve, and sharing (0.51–0.59, optionally anti-correlated). DGX: 1/n per PSU.
3. **PDU totals:** P_total = ΣP plus about 1 % timing noise; I_total = ΣI; V copied to every outlet; PF_total = P/(V·I).
4. **Voltage:** feed level 229.5–231.3 V, 30 s noise 0.3 V at 0.1 V resolution. Hourly variation is shared within feed A, and the feeds are independent. Sag is negligible.
5. **Outlet PF and current:** take PF from ntu_pf_vs_kw.csv; set I = 1000 P/(V·PF), rounded to 0.01 A.
6. **Energy:** E = cumsum(P·dt) × (1.01..1.02), quantised to 0.1 kWh and never decreasing.
7. **Fault templates seen in real data:** dead energy register; frozen meter with a catch-up jump; duplicated PDU stream; register-shifted rows; PF placeholder 1.00 or sentinel 21474840.
8. **Three-phase:** building line about 2 % imbalance, CRAC panels 9–10 %, single-phase rack load centres 45–60 % with L1 heavy. Neutral current = vector sum × 1.1–1.6.
9. **Unmetered load:** outlets are about 70–74 % of the line; add a steady 14–17 kW remainder.
10. **Rack thermal:** dT of 2.5–5 °C per rack, rack-specific rather than a function of kW. Front top is 1.5 °C above bottom without containment. Inlet temperature can raise rack power (R0504: +25 W/°C above about 30 °C).

## 8. Not measured / caveats
- **Power-to-exhaust lag:** not identifiable at NTU.
- **NTU A/B pairing:** assumed from outlet numbers.
- **ORFEO device types:** taken from names only; the line meter is live for only 9.6 days.
- **Kasetsart units:** THD and kW units are undocumented.
- **CINECA qe-cdz-1/2:** the equipment is unidentified and their PF is a placeholder.
- **LRZ:** units are undocumented, and the phase/unit reading of the channel names is inferred.
