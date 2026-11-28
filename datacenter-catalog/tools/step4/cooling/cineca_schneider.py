"""CINECA M100 Schneider PLC, RDHx liquid-cooling loop (panels Q101 / Q102).

Control error of supply water temperature (valve loop) and of water delta-T
(pump loop), valve dynamics, flow vs heat load, pump rotation, alarm events.
Also writes quirks for schneider_pub and the natural-anomaly events for the
faults area.

Scaling per docs/schneider.md: Temp_*, Set_temperatura, Delta_temp x10 (degC),
Portata_attiva / *_hmi x10 (m3/h), Portata_1/2 x50 (m3/h), Pos_valvola* x100
(%), Rif_inverter x100 (%), Out_pid_* / Cmd_valvola_* treated as x100 (%) --
inferred, they equal Pos/Rif ranges (0..10000).

Run: python3 -I cineca_schneider.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

from common import (ACQ, P, aggregate_quirks, bool_runs, chart, hist_table, quirks_series, register_charts,
                    write_csv, write_params, write_quirks, xcorr_lag)

AREA = 'cooling'
SRC = 'CINECA M100 ExaData schneider_pub (RDHx PLC) + logics_pub Tot_ict'
BASE = os.path.join(ACQ, 'cineca-m100')
MONTHS = ['21-06', '22-01']
PAN = ['Q101', 'Q102']
PFX = 'PLC_PLC_Q101.'


def fp(m, metric, plugin='schneider_pub'):
    return os.path.join(BASE, m, f'{m}__{plugin}__{metric}.parquet')


def period_of(m):
    return {'21-06': '2021-06-01..2021-06-30 (UTC)', '22-01': '2022-01-01..2022-01-31 (UTC)'}[m]


def metrics(m):
    out = []
    for f in sorted(os.listdir(os.path.join(BASE, m))):
        if '__schneider_pub__' in f:
            out.append(f.split('__schneider_pub__')[1][:-8])
    return out


def wide(m, metric):
    d = pd.read_parquet(fp(m, metric))
    w = d.pivot_table(index='timestamp', columns='panel', values='value', aggfunc='first')
    return w.sort_index().reindex(columns=PAN).astype(float)


params = []
charts = []

# --------------------------------------------------------------------------
# Quirks
# --------------------------------------------------------------------------
CLASS_RULES = [
    ('schneider_water_temperature', r'^(Temp_mandata|Temp_ritorno|T_mandata_hmi|T_ritorno_hmi)$'),
    ('schneider_flow', r'^Portata'),
    ('schneider_valve', r'^(Pos_valvola|Posizione_ty|Cmd_valvola|Out_pid_val|Rif_auto_ty|Set_man_pid_valv)'),
    ('schneider_pump_speed', r'^(Rif_inverter|Out_pid_pompe|Set_man_pid_pompe|Rif_auto_attivo|Rif_auto_p)'),
    ('schneider_pump_status', r'^(In_marcia|P10\d_in_marcia|Stato_p|Start_p|P10\d_fault|Manuale_p)'),
    ('schneider_alarms', r'^(Alm_|Allarme)'),
    ('schneider_counters', r'^(Ore_|Min_lavoro|Min_parz|V_ore|V_min|Diff_minuti|Min_out_pid)'),
]


def classify(name):
    for cls, rx in CLASS_RULES:
        if re.search(rx, name):
            return cls
    return 'schneider_config_constants'


QNOTES = {
    'schneider_water_temperature': ('Scaled integers, 0.1 degC per count (divide by 10). *_hmi copies are identical '
                                    'to Temp_mandata/Temp_ritorno. Q101 and Q102 both report (separate probes, '
                                    'Q102 reads ~0.3-0.5 degC higher). Panel timestamps are not aligned.'),
    'schneider_flow': ('Portata_attiva and *_hmi are x10 m3/h; Portata_1/2 are x50 m3/h (raw ADC-like scale, '
                       'Portata_1/50 == Portata_1_hmi/10 within rounding). Portata_attiva equals Portata_2_hmi.'),
    'schneider_valve': ('Pos_valvola*, Cmd_valvola*, Out_pid_val are x100 %; Posizione_ty14x and Rif_auto_ty14x are '
                        'integer %. Posizione_ty141 occasionally reads 101 %.'),
    'schneider_pump_speed': 'Rif_inverter / Out_pid_pompe x100 %; standby panel holds a constant manual reference.',
    'schneider_pump_status': '0/1 integers; In_marcia_p10x and P10x_in_marcia and Stato_p10x are duplicates.',
    'schneider_alarms': 'Mostly constant 0; rare 0->1 events (see cooling/cineca_schneider.json alarm list).',
    'schneider_counters': ('Running-time counters. Ore_lavoro_p10x are labelled "hours" in the docs but are equal to '
                           'Min_lavoro_p10x and increase by 1 per minute of pump run: they are minutes. '
                           'Diff_minuti_* / V_min_rem_* are minute-of-day style sawtooth counters (wrap at 1440 or 60), '
                           'counted as counter_resets.'),
    'schneider_config_constants': ('PID gains, limits, enables, panel status words; constant within a month except '
                                   'at the Q101->Q102 panel switch-over in Jan 2022.'),
}
per_cls = {c: {} for c in list(QNOTES)}
for m in MONTHS:
    for met in metrics(m):
        name = met.replace(PFX, '')
        cls = classify(name)
        d = pd.read_parquet(fp(m, met))
        for pan, g in d.groupby('panel'):
            t = g['timestamp'].dt.tz_localize(None).astype('datetime64[ns]').astype('int64').to_numpy() / 1e9
            per_cls[cls][f'{m}/{name}/{pan}'] = quirks_series(t, g['value'].to_numpy(dtype=float), 20,
                                                              counter=(cls == 'schneider_counters'), decimals=2)
for cls, per in per_cls.items():
    rec = aggregate_quirks(per, 20, ', '.join(period_of(m) for m in MONTHS), QNOTES[cls],
                           counter=(cls == 'schneider_counters'))
    write_quirks('cineca-m100', cls, rec)
print('schneider quirks done')

# --------------------------------------------------------------------------
# Load the points used for behaviour
# --------------------------------------------------------------------------
USE = {'Temp_mandata': 0.1, 'Temp_ritorno': 0.1, 'Set_temperatura': 0.1, 'Delta_temp': 0.1,
       'Portata_attiva': 0.1, 'Pos_valvola1': 0.01, 'Pos_valvola_2': 0.01, 'Out_pid_val': 0.01,
       'Posizione_ty141': 1.0, 'Rif_inverter': 0.01, 'Out_pid_pompe': 0.01, 'Start_impianto': 1.0,
       'Stato_quadro': 1.0, 'In_marcia_p101': 1, 'In_marcia_p102': 1, 'In_marcia_p103': 1, 'In_marcia_p104': 1,
       'Min_lavoro_p101': 1, 'Min_lavoro_p102': 1, 'Min_lavoro_p103': 1, 'Min_lavoro_p104': 1}
D = {}
for m in MONTHS:
    for k, sc in USE.items():
        D[(m, k)] = wide(m, PFX + k) * sc

ctrl = {}
hist_rows = []
hist_dt_rows = []
valve = {}
flow_rows = []
flowp = {}
pumps = {}
pump_events = []
for m in MONTHS:
    # active panel at each timestamp (Start_impianto == 1)
    st = D[(m, 'Start_impianto')]
    act = {}
    for pan in PAN:
        df = pd.DataFrame({k: D[(m, k)][pan] for k in USE}).dropna(subset=['Temp_mandata'])
        df = df[df['Start_impianto'] == 1]
        act[pan] = df
    A = pd.concat([act[p].assign(panel=p) for p in PAN]).sort_index()
    A = A[~A.index.duplicated(keep='first')]
    ctrl[f'{m}/active_panel_share'] = {p: float(len(act[p]) / max(len(A), 1)) for p in PAN}
    # panel switch-over events
    sw = A['panel'].ne(A['panel'].shift()).to_numpy()
    swt = A.index[sw][1:]
    ctrl[f'{m}/panel_switch_times_utc'] = [str(t) for t in swt]
    for t in swt:
        pump_events.append(('cineca-m100 schneider_pub', 'Start_impianto (active panel)', 'Q101/Q102', str(t), None,
                            'panel switch-over', f'active panel -> {A.loc[t, "panel"]}'))
    e = (A['Temp_mandata'] - A['Set_temperatura'])
    edt = (A['Temp_ritorno'] - A['Temp_mandata']) - A['Delta_temp']
    ctrl[f'{m}/supply_water_error'] = {
        'setpoint_values_degC': sorted(A['Set_temperatura'].round(1).unique().tolist()),
        'pcts_degC': {f'p{q}': float(np.percentile(e, q)) for q in [1, 5, 25, 50, 75, 95, 99]},
        'mean_degC': float(e.mean()), 'std_degC': float(e.std()), 'frac_abs_le_0p2': float((e.abs() <= 0.2).mean()),
        'n': int(e.size)}
    ctrl[f'{m}/deltaT_error'] = {
        'deltaT_setpoint_values_degC': sorted(A['Delta_temp'].round(1).unique().tolist()),
        'pcts_degC': {f'p{q}': float(np.percentile(edt, q)) for q in [1, 5, 25, 50, 75, 95, 99]},
        'mean_degC': float(edt.mean()), 'std_degC': float(edt.std()), 'n': int(edt.size)}
    h = hist_table(e, np.arange(-3, 5.01, 0.1), 'e', 'degC')
    for _, r in h.iterrows():
        if r['count']:
            hist_rows.append((round(r['e_bin_mid_degC'], 2), m, r['fraction'], int(r['count'])))
    h = hist_table(edt, np.arange(-4, 4.01, 0.1), 'e', 'degC')
    for _, r in h.iterrows():
        if r['count']:
            hist_dt_rows.append((round(r['e_bin_mid_degC'], 2), m, r['fraction'], int(r['count'])))

    # valve dynamics on the active panel (regular 20 s grid per panel)
    vv = {}
    for pan in PAN:
        a = act[pan]
        if len(a) < 1000:
            continue
        s = a['Pos_valvola1']
        cmd = a['Out_pid_val']
        dx = s.diff()
        hours = len(s) * 20 / 3600
        r1 = s.resample('1min').mean()
        acf = np.array([1.0] + [float((r1 - r1.mean()).autocorr(L)) for L in range(1, 361)])
        below = np.flatnonzero(acf < 1 / np.e)
        c1 = cmd.resample('1min').mean()
        bl, br, _, _ = xcorr_lag(c1.to_numpy(), r1.to_numpy(), 10, 60)
        e1 = (a['Temp_mandata'] - a['Set_temperatura']).resample('1min').mean()
        bl2, br2, _, _ = xcorr_lag(e1.to_numpy(), c1.to_numpy(), 30, 60)
        vv[pan] = {'pos_pcts_pct': {f'p{q}': float(np.percentile(s.dropna(), q)) for q in [1, 5, 50, 95, 99]},
                   'changes_per_hour': float((dx.fillna(0) != 0).sum() / hours),
                   'abs_change_per_20s_pcts_pct': {f'p{q}': float(np.percentile(dx.dropna().abs(), q)) for q in [50, 90, 99]},
                   'acf_1e_time_min': float(below[0]) if below.size else '>360',
                   'cmd_to_position_lag_min': bl, 'cmd_to_position_r': br,
                   'supply_err_to_cmd_lag_min': bl2, 'supply_err_to_cmd_r': br2,
                   'n': int(len(s))}
    valve[m] = vv

    # flow vs heat load
    q_kw = A['Portata_attiva'] / 3.6 * 4.186 * (A['Temp_ritorno'] - A['Temp_mandata'])  # rho ~1000 kg/m3
    df = pd.DataFrame({'flow': A['Portata_attiva'], 'q': q_kw, 'pump': A['Rif_inverter'],
                       'dT': A['Temp_ritorno'] - A['Temp_mandata'], 'valve': A['Pos_valvola1']})
    ict = pd.read_parquet(fp(m, 'Tot_ict', 'logics_pub')).sort_values('timestamp').set_index('timestamp')['value'].astype(float)
    ict = ict[ict > 0]
    h10 = df.resample('10min').mean()
    h10['ict'] = ict.resample('10min').mean()
    h10 = h10.dropna()
    cf = np.polyfit(h10['ict'], h10['q'], 1)
    cff = np.polyfit(h10['pump'], h10['flow'], 1)
    cfq = np.polyfit(h10['q'], h10['flow'], 1)
    flowp[m] = {'flow_pcts_m3h': {f'p{q}': float(np.percentile(df['flow'].dropna(), q)) for q in [1, 5, 50, 95, 99]},
                'heat_removed_pcts_kW': {f'p{q}': float(np.percentile(df['q'].dropna(), q)) for q in [5, 50, 95]},
                'heat_removed_over_Tot_ict_median': float((h10['q'] / h10['ict']).median()),
                'fit_heat_kW_vs_Tot_ict_kW': {'slope': float(cf[0]), 'intercept': float(cf[1]),
                                              'r': float(h10['q'].corr(h10['ict']))},
                'fit_flow_m3h_vs_pump_ref_pct': {'slope': float(cff[0]), 'intercept': float(cff[1]),
                                                  'r': float(h10['flow'].corr(h10['pump']))},
                'fit_flow_m3h_vs_heat_kW': {'slope': float(cfq[0]), 'intercept': float(cfq[1]),
                                            'r': float(h10['flow'].corr(h10['q']))},
                'corr_dT_vs_flow': float(h10['dT'].corr(h10['flow'])),
                'n_10min': int(len(h10))}
    h10['bin'] = (np.floor(h10['ict'] / 20) * 20 + 10)
    g = h10.groupby('bin').agg(n=('q', 'size'), q=('q', 'mean'), flow=('flow', 'mean'), pump=('pump', 'mean'),
                               dT=('dT', 'mean'), valve=('valve', 'mean'))
    for b, r in g[g['n'] >= 6].iterrows():
        flow_rows.append((b, m, r['n'], r['q'], r['flow'], r['pump'], r['dT'], r['valve']))

    # pumps: which run, switching events, run durations
    pr = A[[f'In_marcia_p10{i}' for i in range(1, 5)]].astype(float)
    nrun = pr.sum(axis=1)
    key = pr.astype(int).astype(str).agg(''.join, axis=1)
    chg = key.ne(key.shift())
    chg.iloc[0] = False
    evt = key[chg]
    t = A.index.tz_localize(None).astype('datetime64[ns]').astype('int64').to_numpy() / 1e9
    seg = {}
    for i in range(1, 5):
        col = f'In_marcia_p10{i}'
        runs = bool_runs(t, pr[col].to_numpy() > 0.5, max_gap_s=120)
        full = runs[~runs['censored'] & runs['state']]
        seg[f'p10{i}'] = {'run_fraction': float(pr[col].mean()),
                          'starts': int(runs['state'].sum() - (1 if runs['state'].iloc[0] else 0)),
                          'run_h_uncensored': [round(x / 3600, 2) for x in full['dur_s']]}
        mins = A[f'Min_lavoro_p10{i}'].dropna()
        seg[f'p10{i}']['counter_minutes_gain_per_run_hour'] = float(
            (mins.iloc[-1] - mins.iloc[0]) / max(pr[col].sum() * 20 / 3600, 1e-9)) if len(mins) > 1 else None
    prev = None
    for ts, k in key.items():
        if prev is not None and k != prev:
            pump_events.append(('cineca-m100 schneider_pub', 'In_marcia_p101..p104', A.loc[ts, 'panel'], str(ts), None,
                                'pump set change', f'running pumps {prev} -> {k} (p101..p104 bits)'))
        prev = k
    pumps[m] = {'n_running_distribution': {str(int(k)): float(v) for k, v in nrun.value_counts(normalize=True).sort_index().items()},
                'set_changes': int(chg.sum()), 'set_change_times_utc': [str(x) for x in evt.index],
                'per_pump': seg}

hd = pd.DataFrame(hist_rows, columns=['supply_water_error_degC', 'month', 'fraction', 'count'])
write_csv(AREA, 'cineca_rdhx_supply_water_error_hist.csv', hd)
charts.append(chart('cineca_rdhx_supply_water_error_hist.csv',
                    'CINECA RDHx loop: supply water temperature error (Temp_mandata - Set_temperatura), active panel',
                    'supply_water_error_degC', ['fraction'], 'hist', '20 s samples, 0.1 degC bins (sensor resolution)',
                    group='month'))
hd = pd.DataFrame(hist_dt_rows, columns=['deltaT_error_degC', 'month', 'fraction', 'count'])
write_csv(AREA, 'cineca_rdhx_deltaT_error_hist.csv', hd)
charts.append(chart('cineca_rdhx_deltaT_error_hist.csv',
                    'CINECA RDHx loop: water delta-T error ((Temp_ritorno - Temp_mandata) - Delta_temp), active panel',
                    'deltaT_error_degC', ['fraction'], 'hist', 'Delta_temp is a constant 6.0 degC target (pump loop)',
                    group='month'))
fl = pd.DataFrame(flow_rows, columns=['Tot_ict_kW', 'month', 'n_10min', 'heat_removed_kW', 'flow_m3h',
                                      'pump_ref_pct', 'water_deltaT_degC', 'valve_pos_pct'])
write_csv(AREA, 'cineca_rdhx_flow_vs_load.csv', fl)
charts.append(chart('cineca_rdhx_flow_vs_load.csv', 'CINECA RDHx: water flow and heat removed vs IT power',
                    'Tot_ict_kW', ['heat_removed_kW', 'flow_m3h'], 'line',
                    'heat = flow/3.6 * 4.186 * (Temp_ritorno - Temp_mandata); 10-min means binned by 20 kW of Tot_ict',
                    group='month'))

params.append(P('cineca_rdhx_control', ctrl, 'degC', SRC,
                ['Temp_mandata', 'Temp_ritorno', 'Set_temperatura', 'Delta_temp', 'Start_impianto'],
                'June 2021; Jan 2022', None,
                'Values scaled x0.1. Active panel = Start_impianto == 1. Supply error = Temp_mandata - Set_temperatura; '
                'delta-T error = (Temp_ritorno - Temp_mandata) - Delta_temp.',
                'Two cascaded loops: 3-way valves (TY141/TY142) hold the supply water at Set_temperatura (18.0 degC in '
                'June 2021, 16.0 degC in Jan 2022) and the inverter-driven pumps hold delta-T at 6.0 degC.'))
params.append(P('cineca_rdhx_valve_dynamics', valve, 'pct, min', SRC,
                ['Pos_valvola1', 'Out_pid_val', 'Temp_mandata', 'Set_temperatura'], 'June 2021; Jan 2022', None,
                'Per active panel. ACF on 1-min means; lags by cross-correlation of 1-min means (positive = second '
                'series lags the first).', 'Pos_valvola1 scaled x0.01 to %.'))
params.append(P('cineca_rdhx_flow_vs_heat', flowp, 'm3/h, kW', SRC,
                ['Portata_attiva', 'Temp_mandata', 'Temp_ritorno', 'Rif_inverter', 'Tot_ict'], 'June 2021; Jan 2022',
                int(sum(v['n_10min'] for v in flowp.values())),
                'heat_removed_kW = Portata_attiva[m3/h]/3.6 * 4.186 * dT (water, rho 1000); fits on 10-min means.',
                'Heat removed by the RDHx loop relative to logics Tot_ict gives the liquid fraction of IT heat.'))
params.append(P('cineca_rdhx_pumps', pumps, 'fraction / count / h', SRC,
                ['In_marcia_p101', 'In_marcia_p102', 'In_marcia_p103', 'In_marcia_p104', 'Min_lavoro_p10x'],
                'June 2021; Jan 2022', None,
                'Active-panel In_marcia flags; a set change = any change of the 4-bit running pattern; run durations '
                'from uncensored runs (gaps > 120 s censor).',
                'Two of four pumps run at a time (duty/standby pairs).'))

# --------------------------------------------------------------------------
# Alarm events (all Alm_*, Allarme_*, P10x_fault) per panel
# --------------------------------------------------------------------------
alarm_rows = []
for m in MONTHS:
    for met in metrics(m):
        name = met.replace(PFX, '')
        if not re.search(r'^(Alm_|Allarme|P10\d_fault)', name):
            continue
        w = wide(m, met)
        for pan in PAN:
            s = w[pan].dropna()
            if s.max() <= 0:
                continue
            t = s.index.tz_localize(None).astype('datetime64[ns]').astype('int64').to_numpy() / 1e9
            runs = bool_runs(t, s.to_numpy() > 0, max_gap_s=120)
            for _, r in runs[runs['state']].iterrows():
                alarm_rows.append((m, name, pan, pd.Timestamp(r['start_s'], unit='s', tz='UTC'),
                                   pd.Timestamp(r['end_s'], unit='s', tz='UTC'), r['dur_s'] / 60, bool(r['censored'])))
al = pd.DataFrame(alarm_rows, columns=['month', 'point', 'panel', 'start_utc', 'end_utc', 'duration_min', 'censored'])
alp = {}
for (pt, pan), g in al.groupby(['point', 'panel']):
    alp[f'{pt}/{pan}'] = {'events': int(len(g)), 'duration_min_pcts': {f'p{q}': float(np.percentile(g['duration_min'], q)) for q in [0, 50, 100]},
                          'months': sorted(g['month'].unique().tolist())}
params.append(P('cineca_rdhx_alarm_events', alp, 'count, min', SRC, sorted(al['point'].unique().tolist()),
                'June 2021; Jan 2022', int(len(al)),
                'Runs of value > 0 in alarm / fault points per panel at 20 s; end = first 0 sample.',
                'Full event list in synthetic-params/faults/dc_anomalies_cineca_schneider.csv and dc_natural_anomalies.csv.'))
write_params(AREA, 'cineca_schneider.json', params)
register_charts(AREA, charts)

# hand events to the faults area (merged into dc_natural_anomalies.csv by faults/dc_natural_anomalies.py)
ev = [('cineca-m100 schneider_pub', r['point'], r['panel'], str(r['start_utc']), str(r['end_utc']), 'alarm',
       f'duration {r["duration_min"]:.1f} min' + (' (censored)' if r['censored'] else '')) for _, r in al.iterrows()]
ev += pump_events
evdf = pd.DataFrame(ev, columns=['source', 'point', 'equip', 'start', 'end', 'type', 'detail'])
evdf['tz'] = 'UTC'
write_csv('faults', 'dc_anomalies_cineca_schneider.csv', evdf)
print('done', len(al), 'alarm runs', len(pump_events), 'pump/panel events')
