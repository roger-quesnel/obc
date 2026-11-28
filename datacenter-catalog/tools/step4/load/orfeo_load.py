"""ORFEO (Trieste) outlet power: hall-total and per-outlet load shapes and steps.

Input : acquired/orfeo/pdu_power_*.parquet (timestamp UTC, pdu, port, outlet_num,
        connected_device, value_W; 195 outlets, 30 s, 2026-03-02..03-29).
Output: synthetic-params/load/orfeo_*.{json,csv}
Local time Europe/Rome (UTC+1 for the whole window; DST starts 2026-03-29 01:00 UTC,
after the last sample). No Italian national holiday in the window.
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import common as C

SRC = 'ORFEO (Zenodo 19456383) pdu_power'
TZ = 'Europe/Rome'
NATIVE = 30.0


def device_class(dev):
    d = dev.lower()
    if re.match(r'(genoa|epyc|fat|thin)', d):
        return 'cpu_compute'
    if re.match(r'(dgx|gpu)', d):
        return 'gpu_compute'
    if re.match(r'(ceph|disk|powervault|nfs)', d):
        return 'storage'
    if re.match(r'(inband|outband|infiniband|pfsense)', d):
        return 'network'
    return 'infra_virt'  # pve, kub, k0x, kdevel, ondemand


def read_all():
    cache = os.path.join(C.CACHE, 'orfeo_wide.parquet')
    meta_cache = os.path.join(C.CACHE, 'orfeo_meta.csv')
    if os.path.exists(cache) and os.path.exists(meta_cache):
        return pd.read_parquet(cache), pd.read_csv(meta_cache, dtype=str)
    files = sorted(glob.glob(os.path.join(C.ACQ, 'orfeo', 'pdu_power_*.parquet')))
    blocks, meta = [], None
    spread_max = 0.0
    for f in files:
        d = pd.read_parquet(f, columns=['timestamp', 'pdu', 'port', 'outlet_num', 'connected_device', 'value_W'])
        d['oid'] = d.pdu + '|' + d.port + '|' + d.outlet_num
        if meta is None:
            meta = d[['oid', 'pdu', 'port', 'outlet_num', 'connected_device']].drop_duplicates('oid')
        d = d.sort_values(['oid', 'timestamp'])
        d['k'] = d.groupby('oid').cumcount()
        sp = d.groupby('k').timestamp.agg(['min', 'max'])
        spread_max = max(spread_max, (sp['max'] - sp['min']).dt.total_seconds().max())
        w = d.pivot(index='k', columns='oid', values='value_W').astype('float32')
        w.index = sp['min']
        blocks.append(w)
        print(os.path.basename(f), w.shape)
    wide = pd.concat(blocks).sort_index()
    print('max within-poll timestamp spread across outlets (s):', spread_max)
    wide.columns = wide.columns.astype(str)
    wide.to_parquet(cache)
    meta.to_csv(meta_cache, index=False)
    return wide, meta


def main():
    wide, meta = read_all()
    meta = meta.set_index('oid').loc[wide.columns]
    meta['device_class'] = [device_class(x) for x in meta.connected_device]
    period = f'{wide.index[0].isoformat()} .. {wide.index[-1].isoformat()} (UTC)'
    pts = 'value_W (all 195 outlets: pdu|port|outlet_num)'
    P = C.Params('orfeo_load_params.json')
    hist_rows, ccdf_rows, how_rows = [], [], []

    # ---------------- hall total
    tot = wide.sum(axis=1, min_count=len(wide.columns))
    st, hw, hourly, tenmin = C.load_shape(tot, TZ, NATIVE)
    C.shape_params(P, st, SRC, pts, period, int(tot.notna().sum()), TZ, 'orfeo.hall_total',
                   'no national holiday in window (19 Mar St Joseph is not a holiday in Italy)')
    hw.insert(0, 'series', 'hall_total')
    how_rows.append(hw)
    for rule, lab in (('30s', 'native_30s'), ('10min', '10min'), ('1h', '1h')):
        m = tot.tz_convert(TZ) if rule == '30s' else C.bin_means(tot.tz_convert(TZ), rule, NATIVE)
        so, r = C.step_stats(m, lab)
        C.step_params(P, so, SRC, pts, period, 'orfeo.hall_total')
        h, c = C.step_hist_rows(r, 'orfeo.hall_total', lab)
        hist_rows.append(h)
        ccdf_rows.append(c)
    print('hall', {k: st[k] for k in ('mean', 'weekday_weekend_ratio', 'peak_over_mean_hourly', 'daily_mean_cv')})

    # ---------------- per device class
    for cls, cols in meta.groupby('device_class').groups.items():
        s = wide[list(cols)].sum(axis=1, min_count=len(cols))
        stc, hwc, _, tm = C.load_shape(s, TZ, NATIVE)
        C.shape_params(P, stc, SRC, f'value_W, {len(cols)} outlets of class {cls}', period, int(s.notna().sum()),
                       TZ, f'orfeo.class.{cls}')
        so, r = C.step_stats(tm, '10min')
        C.step_params(P, so, SRC, f'{len(cols)} outlets of class {cls}', period, f'orfeo.class.{cls}')
        h, c = C.step_hist_rows(r, f'orfeo.class.{cls}', '10min')
        hist_rows.append(h)
        ccdf_rows.append(c)
        hwc.insert(0, 'series', f'class_{cls}')
        how_rows.append(hwc)

    # ---------------- per outlet
    rows = []
    for oid in wide.columns:
        s = wide[oid]
        m = meta.loc[oid]
        mean_w = float(s.mean())
        rec = {'oid': oid, 'pdu': m.pdu, 'port': m.port, 'outlet_num': m.outlet_num,
               'connected_device': m.connected_device, 'device_class': m.device_class,
               'mean_W': mean_w, 'max_W': float(s.max()), 'min_W': float(s.min()),
               'p1_W': float(s.quantile(0.01)), 'p99_W': float(s.quantile(0.99))}
        if mean_w >= 5:
            so_, hw_, hr_, tm_ = C.load_shape(s, TZ, NATIVE)
            ss, _ = C.step_stats(tm_, '10min')
            rec.update({'weekday_weekend_ratio': so_['weekday_weekend_ratio'],
                        'peak_over_mean_hourly': so_['peak_over_mean_hourly'],
                        'peak_over_mean_native': so_['peak_over_mean_native'],
                        'daily_mean_cv': so_['daily_mean_cv'], 'hourly_cv': so_['hourly_cv'],
                        'ac_1h': so_['autocorr_hourly']['lag_1h'], 'ac_24h': so_['autocorr_hourly']['lag_24h'],
                        'ac_168h': so_['autocorr_hourly']['lag_168h'],
                        'diurnal_amplitude_weekday': so_['diurnal_amplitude_weekday'],
                        'p1_over_max_10min': so_['idle_floor_p1_over_max_sub'],
                        'step10_std': ss['std'], 'step10_gt0.2_per_day': ss['abs_exceed_per_day']['gt_0.2']})
        rows.append(rec)
    po = pd.DataFrame(rows)

    def cat(r):
        if r.mean_W < 5:
            return 'near_zero(<5W)'
        if r.hourly_cv < 0.02:
            return 'flat(hourly_cv<2%)'
        if r.hourly_cv < 0.10:
            return 'mild(2-10%)'
        return 'variable(>=10%)'
    po['category'] = po.apply(cat, axis=1)
    C.save_csv(po, 'orfeo_per_outlet_stats.csv')
    cats = po.category.value_counts()
    P.add('orfeo.outlet.category_fractions', (cats / len(po)).to_dict(), 'fraction of outlets', SRC, pts, period,
          len(po), 'near_zero: mean<5 W; flat: hourly-mean CV<2%; mild: 2-10%; variable: >=10% (CV = std/mean of hourly means)',
          'near-zero outlets are idle/unused or standby PSUs (e.g. second PSU of a pair reading 0-4 W)')
    P.add('orfeo.outlet.category_counts', cats.to_dict(), 'outlets', SRC, pts, period, len(po), 'as above')
    act = po[po.mean_W >= 5]
    qcols = ['mean_W', 'weekday_weekend_ratio', 'peak_over_mean_hourly', 'peak_over_mean_native', 'daily_mean_cv',
             'hourly_cv', 'ac_1h', 'ac_24h', 'ac_168h', 'diurnal_amplitude_weekday', 'p1_over_max_10min', 'step10_std',
             'step10_gt0.2_per_day']
    dist = {c: {f'p{int(q*100)}': float(act[c].quantile(q)) for q in (0.05, 0.25, 0.5, 0.75, 0.95)} for c in qcols}
    P.add('orfeo.outlet.stat_distribution', dist, 'per-stat (see load_shape)', SRC, pts, period, len(act),
          'quantiles across outlets with mean>=5 W of each per-outlet statistic (same definitions as hall_total)')
    bycls = act.groupby('device_class')[['mean_W', 'hourly_cv', 'weekday_weekend_ratio', 'peak_over_mean_hourly',
                                         'p1_over_max_10min', 'daily_mean_cv']].median()
    bycls['n_outlets_active'] = act.groupby('device_class').size()
    bycls['n_outlets_all'] = po.groupby('device_class').size()
    P.add('orfeo.outlet.median_by_device_class', bycls.T.to_dict(), 'mixed', SRC, pts, period, len(act),
          'median over active outlets (mean>=5 W) per device class; classes from connected_device name')
    P.add('orfeo.outlet.mean_W_distribution_all', {f'p{q}': float(po.mean_W.quantile(q / 100)) for q in (5, 10, 25, 50, 75, 90, 95)},
          'W', SRC, pts, period, len(po), 'quantiles of per-outlet mean power over all 195 outlets')
    share = po.groupby('device_class').mean_W.sum() / po.mean_W.sum()
    P.add('orfeo.class_share_of_hall_power', share.to_dict(), 'fraction', SRC, pts, period, len(po),
          'sum of outlet means per class / sum over all outlets')
    # how many outlets are flat or near-zero vs share of power
    P.add('orfeo.outlet.power_share_by_category', (po.groupby('category').mean_W.sum() / po.mean_W.sum()).to_dict(),
          'fraction of hall power', SRC, pts, period, len(po), 'sum of outlet means per category / total')

    # ---------------- correlation structure (10-min means of active outlets)
    actv = po[po.mean_W >= 5].oid.tolist()
    W10 = wide[actv].tz_convert(TZ).resample('10min').mean()
    cm = W10.corr().to_numpy()
    iu = np.triu_indices(len(actv), 1)
    pair = cm[iu]
    pair = pair[np.isfinite(pair)]
    cls = meta.loc[actv, 'device_class'].to_numpy()
    same = (cls[iu[0]] == cls[iu[1]])[np.isfinite(cm[iu])]
    P.add('orfeo.outlet.pairwise_corr_10min', {
        'all_pairs': {f'p{q}': float(np.percentile(pair, q)) for q in (10, 25, 50, 75, 90)},
        'same_class_median': float(np.median(pair[same])), 'different_class_median': float(np.median(pair[~same]))},
        'Pearson r', SRC, pts, period, int(len(pair)), 'pairwise correlation of 10-min means between active outlets (mean >= 5 W)')
    # devices fed from more than one outlet (A/B feeds or multiple PSUs): correlation and power split
    drows = []
    for dev, g in meta.loc[actv].groupby('connected_device'):
        if len(g) < 2:
            continue
        x = W10[g.index.tolist()]
        c2 = x.corr().to_numpy()[np.triu_indices(len(g), 1)]
        share = x.mean() / x.mean().sum()
        drows.append({'device': dev, 'n_outlets_active': len(g), 'corr_median': float(np.nanmedian(c2)),
                      'max_share': float(share.max()), 'min_share': float(share.min())})
    DV = pd.DataFrame(drows)
    n_multi_all = int((meta.groupby('connected_device').size() >= 2).sum())
    P.add('orfeo.device_multi_feed', {'devices_with_2plus_outlets_all': n_multi_all,
                                      'devices_with_2plus_active_outlets': len(DV),
                                      'corr_median_quantiles': {f'p{q}': float(DV.corr_median.quantile(q / 100)) for q in (10, 50, 90)},
                                      'max_share_quantiles': {f'p{q}': float(DV.max_share.quantile(q / 100)) for q in (10, 50, 90)}},
          'count / Pearson r / fraction', SRC, 'value_W grouped by connected_device', period, len(DV),
          'devices with >=2 active outlets: median pairwise r of 10-min means across their outlets; share of device power on its '
          'largest outlet (0.5 = even split for 2 feeds)', 'devices whose second PSU reads near zero are not in this set (see near_zero outlets)')

    P.save()
    how = pd.concat(how_rows, ignore_index=True)
    C.save_csv(how, 'orfeo_how_profiles.csv')
    C.save_csv(pd.concat(hist_rows, ignore_index=True), 'orfeo_step_hist.csv')
    C.save_csv(pd.concat(ccdf_rows, ignore_index=True), 'orfeo_step_ccdf.csv')
    # daily means of hall total for a chart
    dg = tot.tz_convert(TZ).resample('1D')
    dm, dc = dg.mean(), dg.count()
    C.save_csv(pd.DataFrame({'date_local': dm.index.strftime('%Y-%m-%d'), 'hall_total_kW': dm.values / 1000.0,
                             'dow': [C.DOW[d] for d in dm.index.dayofweek],
                             'coverage_fraction': dc.values / 2880.0}), 'orfeo_daily_hall_total.csv')
    C.register_charts([
        C.chart('orfeo_how_profiles.csv', 'ORFEO hour-of-week load profile (normalised to period mean)', 'hour_of_week',
                ['mean_norm', 'p5_10min_norm', 'p95_10min_norm'], 'line',
                'hour 0 = Monday 00:00 Europe/Rome; series = hall_total and device-class sums; envelope from 10-min means', 'series'),
        C.chart('orfeo_step_hist.csv', 'ORFEO distribution of relative load steps dP/P', 'dP_over_P_bin_center',
                ['fraction_of_steps'], 'hist', 'tails beyond +/-0.2 are clipped into the edge bins; filter by lag', 'series_lag'),
        C.chart('orfeo_step_ccdf.csv', 'ORFEO tail of |dP/P| (fraction of steps exceeding)', 'abs_dP_over_P_threshold',
                ['fraction_exceeding'], 'line', 'log-x suggested; filter by lag', 'series_lag'),
        C.chart('orfeo_per_outlet_stats.csv', 'ORFEO per-outlet hourly CV vs mean power', 'mean_W', ['hourly_cv'], 'scatter',
                'one point per outlet (mean>=5 W have stats); colour by device_class', 'device_class'),
        C.chart('orfeo_daily_hall_total.csv', 'ORFEO hall total daily mean (sum of 195 outlets)', 'date_local',
                ['hall_total_kW'], 'line', 'local days Europe/Rome; last row (03-29) covers 1 h only (coverage_fraction)'),
    ], 'orfeo_')


if __name__ == '__main__':
    main()
