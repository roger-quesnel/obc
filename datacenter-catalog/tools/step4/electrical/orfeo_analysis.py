"""ORFEO (Trieste): outlet statistics, device types, dual/multi-PSU behaviour, outlet sum vs
building line meter, three-phase balance of the line meter, and quirks of both point classes.

Inputs (read-only): acquired/orfeo/pdu_power_*.parquet, energy_meter_*.parquet.
Window: 2026-03-02 00:00 to 2026-03-29 00:00 UTC (27 days; Europe/Rome = UTC+1 throughout,
the DST change is 2026-03-29 01:00 UTC, after the window).
Run: python3 -I orfeo_analysis.py
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common import (ACQ, Params, QuirkAcc, binned_curve, chart, lagged_xcorr,  # noqa: E402
                    register_charts, save_csv, save_quirks, to_seconds)

D = os.path.join(ACQ, 'orfeo')
SRC_P = 'ORFEO pdu_power (Zenodo 19456383)'
SRC_E = 'ORFEO energy_meter (Zenodo 19453592)'
PERIOD = '2026-03-02 00:00 to 2026-03-29 00:00 UTC (27 days)'
P = Params('orfeo_outlets.json')
charts = []


def device_type(name):
    n = name.lower()
    if re.match(r'^(gpu\d+|dgx\d+)', n):
        return 'gpu_node'
    if re.match(r'^(genoa|epyc|thin|fat)\d+', n):
        return 'cpu_compute_node'
    if re.match(r'^(ceph|nfs)', n) or 'powervault' in n or 'disk enclosure' in n:
        return 'storage'
    if re.match(r'^(inband|outband|infiniband|pfsense)', n):
        return 'network'
    if re.match(r'^(pve|kdevel|k\d+|kub|ondemand)', n):
        return 'service_virtualisation'
    return 'other'


TYPE_RULE = ('gpu_node: gpu00x, dgx00x/DGX00x (NVIDIA DGX); cpu_compute_node: genoa*, epyc*, thin*, fat*; '
             'storage: ceph* (incl. ceph-svc), nfs01, Powervault ME, Disk Enclosures; network: inband* and '
             'outband modulo* (management switches), infiniband* (IB switches), pfsense* (firewalls); '
             'service_virtualisation: pve-* (Proxmox), kdevel-*, k01-k03, kub01/02 (Kubernetes), ondemand. '
             'Inferred from connected_device names only.')


def load_pdu():
    """Return numpy arrays (t_ns, key_code, value) sorted by key then time, and a meta table.

    Memory-lean: strings stay categorical; no per-row Python strings are built."""
    ts, kc, val, metas = [], [], [], []
    for f in sorted(glob.glob(os.path.join(D, 'pdu_power_*.parquet'))):
        d = pd.read_parquet(f)
        for c in ('pdu', 'port', 'outlet_num', 'connected_device'):
            d[c] = d[c].astype('category')
        pn = d['pdu'].cat.categories.str.split('-').str[0].astype(int).to_numpy()[d['pdu'].cat.codes.to_numpy()]
        on = d['outlet_num'].cat.categories.astype(int).to_numpy()[d['outlet_num'].cat.codes.to_numpy()]
        kc.append((pn * 100 + on).astype(np.int32))
        ts.append(d['timestamp'].astype('datetime64[ns, UTC]').astype('int64').to_numpy())
        val.append(d['value_W'].to_numpy(dtype=np.float32))
        m = d[['pdu', 'port', 'outlet_num', 'connected_device']].drop_duplicates()
        metas.append(m.astype(str))
        del d
    ts, kc, val = np.concatenate(ts), np.concatenate(kc), np.concatenate(val)
    order = np.lexsort((ts, kc))
    ts, kc, val = ts[order], kc[order], val[order]
    meta = pd.concat(metas).drop_duplicates()
    meta['pdu_n'] = meta['pdu'].str.split('-').str[0].astype(int)
    meta['code'] = meta['pdu_n'] * 100 + meta['outlet_num'].astype(int)
    meta['key'] = meta['pdu_n'].astype(str) + '|' + meta['outlet_num']
    meta = meta.drop_duplicates('code').set_index('key')
    return ts, kc, val, meta


def main():
    ts, kc, val, meta = load_pdu()
    meta['side'] = meta['pdu'].astype(str).str.extract(r'PDU-(DX|SX)')[0]
    meta['device_type'] = [device_type(x) for x in meta.connected_device.astype(str)]
    code2key = {c: k for k, c in zip(meta.index, meta.code)}
    # ---------------------------------------------------------------- quirks
    q = QuirkAcc(30)
    bounds = np.flatnonzero(np.diff(kc)) + 1
    starts = np.r_[0, bounds]
    ends = np.r_[bounds, len(kc)]
    for a, b in zip(starts, ends):
        x = val[a:b].astype(float)
        q.add_times(ts[a:b] / 1e9)
        q.add_values('value_W', x, phys_bad=x < 0)
    # 30 s bins (floor), wide matrix built directly in numpy
    t0 = int(pd.Timestamp('2026-03-02', tz='UTC').value)
    nb = 27 * 2880
    b_idx = ((ts - t0) // 30_000_000_000).astype(np.int64)
    keys = list(meta.sort_values('code').index)
    codes = np.array([meta.loc[k, 'code'] for k in keys])
    col = np.searchsorted(codes, kc)
    lin = b_idx * len(keys) + col
    dup_bins = int(len(lin) - len(np.unique(lin)))
    M = np.full((nb, len(keys)), np.nan, dtype=np.float64)
    ok = (b_idx >= 0) & (b_idx < nb)
    M[b_idx[ok][::-1], col[ok][::-1]] = val[ok][::-1]  # reversed so the first sample in a bin wins
    full_idx = pd.date_range('2026-03-02', '2026-03-29', freq='30s', inclusive='left', tz='UTC')
    W = pd.DataFrame(M, index=full_idx, columns=keys)
    del ts, kc, val, b_idx, col, lin, M
    W = W[W.notna().any(axis=1)]
    missing_bins = int(len(full_idx) - len(W))
    # PDU 3 vs PDU 4 equality
    eq = {}
    for k in meta.index[meta.pdu_n == 3]:
        o = '4|' + k.split('|')[1]
        eq[f'{k} vs {o}'] = float((W[k] == W[o]).mean())
    eq_other = {}
    for a, b in [(5, 6), (7, 8), (1, 2), (11, 12)]:
        ks = [k for k in meta.index[meta.pdu_n == a] if f'{b}|' + k.split('|')[1] in W.columns]
        eq_other[f'PDU{a} vs PDU{b}'] = float(np.mean([(W[k] == W[f'{b}|' + k.split('|')[1]]).mean() for k in ks]))
    save_quirks('orfeo', 'pdu_power', q.result(
        PERIOD,
        'Long format: one row per outlet per poll, integer W. Polls ~30 s; all PDUs share the poller timestamp '
        '(ms precision) with sub-second offsets between outlets of one poll. Two common outages of 2220 s affect '
        f'every outlet. 30 s bins (floor) with >1 row for the same outlet: {dup_bins}; 30 s bins missing for all '
        f'outlets out of {len(full_idx)}: {missing_bins}. PDU 3-PDU-DX-Array1-Rack02 and 4-PDU-SX-Array1-Rack02 '
        f'report identical values on the same outlet numbers ({min(eq.values()):.3f}-{max(eq.values()):.3f} of '
        f'aligned samples equal; other DX/SX pairs: {min(eq_other.values()):.3f}-{max(eq_other.values()):.3f}): '
        'very likely one stream duplicated under two PDU names. Standby PSUs read a constant 2-4 W.',
        phys_desc='value_W < 0', extra={'pdu3_vs_pdu4_equal_fraction': eq, 'other_pairs_equal_fraction': eq_other}))
    # ------------------------------------------------------------ outlets
    rows = []
    for k in W.columns:
        x = W[k].dropna().to_numpy()
        m = x.mean()
        cls = 'unused' if x.max() == 0 else ('standby' if m < 10 else 'active')
        pc = np.percentile(x, [1, 5, 50, 95, 99])
        rows.append({'key': k, 'pdu': meta.loc[k, 'pdu'], 'outlet_num': meta.loc[k, 'outlet_num'],
                     'port': meta.loc[k, 'port'], 'connected_device': meta.loc[k, 'connected_device'],
                     'device_type': meta.loc[k, 'device_type'], 'side': meta.loc[k, 'side'], 'class': cls,
                     'mean_W': m, 'std_W': x.std(), 'cv': x.std() / m if m > 0 else np.nan, 'p1_W': pc[0],
                     'p5_W': pc[1], 'p50_W': pc[2], 'p95_W': pc[3], 'p99_W': pc[4], 'max_W': x.max(),
                     'frac_zero': float((x == 0).mean())})
    oc = pd.DataFrame(rows)
    save_csv(oc, 'orfeo_outlet_census.csv')
    P.add('outlet_class_fractions', (oc['class'].value_counts() / len(oc)).to_dict(), 'fraction of outlets', SRC_P,
          'value_W', PERIOD, len(oc), 'unused = all samples 0 W; standby = mean < 10 W; active = mean >= 10 W',
          'Only connected outlets are in the dataset (195 of the PDUs outlets), so "unused" is nearly empty here; '
          'standby = idle redundant PSU or a powered-off node (2-4 W).')
    act = oc[oc['class'] == 'active']
    by_t = {}
    for t, g in act.groupby('device_type'):
        by_t[t] = {'n_outlets': len(g), 'mean_W_p10': g.mean_W.quantile(.1), 'mean_W_p50': g.mean_W.median(),
                   'mean_W_p90': g.mean_W.quantile(.9), 'cv_p50': g.cv.median(), 'cv_p90': g.cv.quantile(.9),
                   'p1_over_mean_p50': (g.p1_W / g.mean_W).median(), 'p99_over_mean_p50': (g.p99_W / g.mean_W).median()}
    P.add('active_outlet_stats_by_device_type', by_t, 'W / ratio', SRC_P, 'value_W', PERIOD, len(act),
          'per active outlet: 27-day mean, CV of 30 s samples, p1/mean (idle floor) and p99/mean; quantiles across '
          'outlets of each device type', TYPE_RULE)
    sb = oc[oc['class'] == 'standby']
    P.add('standby_outlet_W', {'p50_of_means': sb.mean_W.median(), 'min': sb.mean_W.min(), 'max': sb.mean_W.max(),
                               'cv_p50': sb.cv.median()}, 'W', SRC_P, 'value_W', PERIOD, len(sb),
          'outlets with mean < 10 W (redundant PSU in standby, or node off)')
    # histograms by device type (30 s samples, active outlets)
    edges = np.arange(0, 1500.1, 10)
    hist = {'W_lo': edges[:-1], 'W_mid': edges[:-1] + 5}
    for t in sorted(act.device_type.unique()):
        ks = act[act.device_type == t].key
        v = W[ks].to_numpy().ravel()
        v = v[np.isfinite(v)]
        h, _ = np.histogram(v, bins=edges)
        hist[f'fraction_{t}'] = h / h.sum()
    save_csv(pd.DataFrame(hist), 'orfeo_outlet_power_hist_by_type.csv')
    charts.append(chart('orfeo_outlet_power_hist_by_type.csv', 'ORFEO outlet 30 s power by device type', 'W_mid',
                        [c for c in hist if c.startswith('fraction_')], 'hist',
                        'active outlets (mean >= 10 W), all 30 s samples, 10 W bins; device types inferred from names'))
    # ------------------------------------------------- devices and PSU modes
    dup4 = set(meta.index[meta.pdu_n == 4])
    dev_rows, share_x, share_y, share_t, share_d = [], [], [], [], []
    for dev, g in meta.groupby('connected_device', observed=True):
        ks = [k for k in g.index if k not in dup4]
        if len(ks) < 2:
            continue
        sub = W[ks]
        tot = sub.sum(axis=1, min_count=len(ks))
        means = sub.mean()
        lo_k = means.idxmin()
        frac_sb = float((sub[lo_k].dropna() < 10).mean())
        if means.max() < 10:
            mode = 'all_standby'
        elif frac_sb > 0.99:
            mode = 'active_standby'
        elif frac_sb > 0.05:
            mode = 'hot_spare_wake'
        else:
            mode = 'sharing'
        row = {'device': dev, 'device_type': device_type(str(dev)), 'n_psu_outlets': len(ks), 'mode': mode,
               'outlets': ';'.join(ks), 'device_mean_W': tot.mean(), 'device_cv': tot.std() / tot.mean(),
               'psu_means_W': ';'.join(f'{m:.1f}' for m in means), 'minor_frac_time_lt_10W': frac_sb}
        s5 = sub.resample('5min').mean()
        if len(ks) == 2:
            a, b = ks
            row['corr_5min'] = s5[a].corr(s5[b])
            row['corr_5min_diff'] = s5[a].diff().corr(s5[b].diff())
            row['corr_30s'] = sub[a].corr(sub[b])
            hi = means.idxmax()
            sh = (sub[hi] / tot).where(tot > 0)
            row['share_major_median'] = sh.median()
            row['share_major_p5'] = sh.quantile(.05)
            row['share_major_p95'] = sh.quantile(.95)
            row['share_major_std'] = sh.std()
            lo = means.idxmin()
            row['minor_frac_time_gt_50W'] = float((sub[lo] > 50).mean())
            row['minor_standby_W_p50'] = float(sub[lo][sub[lo] < 20].median()) if (sub[lo] < 20).any() else np.nan
            row['device_W_when_minor_awake_p10'] = float(tot[sub[lo] > 50].quantile(.1)) if (sub[lo] > 50).any() else np.nan
            row['device_W_when_minor_asleep_p99'] = float(tot[sub[lo] < 20].quantile(.99)) if (sub[lo] < 20).any() else np.nan
            ok = tot.notna() & (tot > 0)
            share_x.append(tot[ok].to_numpy())
            share_y.append((sub[lo][ok] / tot[ok]).to_numpy())
            share_t.append(np.full(int(ok.sum()), mode, dtype=object))
            share_d.append(np.full(int(ok.sum()), str(dev), dtype=object))
        else:
            shares = sub.div(tot, axis=0)
            row['psu_share_means'] = ';'.join(f'{m:.3f}' for m in shares.mean())
            row['psu_share_std_median'] = float(shares.std().median())
            c = s5.corr().to_numpy()
            row['corr_5min'] = float(np.nanmean(c[np.triu_indices(len(ks), 1)]))
        dev_rows.append(row)
    dv = pd.DataFrame(dev_rows)
    save_csv(dv, 'orfeo_device_psu.csv')
    two = dv[dv.n_psu_outlets == 2]
    sharing = two[two['mode'] == 'sharing']
    asb = two[two['mode'] == 'active_standby']
    P.add('psu_mode_counts', dv['mode'].value_counts().to_dict(), 'devices', SRC_P,
          'value_W of outlets with the same connected_device', PERIOD, len(dv),
          'per multi-outlet device, minor = PSU outlet with the lowest mean; f = fraction of 30 s samples with the '
          'minor < 10 W: active_standby f > 0.99, hot_spare_wake 0.05 < f <= 0.99, sharing f <= 0.05. PDU 4 '
          '(duplicate of PDU 3) excluded, so epyc001-008 drop out and DGX003 has 3 outlets', 'By type: ' + '; '.join(
              f"{t}: {g['mode'].value_counts().to_dict()}" for t, g in dv.groupby('device_type')))
    P.add('psu_sharing_split', {'share_major_median_p50': sharing.share_major_median.median(),
                                'share_major_median_min': sharing.share_major_median.min(),
                                'share_major_median_max': sharing.share_major_median.max(),
                                'share_major_std_p50': sharing.share_major_std.median(),
                                'corr_5min_p50': sharing.corr_5min.median(),
                                'corr_5min_min': sharing.corr_5min.min(), 'corr_5min_max': sharing.corr_5min.max(),
                                'n_negative_corr_5min': int((sharing.corr_5min < 0).sum()),
                                'devices': list(sharing.device.astype(str))},
          'fraction / r', SRC_P, 'value_W', PERIOD, len(sharing),
          'two-PSU devices in sharing mode: share of the larger PSU (P_major / (P_a + P_b)) per 30 s sample, '
          'median per device; Pearson r of 5 min means',
          'Negative r means load moves between the two PSUs while the device total stays flat '
          '(e.g. inband09/10 r ~ -0.99).')
    P.add('psu_active_standby', {'standby_W_p50': asb.minor_standby_W_p50.median(),
                                 'standby_W_min': asb.minor_standby_W_p50.min(),
                                 'standby_W_max': asb.minor_standby_W_p50.max(),
                                 'n_devices': len(asb), 'devices': list(asb.device.astype(str))},
          'W', SRC_P, 'value_W', PERIOD, len(asb),
          'active_standby devices (minor PSU < 10 W in > 99 % of samples): median reading of the idle PSU outlet',
          'Generator: one PSU carries the whole device load, the other reads a constant 2-4 W (0 W = PSU unplugged).')
    hs = two[two['mode'] == 'hot_spare_wake']
    P.add('psu_hot_spare_wake', {str(r.device): {'frac_time_minor_asleep': r.minor_frac_time_lt_10W,
                                                 'device_W_awake_p10': r.device_W_when_minor_awake_p10,
                                                 'device_W_asleep_p99': r.device_W_when_minor_asleep_p99,
                                                 'share_major_median': r.share_major_median}
                                 for r in hs.itertuples()},
          'fraction / W', SRC_P, 'value_W', PERIOD, len(hs),
          'devices whose idle PSU wakes for part of the time (awake = minor outlet > 50 W, asleep = < 20 W); device W '
          '= sum of both outlets', 'See orfeo_psu_wake_vs_load.csv for P(awake) vs device power. When awake the two '
          'PSUs carry ~50/50.')
    sx, sy, st = np.concatenate(share_x), np.concatenate(share_y), np.concatenate(share_t)
    sd = np.concatenate(share_d)
    mostly_asleep = set(hs[hs.minor_frac_time_lt_10W > 0.5].device.astype(str))
    msk = np.isin(sd, list(mostly_asleep))
    awake = (sy[msk] * sx[msk] > 50).astype(float)
    wc = binned_curve(sx[msk], awake, np.arange(0, 1500.1, 50), min_n=50)
    wc = wc[['x_lo', 'x_hi', 'x_mid', 'n', 'mean']].rename(columns={'x_lo': 'device_W_lo', 'x_hi': 'device_W_hi',
                                                                  'x_mid': 'device_W_median', 'mean': 'p_minor_awake'})
    save_csv(wc, 'orfeo_psu_wake_vs_load.csv')
    charts.append(chart('orfeo_psu_wake_vs_load.csv', 'ORFEO hot-spare PSU: probability the idle PSU is awake vs device power',
                        'device_W_median', ['p_minor_awake'], 'step',
                        'hot-spare devices whose idle PSU sleeps > 50 % of the time (genoa*, fat002), pooled; 30 s '
                        'samples, 50 W bins; awake = minor PSU outlet > 50 W'))
    thr = {}
    for dname in sorted(mostly_asleep):
        m2 = sd == dname
        cc = binned_curve(sx[m2], (sy[m2] * sx[m2] > 50).astype(float), np.arange(0, 1500.1, 25), min_n=20)
        ok2 = cc['mean'].to_numpy() >= 0.5
        # lowest bin from which every higher populated bin has P(awake) >= 0.5
        idx = next((i for i in range(len(cc)) if ok2[i:].all()), None)
        thr[dname] = float(cc.x_lo.iloc[idx]) if idx is not None else None
    tv = [v for v in thr.values() if v is not None]
    P.add('psu_hot_spare_wake_threshold', {'per_device_W': thr, 'median_W': float(np.median(tv)) if tv else None,
                                           'p_awake_by_50W_bin_pooled': dict(zip(wc.device_W_lo, wc.p_minor_awake))},
          'W / probability', SRC_P, 'value_W', PERIOD, int(msk.sum()),
          'per device: lowest 25 W bin of device total power from which P(minor PSU > 50 W) >= 0.5 in every higher '
          'bin (bins with >= 20 samples); devices whose idle PSU sleeps > 50 % of the time',
          'Below the threshold the idle PSU still wakes occasionally (P 0.1-0.4), so model it as a probability curve '
          'with hysteresis rather than a hard switch. ceph11/ceph12 are the opposite case (asleep only ~7 % of the '
          'time; mostly sharing).')
    rows = []
    for mname in ('active_standby', 'hot_spare_wake', 'sharing'):
        msk = st == mname
        c = binned_curve(sx[msk], sy[msk], np.arange(0, 1500.1, 50), min_n=50)
        c.insert(0, 'mode', mname)
        rows.append(c)
    sc = pd.concat(rows).rename(columns={'x_lo': 'device_W_lo', 'x_hi': 'device_W_hi', 'x_mid': 'device_W_median',
                                        'mean': 'minor_share_mean', 'std': 'minor_share_std', 'p10': 'minor_share_p10',
                                        'p50': 'minor_share_p50', 'p90': 'minor_share_p90'})
    save_csv(sc, 'orfeo_psu_share_vs_load.csv')
    charts.append(chart('orfeo_psu_share_vs_load.csv', 'ORFEO share of the smaller PSU vs device power', 'device_W_median',
                        ['minor_share_p10', 'minor_share_p50', 'minor_share_p90'], 'line',
                        'two-PSU devices, 30 s samples, 50 W bins of device total; minor = PSU with the lower 27-day mean',
                        group='mode'))
    edges = np.round(np.arange(0.5, 1.0001, 0.01), 3)
    hh = {'share_major_lo': edges[:-1], 'share_major_mid': edges[:-1] + 0.005}
    for mname in ('active_standby', 'hot_spare_wake', 'sharing'):
        msk = st == mname
        h, _ = np.histogram(1 - sy[msk], bins=edges)
        hh[f'fraction_{mname}'] = h / max(h.sum(), 1)
    save_csv(pd.DataFrame(hh), 'orfeo_psu_split_hist.csv')
    charts.append(chart('orfeo_psu_split_hist.csv', 'ORFEO dual-PSU split (share of the larger PSU)', 'share_major_mid',
                        ['fraction_active_standby', 'fraction_hot_spare_wake', 'fraction_sharing'], 'hist',
                        '30 s samples of two-PSU devices by mode, 0.01 bins'))
    multi = dv[dv.n_psu_outlets > 2]
    P.add('multi_psu_dgx', {str(r.device): {'n_psu': r.n_psu_outlets, 'share_means': r.psu_share_means,
                                            'share_std_median': r.psu_share_std_median, 'corr_5min_mean': r.corr_5min,
                                            'device_mean_W': r.device_mean_W} for r in multi.itertuples()},
          'fraction / r / W', SRC_P, 'value_W', PERIOD, len(multi),
          'devices with 3 or 6 PSU outlets (DGX): each PSU share of the device total, its std over time, mean '
          'pairwise r of 5 min means', 'DGX003 counted on PDU 3 only (PDU 4 duplicate).')
    dtot = dv.groupby('device_type').device_mean_W.describe()[['count', 'mean', '50%', 'min', 'max']]
    P.add('device_total_W_by_type', dtot.to_dict(orient='index'), 'W', SRC_P, 'sum of value_W per device', PERIOD,
          len(dv), 'device total = sum of its PSU outlets (multi-outlet devices only), 27-day mean; stats across devices')
    # --------------------------------------------- outlet sum vs line meter
    e = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(os.path.join(D, 'energy_meter_*.parquet')))],
                  ignore_index=True)
    e['description'] = e['description'].astype('category')
    e['short'] = e['description'].cat.rename_categories(
        lambda c: c.replace('Basovizza Linea Orfeo 2', '').strip())
    e['tsr'] = e['timestamp'].dt.round('1s')  # descriptions of one reading differ by a few ms
    E = e.pivot_table(index='tsr', columns='short', values='value', aggfunc='first', observed=True)
    pa = E['P. attiva'].dropna()
    live_start = pa.index[(pa != pa.iloc[0]).to_numpy()][0]
    fz = E[E.index < live_start]
    frozen = {'start': str(pa.index[0]), 'end': str(live_start), 'value_W': float(pa.iloc[0]),
              'days': (live_start - pa.index[0]).total_seconds() / 86400,
              'n_unique_values_per_channel_while_frozen': {c: int(fz[c].nunique()) for c in fz.columns}}
    tz = E['Totalizzatore Attiva'].dropna()
    jump = float(tz[tz.index >= live_start].iloc[0] - tz.iloc[0])
    # energy meter quirks (live and frozen separately reported in notes)
    qe = QuirkAcc(30, counters=['Totalizzatore Attiva'])
    for s, g in e.groupby('short', observed=True):
        g = g.sort_values('timestamp')
        qe.add_times(to_seconds(g['timestamp']))
        x = g['value'].to_numpy(dtype=float)
        bad = None
        if s.startswith('Cosphi'):
            bad = np.abs(x) > 1
        qe.add_values(s, x, phys_bad=bad)
    live = E[E.index >= live_start]
    lpa = live['P. attiva'].dropna()
    ut = lpa.index[lpa.ne(lpa.shift()).to_numpy()]
    udt = np.diff(ut.values).astype('timedelta64[ms]').astype(float) / 1000
    save_quirks('orfeo', 'energy_meter', qe.result(
        PERIOD,
        f'Long format, 16 descriptions of one 3-phase line meter (Basovizza Linea Orfeo 2), 30 s rows. Values are '
        f'frozen (see frozen_period.n_unique_values_per_channel_while_frozen) from {frozen["start"]} to {frozen["end"]} ({frozen["days"]:.1f} days; P. attiva held at '
        f'{frozen["value_W"]:.0f} W); the Wh totaliser then jumps by {jump / 1e6:.2f} MWh at recovery. After '
        f'recovery values are refreshed only every {np.median(udt):.0f} s (median; p10 {np.percentile(udt, 10):.0f} s, '
        f'p90 {np.percentile(udt, 90):.0f} s) and held in between, so 30 s rows repeat. Cosphi is signed (negative '
        'with negative P. reattiva: capacitive). C. trifase = sqrt(3) x mean phase current (checked below).',
        extra={'frozen_period': frozen, 'totaliser_jump_at_recovery_Wh': jump,
               'refresh_interval_s_live': {'p10': np.percentile(udt, 10), 'p50': np.median(udt),
                                           'p90': np.percentile(udt, 90), 'n_updates': len(udt)}}))
    P.add('line_meter_frozen_period', frozen, 'dates / W / days', SRC_E, 'all 16 energy_meter descriptions', PERIOD, 1,
          'first change of P. attiva after the window start', f'Totaliser jump at recovery {jump:.0f} Wh. Fault template: '
          'stale meter (all channels constant) followed by a counter catch-up step.')
    P.add('line_meter_refresh_interval', {'p10_s': np.percentile(udt, 10), 'p50_s': np.median(udt),
                                          'p90_s': np.percentile(udt, 90), 'mean_s': udt.mean()}, 's', SRC_E,
          'P. attiva', f'{live_start} to 2026-03-29 00:00 UTC', len(udt),
          'time between successive changes of P. attiva in the live period (30 s rows hold the last value)')
    # outlet sum: 1 min means of 30 s bins with all outlets present
    allk = list(W.columns)
    no4 = [k for k in allk if k not in dup4]
    Wl = W[W.index >= live_start]
    s_all = Wl[allk].sum(axis=1, min_count=len(allk))
    s_no4 = Wl[no4].sum(axis=1, min_count=len(no4))
    m1 = pd.DataFrame({'outlets_all_W': s_all.resample('1min').mean(), 'outlets_no_pdu4_W': s_no4.resample('1min').mean(),
                       'line_W': live['P. attiva'].resample('1min').mean()}).dropna()
    m15 = m1.resample('15min').mean().dropna()
    res = {}
    for c in ('outlets_all_W', 'outlets_no_pdu4_W'):
        r = m15['line_W'] - m15[c]
        res[c] = {'ratio_outlets_over_line_mean': float((m15[c] / m15.line_W).mean()),
                  'ratio_p5': float((m15[c] / m15.line_W).quantile(.05)),
                  'ratio_p95': float((m15[c] / m15.line_W).quantile(.95)),
                  'residual_line_minus_outlets_kW_mean': r.mean() / 1000, 'residual_kW_std': r.std() / 1000,
                  'corr_15min': m15[c].corr(m15.line_W), 'corr_15min_diff': m15[c].diff().corr(m15.line_W.diff())}
    lags, cc = lagged_xcorr(m1.outlets_all_W.diff().to_numpy(), m1.line_W.diff().to_numpy(), 20)
    P.add('outlet_sum_vs_line_meter', res, 'ratio / kW / r', SRC_P + ' + ' + SRC_E, 'sum(value_W) vs P. attiva',
          f'{live_start} to 2026-03-29 00:00 UTC (line meter live)', len(m15),
          '15 min means; outlet sum uses 30 s bins where all outlets reported, averaged to 1 min then 15 min; '
          'outlets_no_pdu4 drops the duplicated PDU 4 stream',
          'The line feeds more than the 195 metered outlets (cooling, unmetered loads, PDU losses), so the residual is '
          f'the unmetered share. Best lag of 1 min diffs (line vs outlets): {int(lags[np.nanargmax(cc)])} min '
          f'(r={np.nanmax(cc):.2f}).')
    m15o = m15.reset_index().rename(columns={'index': 'timestamp_utc', 'tb': 'timestamp_utc'})
    m15o.columns = ['timestamp_utc'] + list(m15o.columns[1:])
    m15o['residual_line_minus_outlets_W'] = m15o.line_W - m15o.outlets_all_W
    save_csv(m15o, 'orfeo_outlets_vs_line_15min.csv')
    charts.append(chart('orfeo_outlets_vs_line_15min.csv', 'ORFEO outlet sum vs building line meter (15 min)',
                        'timestamp_utc', ['line_W', 'outlets_all_W', 'outlets_no_pdu4_W'], 'line',
                        'live period of the line meter only; residual = unmetered load'))
    # ------------------------------------------------- three-phase balance
    I = live[['Corrente L1', 'Corrente L2', 'Corrente L3']]
    Iavg = I.mean(axis=1)
    imb = 100 * I.sub(Iavg, axis=0).abs().max(axis=1) / Iavg
    Vn = live[['Tensione L1-N', 'Tensione L2-N', 'Tensione L3-N']]
    vavg = Vn.mean(axis=1)
    vimb = 100 * Vn.sub(vavg, axis=0).abs().max(axis=1) / vavg
    spread = Vn.max(axis=1) - Vn.min(axis=1)
    Vll = live[['Tensione L1-L2', 'Tensione L2-L3', 'Tensione L3-L1']]
    ct = live['C. trifase'] / (np.sqrt(3) * Iavg)
    ts_ = live['T. stellata'] - vavg
    tc_ = live['T. concatenata'] - Vll.mean(axis=1)
    pcalc = np.sqrt(3) * Vll.mean(axis=1) * Iavg * live['Cosphi'].abs()
    prel = (live['P. attiva'] - pcalc) / live['P. attiva']
    P.add('line_meter_phase_balance', {
        'current_imbalance_pct_p50': imb.median(), 'current_imbalance_pct_p95': imb.quantile(.95),
        'current_imbalance_pct_max': imb.max(),
        'phase_current_share_mean': (I.div(I.sum(axis=1), axis=0).mean()).to_dict(),
        'voltage_LN_spread_V_p50': spread.median(), 'voltage_LN_spread_V_p95': spread.quantile(.95),
        'voltage_unbalance_pct_p50': vimb.median(), 'voltage_unbalance_pct_p95': vimb.quantile(.95),
        'V_LN_mean': Vn.mean().to_dict(), 'V_LN_std': Vn.std().to_dict(), 'V_LL_mean': Vll.mean().to_dict(),
        'cosphi_p50': live['Cosphi'].median(), 'cosphi_p5': live['Cosphi'].quantile(.05),
        'cosphi_p95': live['Cosphi'].quantile(.95)},
        '% / V / fraction', SRC_E, 'Corrente L1..L3, Tensione Lx-N, Tensione Lx-Ly, Cosphi',
        f'{live_start} to 2026-03-29 00:00 UTC', len(live),
        'current imbalance = 100*max|I_k - I_avg|/I_avg per row; voltage unbalance likewise on L-N; spread = max-min L-N',
        'Rows are held values (refresh ~ every few minutes), statistics are over rows.')
    P.add('line_meter_internal_consistency', {
        'C_trifase_over_sqrt3_Iavg_p50': ct.median(), 'C_trifase_over_sqrt3_Iavg_p1': ct.quantile(.01),
        'C_trifase_over_sqrt3_Iavg_p99': ct.quantile(.99),
        'T_stellata_minus_mean_VLN_p50': ts_.median(), 'T_concatenata_minus_mean_VLL_p50': tc_.median(),
        'P_rel_resid_vs_sqrt3_VLL_I_cosphi_p50': prel.median(), 'P_rel_resid_p5': prel.quantile(.05),
        'P_rel_resid_p95': prel.quantile(.95),
        'Q_sign_negative_frac': float((live['P. reattiva'] < 0).mean()),
        'cosphi_negative_frac': float((live['Cosphi'] < 0).mean())},
        'ratio / V / fraction', SRC_E, 'C. trifase, T. stellata, T. concatenata, P. attiva', f'{live_start} to end',
        len(live), 'row-wise identities checked on held values',
        'C. trifase is sqrt(3) x the mean phase current (not the sum or mean); T. stellata / T. concatenata are the '
        'mean L-N / L-L voltages. Generator: derive these from the per-phase points.')
    pf_c = binned_curve(live['P. attiva'] / 1000, live['Cosphi'].abs(), np.arange(30, 70.1, 2.5), min_n=20)
    pf_c = pf_c.rename(columns={'x_lo': 'kW_lo', 'x_hi': 'kW_hi', 'x_mid': 'kW_median', 'mean': 'abs_cosphi_mean',
                                'std': 'abs_cosphi_std', 'p10': 'abs_cosphi_p10', 'p50': 'abs_cosphi_p50',
                                'p90': 'abs_cosphi_p90'})
    save_csv(pf_c, 'orfeo_line_cosphi_vs_kw.csv')
    charts.append(chart('orfeo_line_cosphi_vs_kw.csv', 'ORFEO line meter |cos phi| vs active power', 'kW_median',
                        ['abs_cosphi_p10', 'abs_cosphi_p50', 'abs_cosphi_p90'], 'line',
                        'live period rows, 2.5 kW bins; cos phi is negative (capacitive) in the file'))
    ib = pd.DataFrame({'imbalance_pct_lo': np.arange(0, 6, 0.25)})
    h, _ = np.histogram(imb.dropna(), bins=np.arange(0, 6.01, 0.25))
    ib['imbalance_pct_mid'] = ib.imbalance_pct_lo + 0.125
    ib['fraction'] = h / h.sum()
    save_csv(ib, 'orfeo_line_current_imbalance_hist.csv')
    charts.append(chart('orfeo_line_current_imbalance_hist.csv', 'ORFEO line meter current imbalance', 'imbalance_pct_mid',
                        ['fraction'], 'hist', '100*max|I_k-I_avg|/I_avg, live period rows'))
    # energy totaliser vs integrated power (live)
    lv = live[['Totalizzatore Attiva', 'P. attiva']].dropna()
    lt = lv['Totalizzatore Attiva']
    lp = lv['P. attiva']
    dt_h = np.diff(lv.index.values).astype('timedelta64[ms]').astype(float) / 3.6e6
    integ = float(np.sum(lp.to_numpy()[:-1] * np.minimum(dt_h, 0.05)))
    dE = float(lt.iloc[-1] - lt.iloc[0])
    P.add('line_totaliser_vs_integrated_power', {'dE_Wh': dE, 'integral_P_Wh': integ,
                                                 'drift_pct': 100 * (dE - integ) / integ,
                                                 'totaliser_resolution_Wh': float(np.min(np.diff(np.unique(lt))))},
          'Wh / %', SRC_E, 'Totalizzatore Attiva vs P. attiva', f'{live_start} to end', len(live),
          'counter increase vs sum(P*dt) with dt capped at 180 s over the live period')
    P.add('timezone_note', 'Europe/Rome = UTC+1 for the whole window (DST starts 2026-03-29 01:00 UTC)', '-', SRC_P,
          '-', PERIOD, 0, 'calendar', 'No Italian public holiday in the window.')
    P.save()
    register_charts(charts, 'orfeo_')


if __name__ == '__main__':
    main()
