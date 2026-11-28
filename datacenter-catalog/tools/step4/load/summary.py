"""Cross-source summary of the load-shape parameters written by the other load scripts.

Reads synthetic-params/load/*_load_params.json and *_how_profiles.csv / *_step_ccdf.csv; writes
load_summary_by_series.csv, load_how_headline.csv, load_step_ccdf_10min_headline.csv and chart entries.
Run after the per-source scripts.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd

import common as C

HEAD = [  # (label, params prefix, how file, how series, ccdf file, ccdf series)
    ('ORFEO hall total (195 outlets)', 'orfeo.hall_total', 'orfeo_how_profiles.csv', 'hall_total', 'orfeo_step_ccdf.csv', 'orfeo.hall_total'),
    ('NTU TDC2 IT total (24 PDUs, longterm test)', 'ntu.it_total', 'ntu_how_profiles.csv', 'it_total', 'ntu_step_ccdf.csv', 'ntu.it_total'),
    ('Google PowerData2019 pooled (57 domains)', 'google.pooled', 'google_how_profiles.csv', 'pooled_mean_57', 'google_step_ccdf.csv', 'google.pooled'),
    ('CINECA M100 Tot_ict June 2021', 'cineca.21-06.Tot_ict', 'cineca_how_profiles.csv', '21-06_Tot_ict', 'cineca_step_ccdf.csv', 'cineca.21-06.Tot_ict'),
    ('CINECA M100 Tot_ict January 2022', 'cineca.22-01.Tot_ict', 'cineca_how_profiles.csv', '22-01_Tot_ict', 'cineca_step_ccdf.csv', 'cineca.22-01.Tot_ict'),
    ('LRZ CooLMUC-3 3 racks', 'lrz.hall_3racks', 'lrz_how_profiles.csv', 'hall_3racks', 'lrz_step_ccdf.csv', 'lrz.hall_3racks'),
    ('INL C3 2025', 'inl.2025', 'inl_how_profiles.csv', 'year_2025', None, None),
    ('Frontier compute 2023', 'frontier.compute', 'frontier_how_profiles.csv', 'compute_power_2023', 'frontier_step_ccdf.csv', 'frontier.compute'),
]


def main():
    params = {}
    for f in sorted(os.listdir(C.OUT)):
        if f.endswith('_load_params.json'):
            for p in json.load(open(os.path.join(C.OUT, f))):
                params[p['name']] = p
    rows, hows, ccdfs = [], [], []
    for label, pre, hf, hs, cf, cs in HEAD:
        g = lambda k: params.get(f'{pre}.{k}', {}).get('value')  # noqa
        pk, env, idle, ac, di = g('peak_over_mean'), g('envelope_p5_p95'), g('idle_floor'), g('autocorr'), g('diurnal')
        sub = [k for k in (pk or {}) if k not in ('hourly', 'native')]
        sub = sub[0] if sub else 'hourly'
        s10 = g('steps_10min') or {}
        s1h = g('steps_1h') or {}
        rows.append({
            'series': label, 'params_prefix': pre, 'period': params.get(f'{pre}.mean', {}).get('period'),
            'weekday_weekend_ratio': g('weekday_weekend_ratio'),
            'peak_over_mean_hourly': (pk or {}).get('hourly'), 'peak_over_mean_native': (pk or {}).get('native'),
            'p5_hourly_norm': (env or {}).get('hourly', [None, None])[0], 'p95_hourly_norm': (env or {}).get('hourly', [None, None])[1],
            'daily_mean_cv': g('daily_mean_cv'), 'hourly_cv': g('hourly_cv'),
            'ac_1h': (ac or {}).get('lag_1h'), 'ac_24h': (ac or {}).get('lag_24h'), 'ac_168h': (ac or {}).get('lag_168h'),
            'diurnal_amplitude_weekday': (di or {}).get('amplitude_weekday'),
            'diurnal_peak_hour_weekday': (di or {}).get('peak_hour_weekday'),
            'idle_floor_p1_over_max_pct': 100 * idle['p1_over_max'] if idle else None,
            'idle_floor_resolution': sub,
            'step10_std': s10.get('std'), 'step10_gt0.2_per_day': (s10.get('abs_exceed_per_day') or {}).get('gt_0.2'),
            'step10_gt0.1_per_day': (s10.get('abs_exceed_per_day') or {}).get('gt_0.1'),
            'step1h_std': s1h.get('std'), 'step1h_gt0.2_per_day': (s1h.get('abs_exceed_per_day') or {}).get('gt_0.2'),
        })
        h = pd.read_csv(os.path.join(C.OUT, hf))
        h = h[h.series == hs][['hour_of_week', 'mean_norm']].copy()
        h.insert(0, 'source', label)
        hows.append(h)
        if cf:
            c = pd.read_csv(os.path.join(C.OUT, cf))
            c = c[(c.series == cs) & (c.lag == '10min')][['abs_dP_over_P_threshold', 'fraction_exceeding']].copy()
            c.insert(0, 'source', label)
            ccdfs.append(c)
    S = pd.DataFrame(rows)
    C.save_csv(S, 'load_summary_by_series.csv')
    C.save_csv(pd.concat(hows, ignore_index=True), 'load_how_headline.csv')
    C.save_csv(pd.concat(ccdfs, ignore_index=True), 'load_step_ccdf_10min_headline.csv')
    C.register_charts([
        C.chart('load_how_headline.csv', 'Hour-of-week load profile, headline series of each source', 'hour_of_week',
                ['mean_norm'], 'line', 'each normalised to its own period mean; local time of each site; hour 0 = Monday 00:00', 'source'),
        C.chart('load_step_ccdf_10min_headline.csv', 'Tail of 10-min |dP/P| by source', 'abs_dP_over_P_threshold',
                ['fraction_exceeding'], 'line', 'log-log suggested; Frontier power is a 15-min source held on 10 min', 'source'),
        C.chart('load_summary_by_series.csv', 'Idle floor (p1/max of 10-min means, %) by source', 'series',
                ['idle_floor_p1_over_max_pct'], 'step', 'INL uses hourly values'),
    ], 'load_')
    print(S.T.to_string())


if __name__ == '__main__':
    main()
