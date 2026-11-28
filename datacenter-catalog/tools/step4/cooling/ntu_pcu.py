"""NTU TDC2.0 DX CRACs PCU-4 / PCU-5: compressor cycling and staging, fans,
refrigerant ranges, and step responses to the test-plan setpoint changes.

Run: python3 -I ntu_pcu.py   (optional env NTU_CACHE=<dir>)
Time base: Singapore local time as written in the files (naive); the
test-plan times are taken to be on the same clock.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import openpyxl
import pandas as pd

import ntu_load as N
from common import ACQ, P, bool_runs, chart, fopdt_fit, register_charts, write_csv, write_params

AREA = 'cooling'
SRC = 'NTU TDC2.0 (SensorGW-1..5, rack THF*, PDU totals) + docs/test-plan.xlsx'
RACKS = [f'R0{r}0{i}' for r in (5, 6) for i in range(1, 7)]
ON_W = 1000.0  # compressor / fan "on" threshold (idle meters read 40-300 W)

params = []
charts = []
anoms = []

# --------------------------------------------------------------------------
# Load
# --------------------------------------------------------------------------
pw = {}
for u in ('PCU-4', 'PCU-5'):
    for part in ('CM', 'CP1', 'CP2', 'EF', 'CF'):
        d = N.read_code('SensorGW-5', f'{u}-P-{part}')
        pw[(u, part)] = d.set_index('ts')['p_W']
dehum = N.read_code('SensorGW-5', 'DEHUM01').set_index('ts')['p_W']
air = {}
for code in ('SATH1', 'SATH2', 'RATH1', 'RATH2', 'OATH1', 'OATH2'):
    air[code] = N.read_code('SensorGW-2', code).set_index('ts')['t_degC']
air['SAT1'] = N.read_code('SensorGW-1', 'SAT1').set_index('ts')['t_degC']
for code in ('SAAV1', 'SAAV2'):
    air[code] = N.read_code('SensorGW-1', code).set_index('ts')['v_ms']
REF = {'PCU-4': 'SensorGW-3', 'PCU-5': 'SensorGW-4'}
RCODES = ['T-SL-1', 'T-SL-2', 'T-DL-1', 'T-DL-2', 'T-LL-1', 'T-EL-1', 'PS-SL-1', 'PS-DL-1', 'PS-DL-2', 'PS-LL-1', 'PS-EL-1']
ref = {}
for u, gw in REF.items():
    for code in RCODES:
        d = N.read_code(gw, code)
        s = d.set_index('ts')[d.columns[1]]
        s.index = pd.DatetimeIndex(s.index)
        clean, bad = N.despike(s.reset_index(drop=True))
        clean.index = s.index
        ref[(u, code)] = clean
print('loaded SensorGW')


def m1(s, how='mean'):
    s = s[~s.index.duplicated()]
    r = s.resample('1min')
    return r.mean() if how == 'mean' else r.median()


G = pd.DataFrame({f'{u}_{p}': m1(s) for (u, p), s in pw.items()})
for k, s in air.items():
    G[k] = m1(s, 'median')
G['DEHUM01'] = m1(dehum)
for (u, c), s in ref.items():
    G[f'{u}_{c}'] = m1(s, 'median')

# rack inlet (front) temperatures and IT load (PDU totals), Sep 2022 - Jan 2023
thf = {}
for r in RACKS:
    for pos in ('THFT', 'THFM', 'THFB'):
        d = N.read_code(f'{r}-PA', pos, months=N.MONTHS[:5])
        if len(d):
            thf[f'{r}_{pos}'] = m1(d.set_index('ts')['t_degC'], 'median')
TH = pd.DataFrame(thf)
it = []
for r in RACKS:
    for side in ('PA', 'PB'):
        d = N.read_code(f'{r}-{side}', f'PM-{r}-{side}', months=N.MONTHS[:5])
        if len(d):
            it.append(m1(d.set_index('ts')['p_kW']).rename(f'{r}-{side}'))
IT = pd.concat(it, axis=1)
G = G.join(pd.DataFrame({'THF_mean': TH.mean(axis=1),
                         'THFT_mean': TH[[c for c in TH if c.endswith('THFT')]].mean(axis=1),
                         'THFM_mean': TH[[c for c in TH if c.endswith('THFM')]].mean(axis=1),
                         'THFB_mean': TH[[c for c in TH if c.endswith('THFB')]].mean(axis=1),
                         'IT_kW': IT.sum(axis=1, min_count=int(IT.shape[1] * 0.8))}), how='left')
G['CM_total_W'] = G['PCU-4_CM'] + G['PCU-5_CM']
G['OAT_mean'] = G[['OATH1', 'OATH2']].mean(axis=1)
print('grid', G.shape)

# --------------------------------------------------------------------------
# Which unit runs, compressor cycling & staging (native 30 s)
# --------------------------------------------------------------------------
act = pd.DataFrame({u: (G[f'{u}_EF'] > ON_W) for u in ('PCU-4', 'PCU-5')})
daily = act.groupby(act.index.date).mean()
lead = daily.idxmax(axis=1).where(daily.max(axis=1) > 0.5, 'none')
sw = lead[lead != lead.shift()]
unit_periods = [(str(k), v) for k, v in sw.items()]
for k, v in list(sw.items())[1:]:
    anoms.append(('ntu-tdc2 SensorGW-5', 'PCU-x-P-EF', 'PCU-4/PCU-5', str(k), None, 'duty unit change',
                  f'running unit becomes {v} (daily majority of EF > 1 kW)'))

cyc = {}
dur_rows = []
stage = {}
for u in ('PCU-4', 'PCU-5'):
    ef = pw[(u, 'EF')]
    for c in ('CP1', 'CP2'):
        s = pw[(u, c)]
        s = s[~s.index.duplicated()]
        t = N.tsec(s.index)
        on = s.to_numpy() > ON_W
        ok = np.isfinite(s.to_numpy())
        runs = bool_runs(t[ok], on[ok], max_gap_s=120)
        # only runs while the unit's evaporator fan runs (unit in duty)
        efa = ef[~ef.index.duplicated()].reindex(s.index, method='nearest', tolerance=pd.Timedelta('60s'))
        active_hours = float((efa > ON_W).sum() * 30 / 3600)
        full = runs[~runs['censored']]
        on_d = full[full['state']]['dur_s'] / 60
        mid = pd.to_datetime(full['start_s'], unit='s')
        off_full = full[~full['state']]
        # off periods while the unit is in duty (fan running at the start of the off period)
        off_in_duty = off_full[efa.reindex(pd.to_datetime(off_full['start_s'], unit='s'), method='nearest').to_numpy() > ON_W]
        off_d = off_in_duty['dur_s'] / 60
        n_on = int(runs['state'].sum())
        cyc[f'{u}/{c}'] = {
            'on_cycles': n_on, 'unit_duty_hours': active_hours,
            'cycles_per_duty_hour': n_on / active_hours if active_hours > 0 else None,
            'on_min_pcts': {f'p{q}': float(np.percentile(on_d, q)) for q in [5, 25, 50, 75, 95]} if len(on_d) else None,
            'off_in_duty_min_pcts': {f'p{q}': float(np.percentile(off_d, q)) for q in [5, 25, 50, 75, 95]} if len(off_d) else None,
            'min_on_min': float(on_d.min()) if len(on_d) else None,
            'min_off_in_duty_min': float(off_d.min()) if len(off_d) else None,
            'power_when_on_W_pcts': {f'p{q}': float(np.percentile(s[s > ON_W], q)) for q in [5, 25, 50, 75, 95]} if (s > ON_W).any() else None,
            'idle_power_W_median': float(s[s <= ON_W].median())}
        for v in on_d:
            dur_rows.append((u, c, 'on', v))
        for v in off_d:
            dur_rows.append((u, c, 'off', v))
    # staging at 1-min
    duty = act[u]
    c1 = G[f'{u}_CP1'] > ON_W
    c2 = G[f'{u}_CP2'] > ON_W
    n = (c1.astype(int) + c2.astype(int))[duty]
    stage[u] = {'duty_fraction_of_time': float(duty.mean()),
                'compressors_on_distribution_in_duty': {str(k): float(v) for k, v in n.value_counts(normalize=True).sort_index().items()},
                'P(CP2 on | CP1 off, in duty)': float((c2 & ~c1)[duty].sum() / max((~c1)[duty].sum(), 1)),
                'P(CP1 on | CP2 on)': float((c1 & c2).sum() / max(c2.sum(), 1))}
dd = pd.DataFrame(dur_rows, columns=['unit', 'compressor', 'state', 'dur_min'])
bins = [0, 1, 2, 3, 5, 7.5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 240, 360, 720, 1440, 4320, 20000, 300000]
rows = []
for (u, c, st), g in dd.groupby(['unit', 'compressor', 'state']):
    h, e = np.histogram(g['dur_min'], bins=bins)
    for lo, hi, k in zip(e[:-1], e[1:], h):
        rows.append((lo, hi, f'{u} {c} {st}', k, k / max(h.sum(), 1)))
write_csv(AREA, 'ntu_compressor_onoff_duration_hist.csv',
          pd.DataFrame(rows, columns=['dur_bin_lo_min', 'dur_bin_hi_min', 'series', 'count', 'fraction']))
charts.append(chart('ntu_compressor_onoff_duration_hist.csv', 'NTU PCU-4/5 compressor on/off run durations',
                    'dur_bin_lo_min', ['fraction'], 'hist',
                    'on = compressor power > 1 kW (30 s); off runs counted only while the unit is in duty; uncensored runs',
                    group='series'))
params.append(P('ntu_compressor_cycling', cyc, 'cycles/h, min, W', SRC,
                ['PCU-4-P-CP1', 'PCU-4-P-CP2', 'PCU-5-P-CP1', 'PCU-5-P-CP2', 'PCU-x-P-EF'],
                '2022-09-01..2023-02-28', int(len(dd)),
                'on = Power > 1000 W at 30 s; runs split at gaps > 120 s; censored runs excluded from durations. '
                'Duty = the unit evaporator fan > 1 kW.',
                'CP1 runs continuously and modulates (variable speed); CP2 is an on/off stage that cycles.'))
params.append(P('ntu_compressor_staging', stage, 'fraction', SRC, ['PCU-x-P-CP1', 'PCU-x-P-CP2', 'PCU-x-P-EF'],
                '2022-09-01..2023-02-28', None, '1-min means; on = > 1 kW.',
                'Only one PCU is in duty at a time (see ntu_duty_unit_periods).'))
params.append(P('ntu_duty_unit_periods', unit_periods, 'date -> unit', SRC, ['PCU-4-P-EF', 'PCU-5-P-EF'],
                '2022-09-01..2023-02-28', None, 'Daily majority of evaporator fan power > 1 kW; listed at each change.',
                'none = neither unit ran most of that day.'))

# --------------------------------------------------------------------------
# Fans: evaporator fan power vs fan setpoint; condenser fan vs outdoor temp
# --------------------------------------------------------------------------
fan = {}
cf_rows = []
for u in ('PCU-4', 'PCU-5'):
    duty = act[u]
    ef = G[f'{u}_EF'][duty]
    fan[f'{u}/EF_W_pcts_in_duty'] = {f'p{q}': float(ef.quantile(q / 100)) for q in [5, 50, 95]}
    cf = G[f'{u}_CF']
    df = pd.DataFrame({'cf': cf, 'oat': G['OAT_mean'], 'cp2': G[f'{u}_CP2'] > ON_W, 'cp1': G[f'{u}_CP1'],
                       'duty': duty}).dropna()
    dd_ = df[df['duty']]
    fan[f'{u}/CF_W_pcts_in_duty'] = {f'p{q}': float(dd_['cf'].quantile(q / 100)) for q in [5, 50, 95]}
    fan[f'{u}/CF_W_idle_median'] = float(df[~df['duty']]['cf'].median()) if (~df['duty']).any() else None
    fan[f'{u}/CF_corr_with_OAT_in_duty'] = float(dd_['cf'].corr(dd_['oat']))
    fan[f'{u}/CF_corr_with_CP1_power_in_duty'] = float(dd_['cf'].corr(dd_['cp1']))
    fan[f'{u}/CF_W_mean_CP2_on_vs_off'] = [float(dd_[dd_['cp2']]['cf'].mean()), float(dd_[~dd_['cp2']]['cf'].mean())]
    # condenser fan on/off cycling: changes of CF level by > 100 W within duty
    cfs = pw[(u, 'CF')]
    cfs = cfs[~cfs.index.duplicated()]
    t = N.tsec(cfs.index)
    efa = pw[(u, 'EF')][~pw[(u, 'EF')].index.duplicated()].reindex(cfs.index, method='nearest', tolerance=pd.Timedelta('60s'))
    hi = cfs > (cfs[efa > ON_W].median() * 0.5 + cfs[efa <= ON_W].median() * 0.5 if (efa <= ON_W).any() else 250)
    runs = bool_runs(t, hi.to_numpy(), max_gap_s=120)
    inn = runs[(~runs['censored'])]
    fan[f'{u}/CF_high_low_switches_per_duty_hour'] = float(runs['state'].sum() / max((efa > ON_W).sum() * 30 / 3600, 1e-9))
    dd_ = dd_.copy()
    dd_['bin'] = np.floor(dd_['oat']) + 0.5
    g = dd_.groupby('bin').agg(n=('cf', 'size'), cf=('cf', 'mean'), cf_p10=('cf', lambda x: x.quantile(.1)),
                               cf_p90=('cf', lambda x: x.quantile(.9)), cp1=('cp1', 'mean'),
                               cp2=('cp2', 'mean'))
    for b, r in g[g['n'] >= 60].iterrows():
        cf_rows.append((b, u, r['n'], r['cf'], r['cf_p10'], r['cf_p90'], r['cp1'], r['cp2']))
# EF power by fan-speed setpoint (test plan): 85 % in Temperature/RH tests, 70 % (0.7) from 2022-12-03
efp = {}
for lab, a, b in [('fan_85pct_2022-09-05..2022-11-13', '2022-09-05 17:00', '2022-11-13 18:00'),
                  ('fan_70pct_2022-12-03..2023-02-28', '2022-12-03 23:30', '2023-02-28 23:59')]:
    sl = G.loc[a:b]
    for u in ('PCU-4', 'PCU-5'):
        x = sl[f'{u}_EF'][sl[f'{u}_EF'] > ON_W]
        if len(x) > 60:
            efp[f'{lab}/{u}'] = float(x.median())
fan['EF_W_median_by_fan_setpoint'] = efp
k85 = [v for k, v in efp.items() if '85' in k]
k70 = [v for k, v in efp.items() if '70' in k]
if k85 and k70:
    fan['EF_ratio_70_over_85'] = float(np.median(k70) / np.median(k85))
    fan['cube_law_prediction_(0.70/0.85)^3'] = float((0.70 / 0.85) ** 3)
cfd = pd.DataFrame(cf_rows, columns=['outdoor_temp_degC', 'unit', 'n_min', 'cf_power_mean_W', 'cf_power_p10_W',
                                     'cf_power_p90_W', 'cp1_power_mean_W', 'cp2_on_fraction'])
write_csv(AREA, 'ntu_condenser_fan_vs_outdoor.csv', cfd)
charts.append(chart('ntu_condenser_fan_vs_outdoor.csv', 'NTU condenser-fan power vs outdoor temperature (unit in duty)',
                    'outdoor_temp_degC', ['cf_power_mean_W', 'cf_power_p10_W', 'cf_power_p90_W'], 'line',
                    'OAT = mean of OATH1/OATH2; 1-min means binned by 1 degC (>= 1 h per bin)', group='unit'))
params.append(P('ntu_fans', fan, 'W / ratio', SRC, ['PCU-x-P-EF', 'PCU-x-P-CF', 'OATH1', 'OATH2', 'PCU-x-P-CP1/CP2'],
                '2022-09-01..2023-02-28', None,
                '1-min means; duty = EF > 1 kW. CF high/low switching = crossings of the midpoint between duty and '
                'idle CF medians at 30 s.',
                'Evaporator fan power follows the fan-speed setpoint with a near-cube law; condenser fans run '
                'continuously while in duty and step with compressor stage, only weakly with outdoor temperature.'))

# --------------------------------------------------------------------------
# Refrigerant ranges when on vs off
# --------------------------------------------------------------------------
rr = []
refp = {}
for u in ('PCU-4', 'PCU-5'):
    duty = act[u]
    c1 = G[f'{u}_CP1'] > ON_W
    c2 = G[f'{u}_CP2'] > ON_W
    states = {'unit_off': ~duty, 'CP1_only': duty & c1 & ~c2, 'CP1+CP2': duty & c1 & c2}
    for code in RCODES:
        x = G[f'{u}_{code}']
        unit = 'degC' if code.startswith('T-') else 'psi'
        for stn, m in states.items():
            v = x[m].dropna()
            if len(v) < 60:
                continue
            q = v.quantile([.05, .5, .95])
            rr.append((u, code, unit, stn, len(v), q.iloc[0], q.iloc[1], q.iloc[2]))
            refp[f'{u}/{code}/{stn}'] = {'p5': float(q.iloc[0]), 'p50': float(q.iloc[1]), 'p95': float(q.iloc[2]),
                                         'n_min': int(len(v)), 'unit': unit}
RR = pd.DataFrame(rr, columns=['unit', 'point', 'unit_of_measure', 'state', 'n_min', 'p5', 'p50', 'p95'])
write_csv(AREA, 'ntu_refrigerant_ranges.csv', RR)
params.append(P('ntu_refrigerant_ranges', refp, 'degC / psi', SRC, [f'{c} (SensorGW-3=PCU-4, SensorGW-4=PCU-5)' for c in RCODES],
                '2022-09-01..2023-02-28', int(RR['n_min'].sum()),
                'Glitch spikes removed (|x - median9| > max(3, 0.5|median|)), then 1-min medians; percentiles by '
                'state (unit off = evaporator fan < 1 kW; CP1 only; CP1 + CP2).',
                'T-DL-2 saturates at 60 degC (range cap) so its p95 when on is censored. PCU-5 PS-SL-1 reads 0 psi '
                'for long periods (dead channel). Pressures are psi as labelled (gauge assumed).'))
print('pcu done')

# --------------------------------------------------------------------------
# Step responses
# --------------------------------------------------------------------------
wb = openpyxl.load_workbook(os.path.join(ACQ, 'ntu-tdc2', 'docs', 'TDC2.0 Dataset', 'test-plan.xlsx'), data_only=True)


def sheet_rows(name, tcol, spcol, fancol):
    out = []
    ws = wb[name]
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if row[tcol] is None or (isinstance(row[tcol], str) and not row[tcol][:1].isdigit()):
            continue
        t = row[tcol]
        if isinstance(t, str):
            t = pd.to_datetime(t, dayfirst=True)
        out.append((pd.Timestamp(t), float(row[spcol]), row[fancol]))
    return out


steps = []
for name, tc, sc, fc in [('Temperature-Control-Test', 0, 2, 3), ('RH-Control-Test', 0, 2, 3),
                         ('Airflow-Control-Test', 0, 2, 3), ('Longterm Reliability Test', 1, 3, 4)]:
    for t, sp, fanv in sheet_rows(name, tc, sc, fc):
        steps.append({'test': name, 't': t, 'sp': sp, 'fan_or_rh': fanv})
S = pd.DataFrame(steps).sort_values('t').reset_index(drop=True)
S['sp_old'] = S['sp'].shift()
S['t_next'] = S['t'].shift(-1)
# end times of the test blocks
S.loc[S['t'] == pd.Timestamp('2022-09-30 23:10'), 't_next'] = pd.Timestamp('2022-10-02 23:10')
S.loc[S['t'] == pd.Timestamp('2022-11-11 18:00'), 't_next'] = pd.Timestamp('2022-11-13 18:00')
S.loc[S['test'] == 'Longterm Reliability Test', 't_next'] = pd.Timestamp('2023-02-28 23:59')
# block starts: the previous setpoint is unknown when the preceding block ended > 1 h earlier
# (2022-10-03 RH test start, 2022-12-03 airflow test start) or for the very first row
gap = (S['t'] - S['t_next'].shift()).dt.total_seconds() / 3600
S.loc[S.index[0], 'sp_old'] = np.nan
S.loc[gap > 1, 'sp_old'] = np.nan
S['prev_block_gap_h'] = gap

SENS = ['SATH1', 'SATH2', 'SAT1', 'RATH1', 'RATH2', 'THF_mean', 'THFB_mean', 'THFT_mean']
fits = []
trace_rows = []
plate = []
for i, st in S.iterrows():
    t0, t1 = st['t'], st['t_next']
    if pd.isna(t1):
        continue
    win_h = min((t1 - t0).total_seconds() / 3600, 48)
    seg = G.loc[t0 - pd.Timedelta(minutes=60): t0 + pd.Timedelta(hours=win_h)]
    if seg['SATH1'].notna().sum() < 120:
        continue
    rel = (seg.index - t0).total_seconds() / 60
    label = f"{t0:%Y-%m-%d %H:%M} {st['sp_old'] if pd.notna(st['sp_old']) else '?'}->{st['sp']:g}"
    dsp = st['sp'] - st['sp_old'] if pd.notna(st['sp_old']) else np.nan
    # plateau: last 12 h before the next step (or of the 48 h window)
    pl = seg[rel >= (win_h - 12) * 60]
    duty_u = 'PCU-5' if pl['PCU-5_EF'].mean() > pl['PCU-4_EF'].mean() else 'PCU-4'
    plate.append({'step': label, 'test': st['test'], 'sp_degC': st['sp'], 'fan_or_rh': st['fan_or_rh'],
                  'CM_total_kW': pl['CM_total_W'].mean() / 1000, 'duty_unit': duty_u,
                  'CP1_kW': pl[f'{duty_u}_CP1'].mean() / 1000, 'CP2_on_frac': float((pl[f'{duty_u}_CP2'] > ON_W).mean()),
                  'EF_kW': pl[f'{duty_u}_EF'].mean() / 1000, 'CF_kW': pl[f'{duty_u}_CF'].mean() / 1000,
                  'IT_kW': pl['IT_kW'].mean(), 'OAT_degC': pl['OAT_mean'].mean(), 'SATH1_degC': pl['SATH1'].mean(),
                  'THF_mean_degC': pl['THF_mean'].mean(), 'RATH_max_degC': pl[['RATH1', 'RATH2']].mean().max(),
                  'DEHUM01_kW': pl['DEHUM01'].mean() / 1000 if pl['DEHUM01'].notna().any() else None,
                  'plateau_hours': 12})
    if pd.isna(dsp) or dsp == 0:
        continue
    keep = rel <= min(win_h, 24) * 60
    for sname in SENS:
        y = seg[sname]
        pre = y[(rel < 0)]
        y0 = pre.mean()
        yfin = y[rel >= (win_h - 2) * 60].mean()
        dy = yfin - y0
        sm = y.rolling(5, center=True, min_periods=2).median()
        f = fopdt_fit(rel[keep & (rel <= 12 * 60)], y[keep & (rel <= 12 * 60)].to_numpy())
        sg = np.sign(dy) if dy != 0 else np.sign(dsp)
        post = sm[rel >= 0]
        prel = rel[rel >= 0]
        over = float(max(0.0, np.nanmax(sg * (post.to_numpy() - yfin))) / abs(dy) * 100) if abs(dy) > 0.1 else None
        # settling evaluated inside the first 12 h, against the 10-12 h mean
        h12 = (prel <= 12 * 60)
        y12 = y[(rel >= 10 * 60) & (rel <= 12 * 60)].mean()
        band = max(0.25, 0.10 * abs(dy))
        outside = np.abs(post.to_numpy()[h12] - y12) > band
        settle = float(prel[h12][np.flatnonzero(outside)[-1]]) if outside.any() else 0.0
        thr = max(3 * pre.std(), 0.2)
        dev = sg * (post.to_numpy() - y0)
        dt_idx = np.flatnonzero(dev > thr)
        dead = float(prel[dt_idx[0]]) if dt_idx.size else None
        fits.append({'step': label, 'test': st['test'], 'sp_old_degC': st['sp_old'], 'sp_new_degC': st['sp'],
                     'dsp_degC': dsp, 'sensor': sname, 'y0_degC': y0, 'y_final_degC': yfin, 'dy_degC': dy,
                     'gain_dy_over_dsp': dy / dsp, 'steady_state_error_degC': yfin - st['sp'],
                     'theta_fit_min': f['theta_min'] if f else None, 'tau_fit_min': f['tau_min'] if f else None,
                     'K_fit_degC': f['K'] if f else None, 'fit_rmse_degC': f['rmse'] if f else None,
                     'dead_time_threshold_min': dead, 'overshoot_pct': over,
                     'settling_time_min': settle if abs(dy) > 0.1 else None,
                     'settling_band_degC': band, 'window_h': win_h})
    tr = seg[rel <= 12 * 60][SENS + ['CM_total_W']].copy()
    tr.insert(0, 't_min', np.round(rel[rel <= 12 * 60]).astype(int))
    tr['CM_total_W'] = tr['CM_total_W'] / 1000
    y0 = seg['SATH1'][rel < 0].mean()
    yf = seg['SATH1'][rel >= (win_h - 2) * 60].mean()
    tr['SATH1_normalised'] = (tr['SATH1'] - y0) / (yf - y0) if abs(yf - y0) > 0.1 else np.nan
    tr.insert(1, 'step', label)
    tr.insert(2, 'test', st['test'])
    tr.insert(3, 'sp_degC', np.where(tr['t_min'] < 0, st['sp_old'], st['sp']))
    trace_rows.append(tr)

F = pd.DataFrame(fits)
write_csv(AREA, 'ntu_step_response_fits.csv', F)
TR = pd.concat(trace_rows, ignore_index=True)
TR = TR.rename(columns={s: f'{s}_degC' for s in SENS} | {'CM_total_W': 'PCU_CM_total_kW'})
write_csv(AREA, 'ntu_step_response_traces.csv', TR)
charts.append(chart('ntu_step_response_traces.csv', 'NTU setpoint step responses: supply air (SATH1), aligned on the step',
                    't_min', ['SATH1_normalised'], 'line',
                    'SATH1_normalised = (SATH1 - pre-step mean) / (final - pre-step mean); 1-min medians; one line per step; '
                    'other sensors (SAT1, RATH1/2, rack inlet THF_mean) and PCU power in the same file', group='step'))
PL = pd.DataFrame(plate)
write_csv(AREA, 'ntu_crac_power_vs_setpoint.csv', PL)
charts.append(chart('ntu_crac_power_vs_setpoint.csv', 'NTU CRAC electrical power (PCU-4 + PCU-5 main meters) vs supply-air setpoint',
                    'sp_degC', ['CM_total_kW'], 'scatter', 'Means over the last 12 h of each setpoint plateau',
                    group='test'))

# summary per sensor (Temperature-Control + Airflow tests are the primary set)
summ = {}
prim = F[F['test'].isin(['Temperature-Control-Test', 'Airflow-Control-Test', 'Longterm Reliability Test'])]
for tset, sub in [('temperature+airflow+longterm', prim), ('rh_test', F[F['test'] == 'RH-Control-Test'])]:
    for sname, g in sub.groupby('sensor'):
        gg = g[g['dy_degC'].abs() > 0.3]
        if gg.empty:
            continue
        summ[f'{tset}/{sname}'] = {
            'n_steps': int(len(gg)),
            'theta_fit_min_median': float(gg['theta_fit_min'].median()),
            'tau_fit_min_median': float(gg['tau_fit_min'].median()),
            'tau_fit_min_p25_p75': [float(gg['tau_fit_min'].quantile(.25)), float(gg['tau_fit_min'].quantile(.75))],
            'dead_time_threshold_min_median': float(gg['dead_time_threshold_min'].median()),
            'gain_dy_over_dsp_median': float(gg['gain_dy_over_dsp'].median()),
            'overshoot_pct_median': float(gg['overshoot_pct'].median()),
            'settling_time_min_median': float(gg['settling_time_min'].median()),
            'steady_state_error_degC_median': float(gg['steady_state_error_degC'].median()),
            'steady_state_error_degC_p10_p90': [float(gg['steady_state_error_degC'].quantile(.1)),
                                                float(gg['steady_state_error_degC'].quantile(.9))],
            'up_steps_tau_median': float(gg[gg['dsp_degC'] > 0]['tau_fit_min'].median()) if (gg['dsp_degC'] > 0).any() else None,
            'down_steps_tau_median': float(gg[gg['dsp_degC'] < 0]['tau_fit_min'].median()) if (gg['dsp_degC'] < 0).any() else None}
params.append(P('ntu_step_response_summary', summ, 'min / degC / %', SRC,
                ['SATH1', 'SATH2', 'SAT1', 'RATH1', 'RATH2', 'R05xx/R06xx-PA THFT/THFM/THFB'],
                'steps 2022-09-05..2023-01-16', int(len(F)),
                'Per step: 1-min medians; FOPDT y0 + K(1-exp(-(t-theta)/tau)) fitted by grid search (theta 0-60 min, '
                'tau 0.5-480 min) on -60..+720 min; dead_time_threshold = first minute the 5-min median deviates from '
                'the pre-step mean by > max(3 pre-std, 0.2 degC) in the step direction; final = mean of the last 2 h '
                'before the next step (window capped at 48 h); overshoot relative to |final - initial|; settling = last '
                'exit (within 0-12 h) from the 10-12 h mean +/- max(0.25 degC, 10 % of |dy|); steady-state error = '
                'final - new setpoint. Steps with '
                '|dy| <= 0.3 degC excluded from the medians.',
                'Setpoint = test-plan "Cold Temperature Setpoint" (supply air). RH-test steps are summarised separately '
                '(dehumidifier running). THF_mean = mean of 36 front sensors of 12 racks.'))

# power per degC
pw_res = {}
for tset, sub in [('Temperature-Control-Test', PL[PL['test'] == 'Temperature-Control-Test']),
                  ('Airflow-Control-Test', PL[PL['test'] == 'Airflow-Control-Test']),
                  ('RH-Control-Test', PL[PL['test'] == 'RH-Control-Test'])]:
    sub = sub.dropna(subset=['CM_total_kW'])
    if len(sub) >= 3:
        b = np.polyfit(sub['sp_degC'], sub['CM_total_kW'], 1)
        bcp = np.polyfit(sub['sp_degC'], sub['CP1_kW'] + sub['CP2_on_frac'] * 4.5, 1)
        pw_res[tset] = {'slope_kW_per_degC': float(b[0]), 'intercept_kW': float(b[1]),
                        'r': float(np.corrcoef(sub['sp_degC'], sub['CM_total_kW'])[0, 1]), 'n_plateaus': int(len(sub)),
                        'IT_kW_range': [float(sub['IT_kW'].min()), float(sub['IT_kW'].max())],
                        'OAT_degC_range': [float(sub['OAT_degC'].min()), float(sub['OAT_degC'].max())]}
allp = PL.dropna(subset=['CM_total_kW', 'IT_kW', 'OAT_degC']).copy()
allp['fan'] = allp['fan_or_rh'].map(lambda v: (float(v) / 100 if float(v) > 1 else float(v)) if isinstance(v, (int, float)) else 0.85)
X = np.vstack([np.ones(len(allp)), allp['sp_degC'], allp['IT_kW'], allp['OAT_degC'], allp['fan']]).T
coef, *_ = np.linalg.lstsq(X, allp['CM_total_kW'].to_numpy(), rcond=None)
pred = X @ coef
r2 = 1 - ((allp['CM_total_kW'] - pred) ** 2).sum() / ((allp['CM_total_kW'] - allp['CM_total_kW'].mean()) ** 2).sum()
pw_res['pooled_regression_all_plateaus'] = {'intercept_kW': float(coef[0]), 'per_degC_setpoint': float(coef[1]),
                                            'per_kW_IT': float(coef[2]), 'per_degC_outdoor': float(coef[3]),
                                            'per_unit_fan_fraction': float(coef[4]), 'r2': float(r2), 'n': int(len(allp))}
params.append(P('ntu_crac_power_per_degC_setpoint', pw_res, 'kW per degC', SRC,
                ['PCU-4-P-CM', 'PCU-5-P-CM', 'PM-Rxxxx-Px (IT)', 'OATH1/2'], 'plateaus 2022-09-05..2023-02-28',
                int(len(PL)),
                'Plateau = last 12 h of each setpoint (or of a 48 h window); OLS of PCU-4 CM + PCU-5 CM mean on the '
                'setpoint per test; pooled OLS also with IT power, outdoor temperature and fan-speed fraction '
                '(RH test rows use 0.85).',
                'Negative slope = less CRAC power at warmer supply air. IT load was not constant between plateaus; '
                'see IT_kW_range and the pooled regression.'))

write_params(AREA, 'ntu_pcu.json', params)
register_charts(AREA, charts)

# natural anomalies for the faults area
for (u, c), s in ref.items():
    pass
gap_rows = []
for k in ['SATH1', 'PCU-5_CM', 'PCU-4_CM', 'SAT1']:
    s = G[k]
    nan = s.isna()
    runs = bool_runs(N.tsec(s.index), nan.to_numpy())
    for _, r in runs[runs['state'] & (runs['dur_s'] >= 30 * 60)].iterrows():
        anoms.append(('ntu-tdc2', k, 'SensorGW', str(pd.Timestamp(r['start_s'], unit='s')),
                      str(pd.Timestamp(r['end_s'], unit='s')), 'data gap >= 30 min', f'{r["dur_s"]/60:.0f} min without samples'))
ps0 = G['PCU-5_PS-SL-1']
z = (ps0 == 0) & act['PCU-5']
runs = bool_runs(N.tsec(z.index), z.to_numpy())
for _, r in runs[runs['state'] & (runs['dur_s'] >= 60 * 60)].iterrows():
    anoms.append(('ntu-tdc2 SensorGW-4', 'PS-SL-1', 'PCU-5', str(pd.Timestamp(r['start_s'], unit='s')),
                  str(pd.Timestamp(r['end_s'], unit='s')), 'sensor reads zero while unit runs',
                  f'{r["dur_s"]/3600:.1f} h of PS-SL-1 == 0 psi with PCU-5 in duty'))
sat = G['PCU-5_T-DL-2'] >= 59.95
runs = bool_runs(N.tsec(sat.index), sat.to_numpy())
nsat = int((runs['state'] & (runs['dur_s'] >= 10 * 60)).sum())
for _, r in runs[runs['state'] & (runs['dur_s'] >= 6 * 3600)].iterrows():
    anoms.append(('ntu-tdc2 SensorGW-4', 'T-DL-2', 'PCU-5', str(pd.Timestamp(r['start_s'], unit='s')),
                  str(pd.Timestamp(r['end_s'], unit='s')), 'sensor saturation', f'T-DL-2 pinned at 60.0 degC for {r["dur_s"]/3600:.1f} h'))
A = pd.DataFrame(anoms, columns=['source', 'point', 'equip', 'start', 'end', 'type', 'detail'])
A['tz'] = 'Asia/Singapore (naive local)'
write_csv('faults', 'dc_anomalies_ntu.csv', A)
print('done', len(F), 'fits', len(PL), 'plateaus', len(A), 'anomalies')
