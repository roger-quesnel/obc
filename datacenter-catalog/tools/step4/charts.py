"""Curated step 4 charts (static PNG) from the agents' curve CSVs.

Writes synthetic-params/charts/*.png.  Each chart's data table is the CSV
named in its footer (the table view for readers who need exact values).
Run: python3 -I charts.py   (from this folder)
"""
import os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plotstyle import plt, SERIES, SEQ, INK2, finish  # noqa: E402

SP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'synthetic-params')
OUT = os.path.join(SP, 'charts')
os.makedirs(OUT, exist_ok=True)
rd = lambda p: pd.read_csv(os.path.join(SP, p))


def label_end(ax, x, y, text):
    ax.annotate(text, (x, y), xytext=(4, 0), textcoords='offset points', va='center', fontsize=8, color=INK2)


# 1. Hour-of-week load profiles (3 sources)
d = rd('load/load_how_headline.csv')
pick = [('ORFEO hall total (195 outlets)', 'ORFEO hall, 195 outlets (Mar 2026)'),
        ('Google PowerData2019 pooled (57 domains)', 'Google, 57 power domains (May 2019)'),
        ('CINECA M100 Tot_ict January 2022', 'CINECA IT load (Jan 2022)')]
fig, ax = plt.subplots(figsize=(8, 3.4))
for i, (src, lab) in enumerate(pick):
    s = d[d.source == src].sort_values('hour_of_week')
    ax.plot(s.hour_of_week, s.mean_norm, color=SERIES[i], label=lab)
ax.set_xticks(range(0, 169, 24)); ax.set_xticklabels(['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun', ''])
ax.set_xlim(0, 168); ax.set_ylabel('load / period mean')
ax.set_title('Weekly load shape is weak: ±2–11 % around the mean')
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.12), ncol=3)
finish(fig, f'{OUT}/01_hour_of_week_profiles.png', 'Data: synthetic-params/load/load_how_headline.csv (all 8 sources). Local time.')

# 2. Tail of 10-min load steps (4 sources)
d = rd('load/load_step_ccdf_10min_headline.csv')
pick = [('ORFEO hall total (195 outlets)', 'ORFEO hall'), ('CINECA M100 Tot_ict January 2022', 'CINECA IT (Jan)'),
        ('LRZ CooLMUC-3 3 racks', 'LRZ 3 racks'), ('Frontier compute 2023', 'Frontier compute')]
fig, ax = plt.subplots(figsize=(8, 3.6))
for i, (src, lab) in enumerate(pick):
    s = d[(d.source == src) & (d.fraction_exceeding > 0)].sort_values('abs_dP_over_P_threshold')
    ax.plot(s.abs_dP_over_P_threshold * 100, s.fraction_exceeding, color=SERIES[i], label=lab)
ax.set_xscale('log'); ax.set_yscale('log')
ax.set_xlabel('10-min load step |ΔP/P| (%)'); ax.set_ylabel('share of steps exceeding')
ax.set_title('Large load steps are rare in halls, frequent on a big HPC system')
ax.legend(loc='lower left')
finish(fig, f'{OUT}/02_load_step_tail.png', 'Data: synthetic-params/load/load_step_ccdf_10min_headline.csv (7 sources).')

# 3. Outlet power factor vs load (NTU)
d = rd('electrical/ntu_pf_vs_kw.csv')
s = d[(d.level == 'outlet') & (d.n >= 100)].sort_values('kW_median')
fig, ax = plt.subplots(figsize=(6.5, 3.4))
ax.fill_between(s.kW_median * 1000, s.PF_p10, s.PF_p90, color=SERIES[0], alpha=0.10, linewidth=0)
ax.plot(s.kW_median * 1000, s.PF_p50, color=SERIES[0], marker='o', markersize=4)
ax.set_xscale('log'); ax.set_ylim(0, 1.02)
ax.set_xlabel('outlet power (W, log scale)'); ax.set_ylabel('power factor')
ax.set_title('Outlet power factor: ~0.5 at 15 W, 0.97 above 120 W')
finish(fig, f'{OUT}/03_outlet_pf_vs_load.png', 'NTU TDC2.0 rPDU outlets, 30 s, 28 days. Band = p10–p90. Data: synthetic-params/electrical/ntu_pf_vs_kw.csv')

# 4. Hot-spare PSU wake probability (ORFEO)
d = rd('electrical/orfeo_psu_wake_vs_load.csv').sort_values('device_W_median')
fig, ax = plt.subplots(figsize=(6.5, 3.2))
ax.step(d.device_W_median, d.p_minor_awake, where='mid', color=SERIES[0])
ax.set_ylim(-0.02, 1.02); ax.set_xlabel('device power (W)'); ax.set_ylabel('P(idle PSU awake)')
ax.set_title('Hot-spare PSUs wake near 840 W and then share 50/50')
finish(fig, f'{OUT}/04_psu_hot_spare_wake.png', 'ORFEO, 16 hot-spare devices (genoa, fat002, thin002, ceph11/12). Data: synthetic-params/electrical/orfeo_psu_wake_vs_load.csv')

# 5. CRAC supply-air step response (NTU)
d = rd('cooling/ntu_step_response_traces.csv')
d = d[d.test.isin(['Temperature-Control-Test', 'Airflow-Control-Test', 'Longterm Reliability Test'])]
g = d.groupby('t_min')['SATH1_normalised'].quantile([0.25, 0.5, 0.75]).unstack()
g = g[(g.index >= -30) & (g.index <= 150)]
fig, ax = plt.subplots(figsize=(7, 3.4))
ax.fill_between(g.index, g[0.25], g[0.75], color=SERIES[0], alpha=0.10, linewidth=0)
ax.plot(g.index, g[0.5], color=SERIES[0])
ax.axvline(0, color='#c2c2c2', linewidth=1)
ax.axhline(1, color='#c2c2c2', linewidth=1)
ax.set_xlabel('minutes from setpoint change'); ax.set_ylabel('response / setpoint step')
ax.set_title('DX CRAC supply air: ~3 min dead time, τ ≈ 7 min, ~14 % overshoot')
finish(fig, f'{OUT}/05_crac_step_response.png', 'NTU PCU-4/5, SATH1, median and IQR across setpoint steps. Data: synthetic-params/cooling/ntu_step_response_traces.csv')

# 6. PUE vs outdoor temperature (CINECA)
d = rd('load/cineca_overhead_vs_outdoor_temp.csv')
d = d[d.Pue_count >= 10]
fig, ax = plt.subplots(figsize=(6.5, 3.2))
ax.plot(d.temp_bin_C, d.Pue_mean, color=SERIES[0], marker='o', markersize=4)
ax.set_xlabel('outdoor temperature (°C, 2 °C bins)'); ax.set_ylabel('PUE (hourly mean)')
ax.set_title('Chilled-water hall: PUE ≈ 1.17 + 0.012 × outdoor °C')
finish(fig, f'{OUT}/06_pue_vs_outdoor.png', 'CINECA Marconi100, June 2021 + January 2022, hourly. Data: synthetic-params/load/cineca_overhead_vs_outdoor_temp.csv')

# 7. CRAC compressor run durations (CINECA)
d = rd('cooling/cineca_vertiv_compressor_onoff_duration_hist.csv')
fig, ax = plt.subplots(figsize=(7, 3.2))
for i, st in enumerate(['on', 'off']):
    s = d[d.state == st].groupby('dur_bin_lo_min')['count'].sum()
    s = s / s.sum()
    ax.step(s.index, s.values, where='post', color=SERIES[i], label=f'compressor {st}')
ax.set_xscale('symlog', linthresh=1); ax.set_xlabel('run duration (min, bin start)'); ax.set_ylabel('share of runs')
ax.set_title('CRAC compressors: minimum on-time ≈ 2.7 min, no minimum off-time')
ax.legend()
finish(fig, f'{OUT}/07_compressor_run_durations.png', 'CINECA Vertiv cdz1–6 pooled, June 2021 + January 2022. Data: synthetic-params/cooling/cineca_vertiv_compressor_onoff_duration_hist.csv')

# 8. Fault template: hot-water valve proxy stuck open (CSIRO)
d = rd('faults/csiro_fault_trace_hw_valve_proxy_stuck_open.csv')
fig, ax = plt.subplots(figsize=(7, 3.4))
ax.axvspan(0, 60, color='#efefef', linewidth=0)
ax.plot(d.t_from_fault_start_min, d.AHU9ahuSaTemp_delta_degC, color=SERIES[0], label='supply air temp')
ax.plot(d.t_from_fault_start_min, d.AHU9ahuAvgZoneTemp_delta_degC, color=SERIES[1], label='average zone temp')
ax.axhline(0, color='#c2c2c2', linewidth=1)
ax.set_xlabel('minutes from fault start (grey: median 60-min fault)'); ax.set_ylabel('change vs hour before (°C)')
ax.set_title('Fault template: stuck valve lifts supply air +2–3 °C, then it undershoots')
ax.legend(loc='upper left')
finish(fig, f'{OUT}/08_fault_template_valve_stuck.png', 'CSIRO AHU9 "HW Valve Proxy Stuck Open", mean of usable events. Data: faults/csiro_fault_trace_hw_valve_proxy_stuck_open.csv')

# 9. Seasonal coolant temperatures (Frontier)
d = rd('load/frontier_monthly.csv')
fig, ax = plt.subplots(figsize=(7, 3.2))
ax.plot(d.month, d['Overall Coolant Supply Temp (degC)'], color=SERIES[0], marker='o', markersize=4, label='supply')
ax.plot(d.month, d['Overall-average Coolant Return Temp (degC)'], color=SERIES[1], marker='o', markersize=4, label='return (avg)')
ax.set_xticks(range(1, 13)); ax.set_xticklabels(list('JFMAMJJASOND'))
ax.set_ylabel('°C (monthly mean)')
ax.set_title('Warm-water loop: supply swings 12 K over the year, return less')
ax.legend(loc='upper left')
finish(fig, f'{OUT}/09_seasonal_coolant_temps.png', 'ORNL Frontier 2023, 10-min data; May–June ~75 % coverage. Data: synthetic-params/load/frontier_monthly.csv')

print(sorted(os.listdir(OUT)))
