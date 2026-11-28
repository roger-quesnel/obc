"""Fault templates from the CSIRO AHU fault experiments (AHU 9 only).

Office AHUs, not a data centre: used only for fault *shapes* (onset, magnitude
relative to normal noise, recovery). Rows for AHU 10 and AHU 15 exist in
fault-experiments.parquet but our copy has no AHU10/AHU15 telemetry, so only
AHU 9 rows are analysed.

Outputs: synthetic-params/faults/csiro_*.json|csv, charts.json entries, and
quirks/csiro-ahu-faults__AHU9_*.json.
Run: python3 -I csiro_faults.py
Times are the dataset's local clock (CSIRO Newcastle, NSW; the fault log says
"EST" = AEST); the data cover only 09:00-17:00 each day.
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cooling'))
import numpy as np
import pandas as pd

from common import (ACQ, P, aggregate_quirks, chart, quirks_series, register_charts, write_csv, write_params,
                    write_quirks)

AREA = 'faults'
SRC = 'CSIRO AHU fault experiments (AHU9.parquet + fault-experiments.parquet)'
D = os.path.join(ACQ, 'csiro-ahu-faults')

raw = pd.read_parquet(os.path.join(D, 'AHU9.parquet'))
fx = pd.read_parquet(os.path.join(D, 'fault-experiments.parquet'))

# --------------------------------------------------------------------------
# Quirks (raw, before cleaning)
# --------------------------------------------------------------------------
QCLS = {
    'AHU9_temperature': ['AHU9ahuZoneTemp', 'AHU9ahuZoneTemp.1', 'AHU9ahuZoneTemp.2', 'AHU9ahuAvgZoneTemp',
                         'AHU9ahuMaTemp', 'AHU9ahuOaTemp', 'AHU9ahuRaTemp', 'AHU9ahuSaTemp', 'AHU9ahuSaTempSP'],
    'AHU9_valve_damper': ['AHU9ahuCcValve', 'AHU9ahuHcValve', 'AHU9ahuOaDamper', 'AHU9ahuRaDamper'],
    'AHU9_fan_speed': ['AHU9ahuSaFanSpeed'],
    'AHU9_humidity': ['AHU9ahuRaRH', 'AHU9ahuSaRH'],
    'AHU9_pressure': ['AHU9ahuSaPressure'],
}
t_all = raw.index.astype('datetime64[ns]').astype('int64').to_numpy() / 1e9
allzero = (raw == 0).all(axis=1)
QN = ('Data exist only 09:00-17:00 local each day (overnight gaps of ~16 h are by design, counted as gaps); '
      'nominal 30 s, with stretches at 300 s. %d rows are all-zero (logger dropouts written as 0). '
      'AHU9ahuMaTemp is identical to AHU9ahuSaTemp in every row (duplicated column, not a real mixed-air '
      'reading). Zone temps contain 0.0 dropouts.' % int(allzero.sum()))
for cls, cols in QCLS.items():
    per = {c: quirks_series(t_all, raw[c].to_numpy(dtype=float), 30, decimals=4) for c in cols}
    for c in cols:
        per[c]['zero_fraction'] = float((raw[c] == 0).mean())
    write_quirks('csiro-ahu-faults', cls, aggregate_quirks(per, 30, '2013-05-01..2015-05-22 (local)', QN))
print('quirks done')

# --------------------------------------------------------------------------
# Clean: all-zero rows -> NaN; zero temperatures / RH -> NaN
# --------------------------------------------------------------------------
d = raw.copy()
d[allzero] = np.nan
for c in QCLS['AHU9_temperature'] + QCLS['AHU9_humidity']:
    d.loc[d[c] == 0, c] = np.nan
d['SaTempErr'] = d['AHU9ahuSaTemp'] - d['AHU9ahuSaTempSP']

POINTS = {  # point -> unit
    'AHU9ahuSaTemp': 'degC', 'AHU9ahuSaTempSP': 'degC', 'SaTempErr': 'degC', 'AHU9ahuCcValve': 'pct',
    'AHU9ahuHcValve': 'pct', 'AHU9ahuSaFanSpeed': 'pct', 'AHU9ahuMaTemp': 'degC', 'AHU9ahuRaTemp': 'degC',
    'AHU9ahuZoneTemp': 'degC', 'AHU9ahuZoneTemp.1': 'degC', 'AHU9ahuZoneTemp.2': 'degC',
    'AHU9ahuAvgZoneTemp': 'degC', 'AHU9ahuOaDamper': 'pct', 'AHU9ahuRaDamper': 'pct',
    'AHU9ahuSaPressure': 'Pa(assumed)', 'AHU9ahuOaTemp': 'degC'}
PRIMARY = {
    'CHW Valve Proxy Stuck Open': ['AHU9ahuCcValve', 'AHU9ahuSaTemp'],
    'HW Valve Proxy Stuck Open': ['AHU9ahuHcValve', 'AHU9ahuSaTemp'],
    'HW Valve Stuck Open': ['AHU9ahuHcValve', 'AHU9ahuSaTemp'],
    'OA Damper Stuck Open': ['AHU9ahuOaDamper', 'AHU9ahuSaTemp'],
    'RA Damper Stuck Open': ['AHU9ahuRaDamper', 'AHU9ahuSaTemp'],
    'SA Fan Belt Slip': ['AHU9ahuSaFanSpeed', 'AHU9ahuSaPressure'],
    'Zone Average Temp Drift': ['AHU9ahuAvgZoneTemp', 'AHU9ahuCcValve'],
    'Zone Temp Drift': ['AHU9ahuZoneTemp', 'AHU9ahuZoneTemp.1'],
    'SA Duct Leakage': ['AHU9ahuSaPressure', 'AHU9ahuSaFanSpeed'],
}


def dur_min(s):
    try:
        h, m, *rest = str(s).split(':')
        sec = int(rest[0]) if rest else 0
        return int(h) * 60 + int(m) + sec / 60
    except Exception:
        return np.nan


f9 = fx[fx['AHU'] == 9].copy().reset_index(drop=True)
# 3 AHU9 rows have no Fault Type (2 x "HW Valve Prx 30%", 1 x "Undocumented 100% CHW Valve all day?"):
# keep them, labelled as untyped, outside the per-type templates.
f9['Fault Type'] = f9['Fault Type'].fillna('(untyped) ' + f9['Fault Name'].astype(str))
f9['dur_min_logged'] = f9['Duration (h:mm)'].map(dur_min)
f9['dur_min'] = (f9['End Datetime'] - f9['Start Datetime']).dt.total_seconds() / 60
f9 = f9.sort_values('Start Datetime').reset_index(drop=True)
f9['prev_end'] = f9['End Datetime'].cummax().shift()  # latest end of any earlier-starting fault
_st, _en = f9['Start Datetime'].to_numpy(), f9['End Datetime'].to_numpy()
f9['overlaps_other_fault'] = [bool(((_st < e) & (_en > s_) ).sum() > 1) for s_, e in zip(_st, _en)]
f9['gap_from_prev_min'] = (f9['Start Datetime'] - f9['prev_end']).dt.total_seconds() / 60
in_range = (f9['Start Datetime'] >= d.index.min()) & (f9['End Datetime'] <= d.index.max())
f9['in_data_range'] = in_range

# per-type catalogue
cat = {}
for ft, g in f9.groupby('Fault Type'):
    dm = g['dur_min']
    cat[ft] = {'count_logged': int(len(g)), 'count_in_data_range': int(g['in_data_range'].sum()),
               'duration_min': {'min': float(dm.min()), 'p25': float(dm.quantile(.25)), 'p50': float(dm.median()),
                                'p75': float(dm.quantile(.75)), 'max': float(dm.max())},
               'magnitudes': {str(k): int(v) for k, v in g['Magnitude'].value_counts(dropna=False).sort_index().items()},
               'magnitude_meaning': ('degC offset/override of the zone sensor' if 'Temp' in ft else
                                     '% belt slip (fan speed offset)' if 'Belt' in ft else
                                     '% leak opening (randomised 1-min steps)' if 'Leak' in ft else
                                     '% position the actuator/proxy is stuck at'),
               'example_names': sorted(g['Fault Name'].dropna().unique().tolist())[:6],
               'first_start': str(g['Start Datetime'].min()), 'last_start': str(g['Start Datetime'].max())}
other_ahu = fx[fx['AHU'] != 9].groupby(['AHU', 'Fault Type']).size()
params = [P('csiro_fault_catalogue_ahu9', cat, 'count / min / magnitude units', SRC,
            ['fault-experiments: AHU, Fault Type, Fault Name, Magnitude, Start/End Datetime'],
            f"{f9['Start Datetime'].min()}..{f9['End Datetime'].max()}", int(len(f9)),
            'Rows with AHU == 9; duration = End - Start (the logged h:mm duration agrees to < 1 min).',
            'fault-experiments.parquet also lists %d AHU10 and %d AHU15 rows, but no AHU10/AHU15 telemetry exists in '
            'our copy, so they are not analysed. 22 AHU9 rows (April 2013) precede the telemetry start '
            '(2013-05-01).' % (int((fx['AHU'] == 10).sum()), int((fx['AHU'] == 15).sum())))]

# --------------------------------------------------------------------------
# Event responses
# --------------------------------------------------------------------------
PRE, POST = 60, 120
cols = list(POINTS)
rows = []
traces = {}
for i, ev in f9[f9['in_data_range']].iterrows():
    st, en = ev['Start Datetime'], ev['End Datetime']
    seg = d.loc[st - pd.Timedelta(minutes=PRE): en + pd.Timedelta(minutes=POST), cols]
    if seg.empty:
        continue
    m1 = seg.resample('1min').mean()
    rel = (m1.index - st).total_seconds() / 60
    # pre-window: the 60 min before the start, truncated to begin 10 min after the end of a
    # preceding AHU9 fault (back-to-back experiments are common)
    pre_lo = -PRE
    if pd.notna(ev['gap_from_prev_min']) and ev['gap_from_prev_min'] - 10 < PRE:
        pre_lo = -(ev['gap_from_prev_min'] - 10)
    pre = m1[(rel >= pre_lo) & (rel < 0)]
    dur = m1[(rel >= 0) & (rel <= ev['dur_min'])]
    post = m1[rel > ev['dur_min']]
    pre_cov = float(pre['AHU9ahuSaTemp'].notna().mean()) if len(pre) else 0.0
    pre_len = float(-pre_lo)
    contaminated = bool(ev['gap_from_prev_min'] < PRE) if pd.notna(ev['gap_from_prev_min']) else False
    rec = {'event_id': int(i), 'fault_type': ev['Fault Type'], 'fault_name': ev['Fault Name'],
           'magnitude': ev['Magnitude'], 'start': str(st), 'end': str(en), 'dur_min': ev['dur_min'],
           'pre_window_min': pre_len, 'pre_coverage': pre_cov,
           'previous_fault_within_60min': contaminated, 'overlaps_other_fault': bool(ev['overlaps_other_fault']),
           'usable': bool(pre_len >= 10 and pre_cov >= 0.5 and dur['AHU9ahuSaTemp'].notna().sum() >= 1
                          and not ev['overlaps_other_fault'])}
    sm = m1.rolling(3, center=True, min_periods=1).median()
    for c in cols:
        pm, ps = pre[c].mean(), pre[c].std()
        dm = dur[c].mean()
        late = dur[c].iloc[len(dur) // 2:].mean() if len(dur) >= 2 else dm
        shift = dm - pm
        rec[f'{c}__pre_mean'] = pm
        rec[f'{c}__pre_std'] = ps
        rec[f'{c}__shift'] = shift
        rec[f'{c}__late_shift'] = late - pm
        floor = 0.05 if POINTS[c] == 'degC' else 0.5
        z = shift / max(ps if pd.notna(ps) else 0, floor)
        rec[f'{c}__shift_z'] = z
        onset = rec_t = np.nan
        if pd.notna(shift) and abs(z) >= 2:
            sgn = np.sign(shift)
            x = (sm[c] - pm) * sgn
            after = x[(rel >= 0) & (rel <= ev['dur_min'])]
            hit = after[after >= 0.63 * abs(shift)]
            if len(hit):
                onset = (hit.index[0] - st).total_seconds() / 60
            xp = x[rel > ev['dur_min']]
            back = xp[xp <= 0.37 * abs(shift)]
            if len(back):
                rec_t = (back.index[0] - en).total_seconds() / 60
        rec[f'{c}__onset63_min'] = onset
        rec[f'{c}__recovery63_min'] = rec_t
    rows.append(rec)
    if rec['usable']:
        tr = pd.DataFrame(index=np.arange(-PRE, POST + 1))
        mm = m1.copy()
        mm.index = np.round(rel).astype(int)
        mm = mm[~mm.index.duplicated()]
        for c in cols:
            tr[c] = mm[c].reindex(tr.index) - rec[f'{c}__pre_mean']
        tr['in_fault'] = (tr.index >= 0) & (tr.index <= ev['dur_min'])
        traces.setdefault(ev['Fault Type'], []).append(tr)

E = pd.DataFrame(rows)
write_csv(AREA, 'csiro_fault_events.csv', E)

# per-type response summary (usable events)
summ = {}
srows = []
for ft, g in E.groupby('fault_type'):
    u = g[g['usable']]
    s = {'events_in_range': int(len(g)), 'events_usable': int(len(u)), 'points': {}}
    for c in cols:
        sh = u[f'{c}__shift'].dropna()
        if sh.empty:
            continue
        s['points'][c] = {
            'unit': POINTS[c], 'shift_median': float(sh.median()), 'shift_p25': float(sh.quantile(.25)),
            'shift_p75': float(sh.quantile(.75)), 'late_shift_median': float(u[f'{c}__late_shift'].median()),
            'shift_z_median': float(u[f'{c}__shift_z'].median()),
            'frac_events_abs_z_ge_2': float((u[f'{c}__shift_z'].abs() >= 2).mean()),
            'onset63_min_median': float(u[f'{c}__onset63_min'].median()) if u[f'{c}__onset63_min'].notna().any() else None,
            'recovery63_min_median': float(u[f'{c}__recovery63_min'].median()) if u[f'{c}__recovery63_min'].notna().any() else None,
            'n_onset': int(u[f'{c}__onset63_min'].notna().sum()), 'n_recovery': int(u[f'{c}__recovery63_min'].notna().sum())}
        srows.append((ft, c, POINTS[c], len(sh), sh.median(), sh.quantile(.25), sh.quantile(.75),
                      u[f'{c}__late_shift'].median(), u[f'{c}__shift_z'].median(),
                      (u[f'{c}__shift_z'].abs() >= 2).mean(), u[f'{c}__onset63_min'].median(),
                      u[f'{c}__recovery63_min'].median()))
    s['primary_points'] = PRIMARY.get(ft)
    summ[ft] = s
S = pd.DataFrame(srows, columns=['fault_type', 'point', 'unit', 'n_events', 'shift_median', 'shift_p25',
                                 'shift_p75', 'late_shift_median', 'shift_z_median', 'frac_abs_z_ge_2',
                                 'onset63_min_median', 'recovery63_min_median'])
write_csv(AREA, 'csiro_fault_response_summary.csv', S)
params.append(P('csiro_fault_response_by_type', summ, 'native units (see unit per point); minutes', SRC, cols,
                '2013-05-01..2013-11-15 (fault days)', int(E['usable'].sum()),
                'Per event: 1-min means; pre = 60 min before start; shift = mean(during fault) - mean(pre); '
                'late_shift uses the second half of the fault; z = shift / max(pre std, floor) with floor 0.05 degC '
                'or 0.5 %; onset63 = first minute (3-min rolling median) at which the deviation reaches 63 % of the '
                'shift, only when |z| >= 2; recovery63 = minutes after the fault end until the deviation falls back '
                'below 37 % of the shift (NaN if not within 120 min or no data). When another AHU9 fault ended less '
                'than 70 min before the start, the pre-window is shortened to start 10 min after that fault ended. '
                'Usable = pre-window >= 10 min long and >= 50 % covered, data during the fault, and no other AHU9 '
                'fault overlapping the fault window (combined-fault tests excluded). '
                'SaTempErr = SaTemp - SaTempSP.',
                'AHU9ahuMaTemp duplicates AHU9ahuSaTemp in this copy, so its response equals SaTemp. '
                'Back-to-back experiments are common; events with a shortened pre-window carry the previous '
                'fault\'s recovery tail into the baseline (flag previous_fault_within_60min in csiro_fault_events.csv).'))

# null distribution: same statistic on 60-min pseudo-faults on days without any AHU9 fault experiment
fault_days = set(pd.to_datetime(f9['Start Datetime']).dt.date) | set(pd.to_datetime(f9['End Datetime']).dt.date)
m1all = d[cols].resample('1min').mean()
null_rows = []
for day in sorted(set(m1all.index.date)):
    if day in fault_days:
        continue
    for hh in (10, 11, 12, 13, 14, 15):
        st = pd.Timestamp(day) + pd.Timedelta(hours=hh)
        pre = m1all.loc[st - pd.Timedelta(minutes=60): st - pd.Timedelta(minutes=1)]
        dur = m1all.loc[st: st + pd.Timedelta(minutes=60)]
        if pre['AHU9ahuSaTemp'].notna().mean() < 0.5 or dur['AHU9ahuSaTemp'].notna().mean() < 0.5:
            continue
        null_rows.append({c: dur[c].mean() - pre[c].mean() for c in cols} | {'start': st})
NU = pd.DataFrame(null_rows)
nullp = {c: {'p5': float(NU[c].quantile(.05)), 'p50': float(NU[c].median()), 'p95': float(NU[c].quantile(.95)),
             'unit': POINTS[c]} for c in cols}
params.append(P('csiro_null_shift_no_fault', nullp, 'native units', SRC, cols,
                'non-fault days in 2013-05-01..2015-05-22', int(len(NU)),
                'Same shift statistic (mean of 60 min minus mean of the preceding 60 min, 1-min means) for '
                'pseudo-faults starting at 10:00..15:00 on days with no AHU9 fault experiment.',
                'Use as the significance band: a fault shift inside [p5, p95] is indistinguishable from the normal '
                'intra-day drift (zone and return temperatures rise ~0.2-0.5 degC/h in the morning).'))

# averaged traces
charts = []
for ft, trs in traces.items():
    slug = re.sub(r'[^a-z0-9]+', '_', ft.lower()).strip('_')
    stack = pd.concat(trs, keys=range(len(trs)))
    g = stack.groupby(level=1)
    out = pd.DataFrame({'t_from_fault_start_min': np.arange(-PRE, POST + 1)})
    out['n_events'] = g['AHU9ahuSaTemp'].count().reindex(out['t_from_fault_start_min']).to_numpy()
    out['frac_events_still_in_fault'] = g['in_fault'].mean().reindex(out['t_from_fault_start_min']).to_numpy()
    for c in cols:
        out[f'{c}_delta_{POINTS[c].split("(")[0]}'] = g[c].mean().reindex(out['t_from_fault_start_min']).to_numpy()
    for c in PRIMARY.get(ft, [])[:1]:
        out[f'{c}_delta_p25'] = g[c].quantile(.25).reindex(out['t_from_fault_start_min']).to_numpy()
        out[f'{c}_delta_p75'] = g[c].quantile(.75).reindex(out['t_from_fault_start_min']).to_numpy()
    fn = f'csiro_fault_trace_{slug}.csv'
    write_csv(AREA, fn, out)
    ys = [f'{c}_delta_{POINTS[c].split("(")[0]}' for c in PRIMARY.get(ft, [])] + \
         [f'{c}_delta_{POINTS[c]}' for c in ['SaTempErr', 'AHU9ahuCcValve', 'AHU9ahuAvgZoneTemp'] if c not in PRIMARY.get(ft, [])]
    charts.append(chart(fn, f'CSIRO AHU9 "{ft}": mean change vs 1 h pre-fault, aligned on fault start',
                        't_from_fault_start_min', list(dict.fromkeys(ys)), 'line',
                        f'{len(trs)} usable events; 1-min means; delta = value - pre-fault mean; '
                        'frac_events_still_in_fault shows when faults end (most last 60 min)'))
register_charts(AREA, charts)

# shift-per-magnitude for primary point
spm = {}
for ft, g in E[E['usable']].groupby('fault_type'):
    c = PRIMARY.get(ft, [None, None])[1]
    if c is None:
        continue
    gg = g[g['magnitude'].notna() & (g['magnitude'] != 0)]
    if len(gg) >= 3:
        x, y = gg['magnitude'].to_numpy(float), gg[f'{c}__shift'].to_numpy(float)
        ok = np.isfinite(y)
        if ok.sum() >= 3 and np.ptp(x[ok]) > 0:
            b = np.polyfit(x[ok], y[ok], 1)
            spm[ft] = {'point': c, 'slope_per_magnitude_unit': float(b[0]), 'intercept': float(b[1]),
                       'r': float(np.corrcoef(x[ok], y[ok])[0, 1]), 'n': int(ok.sum())}
params.append(P('csiro_secondary_response_vs_magnitude', spm, 'native unit per magnitude unit', SRC,
                [v['point'] for v in spm.values()], 'fault days 2013', int(sum(v['n'] for v in spm.values())),
                'OLS of the mean shift of the second primary point on the logged Magnitude across usable events.',
                'Weak relations (|r| < 0.5) mean the response depends more on weather/operating state than on the '
                'fault size; the generator should scale by magnitude only where r is high.'))

# --------------------------------------------------------------------------
# Mapping to data-centre faults
# --------------------------------------------------------------------------
MAP = [
    {'csiro_fault_type': 'CHW Valve Proxy Stuck Open', 'dc_fault': 'CRAH chilled-water / free-cooling valve stuck open (or stuck at a fixed %)',
     'template_points': 'AHU9ahuCcValve (forced) -> AHU9ahuSaTemp, SaTempErr, zone temps',
     'dc_baseline_signals': 'CINECA vertiv Free_Cooling_Valve_Open_Position + Supply_Air_Temperature (cdz1-4); CINECA schneider Pos_valvola1 / Posizione_ty141 + Temp_mandata (RDHx 3-way valve); LRZ cool-valve + cool-secInletTemp',
     'how_to_plant': 'Freeze the valve point at the magnitude; propagate the supply-air (or supply-water) temperature shift with the onset/recovery times measured here; controller output upstream keeps trying (integrator wind-up).'},
    {'csiro_fault_type': 'HW Valve Proxy Stuck Open / HW Valve Stuck Open', 'dc_fault': 'CRAC reheat / hot-gas bypass valve stuck open; unwanted heating in the supply air',
     'template_points': 'AHU9ahuHcValve -> AHU9ahuSaTemp (warmer), AHU9ahuCcValve (fights it)',
     'dc_baseline_signals': 'CINECA vertiv Hot_Water___Hot_Gas_Valve_Open_Position and Reheat_Utilization (constant 0 in normal operation), Supply_Air_Temperature, Compressor_Utilization; NTU PCU-4/5 CP1 power (compressor works harder)',
     'how_to_plant': 'Step the reheat valve to the magnitude, add the measured SaTemp rise and the compensating cooling-valve/compressor increase.'},
    {'csiro_fault_type': 'OA Damper Stuck Open', 'dc_fault': 'Economiser (free-cooling) damper or 3-way valve stuck open: supply too cold in winter / too warm in summer',
     'template_points': 'AHU9ahuOaDamper -> AHU9ahuMaTemp(=SaTemp here), AHU9ahuCcValve',
     'dc_baseline_signals': 'CINECA vertiv Free_Cooling_Valve_Open_Position + Free_Cooling_Status vs weather_pub temp; Ext_Air_Sensor_C_Temperature (outdoor probe)',
     'how_to_plant': 'Force the economiser position; shift supply temperature towards outdoor temperature in proportion to the opening.'},
    {'csiro_fault_type': 'RA Damper Stuck Open', 'dc_fault': 'Return/mixing damper stuck, or hot-aisle containment breach (hot air recirculates to the cold aisle)',
     'template_points': 'AHU9ahuRaDamper -> AHU9ahuSaTemp, AHU9ahuRaTemp, zone temps',
     'dc_baseline_signals': 'NTU rack inlet THFT/THFM/THFB and RATH1/2, SATH1/2 (containment flag in test-plan Longterm test); CINECA Return_Air_Temperature',
     'how_to_plant': 'Raise rack-inlet temperatures of the affected racks with the zone-temp onset/recovery shape; return-air temp falls slightly.'},
    {'csiro_fault_type': 'SA Fan Belt Slip', 'dc_fault': 'CRAC/CRAH fan degradation (belt slip, failing EC fan, clogged filter): airflow below command',
     'template_points': 'AHU9ahuSaFanSpeed (offset) -> AHU9ahuSaPressure, AHU9ahuSaTemp, zone temps',
     'dc_baseline_signals': 'CINECA vertiv Fan_Speed + Filter_Pressure_Drop; NTU PCU-x-P-EF power (cubic in speed) and SAAV1/2 supply air velocity',
     'how_to_plant': 'Keep Fan_Speed command unchanged, reduce airflow-related points (EF power, velocity, static pressure) by the slip; raise rack inlet temperatures slowly.'},
    {'csiro_fault_type': 'Zone Temp Drift / Zone Average Temp Drift', 'dc_fault': 'Rack-inlet or CRAC return-air sensor offset / drift (sensor fault, not a thermal fault)',
     'template_points': 'AHU9ahuZoneTemp* (offset) -> AHU9ahuCcValve, AHU9ahuSaTemp (controller reacts to a false reading)',
     'dc_baseline_signals': 'NTU THF* rack inlet sensors, SAT1 vs SATH1/2 (redundant supply sensors); CINECA Return_Air_Temperature vs Ext_Air_Sensor_A_Temperature; LRZ cool-secInletTemp vs setTemp',
     'how_to_plant': 'Add the offset (step or ramp) to one sensor only; if that sensor is a control input, propagate the controller reaction with the measured onset times; redundant sensors keep the true value.'},
    {'csiro_fault_type': 'SA Duct Leakage', 'dc_fault': 'Raised-floor / plenum leakage or bypass airflow (cable cut-outs, missing tiles)',
     'template_points': 'AHU9ahuSaPressure, AHU9ahuSaFanSpeed (only one randomised test, 1-min steps)',
     'dc_baseline_signals': 'NTU DPS1-3 differential pressures; CINECA Underflow_Static_Pressure is constant 0 (not instrumented)',
     'how_to_plant': 'Drop static/differential pressure, let fan speed rise to compensate; only one event, so treat magnitudes as illustrative.'},
]
mp = pd.DataFrame(MAP)
write_csv(AREA, 'fault_mapping_csiro_to_dc.csv', mp)
params.append(P('fault_template_mapping', MAP, 'n/a', SRC + ' + CINECA / NTU / LRZ point names', [],
                'n/a', len(MAP), 'Engineering mapping of each CSIRO fault type to the closest data-centre fault and '
                'the real DC points that give the normal-operation baseline.',
                'Judgement, not measurement: the measured shapes come from csiro_fault_response_by_type.'))
write_params(AREA, 'csiro_faults.json', params)
print('done', len(E), 'events', int(E['usable'].sum()), 'usable')
