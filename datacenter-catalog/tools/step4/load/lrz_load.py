"""LRZ HPC-ODA CooLMUC-3: rack power (sum of the 15 powerXnn channels per rack) load shapes and steps.

Input : acquired/lrz-hpc-oda/rackN/rackN.power{A,B,C}{01..05}.csv (Time Unix ns UTC, Value; 10 s).
Units : not documented; W assumed (crosswalk, 'inferred'). Shapes use Europe/Berlin local time.
Window: 2019-12-14..12-31 (18 days). Holidays in window: 24 Dec (Christmas Eve, de facto), 25-26 Dec (public),
        31 Dec (New Year's Eve, de facto); 23 Dec - 6 Jan is the Bavarian school/university break.
Output: synthetic-params/load/lrz_*.{json,csv}
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import common as C

SRC = 'LRZ HPC-ODA CooLMUC-3 infrastructure (Zenodo 4671477)'
TZ = 'Europe/Berlin'
NATIVE = 10.0
HOLIDAYS = ['2019-12-24', '2019-12-25', '2019-12-26', '2019-12-31']
CH = [f'power{a}{i:02d}' for a in 'ABC' for i in range(1, 6)]


def main():
    P = C.Params('lrz_load_params.json')
    how_rows, hist_rows, ccdf_rows, chrows = [], [], [], []
    racks = {}
    for r in ('rack0', 'rack1', 'rack2'):
        cols = {}
        for ch in CH:
            d = pd.read_csv(os.path.join(C.ACQ, 'lrz-hpc-oda', r, f'{r}.{ch}.csv'))
            s = pd.Series(d.Value.to_numpy(dtype='float32'), index=pd.to_datetime(d.Time, unit='ns', utc=True))
            cols[ch] = s
        W = pd.DataFrame(cols)
        racks[r] = W.sum(axis=1, min_count=len(CH))
        for ch in CH:
            s = W[ch]
            st, _, _, tm = C.load_shape(s, TZ, NATIVE, HOLIDAYS)
            ss, _ = C.step_stats(tm, '10min')
            chrows.append({'rack': r, 'channel': ch, 'mean_W': float(s.mean()), 'min_W': float(s.min()), 'max_W': float(s.max()),
                           'hourly_cv': st['hourly_cv'], 'peak_over_mean_hourly': st['peak_over_mean_hourly'],
                           'p1_over_max_10min': st['idle_floor_p1_over_max_sub'], 'ac_1h': st['autocorr_hourly']['lag_1h'],
                           'ac_24h': st['autocorr_hourly']['lag_24h'], 'step10_std': ss['std'],
                           'step10_gt0.2_per_day': ss['abs_exceed_per_day']['gt_0.2']})
        # correlation between channels of the same rack (10-min means)
        W10 = W.resample('10min').mean()
        cc = W10.corr().to_numpy()
        chrows[-1]['_rack_corr_median'] = float(np.median(cc[np.triu_indices(len(CH), 1)]))
    chd = pd.DataFrame(chrows)
    C.save_csv(chd.drop(columns=['_rack_corr_median']), 'lrz_per_channel_stats.csv')
    period = '2019-12-14T00:00:10Z .. 2019-12-31T22:59:50Z'
    hall = sum(racks.values())
    for name, s in list(racks.items()) + [('hall_3racks', hall)]:
        pts = (f'{name}.powerA01..C05 (15 channels) summed' if name != 'hall_3racks'
               else 'rack0..2 powerA01..C05 (45 channels) summed')
        st, hw, hourly, tm = C.load_shape(s, TZ, NATIVE, HOLIDAYS)
        C.shape_params(P, st, SRC, pts, period, int(s.notna().sum()), TZ, f'lrz.{name}',
                       'holidays excluded from weekday group: 12-24, 12-25, 12-26, 12-31; 23 Dec - 6 Jan is a university break, '
                       'so 7 of the 12 weekdays fall in it; 168 h autocorrelation rests on ~11 days of overlap')
        hw.insert(0, 'series', name)
        how_rows.append(hw)
        for m, lab in ((s.tz_convert(TZ), 'native_10s'), (C.bin_means(s.tz_convert(TZ), '1min', NATIVE), '1min'),
                       (tm, '10min'), (hourly, '1h')):
            so, r_ = C.step_stats(m, lab)
            C.step_params(P, so, SRC, pts, period, f'lrz.{name}')
            h, c = C.step_hist_rows(r_, f'lrz.{name}', lab)
            hist_rows.append(h)
            ccdf_rows.append(c)
    qcols = ['mean_W', 'hourly_cv', 'peak_over_mean_hourly', 'p1_over_max_10min', 'ac_1h', 'ac_24h', 'step10_std',
             'step10_gt0.2_per_day']
    P.add('lrz.channel.stat_distribution', {c: {f'p{int(q*100)}': float(chd[c].quantile(q)) for q in (0, 0.25, 0.5, 0.75, 1)}
                                            for c in qcols}, 'per-stat', SRC, 'rackN.powerA01..C05', period, len(chd),
          'quantiles across the 45 channels of each per-channel statistic (W assumed)')
    P.add('lrz.channel.within_rack_corr_median', {r: float(v) for r, v in zip(chd.rack[chd._rack_corr_median.notna()],
                                                                            chd._rack_corr_median.dropna())},
          'Pearson r', SRC, 'rackN.powerA01..C05', period, 15, 'median pairwise correlation of 10-min means between the 15 channels of a rack')
    rr = pd.DataFrame({k: C.bin_means(v, '10min', NATIVE) for k, v in racks.items()}).corr()
    P.add('lrz.rack.between_rack_corr', rr.to_dict(), 'Pearson r', SRC, 'rack sums', period, 3,
          'correlation of 10-min means of rack sums')
    P.save()
    C.save_csv(pd.concat(how_rows, ignore_index=True), 'lrz_how_profiles.csv')
    C.save_csv(pd.concat(hist_rows, ignore_index=True), 'lrz_step_hist.csv')
    C.save_csv(pd.concat(ccdf_rows, ignore_index=True), 'lrz_step_ccdf.csv')
    hh = pd.DataFrame({k: C.bin_means(v.tz_convert(TZ), '1h', NATIVE) / 1000.0 for k, v in racks.items()})
    hh.columns = [f'{c}_kW' for c in hh.columns]
    hh = hh.rename_axis('hour_local').reset_index()
    hh['hour_local'] = hh.hour_local.astype(str)
    C.save_csv(hh, 'lrz_hourly_rack_power.csv')
    C.register_charts([
        C.chart('lrz_how_profiles.csv', 'LRZ CooLMUC-3 hour-of-week rack power (18 days, Dec 2019)', 'hour_of_week',
                ['mean_norm', 'p5_10min_norm', 'p95_10min_norm'], 'line',
                'hour 0 = Monday 00:00 Europe/Berlin; only 2-3 samples per hour-of-week bin; Christmas break included', 'series'),
        C.chart('lrz_hourly_rack_power.csv', 'LRZ hourly rack power (sum of 15 powerXnn channels)', 'hour_local',
                ['rack0_kW', 'rack1_kW', 'rack2_kW'], 'line', 'W assumed for raw values'),
        C.chart('lrz_step_hist.csv', 'LRZ distribution of relative rack-power steps dP/P', 'dP_over_P_bin_center',
                ['fraction_of_steps'], 'hist', 'filter by lag', 'series_lag'),
        C.chart('lrz_step_ccdf.csv', 'LRZ tail of |dP/P|', 'abs_dP_over_P_threshold', ['fraction_exceeding'], 'line',
                'log-x suggested; filter by lag', 'series_lag'),
    ], 'lrz_')


if __name__ == '__main__':
    main()
