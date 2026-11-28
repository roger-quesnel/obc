"""Google PowerData2019: per power domain (57) and pooled load shapes, steps, quirks.

Input : acquired/google-powerdata-2019/*_pdu*.csv.gz, *_mvpp*.csv.gz (time, cell, pdu,
        measured_power_util, production_power_util, bad_measurement_data, bad_production_power_data)
Time  : per power_trace_documentation.pdf (google/cluster-data, fetched 2026-11-28): `time` = microseconds
        since 600 s before the trace start, trace start = 2019-05-01 00:00 PT; each value is the mean
        of the 5-min interval beginning at `time`. Local time America/Los_Angeles (PDT all month).
Output: synthetic-params/load/google_*.{json,csv}; quirks/google-powerdata-2019__*.json
"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import common as C

SRC = 'Google PowerData2019 (gs://powerdata_2019)'
TZ = 'America/Los_Angeles'
NATIVE = 300.0
T0 = pd.Timestamp('2019-05-01 00:00', tz=TZ)
HOLIDAYS = ['2019-05-27']  # Memorial Day (US)


def main():
    files = sorted(glob.glob(os.path.join(C.ACQ, 'google-powerdata-2019', 'cell*_*.csv.gz')))
    qm = C.QuirkAcc(NATIVE)
    qp = C.QuirkAcc(NATIVE)
    series, prod, rows, how_rows, hist_rows, ccdf_rows = {}, {}, [], [], [], []
    bad_m = bad_p = n_all = 0
    for f in files:
        d = pd.read_csv(f)
        n_all += len(d)
        tsec = (d.time.to_numpy() - 600e6) / 1e6
        qm.add(tsec, d.measured_power_util.to_numpy())
        qp.add(tsec, d.production_power_util.to_numpy())
        bad_m += int(d.bad_measurement_data.sum())
        bad_p += int(d.bad_production_power_data.sum())
        d['t'] = T0 + pd.to_timedelta((d.time - 600_000_000) // 1, unit='us')
        d = d.sort_values('t')
        key = f'cell{d.cell.iloc[0]}_{d.pdu.iloc[0]}'
        s = d.set_index('t').measured_power_util.where(~d.set_index('t').bad_measurement_data)
        series[key] = s
        prod[key] = d.set_index('t').production_power_util.where(~d.set_index('t').bad_production_power_data)
    period = f'{T0.isoformat()} .. 2019-05-31T23:55-07:00 (5-min intervals, PT)'
    C.save_quirks('google-powerdata-2019', 'measured_power_util', qm.result(
        period, 'fraction of domain capacity [0,1], 3 decimals; rows are NOT time-ordered in the CSVs '
                '(non_monotonic_steps counts file-order reversals); includes floor cooling power per the docs.',
        {'bad_measurement_data_true': bad_m, 'rows': n_all}))
    C.save_quirks('google-powerdata-2019', 'production_power_util', qp.result(
        period, 'estimated production share of power (fraction of capacity), derived by Google from CPU usage '
                '(interpolated idle/busy machine power) - a model output, not a meter',
        {'bad_production_power_data_true': bad_p, 'rows': n_all}))

    P = C.Params('google_load_params.json')
    W = pd.DataFrame(series)
    for key in W.columns:
        s = W[key]
        st, hw, hourly, tm = C.load_shape(s, TZ, NATIVE, HOLIDAYS)
        ss10, r10 = C.step_stats(tm, '10min')
        ss60, r60 = C.step_stats(hourly, '1h')
        ssn, rn = C.step_stats(s.tz_convert(TZ), 'native_5min')
        rows.append({'domain': key, 'cell': key.split('_')[0], 'mvpp': 'mvpp' in key,
                     'mean_util': st['mean'], 'max_util_5min': float(s.max()), 'min_util_5min': float(s.min()),
                     'prod_mean_util': float(prod[key].mean()),
                     'weekday_weekend_ratio': st['weekday_weekend_ratio'],
                     'peak_over_mean_hourly': st['peak_over_mean_hourly'], 'peak_over_mean_5min': st['peak_over_mean_native'],
                     'p5_hourly_norm': st['p5_hourly_norm'], 'p95_hourly_norm': st['p95_hourly_norm'],
                     'daily_mean_cv': st['daily_mean_cv'], 'hourly_cv': st['hourly_cv'],
                     'ac_1h': st['autocorr_hourly']['lag_1h'], 'ac_24h': st['autocorr_hourly']['lag_24h'],
                     'ac_168h': st['autocorr_hourly']['lag_168h'],
                     'diurnal_amplitude_weekday': st['diurnal_amplitude_weekday'],
                     'diurnal_peak_hour_weekday': st['diurnal_peak_hour_weekday'],
                     'diurnal_trough_hour_weekday': st['diurnal_trough_hour_weekday'],
                     'p1_over_max_10min': st['idle_floor_p1_over_max_sub'],
                     'step5_std': ssn['std'], 'step10_std': ss10['std'], 'step60_std': ss60['std'],
                     'step10_gt0.05_per_day': ss10['abs_exceed_per_day']['gt_0.05'],
                     'step10_gt0.1_per_day': ss10['abs_exceed_per_day']['gt_0.1'],
                     'step10_gt0.2_per_day': ss10['abs_exceed_per_day']['gt_0.2'],
                     'step10_q0.999_abs': float(r10.abs().quantile(0.999))})
        hw.insert(0, 'series', key)
        how_rows.append(hw)
    dom = pd.DataFrame(rows)
    C.save_csv(dom, 'google_per_domain_stats.csv')
    qcols = [c for c in dom.columns if c not in ('domain', 'cell', 'mvpp')]
    spread = {c: {f'p{int(q*100)}': float(dom[c].quantile(q)) for q in (0, 0.05, 0.25, 0.5, 0.75, 0.95, 1.0)} for c in qcols}
    P.add('google.domain.stat_spread', spread, 'per-stat', SRC, 'measured_power_util (57 domains)', period, len(dom),
          'quantiles across the 57 power domains of each per-domain statistic (load_shape definitions, normalised to each domain mean); '
          'mean_util etc. in fraction of domain capacity', f'bad_measurement_data rows masked ({bad_m} of {n_all} flagged)')

    # pooled: equal-weight mean of utilisation across domains (capacities are not published)
    pooled = W.mean(axis=1, skipna=True)
    st, hw, hourly, tm = C.load_shape(pooled, TZ, NATIVE, HOLIDAYS)
    pts = 'mean of measured_power_util over 57 domains (equal weight)'
    C.shape_params(P, st, SRC, pts, period, int(pooled.notna().sum()), TZ, 'google.pooled',
                   'Memorial Day 2019-05-27 excluded from weekday group')
    hw.insert(0, 'series', 'pooled_mean_57')
    how_rows.append(hw)
    for m, lab in ((pooled.tz_convert(TZ), 'native_5min'), (tm, '10min'), (hourly, '1h')):
        so, r = C.step_stats(m, lab)
        C.step_params(P, so, SRC, pts, period, 'google.pooled')
        h, c = C.step_hist_rows(r, 'google.pooled', lab)
        hist_rows.append(h)
        ccdf_rows.append(c)
    # pooled steps over all individual domains (10 min), for per-domain generator noise
    allr = []
    for key in W.columns:
        _, r = C.step_stats(C.bin_means(W[key].tz_convert(TZ), '10min', NATIVE), '10min')
        allr.append(r)
    allr = pd.concat(allr)
    so = {'lag': '10min'}
    a = allr.abs()
    P.add('google.domain.steps_10min_pooled_over_domains',
          {'std': float(allr.std()), 'quantiles': {f'q{q:g}': float(allr.quantile(q)) for q in C.STEP_Q},
           'abs_exceed_fraction': {f'gt_{t:g}': float((a > t).mean()) for t in C.STEP_THRESH}},
          'fraction (dP/P_prev)', SRC, 'measured_power_util, each of 57 domains', period, int(len(allr)),
          'relative change between consecutive 10-min means of each domain, all domains pooled')
    h, c = C.step_hist_rows(allr, 'google.each_domain_pooled', '10min')
    hist_rows.append(h)
    ccdf_rows.append(c)
    # weekday/weekend: fraction of domains with ratio > 1
    P.add('google.domain.weekday_weekend_ratio_fraction_gt1', float((dom.weekday_weekend_ratio > 1).mean()), 'fraction',
          SRC, 'measured_power_util', period, len(dom), 'share of domains whose weekday mean exceeds weekend mean')
    P.add('google.domain.utilisation_level', {f'p{int(q*100)}': float(dom.mean_util.quantile(q)) for q in (0, 0.25, 0.5, 0.75, 1)},
          'fraction of capacity', SRC, 'measured_power_util', period, len(dom), 'quantiles across domains of the monthly mean utilisation')
    P.add('google.domain.production_share', float((dom.prod_mean_util / dom.mean_util).median()), 'ratio', SRC,
          'production_power_util / measured_power_util', period, len(dom), 'median across domains of monthly means ratio')
    W10 = W.tz_convert(TZ).resample('10min').mean()
    cm = W10.corr().to_numpy()
    cells = np.array([k.split('_')[0] for k in W.columns])
    iu = np.triu_indices(len(cells), 1)
    same = cells[iu[0]] == cells[iu[1]]
    pr = cm[iu]
    P.add('google.domain.pairwise_corr_10min', {'same_cell_median': float(np.nanmedian(pr[same])),
                                                'different_cell_median': float(np.nanmedian(pr[~same])),
                                                'same_cell_p10_p90': [float(np.nanpercentile(pr[same], 10)), float(np.nanpercentile(pr[same], 90))],
                                                'n_same_pairs': int(same.sum()), 'n_diff_pairs': int((~same).sum())},
          'Pearson r', SRC, 'measured_power_util', period, int(len(pr)), 'pairwise correlation of 10-min means between power domains')
    P.save()
    C.save_csv(pd.concat(how_rows, ignore_index=True), 'google_how_profiles.csv')
    C.save_csv(pd.concat(hist_rows, ignore_index=True), 'google_step_hist.csv')
    C.save_csv(pd.concat(ccdf_rows, ignore_index=True), 'google_step_ccdf.csv')
    C.register_charts([
        C.chart('google_how_profiles.csv', 'Google PowerData2019 hour-of-week profile per power domain and pooled',
                'hour_of_week', ['mean_norm', 'p5_10min_norm', 'p95_10min_norm'], 'line',
                'hour 0 = Monday 00:00 PT; 57 domains + pooled_mean_57; each normalised to its own May-2019 mean', 'series'),
        C.chart('google_per_domain_stats.csv', 'Google: per-domain weekday/weekend ratio vs mean utilisation', 'mean_util',
                ['weekday_weekend_ratio'], 'scatter', 'one point per domain', 'cell'),
        C.chart('google_step_hist.csv', 'Google distribution of relative load steps dP/P', 'dP_over_P_bin_center',
                ['fraction_of_steps'], 'hist', 'filter by lag; each_domain_pooled = all domains individually', 'series_lag'),
        C.chart('google_step_ccdf.csv', 'Google tail of |dP/P|', 'abs_dP_over_P_threshold', ['fraction_exceeding'],
                'line', 'log-x suggested; filter by lag', 'series_lag'),
    ], 'google_')
    print(dom.describe().T.to_string())


if __name__ == '__main__':
    main()
