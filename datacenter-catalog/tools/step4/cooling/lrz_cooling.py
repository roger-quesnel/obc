"""LRZ CooLMUC-3 (HPC-ODA) per-rack warm-water cooling units, rack0..rack2.

Valve vs removed heat vs rack power, control of the secondary inlet temperature
to setTemp, and the lag between rack power changes and the cooling response.
Also writes quirks for the cool-* points and natural anomalies.

Units are undocumented. Used here (inferred, see FINDINGS): temperatures x1e-5
degC, valve x0.01 %, pressures x0.01 bar, cool-flow x0.01 m3/h (primary side),
cool-power x10 W. The flow/power scales follow from cool-power = 1.15 * flow *
(priReturnTemp - priInletTemp), which equals rho*cp/3600 with rho ~ 990 kg/m3
(water at ~45 degC) when flow is in 0.01 m3/h and power in 10 W, and makes the
removed heat ~ 93-100 % of the summed rack power channels.
Rack power = sum of powerA01..A05, B01..B05, C01..C05 (W assumed).
Run: python3 -I lrz_cooling.py   (times UTC; Munich local = UTC+1 in Dec 2019)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

from common import (ACQ, P, aggregate_quirks, chart, fopdt_fit, hist_table, quirks_series, register_charts,
                    write_csv, write_params, write_quirks, xcorr_lag, bool_runs)

AREA = 'cooling'
SRC = 'LRZ HPC-ODA CooLMUC-3 infrastructure (rack0..rack2)'
B = os.path.join(ACQ, 'lrz-hpc-oda')
RACKS = ['rack0', 'rack1', 'rack2']
COOL = ['cool-flow', 'cool-power', 'cool-priInletTemp', 'cool-priReturnTemp', 'cool-secInletPres',
        'cool-secInletTemp', 'cool-secReturnPres', 'cool-secReturnTemp', 'cool-setTemp', 'cool-valve']
SCALE = {'cool-flow': 0.01, 'cool-power': 10.0, 'cool-priInletTemp': 1e-5, 'cool-priReturnTemp': 1e-5,
         'cool-secInletPres': 0.01, 'cool-secInletTemp': 1e-5, 'cool-secReturnPres': 0.01,
         'cool-secReturnTemp': 1e-5, 'cool-setTemp': 1e-5, 'cool-valve': 0.01}
CH = [f'power{a}0{i}' for a in 'ABC' for i in range(1, 6)]
PERIOD = '2019-12-14..2019-12-31 (UTC)'


def rd(r, n):
    return pd.read_csv(os.path.join(B, r, f'{r}.{n}.csv'))


params, charts, anoms = [], [], []

# --------------------------------------------------------------------------
# Quirks for cool-*
# --------------------------------------------------------------------------
QC = {'cool_temperature': ['cool-priInletTemp', 'cool-priReturnTemp', 'cool-secInletTemp', 'cool-secReturnTemp',
                           'cool-setTemp'],
      'cool_pressure': ['cool-secInletPres', 'cool-secReturnPres'],
      'cool_valve': ['cool-valve'], 'cool_flow': ['cool-flow'], 'cool_power': ['cool-power']}
QN = {'cool_temperature': ('Raw integers, x1e-5 degC (4500000 = 45.0 degC); steps of 10000 = 0.1 degC. setTemp '
                           'constant 45.0 degC on all racks. Simultaneous gaps on all points of a rack (collector).'),
      'cool_pressure': ('Raw x0.01 bar (170 = 1.70 bar); only 2-4 distinct values in 18 days, so effectively a '
                        'quantised constant.'),
      'cool_valve': 'Raw x0.01 % (1000..10000 = 10..100 %); 10 % appears to be the minimum position.',
      'cool_flow': ('Raw integer, inferred x0.01 m3/h (130 = 1.30 m3/h) on the primary side; steps of 10 (0.1 m3/h); '
                    'zero readings are dropouts (rows where flow and power read 0 together).'),
      'cool_power': 'Raw integer, inferred x10 W (810 = 8.1 kW removed heat); steps of 10 (100 W).'}
for cls, names in QC.items():
    per = {}
    for r in RACKS:
        for n in names:
            d = rd(r, n)
            per[f'{r}/{n}'] = quirks_series(d['Time'].to_numpy() / 1e9, d['Value'].to_numpy(dtype=float), 10, decimals=0)
            per[f'{r}/{n}']['scale_used'] = SCALE[n]
    write_quirks('lrz-hpc-oda', cls, aggregate_quirks(per, 10, PERIOD, QN[cls] + ' Values in per_point are RAW units.'))
print('quirks done')

# --------------------------------------------------------------------------
# Load scaled, 10 s grid per rack
# --------------------------------------------------------------------------
R = {}
for r in RACKS:
    cols = {}
    for n in COOL + CH + ['cs1-power', 'cs2-power', 'rcu-power']:
        d = rd(r, n).drop_duplicates('Time')
        s = pd.Series(d['Value'].to_numpy(dtype=float), index=pd.to_datetime(d['Time'])).sort_index()
        cols[n] = s * SCALE.get(n, 1.0)
    D = pd.DataFrame(cols)
    D['rack_kW'] = D[CH].sum(axis=1, min_count=15) / 1000
    D['cool_kW'] = D['cool-power'] / 1000
    D = D.drop(columns=CH)
    zero = (D['cool-flow'] == 0)
    runs = bool_runs(D.index.astype('datetime64[ns]').astype('int64').to_numpy() / 1e9, zero.to_numpy())
    for _, rr in runs[runs['state']].iterrows():
        anoms.append(('lrz-hpc-oda', 'cool-flow/cool-power', r, str(pd.Timestamp(rr['start_s'], unit='s')),
                      str(pd.Timestamp(rr['end_s'], unit='s')), 'zero dropout', f'{rr["dur_s"]:.0f} s of flow == 0'))
    D.loc[zero, ['cool-flow', 'cool-power', 'cool_kW']] = np.nan
    t = D.index.astype('datetime64[ns]').astype('int64').to_numpy() / 1e9
    dt = np.diff(t)
    for k in np.flatnonzero(dt > 120):
        anoms.append(('lrz-hpc-oda', 'all points', r, str(D.index[k]), str(D.index[k + 1]), 'data gap',
                      f'{dt[k]:.0f} s without samples'))
    sp = D['cool-setTemp']
    ch = sp.ne(sp.shift()) & sp.shift().notna()
    for ts in D.index[ch]:
        anoms.append(('lrz-hpc-oda', 'cool-setTemp', r, str(ts), None, 'setpoint change', 'setTemp changed'))
    R[r] = D

# --------------------------------------------------------------------------
# Control of secondary inlet temperature
# --------------------------------------------------------------------------
ctrl = {}
hrows = []
for r, D in R.items():
    e = (D['cool-secInletTemp'] - D['cool-setTemp']).dropna()
    ctrl[r] = {'setTemp_values_degC': sorted(D['cool-setTemp'].dropna().unique().round(2).tolist()),
               'error_pcts_degC': {f'p{q}': float(np.percentile(e, q)) for q in [1, 5, 25, 50, 75, 95, 99]},
               'error_mean_degC': float(e.mean()), 'error_std_degC': float(e.std()),
               'frac_abs_error_le_0p1': float((e.abs() <= 0.1 + 1e-9).mean()),
               'priInletTemp_pcts_degC': {f'p{q}': float(D['cool-priInletTemp'].quantile(q / 100)) for q in [1, 50, 99]},
               'secReturn_minus_secInlet_median_degC': float((D['cool-secReturnTemp'] - D['cool-secInletTemp']).median()),
               'priReturn_minus_priInlet_median_degC': float((D['cool-priReturnTemp'] - D['cool-priInletTemp']).median()),
               'n': int(e.size)}
    h = hist_table(e, np.arange(-1.0, 1.51, 0.05), 'e', 'degC')
    for _, x in h.iterrows():
        if x['count']:
            hrows.append((round(x['e_bin_mid_degC'], 3), r, x['fraction'], int(x['count'])))
write_csv(AREA, 'lrz_secinlet_error_hist.csv', pd.DataFrame(hrows, columns=['secinlet_error_degC', 'rack', 'fraction', 'count']))
charts.append(chart('lrz_secinlet_error_hist.csv', 'LRZ rack cooling units: secondary inlet temperature error (secInletTemp - setTemp)',
                    'secinlet_error_degC', ['fraction'], 'hist', '10 s samples; 0.05 degC bins (sensor step 0.1 degC)',
                    group='rack'))
params.append(P('lrz_secinlet_control', ctrl, 'degC', SRC, ['cool-secInletTemp', 'cool-setTemp', 'cool-priInletTemp',
                                                             'cool-priReturnTemp', 'cool-secReturnTemp'],
                PERIOD, int(sum(v['n'] for v in ctrl.values())), 'secInletTemp - setTemp on 10 s samples (x1e-5 scaling).',
                'setTemp is a constant 45.0 degC; the error is quantised to 0.1 degC.'))

# --------------------------------------------------------------------------
# Valve vs removed heat vs rack power
# --------------------------------------------------------------------------
rel = {}
brows = []
for r, D in R.items():
    m = D.resample('1min').mean()
    ok = m[['rack_kW', 'cool_kW', 'cool-valve', 'cool-flow']].dropna()
    b1 = np.polyfit(ok['rack_kW'], ok['cool_kW'], 1)
    b2 = np.polyfit(ok['cool_kW'], ok['cool-valve'], 1)
    b3 = np.polyfit(ok['cool-valve'], ok['cool-flow'], 1)
    rel[r] = {'cool_kW_vs_rack_kW': {'slope': float(b1[0]), 'intercept_kW': float(b1[1]),
                                     'r': float(ok['cool_kW'].corr(ok['rack_kW']))},
              'removed_over_rack_power_median': float((ok['cool_kW'] / ok['rack_kW']).median()),
              'valve_pct_vs_cool_kW': {'slope_pct_per_kW': float(b2[0]), 'intercept_pct': float(b2[1]),
                                       'r': float(ok['cool-valve'].corr(ok['cool_kW']))},
              'flow_m3h_vs_valve_pct': {'slope': float(b3[0]), 'intercept': float(b3[1]),
                                        'r': float(ok['cool-flow'].corr(ok['cool-valve']))},
              'rack_kW_pcts': {f'p{q}': float(ok['rack_kW'].quantile(q / 100)) for q in [1, 50, 99]},
              'valve_pct_pcts': {f'p{q}': float(ok['cool-valve'].quantile(q / 100)) for q in [1, 50, 99]},
              'frac_valve_at_min_10pct': float((m['cool-valve'] <= 10.01).mean()),
              'frac_valve_at_100pct': float((m['cool-valve'] >= 99.99).mean()),
              'n_min': int(len(ok))}
    ok = ok.copy()
    ok['bin'] = np.floor(ok['rack_kW'] / 0.25) * 0.25 + 0.125
    g = ok.groupby('bin').agg(n=('cool_kW', 'size'), cool=('cool_kW', 'mean'), valve=('cool-valve', 'mean'),
                              vp10=('cool-valve', lambda x: x.quantile(.1)), vp90=('cool-valve', lambda x: x.quantile(.9)),
                              flow=('cool-flow', 'mean'))
    for bb, x in g[g['n'] >= 30].iterrows():
        brows.append((bb, r, x['n'], x['cool'], x['valve'], x['vp10'], x['vp90'], x['flow']))
write_csv(AREA, 'lrz_valve_heat_vs_rack_power.csv',
          pd.DataFrame(brows, columns=['rack_power_kW', 'rack', 'n_min', 'cool_power_kW', 'valve_mean_pct',
                                       'valve_p10_pct', 'valve_p90_pct', 'flow_m3h']))
charts.append(chart('lrz_valve_heat_vs_rack_power.csv', 'LRZ: removed heat (cool-power) and valve position vs rack power',
                    'rack_power_kW', ['cool_power_kW', 'valve_mean_pct'], 'line',
                    '1-min means binned by 0.25 kW of summed rack power channels (>= 30 min per bin); scales inferred',
                    group='rack'))
params.append(P('lrz_valve_heat_rack_power', rel, 'kW, %, m3/h', SRC,
                ['cool-valve', 'cool-power', 'cool-flow', 'powerA01..C05'], PERIOD,
                int(sum(v['n_min'] for v in rel.values())), 'OLS on 1-min means (zero-flow dropouts removed).',
                'Removed heat tracks rack power almost 1:1 (water removes ~all rack heat in this warm-water design).'))

# --------------------------------------------------------------------------
# Lags: cross-correlation and load-step event averages
# --------------------------------------------------------------------------
lag = {}
xrows = []
ev_rows = []
for r, D in R.items():
    g = D[['rack_kW', 'cool_kW', 'cool-valve', 'cool-flow', 'cool-secReturnTemp', 'cool-priReturnTemp']].resample('10s').mean()
    g = g.interpolate(limit=3)
    hp = g - g.rolling(180, center=True, min_periods=60).mean()  # 30 min high-pass
    for tgt in ['cool_kW', 'cool-valve', 'cool-flow', 'cool-secReturnTemp', 'cool-priReturnTemp']:
        bl, br, lags, rs = xcorr_lag(hp['rack_kW'].to_numpy(), hp[tgt].to_numpy(), 90, 10)
        lag[f'{r}/rack_kW->{tgt}'] = {'best_lag_s': bl * 10 if bl is not None else None, 'r': br}
        for L, x in zip(lags, rs):
            if L % 3 == 0:
                xrows.append((int(L) * 10, f'{r} rack_kW->{tgt}', x))
    # step events in rack power (2-min means differ by > 1 kW, isolated by 20 min)
    m = g.resample('1min').mean()
    before = m['rack_kW'].rolling(3).mean()
    after = m['rack_kW'][::-1].rolling(3).mean()[::-1].shift(-1)
    jump = after - before
    cand = jump[jump.abs() > 1.0]
    last = None
    for ts, j in cand.items():
        if last is not None and (ts - last) < pd.Timedelta(minutes=20):
            continue
        win = m.loc[ts - pd.Timedelta(minutes=10): ts + pd.Timedelta(minutes=30)]
        if len(win) < 35:
            continue
        rl = ((win.index - ts).total_seconds() / 60).round().astype(int)
        pre = win[rl < 0].mean()
        post = win[(rl >= 20) & (rl <= 30)].mean()
        for c in ['rack_kW', 'cool_kW', 'cool-valve', 'cool-flow', 'cool-secReturnTemp', 'cool-priReturnTemp']:
            dd = post[c] - pre[c]
            for tt, v in zip(rl, win[c].to_numpy()):
                ev_rows.append((r, str(ts), 'up' if j > 0 else 'down', c, tt, v - pre[c], (v - pre[c]) / dd if abs(dd) > 1e-9 else np.nan, dd))
        last = ts
XR = pd.DataFrame(xrows, columns=['lag_s', 'series', 'r_highpass'])
write_csv(AREA, 'lrz_power_cooling_xcorr.csv', XR)
charts.append(chart('lrz_power_cooling_xcorr.csv', 'LRZ: cross-correlation of rack power with cooling response points',
                    'lag_s', ['r_highpass'], 'line', '10 s means, 30-min rolling mean removed; positive lag = target lags rack power',
                    group='series'))
EV = pd.DataFrame(ev_rows, columns=['rack', 'event', 'direction', 'point', 't_min', 'delta', 'normalised', 'final_delta'])
avg = EV.groupby(['point', 't_min'])['normalised'].median().unstack(0).reset_index()
avg.columns = ['t_from_power_step_min'] + [f'{c}_normalised' for c in avg.columns[1:]]
nev = EV.groupby('event').ngroups
write_csv(AREA, 'lrz_load_step_response.csv', avg)
charts.append(chart('lrz_load_step_response.csv', 'LRZ: median normalised response to rack-power steps (> 1 kW)',
                    't_from_power_step_min', [c for c in avg.columns if c != 't_from_power_step_min'], 'line',
                    f'{nev} step events (3 racks, up and down); normalised = (x - pre mean)/(20-30 min mean - pre mean)'))
fits = {}
for c in ['rack_kW', 'cool_kW', 'cool-valve', 'cool-flow', 'cool-secReturnTemp', 'cool-priReturnTemp']:
    sub = EV[EV['point'] == c].groupby('t_min')['normalised'].median()
    f = fopdt_fit(sub.index.to_numpy(float), sub.to_numpy(float))
    fits[c] = f
    sub2 = EV[EV['point'] == c].groupby('event')['final_delta'].first()
    fits[c] = (f or {}) | {'median_abs_final_delta': float(sub2.abs().median())}
lag['load_step_events'] = {'n_events': int(nev), 'fopdt_on_median_normalised_response': fits,
                           'per_kW_rack_step': {c: float((EV[EV['point'] == c].groupby('event')['final_delta'].first() /
                                                          EV[EV['point'] == 'rack_kW'].groupby('event')['final_delta'].first()).median())
                                                for c in ['cool_kW', 'cool-valve', 'cool-flow', 'cool-secReturnTemp', 'cool-priReturnTemp']}}
params.append(P('lrz_power_to_cooling_lag', lag, 's / min / ratio', SRC,
                ['powerA01..C05', 'cool-power', 'cool-valve', 'cool-flow', 'cool-secReturnTemp', 'cool-priReturnTemp'],
                PERIOD, int(nev),
                'Cross-correlation of 10 s means after removing a 30-min rolling mean (lags +/-15 min). Load steps: '
                '1-min means; events where the 3-min mean after minus the 3-min mean before exceeds 1 kW, >= 20 min '
                'apart; responses normalised by their 20-30 min change; FOPDT fitted to the median normalised curve '
                '(theta = dead time, tau = time constant, minutes).',
                'per_kW_rack_step: median change of each point per kW of rack-power step (native scaled units).'))
write_params(AREA, 'lrz_cooling.json', params)
register_charts(AREA, charts)
A = pd.DataFrame(anoms, columns=['source', 'point', 'equip', 'start', 'end', 'type', 'detail'])
A['tz'] = 'UTC'
write_csv('faults', 'dc_anomalies_lrz.csv', A)
print('done', nev, 'events', len(A), 'anomalies')
