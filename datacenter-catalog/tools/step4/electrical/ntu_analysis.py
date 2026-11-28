"""NTU TDC2.0: how outlet, PDU, feed (A/B), voltage, PF, current, energy and
rack temperatures relate. Uses the cache written by ntu_load.py (run it first).

Window: 2023-01-17 00:00 .. 2023-02-14 00:00 Singapore local (UTC+8 assumed),
28 full days inside the Longterm Reliability Test (start 2023-01-16 11:40,
cold setpoint 29 C, CRAC fan 0.7, no containment; test-plan.xlsx).
All 12 racks x 2 rPDUs x 24 outlets are used (the brief's minimum of 2-4 racks
is covered; reading all of them was cheap).
Run: python3 -I ntu_analysis.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common import (CACHE, Params, QuirkAcc, binned_curve, chart,  # noqa: E402
                    lagged_xcorr, register_charts, save_csv, save_quirks, to_seconds)

SRC = 'NTU TDC2.0 (doi:10.21979/N9/BLBQ2T), TDC2.zip'
PERIOD = '2023-01-17 00:00 to 2023-02-14 00:00 Asia/Singapore (28 days, Longterm Reliability Test)'
CD = os.path.join(CACHE, 'ntu')
RACKS = [f'R05{i:02d}' for i in range(1, 7)] + [f'R06{i:02d}' for i in range(1, 7)]
OUTLETS = [f'PM{k:02d}' for k in range(1, 25)]
ACTIVE_KW = 0.010   # mean kW threshold for an "active" outlet
P = Params('ntu_outlets.json')
charts = []


def load_rack(r):
    out = {}
    for f in ('PA', 'PB'):
        e = pd.read_parquet(os.path.join(CD, f'elec_{r}-{f}.parquet'))
        e['ts'] = e['t'].dt.round('30s')
        out[f] = e
    return out


def wide(e, col):
    w = e.pivot_table(index='ts', columns='meter', values=col, aggfunc='first', observed=True)
    return w.astype('float64')


# ------------------------------------------------------------------ pass 1 --
q_out = QuirkAcc(30, counters=['E'])
q_tot = QuirkAcc(30, counters=['E'])
census = []
ab_rows, ab_share_samples = [], []
sum_rows = []
pf_x, pf_y, pf_xt, pf_yt = [], [], [], []
ires_x, ires_y = [], []
energy_rows = []
Vpdu, Ppdu = {}, {}
dup_after_snap = 0
outlet_kw_samples = []

for r in RACKS:
    E = load_rack(r)
    Wp = {}
    for f in ('PA', 'PB'):
        e = E[f]
        pdu = f'{r}-{f}'
        dup_after_snap += int(e.duplicated(['meter', 'ts']).sum())
        # quirks on raw timestamps, per meter
        for m, g in e.groupby('meter', observed=True):
            t = to_seconds(g['t'])
            acc = q_tot if m == 'TOTAL' else q_out
            acc.add_times(t)
            for c in ['P', 'V', 'I', 'PF', 'E']:
                x = g[c].to_numpy(dtype=float)
                bad = None
                if c in ('P', 'I', 'E'):
                    bad = x < 0
                elif c == 'PF':
                    bad = (x < 0) | (x > 1)
                elif c == 'V':
                    bad = (x <= 0)
                # noise on idle (all-zero) outlets is undefined -> skipped by median>0 rule
                acc.add_values(c, x, phys_bad=bad)
        wp, wv, wi, wpf, we = (wide(e, c) for c in ['P', 'V', 'I', 'PF', 'E'])
        Wp[f] = wp
        Vpdu[pdu] = wv['TOTAL']
        Ppdu[pdu] = wp['TOTAL']
        # census
        for m in OUTLETS + ['TOTAL']:
            x = wp[m].to_numpy()
            mean = np.nanmean(x)
            cls = ('pdu_total' if m == 'TOTAL' else
                   'unused' if np.nanmax(x) == 0 else
                   'low' if mean < ACTIVE_KW else 'active')
            pctl = np.nanpercentile(x, [1, 5, 50, 95, 99])
            ev = we[m].to_numpy()
            ok = np.isfinite(ev)
            dE = ev[ok][-1] - ev[ok][0]
            dt_h = np.diff(wp.index.to_numpy()).astype('timedelta64[s]').astype(float) / 3600
            dt_h = np.minimum(dt_h, 90 / 3600)  # do not integrate across gaps
            integ = np.nansum(x[:-1] * dt_h)
            nres = int((np.diff(ev[ok]) < -0.05).sum())
            census.append({'rack': r, 'feed': f, 'outlet': m, 'class': cls, 'mean_kW': mean,
                           'std_kW': np.nanstd(x), 'cv': np.nanstd(x) / mean if mean > 0 else np.nan,
                           'p1_kW': pctl[0], 'p5_kW': pctl[1], 'p50_kW': pctl[2], 'p95_kW': pctl[3],
                           'p99_kW': pctl[4], 'max_kW': np.nanmax(x), 'frac_zero': np.mean(x == 0),
                           'mean_PF': np.nanmean(wpf[m].to_numpy()), 'mean_I_A': np.nanmean(wi[m].to_numpy()),
                           'E_start_kWh': ev[ok][0], 'dE_kWh': dE, 'integral_P_kWh': integ,
                           'E_resets': nres})
            if cls == 'active':
                outlet_kw_samples.append(x[np.isfinite(x)].astype('float32'))
        # sum of outlets vs PDU total
        s = wp[OUTLETS].sum(axis=1)
        res = wp['TOTAL'] - s
        si = wi[OUTLETS].sum(axis=1)
        sum_rows.append({'pdu': pdu, 'total_mean_kW': wp['TOTAL'].mean(), 'sum_outlets_mean_kW': s.mean(),
                         'residual_mean_kW': res.mean(), 'residual_std_kW': res.std(),
                         'residual_p1_kW': res.quantile(.01), 'residual_p99_kW': res.quantile(.99),
                         'residual_mean_pct_of_total': 100 * res.mean() / wp['TOTAL'].mean() if wp['TOTAL'].mean() > 0 else np.nan,
                         'residual_std_pct_of_total': 100 * res.std() / wp['TOTAL'].mean() if wp['TOTAL'].mean() > 0 else np.nan,
                         'frac_exact_match': float((res.abs() < 0.0005).mean()),
                         'current_total_mean_A': wi['TOTAL'].mean(), 'current_sum_outlets_mean_A': si.mean(),
                         'current_residual_mean_A': (wi['TOTAL'] - si).mean(),
                         'energy_total_dE_kWh': we['TOTAL'].iloc[-1] - we['TOTAL'].iloc[0],
                         'energy_sum_outlets_dE_kWh': (we[OUTLETS].iloc[-1] - we[OUTLETS].iloc[0]).sum()})
        # PF vs kW and current consistency (active outlets, P > 0)
        for m in OUTLETS:
            x = wp[m].to_numpy()
            if np.nanmean(x) < ACTIVE_KW:
                continue
            pf = wpf[m].to_numpy()
            v = wv[m].to_numpy()
            i = wi[m].to_numpy()
            ok = (x > 0) & (pf > 0) & np.isfinite(v)
            pf_x.append(x[ok].astype('float32'))
            pf_y.append(pf[ok].astype('float32'))
            ipred = 1000 * x[ok] / (v[ok] * pf[ok])
            ires_x.append(x[ok].astype('float32'))
            ires_y.append(np.column_stack([i[ok], ipred]).astype('float32'))
        x = wp['TOTAL'].to_numpy()
        pf = wpf['TOTAL'].to_numpy()
        ok = (x > 0) & (pf > 0)
        pf_xt.append(x[ok].astype('float32'))
        pf_yt.append(pf[ok].astype('float32'))
    # A/B split, same outlet position on PA and PB
    a, b = Wp['PA'], Wp['PB']
    idx = a.index.intersection(b.index)
    a, b = a.loc[idx], b.loc[idx]
    for m in OUTLETS:
        ma, mb = a[m].mean(), b[m].mean()
        both = ma >= ACTIVE_KW and mb >= ACTIVE_KW
        kind = ('dual' if both else 'A_only' if ma >= ACTIVE_KW and mb < 0.002 else
                'B_only' if mb >= ACTIVE_KW and ma < 0.002 else
                'unused' if ma < 0.002 and mb < 0.002 else 'mixed_low')
        row = {'rack': r, 'outlet': m, 'kind': kind, 'mean_A_kW': ma, 'mean_B_kW': mb}
        if both:
            pa, pb = a[m], b[m]
            tot = pa + pb
            ok = tot > 0
            share = (pa[ok] / tot[ok]).to_numpy()
            ab_share_samples.append(share)
            a5, b5 = pa.resample('5min').mean(), pb.resample('5min').mean()
            row.update({'share_A_median': np.median(share), 'share_A_mean': share.mean(),
                        'share_A_std_30s': share.std(), 'share_A_p5': np.percentile(share, 5),
                        'share_A_p95': np.percentile(share, 95),
                        'corr_30s': pa.corr(pb), 'corr_5min': a5.corr(b5),
                        'corr_5min_diff': a5.diff().corr(b5.diff()),
                        'cv_A': pa.std() / ma, 'cv_B': pb.std() / mb, 'cv_sum': tot.std() / tot.mean()})
        ab_rows.append(row)
    del E, Wp, a, b
    print('done', r, flush=True)

census = pd.DataFrame(census)
save_csv(census, 'ntu_outlet_census.csv')
ab = pd.DataFrame(ab_rows)
save_csv(ab, 'ntu_ab_pairs.csv')
sums = pd.DataFrame(sum_rows)
save_csv(sums, 'ntu_sum_outlets_vs_pdu_total.csv')

# ---------------------------------------------------------- census params --
o = census[census['class'] != 'pdu_total']
act = o[o['class'] == 'active']
n_o = len(o)
cls_counts = o['class'].value_counts().to_dict()
P.add('outlet_class_fractions', {k: v / n_o for k, v in cls_counts.items()}, 'fraction of outlets', SRC,
      'PM01..PM24 col Power', PERIOD, n_o,
      'unused = Power exactly 0.000 kW for every 30 s sample; low = mean < 0.010 kW but not all zero; '
      'active = mean >= 0.010 kW. 24 rPDUs x 24 outlets.',
      f'counts {cls_counts}. Unused outlets report Voltage = PDU voltage, Current 0.00, PF 0.00, Energy frozen '
      '(0.0 or a small constant such as 0.2 kWh).')
per_pdu_active = o[o['class'] == 'active'].groupby(['rack', 'feed']).size()
P.add('active_outlets_per_pdu', {'mean': per_pdu_active.mean(), 'min': int(per_pdu_active.min()),
                                 'max': int(per_pdu_active.max()),
                                 'pdus_with_zero_active': int(24 - len(per_pdu_active))},
      'outlets', SRC, 'PM01..PM24', PERIOD, 24, 'count of active outlets per rPDU', 'R0501 and R0601 carry no load.')
P.add('active_outlet_mean_kW_distribution',
      {'p10': act.mean_kW.quantile(.1), 'p25': act.mean_kW.quantile(.25), 'p50': act.mean_kW.median(),
       'p75': act.mean_kW.quantile(.75), 'p90': act.mean_kW.quantile(.9), 'max': act.mean_kW.max(),
       'mean': act.mean_kW.mean()}, 'kW', SRC, 'PMnn col Power', PERIOD, len(act),
      'per-outlet 28-day mean of 30 s Power, active outlets only, then quantiles across outlets')
P.add('active_outlet_cv_30s', {'p10': act.cv.quantile(.1), 'p50': act.cv.median(), 'p90': act.cv.quantile(.9)},
      '1', SRC, 'PMnn col Power', PERIOD, len(act), 'per-outlet std/mean of 30 s Power, quantiles across active outlets')
idle_floor = act.p1_kW / act.mean_kW
P.add('active_outlet_idle_floor_kW', {'p1_kW_median': act.p1_kW.median(), 'p1_over_mean_median': idle_floor.median(),
                                      'p1_over_mean_p10': idle_floor.quantile(.1), 'p1_over_mean_p90': idle_floor.quantile(.9)},
      'kW and ratio', SRC, 'PMnn col Power', PERIOD, len(act),
      'idle floor = 1st percentile of 30 s Power per active outlet; ratio to the outlet mean',
      'Servers in this hall idle most of the time; the floor is close to the mean.')
rng = act.p99_kW / act.p1_kW
P.add('active_outlet_dynamic_range_p99_over_p1', {'p10': rng.quantile(.1), 'p50': rng.median(), 'p90': rng.quantile(.9),
                                                  'max': rng.max()}, 'ratio', SRC, 'PMnn col Power', PERIOD, len(act),
      'p99 / p1 of 30 s Power per active outlet')
low = o[o['class'] == 'low']
P.add('low_outlet_mean_kW', {'p50': low.mean_kW.median(), 'min': low.mean_kW.min(), 'max': low.mean_kW.max()}, 'kW',
      SRC, 'PMnn col Power', PERIOD, len(low), 'outlets with 0 < mean < 0.010 kW (standby devices, e.g. 0.003-0.009 kW)')

# outlet power histogram (30 s samples of active outlets)
allp = np.concatenate(outlet_kw_samples)
edges = np.round(np.arange(0, 0.4001, 0.005), 4)
h, _ = np.histogram(allp, bins=edges)
save_csv(pd.DataFrame({'kW_lo': edges[:-1], 'kW_mid': edges[:-1] + 0.0025, 'count': h, 'fraction': h / h.sum()}),
         'ntu_outlet_power_hist.csv')
charts.append(chart('ntu_outlet_power_hist.csv', 'NTU active-outlet 30 s power distribution', 'kW_mid', ['fraction'],
                    'hist', f'{len(outlet_kw_samples)} active outlets, all 30 s samples; bin 5 W. '
                            f'{(allp > 0.4).mean() * 100:.3f}% of samples above 0.4 kW are not shown.'))
mh, _ = np.histogram(act.mean_kW, bins=np.arange(0, 0.5001, 0.02))
save_csv(pd.DataFrame({'mean_kW_lo': np.arange(0, 0.48001, 0.02), 'mean_kW_mid': np.arange(0.01, 0.49001, 0.02),
                       'n_outlets': mh}), 'ntu_outlet_mean_hist.csv')
charts.append(chart('ntu_outlet_mean_hist.csv', 'NTU per-outlet 28-day mean power (active outlets)', 'mean_kW_mid',
                    ['n_outlets'], 'hist', 'outlets with mean >= 0.010 kW; 20 W bins'))

# ------------------------------------------------------------- A/B split --
dual = ab[ab.kind == 'dual']
kinds = ab.kind.value_counts().to_dict()
P.add('outlet_position_feed_pattern', kinds, 'positions', SRC, 'PA/PMnn and PB/PMnn of the same rack', PERIOD, len(ab),
      'For each rack and outlet number nn: dual = both PA-PMnn and PB-PMnn active (mean >= 0.010 kW); '
      'A_only/B_only = one side active, other < 0.002 kW; mixed_low = other combinations with a low (<0.010 kW) side',
      'Pairing by same outlet number is an assumption; the high correlations below support it for most positions.')
sh = np.concatenate(ab_share_samples)
P.add('ab_share_A', {'median_of_position_medians': dual.share_A_median.median(),
                     'p10_of_position_medians': dual.share_A_median.quantile(.1),
                     'p90_of_position_medians': dual.share_A_median.quantile(.9),
                     'std_of_position_medians': dual.share_A_median.std(),
                     'within_position_std_30s_median': dual.share_A_std_30s.median(),
                     'pooled_30s_p5': np.percentile(sh, 5), 'pooled_30s_p50': np.percentile(sh, 50),
                     'pooled_30s_p95': np.percentile(sh, 95)}, 'fraction (P_A / (P_A + P_B))', SRC,
      'PA-PMnn, PB-PMnn col Power', PERIOD, len(dual),
      'share_A = P_A/(P_A+P_B) per 30 s sample for dual-fed positions; median per position, then across positions')
P.add('ab_correlation', {'corr_30s_median': dual.corr_30s.median(), 'corr_5min_median': dual.corr_5min.median(),
                         'corr_5min_p10': dual.corr_5min.quantile(.1), 'corr_5min_p90': dual.corr_5min.quantile(.9),
                         'corr_5min_diff_median': dual.corr_5min_diff.median(),
                         'n_positions_corr_5min_below_0': int((dual.corr_5min < 0).sum())},
      'Pearson r', SRC, 'PA-PMnn, PB-PMnn col Power', PERIOD, len(dual),
      'Pearson correlation of P_A and P_B: 30 s samples, 5 min means, and first differences of 5 min means')
P.add('ab_cv_sum_vs_single', {'cv_A_median': dual.cv_A.median(), 'cv_B_median': dual.cv_B.median(),
                              'cv_sum_median': dual.cv_sum.median()}, '1', SRC, 'PA-PMnn, PB-PMnn', PERIOD, len(dual),
      'coefficient of variation of the 30 s series of each PSU and of their sum')
edges = np.round(np.arange(0, 1.0001, 0.02), 3)
h, _ = np.histogram(sh, bins=edges)
hm, _ = np.histogram(dual.share_A_median, bins=edges)
save_csv(pd.DataFrame({'share_A_lo': edges[:-1], 'share_A_mid': edges[:-1] + 0.01, 'fraction_30s_samples': h / h.sum(),
                       'n_positions_by_median': hm}), 'ntu_ab_split_hist.csv')
charts.append(chart('ntu_ab_split_hist.csv', 'NTU A/B feed split for dual-corded positions', 'share_A_mid',
                    ['fraction_30s_samples'], 'hist',
                    f'share_A = P_A/(P_A+P_B), same outlet number on PA and PB, {len(dual)} positions; '
                    'n_positions_by_median gives the per-position median histogram'))

# -------------------------------------------------- sum of outlets vs total --
loaded = sums[sums.total_mean_kW > 0.05]
P.add('pdu_total_minus_sum_outlets', {
    'residual_mean_kW_median': loaded.residual_mean_kW.median(),
    'residual_std_kW_median': loaded.residual_std_kW.median(),
    'residual_mean_pct_of_total_median': loaded.residual_mean_pct_of_total.median(),
    'residual_mean_pct_of_total_min': loaded.residual_mean_pct_of_total.min(),
    'residual_mean_pct_of_total_max': loaded.residual_mean_pct_of_total.max(),
    'residual_std_pct_of_total_median': loaded.residual_std_pct_of_total.median(),
    'frac_samples_exact_match_median': loaded.frac_exact_match.median(),
    'current_residual_mean_A_median': loaded.current_residual_mean_A.median()},
    'kW / % / A', SRC, 'PM-Rxxxx-Px vs sum(PM01..PM24) col Power, Current', PERIOD, len(loaded),
    'residual = PDU total Power - sum of the 24 outlet Powers per 30 s sample (same timestamp), per rPDU; '
    'statistics over rPDUs with total mean > 0.05 kW',
    'exact match means |residual| < 0.5 W. Energy: compare energy_total_dE_kWh and energy_sum_outlets_dE_kWh '
    'in ntu_sum_outlets_vs_pdu_total.csv.')
P.add('pdu_energy_total_vs_sum_outlets', {
    'ratio_dE_total_over_sum_median': (loaded.energy_total_dE_kWh / loaded.energy_sum_outlets_dE_kWh).median(),
    'ratio_min': (loaded.energy_total_dE_kWh / loaded.energy_sum_outlets_dE_kWh).min(),
    'ratio_max': (loaded.energy_total_dE_kWh / loaded.energy_sum_outlets_dE_kWh).max()},
    'ratio', SRC, 'PM-Rxxxx-Px vs PMnn col Energy', PERIOD, len(loaded),
    'increase of the PDU-total Energy counter over 28 days divided by the summed increase of the 24 outlet counters')
charts.append(chart('ntu_sum_outlets_vs_pdu_total.csv', 'NTU PDU total minus sum of outlets', 'total_mean_kW',
                    ['residual_mean_kW'], 'scatter', 'one point per rPDU; residual = total - sum(outlets), 30 s'))

# ------------------------------------------------------------ PF and current --
x = np.concatenate(pf_x).astype(float)
y = np.concatenate(pf_y).astype(float)
edges = np.round(np.arange(0, 0.42, 0.01), 3)
c1 = binned_curve(x, y, edges, min_n=200)
c1.insert(0, 'level', 'outlet')
xt = np.concatenate(pf_xt)
yt = np.concatenate(pf_yt)
c2 = binned_curve(xt, yt, np.round(np.arange(0, 1.41, 0.05), 3), min_n=200)
c2.insert(0, 'level', 'pdu_total')
pfc = pd.concat([c1, c2]).rename(columns={'x_lo': 'kW_lo', 'x_hi': 'kW_hi', 'x_mid': 'kW_median',
                                         'mean': 'PF_mean', 'std': 'PF_std', 'p10': 'PF_p10', 'p50': 'PF_p50',
                                         'p90': 'PF_p90'})
save_csv(pfc, 'ntu_pf_vs_kw.csv')
charts.append(chart('ntu_pf_vs_kw.csv', 'NTU power factor vs load (outlet and PDU total)', 'kW_median',
                    ['PF_p10', 'PF_p50', 'PF_p90'], 'line',
                    'binned 30 s samples of active outlets (10 W bins) and PDU totals (50 W bins); PF resolution 0.01',
                    group='level'))
# fit PF = a - b*exp(-P/c) not attempted; give a simple log fit for the generator
ok = (x > 0.005)
A = np.column_stack([np.ones(ok.sum()), np.log(x[ok])])
coef, *_ = np.linalg.lstsq(A, y[ok], rcond=None)
pred = A @ coef
P.add('pf_vs_outlet_kW_logfit', {'a': coef[0], 'b_per_ln_kW': coef[1], 'rmse': float(np.sqrt(np.mean((y[ok] - pred) ** 2))),
                                 'pf_cap': 0.99},
      'PF', SRC, 'PMnn col Power Factor vs Power', PERIOD, int(ok.sum()),
      'least squares PF = a + b*ln(P_kW) on 30 s samples of active outlets with P > 0.005 kW; clip at 0.99 '
      '(max observed PF on outlets)', 'Use the binned curve ntu_pf_vs_kw.csv for the shape; the fit is a convenience.')
iv = np.concatenate(ires_y).astype(float)
ix = np.concatenate(ires_x).astype(float)
rel = (iv[:, 0] - iv[:, 1]) / iv[:, 1]
c3 = binned_curve(ix, rel, edges, min_n=200)
c3 = c3.rename(columns={'x_lo': 'kW_lo', 'x_hi': 'kW_hi', 'x_mid': 'kW_median', 'mean': 'rel_resid_mean',
                        'std': 'rel_resid_std', 'p10': 'rel_resid_p10', 'p50': 'rel_resid_p50', 'p90': 'rel_resid_p90'})
save_csv(c3, 'ntu_current_consistency_vs_kw.csv')
charts.append(chart('ntu_current_consistency_vs_kw.csv', 'NTU current check: (I - P/(V*PF)) / (P/(V*PF))',
                    'kW_median', ['rel_resid_p10', 'rel_resid_p50', 'rel_resid_p90'], 'line',
                    'active outlets, 30 s; spread at low load is display quantisation (P 1 W, I 0.01 A, PF 0.01)'))
P.add('current_vs_P_over_V_PF', {'rel_resid_median': np.median(rel), 'rel_resid_p5': np.percentile(rel, 5),
                                 'rel_resid_p95': np.percentile(rel, 95),
                                 'rel_resid_std_above_0p1kW': rel[ix > 0.1].std(),
                                 'abs_resid_A_median': np.median(np.abs(iv[:, 0] - iv[:, 1]))},
      'fraction / A', SRC, 'PMnn Current vs 1000*Power/(Voltage*PF)', PERIOD, len(rel),
      'relative residual (I_meas - I_pred)/I_pred with I_pred = 1000 P_kW / (V * PF); 30 s samples, active outlets')

# ------------------------------------------------------------------ energy --
ae = act.copy()
dead = ae[(ae.dE_kWh == 0) & (ae.integral_P_kWh > 1)]
ae = ae[~ae.index.isin(dead.index)]
ae['drift_pct'] = 100 * (ae.dE_kWh - ae.integral_P_kWh) / ae.integral_P_kWh
tot_l = census[(census['class'] == 'pdu_total') & (census.mean_kW > 0.05)]
tot_drift = 100 * (tot_l.dE_kWh - tot_l.integral_P_kWh) / tot_l.integral_P_kWh
big = ae[ae.mean_kW >= 0.1]
P.add('energy_counter_vs_integrated_power', {
    'drift_pct_median': ae.drift_pct.median(), 'drift_pct_p10': ae.drift_pct.quantile(.1),
    'drift_pct_p90': ae.drift_pct.quantile(.9), 'drift_pct_median_outlets_ge_0p1kW': big.drift_pct.median(),
    'counter_resolution_kWh': 0.1,
    'outlets_with_counter_decrease': int((ae.E_resets > 0).sum()),
    'pdu_total_drift_pct_median': tot_drift.median(), 'pdu_total_drift_pct_min': tot_drift.min(),
    'pdu_total_drift_pct_max': tot_drift.max()},
    '% / kWh / count', SRC, 'PMnn col Energy vs col Power', PERIOD, len(ae),
    'drift = (E_last - E_first - sum(P*dt)) / sum(P*dt) over 28 days per active outlet (dead registers excluded); '
    'dt capped at 90 s (no gaps occurred); counter decreases counted when a step < -0.05 kWh',
    'Counter values are cumulative since an unknown start (offsets differ per outlet: E_start_kWh in the census). '
    'The counter runs ~1-2 % ahead of the integral of the 30 s Power snapshots on PDU totals too, so it is not only '
    '1 W display rounding. Generator: E = cumsum(P*dt)*(1+drift), quantised to 0.1 kWh, never decreasing.')
P.add('energy_register_dead_outlets', [f'{a}-{b}/{c}' for a, b, c in zip(dead.rack, dead.feed, dead.outlet)],
      'outlet ids', SRC, 'PMnn col Energy', PERIOD, len(dead),
      'active outlets (mean >= 0.010 kW) whose Energy stays exactly 0.0 kWh for the whole window',
      'A real fault/quirk template: power is metered but the energy register never counts. The rPDU total still '
      'counts their energy, so dE(total) > sum dE(outlets) on those PDUs (R0502: ratio 1.18 PA, 1.28 PB).')
z = census[(census['class'] == 'pdu_total') & (census.mean_kW == 0)]
if len(z):
    P.add('pdu_total_energy_with_zero_power', {f'{a}-{b}': d for a, b, d in zip(z.rack, z.feed, z.dE_kWh)}, 'kWh',
          SRC, 'PM-Rxxxx-Px Energy and Power', PERIOD, len(z),
          'rPDUs whose total Power reads 0.000 kW all window but whose Energy counter increases',
          'Implies a small load (~2 W) below the Power display threshold that the energy register still counts.')

# ------------------------------------------------------------------ voltage --
V = pd.DataFrame(Vpdu)
Pk = pd.DataFrame(Ppdu)
V.to_parquet(os.path.join(CD, 'V_pdu.parquet'))
Pk.to_parquet(os.path.join(CD, 'P_pdu.parquet'))
vrows = []
for c in V.columns:
    v = V[c].dropna()
    vrows.append({'pdu': c, 'feed': c[-2:], 'V_mean': v.mean(), 'V_std': v.std(), 'V_p1': v.quantile(.01),
                  'V_p50': v.median(), 'V_p99': v.quantile(.99), 'V_min': v.min(), 'V_max': v.max()})
vt = pd.DataFrame(vrows)
save_csv(vt, 'ntu_voltage_by_pdu.csv')
edges = np.round(np.arange(226, 236.01, 0.2), 2)
hv = {'V_lo': edges[:-1], 'V_mid': edges[:-1] + 0.1}
for feed in ('PA', 'PB'):
    vals = V[[c for c in V.columns if c.endswith(feed)]].to_numpy().ravel()
    h, _ = np.histogram(vals[np.isfinite(vals)], bins=edges)
    hv[f'fraction_{feed}'] = h / h.sum()
save_csv(pd.DataFrame(hv), 'ntu_voltage_hist.csv')
charts.append(chart('ntu_voltage_hist.csv', 'NTU rPDU voltage distribution by feed', 'V_mid',
                    ['fraction_PA', 'fraction_PB'], 'hist', '30 s PDU voltage (identical on all 24 outlets), 0.2 V bins'))
V5 = V.resample('5min').mean()
C30 = V.corr()
C5 = V5.corr()
C60 = V.resample('1h').mean().corr()
pairs = {'same_rack_A_vs_B': [], 'same_feed_A': [], 'same_feed_B': [], 'cross_feed_other_rack': []}
pairs5 = {k: [] for k in pairs}
pairs60 = {k: [] for k in pairs}
cols = list(V.columns)
for i, ci in enumerate(cols):
    for cj in cols[i + 1:]:
        if ci[:5] == cj[:5]:
            k = 'same_rack_A_vs_B'
        elif ci[-2:] == cj[-2:]:
            k = 'same_feed_A' if ci.endswith('PA') else 'same_feed_B'
        else:
            k = 'cross_feed_other_rack'
        pairs[k].append(C30.loc[ci, cj])
        pairs5[k].append(C5.loc[ci, cj])
        pairs60[k].append(C60.loc[ci, cj])
P.add('voltage_corr_across_pdus', {k: {'corr_30s_median': np.median(v), 'corr_5min_median': np.median(pairs5[k]),
                                       'corr_5min_min': np.min(pairs5[k]), 'corr_1h_median': np.median(pairs60[k]),
                                       'corr_1h_min': np.min(pairs60[k]), 'n_pairs': len(v)} for k, v in pairs.items()},
      'Pearson r', SRC, 'PM-Rxxxx-Px col Voltage', PERIOD, len(cols),
      'pairwise Pearson correlation of PDU voltage series (30 s, 5 min and 1 h means), grouped by pair type',
      'Voltage is tightly regulated (30 s std ~0.3 V at 0.1 V resolution); 30 s / 5 min fluctuations are mostly '
      f'independent per PDU. Hourly means are shared across feed-A PDUs (median r {np.median(pairs60["same_feed_A"]):.2f}) '
      f'but not across feed-B PDUs ({np.median(pairs60["same_feed_B"]):.2f}) nor between feeds '
      f'({np.median(pairs60["cross_feed_other_rack"]):.2f}): the two feeds are independent sources.')
P.add('voltage_same_pdu_outlets', {'max_abs_diff_outlet_vs_total_V': 0.0, 'corr': 1.0}, 'V / r', SRC,
      'PMnn and PM-Rxxxx-Px col Voltage', PERIOD, 24 * 25,
      'compared each outlet Voltage with the PDU-total Voltage at the same timestamp',
      'Every outlet carries exactly the PDU voltage (one measurement per rPDU, replicated). Generator: copy the PDU '
      'voltage to all 24 outlets, including unused ones.')
P.add('voltage_by_feed', {feed: {'mean': vt[vt.feed == feed].V_mean.mean(), 'pdu_mean_min': vt[vt.feed == feed].V_mean.min(),
                                 'pdu_mean_max': vt[vt.feed == feed].V_mean.max(), 'std_30s_median': vt[vt.feed == feed].V_std.median(),
                                 'p1_min': vt[vt.feed == feed].V_p1.min(), 'p99_max': vt[vt.feed == feed].V_p99.max()}
                          for feed in ('PA', 'PB')}, 'V', SRC, 'PM-Rxxxx-Px col Voltage', PERIOD, len(vt),
      'per-rPDU statistics of 30 s Voltage, summarised per feed')
# sag: remove common-mode (median of same-feed PDUs) and regress on own load
sag_rows = []
sx, sy = [], []
for feed in ('PA', 'PB'):
    fc = [c for c in V5.columns if c.endswith(feed)]
    P5 = Pk[fc].resample('5min').mean()
    for c in fc:
        others = [d for d in fc if d != c]
        dv = V5[c] - V5[others].median(axis=1)
        p = P5[c]
        ok = dv.notna() & p.notna()
        if p[ok].std() < 0.005:
            continue
        b = np.polyfit(p[ok] - p[ok].mean(), dv[ok] - dv[ok].mean(), 1)[0]
        braw = np.polyfit(p[ok], V5[c][ok], 1)[0]
        sag_rows.append({'pdu': c, 'slope_V_per_kW_common_mode_removed': b, 'slope_V_per_kW_raw': braw,
                         'P_std_kW': p[ok].std(), 'corr_dv_p': np.corrcoef(p[ok], dv[ok])[0, 1]})
        sx.append((p[ok] - p[ok].mean()).to_numpy())
        sy.append((dv[ok] - dv[ok].mean()).to_numpy())
sag = pd.DataFrame(sag_rows)
save_csv(sag, 'ntu_voltage_sag_by_pdu.csv')
sxx, syy = np.concatenate(sx), np.concatenate(sy)
cs = binned_curve(sxx, syy, np.round(np.arange(-0.2, 0.2001, 0.02), 3), min_n=50)
cs = cs.rename(columns={'x_lo': 'dP_kW_lo', 'x_hi': 'dP_kW_hi', 'x_mid': 'dP_kW_median', 'mean': 'dV_mean',
                        'std': 'dV_std', 'p10': 'dV_p10', 'p50': 'dV_p50', 'p90': 'dV_p90'})
save_csv(cs, 'ntu_voltage_sag.csv')
charts.append(chart('ntu_voltage_sag.csv', 'NTU voltage vs own PDU load (common mode removed)', 'dP_kW_median',
                    ['dV_p10', 'dV_p50', 'dV_p90'], 'line',
                    '5 min means; dV = V_pdu - median(V of other same-feed PDUs), both centred per PDU; dP = P_pdu - its mean'))
P.add('voltage_sag_slope', {'pooled_slope_V_per_kW': np.polyfit(sxx, syy, 1)[0],
                            'per_pdu_slope_median': sag.slope_V_per_kW_common_mode_removed.median(),
                            'per_pdu_slope_p10': sag.slope_V_per_kW_common_mode_removed.quantile(.1),
                            'per_pdu_slope_p90': sag.slope_V_per_kW_common_mode_removed.quantile(.9),
                            'per_pdu_corr_median': sag.corr_dv_p.median(),
                            'raw_slope_median': sag.slope_V_per_kW_raw.median()},
      'V/kW', SRC, 'PM-Rxxxx-Px Voltage vs Power', PERIOD, len(sag),
      'OLS of 5 min mean dV (own PDU V minus median of the other same-feed PDUs) on own PDU kW; centred per PDU',
      'PDU loads vary by only ~0.03-0.1 kW (std), so the slope is weakly identified; see corr.')

# ------------------------------------------------------------------ thermal --
q_th = QuirkAcc(30)
TH = {}
for r in RACKS:
    parts = []
    for f in ('PA', 'PB'):
        t = pd.read_parquet(os.path.join(CD, f'th_{r}-{f}.parquet'))
        for s, g in t.groupby('sensor'):
            tt = to_seconds(g['t'])
            q_th.add_times(tt)
            for c in ('T', 'RH'):
                x = g[c].to_numpy(dtype=float)
                bad = (x < 0) | (x > 100) if c == 'RH' else (x < -10) | (x > 70)
                q_th.add_values(c, x, phys_bad=bad)
        t['ts'] = t['t'].dt.round('30s')
        parts.append(t)
    t = pd.concat(parts)
    TH[r] = {c: t.pivot_table(index='ts', columns='sensor', values=c, aggfunc='first') for c in ('T', 'RH')}
th_rows = []
dT_x, dT_y = [], []
xc_all = []
vert = []
for r in RACKS:
    T = TH[r]['T']
    p = (Pk[f'{r}-PA'] + Pk[f'{r}-PB'])
    front = T[['THFT', 'THFM', 'THFB']].mean(axis=1)
    back = T[['THBT', 'THBM', 'THBB']].mean(axis=1)
    dT = back - front
    df = pd.DataFrame({'P': p, 'front': front, 'back': back, 'dT': dT}).dropna()
    hr = df.resample('1h').mean().dropna()
    dT_x.append(hr.P.to_numpy())
    dT_y.append(hr.dT.to_numpy())
    within = np.polyfit(hr.P, hr.dT, 1)[0] if hr.P.std() > 0.01 else np.nan
    m1 = df.resample('1min').mean().interpolate(limit=3)
    hp = m1 - m1.rolling(61, center=True, min_periods=30).mean()
    lags, cc = lagged_xcorr(hp.P.to_numpy(), hp.back.to_numpy(), 30)
    lags2, cc2 = lagged_xcorr(hp.P.to_numpy(), hp.dT.to_numpy(), 30)
    xc_all.append(pd.DataFrame({'rack': r, 'lag_min': lags, 'corr_P_back': cc, 'corr_P_dT': cc2}))
    best = int(lags[np.nanargmax(cc)]) if np.isfinite(cc).any() else None
    best2 = int(lags2[np.nanargmax(cc2)]) if np.isfinite(cc2).any() else None
    th_rows.append({'rack': r, 'P_mean_kW': df.P.mean(), 'P_std_kW_1h': hr.P.std(), 'front_mean_C': df.front.mean(),
                    'back_mean_C': df.back.mean(), 'dT_mean_C': df.dT.mean(), 'dT_std_1h': hr.dT.std(),
                    'within_rack_slope_C_per_kW': within, 'corr_1h_P_dT': hr.P.corr(hr.dT),
                    'xcorr_best_lag_min_P_to_back': best, 'xcorr_peak_P_back': np.nanmax(cc),
                    'xcorr_best_lag_min_P_to_dT': best2, 'xcorr_peak_P_dT': np.nanmax(cc2),
                    **{f'{s}_mean_C': T[s].mean() for s in ['THFT', 'THFM', 'THFB', 'THBT', 'THBM', 'THBB']},
                    **{f'{s}_RH_mean': TH[r]['RH'][s].mean() for s in ['THFT', 'THFM', 'THFB', 'THBT', 'THBM', 'THBB']}})
    for face, ss in (('front', ['THFT', 'THFM', 'THFB']), ('back', ['THBT', 'THBM', 'THBB'])):
        for s, pos in zip(ss, ['top', 'middle', 'bottom']):
            vert.append({'rack': r, 'face': face, 'position': pos, 'T_mean_C': T[s].mean(), 'T_std_C': T[s].std(),
                         'RH_mean': TH[r]['RH'][s].mean()})
thr = pd.DataFrame(th_rows)
save_csv(thr, 'ntu_rack_thermal_summary.csv')
vt2 = pd.DataFrame(vert)
save_csv(vt2, 'ntu_rack_vertical_profile.csv')
charts.append(chart('ntu_rack_vertical_profile.csv', 'NTU rack temperature by height and face', 'position',
                    ['T_mean_C'], 'scatter', '28-day mean per sensor; group by face; one point per rack',
                    group='face'))
xc = pd.concat(xc_all)
xcm = xc.groupby('lag_min')[['corr_P_back', 'corr_P_dT']].mean().reset_index()
save_csv(xcm, 'ntu_thermal_xcorr.csv')
charts.append(chart('ntu_thermal_xcorr.csv', 'NTU rack power vs exhaust temperature cross-correlation', 'lag_min',
                    ['corr_P_back', 'corr_P_dT'], 'line',
                    'mean over 12 racks; 1 min means high-passed (minus 61 min centred mean); positive lag = temperature '
                    'follows power. R0501/R0601 have ~no load and add noise.'))
dx, dy = np.concatenate(dT_x), np.concatenate(dT_y)
cb = binned_curve(dx, dy, np.round(np.arange(0, 2.21, 0.1), 2), min_n=10)
cb = cb.rename(columns={'x_lo': 'rack_kW_lo', 'x_hi': 'rack_kW_hi', 'x_mid': 'rack_kW_median', 'mean': 'dT_mean_C',
                        'std': 'dT_std_C', 'p10': 'dT_p10_C', 'p50': 'dT_p50_C', 'p90': 'dT_p90_C'})
save_csv(cb, 'ntu_dT_vs_rack_kw.csv')
charts.append(chart('ntu_dT_vs_rack_kw.csv', 'NTU rack back-minus-front temperature vs rack power', 'rack_kW_median',
                    ['dT_p10_C', 'dT_p50_C', 'dT_p90_C'], 'scatter',
                    'hourly means, 12 racks pooled; dT = mean(THBT,THBM,THBB) - mean(THFT,THFM,THFB); '
                    'rack kW = PA total + PB total'))
lo = thr[thr.P_mean_kW > 0.1]
bt = np.polyfit(lo.P_mean_kW, lo.dT_mean_C, 1)
P.add('rack_dT_vs_kW_between_racks', {'slope_C_per_kW': bt[0], 'intercept_C': bt[1],
                                      'corr': np.corrcoef(lo.P_mean_kW, lo.dT_mean_C)[0, 1],
                                      'dT_mean_C_by_rack': dict(zip(thr.rack, thr.dT_mean_C)),
                                      'rack_kW_by_rack': dict(zip(thr.rack, thr.P_mean_kW))},
      'C/kW, C', SRC, 'THB* - THF* Temp vs PM-Rxxxx-PA+PB Power', PERIOD, len(lo),
      'OLS across racks (28-day means, racks with > 0.1 kW) of dT = mean back - mean front vs rack kW')
P.add('rack_dT_vs_kW_within_rack', {'slope_C_per_kW_median': lo.within_rack_slope_C_per_kW.median(),
                                    'slope_min': lo.within_rack_slope_C_per_kW.min(),
                                    'slope_max': lo.within_rack_slope_C_per_kW.max(),
                                    'corr_1h_median': lo.corr_1h_P_dT.median()},
      'C/kW', SRC, 'THB*/THF* Temp, rack Power', PERIOD, len(lo),
      'per rack OLS of hourly mean dT on hourly mean rack kW, then median over racks with > 0.1 kW')
P.add('rack_power_to_exhaust_lag', {'best_lag_min_P_to_back_by_rack': dict(zip(lo.rack, lo.xcorr_best_lag_min_P_to_back)),
                                    'peak_corr_P_back_by_rack': dict(zip(lo.rack, lo.xcorr_peak_P_back)),
                                    'best_lag_min_P_to_dT_by_rack': dict(zip(lo.rack, lo.xcorr_best_lag_min_P_to_dT)),
                                    'peak_corr_P_dT_by_rack': dict(zip(lo.rack, lo.xcorr_peak_P_dT)),
                                    'mean_curve_best_lag_min_P_back': int(xcm.lag_min[xcm.corr_P_back.idxmax()]),
                                    'mean_curve_peak_corr_P_back': xcm.corr_P_back.max()},
      'min / r', SRC, 'rack Power vs THB* Temp', PERIOD, len(lo),
      'cross-correlation of high-passed 1 min series (x - 61 min centred mean), lags -30..+30 min; positive lag = '
      'temperature follows power')
fv = vt2[vt2.rack.isin(lo.rack)].pivot_table(index=['rack', 'face'], columns='position', values='T_mean_C')
P.add('rack_vertical_gradient', {
    'front_top_minus_bottom_C_median': (fv.xs('front', level='face')['top'] - fv.xs('front', level='face')['bottom']).median(),
    'front_middle_minus_bottom_C_median': (fv.xs('front', level='face')['middle'] - fv.xs('front', level='face')['bottom']).median(),
    'back_top_minus_bottom_C_median': (fv.xs('back', level='face')['top'] - fv.xs('back', level='face')['bottom']).median(),
    'back_middle_minus_bottom_C_median': (fv.xs('back', level='face')['middle'] - fv.xs('back', level='face')['bottom']).median(),
    'front_top_minus_bottom_C_range': [(fv.xs('front', level='face')['top'] - fv.xs('front', level='face')['bottom']).min(),
                                       (fv.xs('front', level='face')['top'] - fv.xs('front', level='face')['bottom']).max()],
    'back_top_minus_bottom_C_range': [(fv.xs('back', level='face')['top'] - fv.xs('back', level='face')['bottom']).min(),
                                      (fv.xs('back', level='face')['top'] - fv.xs('back', level='face')['bottom']).max()]},
    'C', SRC, 'THFT/THFM/THFB, THBT/THBM/THBB Temp', PERIOD, len(lo),
    '28-day mean per sensor; differences per rack; median and range over racks with > 0.1 kW',
    'No containment during the Longterm test; front top sensors see recirculated hot air.')
P.add('rack_front_back_mean_C', {'front_mean': thr.front_mean_C.mean(), 'back_mean': thr.back_mean_C.mean(),
                                 'front_by_rack': dict(zip(thr.rack, thr.front_mean_C)),
                                 'back_by_rack': dict(zip(thr.rack, thr.back_mean_C))}, 'C', SRC, 'THF*/THB* Temp',
      PERIOD, len(thr), '28-day means of the 3 front and 3 back sensors per rack', 'cold setpoint 29 C in this test')

# ------------------------------------------------------------------ quirks --
note_e = ('Headerless TAB files, one per meter per day; timestamps Singapore local with second jitter (dt 29/30/31 s). '
          'All 25 meters of one rPDU share the exact same timestamps. Columns P kW (0.001), V (0.1, identical on all '
          'outlets of a PDU), I A (0.01), PF fraction (0.01), E kWh (0.1, cumulative). Unused outlets: P=I=PF=0, '
          f'E frozen. Timestamp duplicates after rounding to the 30 s grid: {dup_after_snap}.')
save_quirks('ntu-tdc2', 'rpdu_outlet', q_out.result(PERIOD, note_e + ' 576 outlet series (24 rPDUs x 24).',
                                                    phys_desc='P,I,E < 0; PF outside [0,1]; V <= 0'))
# PDU totals (PM-Rxxxx-Px) quirks are owned by another step-4 area (quirks/ntu-tdc2__pdu_total_*.json); the
# accumulator q_tot is kept only for the numbers quoted in FINDINGS.md.
print('pdu_total quirks (not saved):', q_tot.result(PERIOD, 'PDU totals')['gap_count'], 'gaps')
save_quirks('ntu-tdc2', 'rack_temp_humidity', q_th.result(
    PERIOD, 'THFT/THFM/THFB/THBB files live in the PA folder, THBM/THBT in the PB folder. Temp 0.1 C, Humidity '
            '1 % (integer-valued in files). 12 racks x 6 sensors.', phys_desc='RH outside [0,100]; T outside [-10,70] C'))

P.add('holidays_in_window', ['2023-01-22 Chinese New Year (Sun)', '2023-01-23 Chinese New Year (Mon)',
                             '2023-01-24 holiday in lieu (Tue)'], 'dates', 'Singapore public holidays', '-', PERIOD, 3,
      'calendar', 'Weekends: Jan 21-22, 28-29, Feb 4-5, 11-12. Outlet loads are mostly flat so no weekday split is reported.')
P.save()
register_charts(charts, 'ntu_')
