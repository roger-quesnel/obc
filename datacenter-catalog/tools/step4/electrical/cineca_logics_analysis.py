"""CINECA Marconi100 Logics plugin: per-breaker electrical metrics (panel/device) for 21-06 and 22-01.
Per-device power distributions, PF, line-current imbalance, what the devices are (evidence from
magnitudes, PF and correlation with the facility totals Tot_cdz / Tot_ict / Tot*), and quirks of the
per-breaker point class. Facility totals are only used as references here.

Inputs (read-only): acquired/cineca-m100/<21-06|22-01>/<yy-mm>__logics_pub__<metric>.parquet.
Timestamps UTC (Europe/Rome = UTC+2 in June, UTC+1 in January).
Run: python3 -I cineca_logics_analysis.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common import (ACQ, Params, QuirkAcc, binned_curve, chart, register_charts,  # noqa: E402
                    save_csv, save_quirks, to_seconds)

D = os.path.join(ACQ, 'cineca-m100')
SRC = 'CINECA Marconi100 ExaData logics_pub (Zenodo 7589131 / 7589942)'
MONTHS = ['21-06', '22-01']
METRICS = ['Potenza_attiva', 'Potenza', 'Corrente', 'Corrente_L1', 'Corrente_L2', 'Corrente_L3',
           'Fattore_di_potenza', 'Tensione', 'Volt1', 'Volt2', 'Volt3', 'Energia', 'Frequenza']
TOTS = ['Tot', 'Tot_cdz', 'Tot_ict', 'Tot_chiller', 'Tot_qpompe', 'Tot_servizi']
SENTINEL = 21474840.0  # (2^31 - 1) / 100: register overflow / invalid
P = Params('cineca_logics.json')
charts = []


def name_class(panel, dev):
    p, d = panel.lower(), dev.lower()
    if d.startswith('scorta') or d.startswith('emer-') or d == 'rifasamento':
        return 'spare_or_emergency'
    if p == 'qe-cdz-f' and d.startswith('cdz'):
        return 'crac_unit (Vertiv cdz1-6 names)'
    if 'cdz' in d or 'hiross' in d or 'uniflair' in d:
        return 'cooling_feeder (name contains cdz/CRAC brand)'
    if 'chiller' in d:
        return 'chiller'
    if 'pompe' in d or p.startswith('qe-qp'):
        return 'pumps'
    if any(s in d for s in ('tr1', 'tr2', 'tr3', 'arrivo', 'alimentazione', 'generale', 'selezionatore', 'ups',
                            'blindosbarra', 'misure-quadro-mt')):
        return 'incomer_transformer_ups_busbar'
    if p in ('qe-cdz-1', 'qe-cdz-2'):
        return 'qe-cdz breaker (see evidence)'
    if p.startswith('smartlink'):
        return 'small_single_phase_breaker'
    if p in ('eni-a', 'marconi-a3') or 'sala' in d:
        return 'room_distribution_panel'
    return 'other'


def load(month, met):
    f = os.path.join(D, month, f'{month}__logics_pub__{met}.parquet')
    if not os.path.exists(f):
        return None
    d = pd.read_parquet(f)
    d['panel'] = d['panel'].astype('category')
    d['device'] = d['device'].astype('category') if 'device' in d else 'none'
    d['value'] = d['value'].astype('float64')
    return d


def main():
    q = QuirkAcc(60, counters=['Energia'])
    allrows, grp_rows, pfx, pfy, imbx, imby = [], [], [], [], [], []
    for month in MONTHS:
        data = {m: load(month, m) for m in METRICS}
        data = {m: d for m, d in data.items() if d is not None}
        pw = []
        for m in ('Potenza_attiva', 'Potenza'):
            if m in data:
                pw.append(data[m].assign(metric=m))
        pw = pd.concat(pw)
        for c in ('panel', 'device', 'metric'):
            pw[c] = pw[c].astype(str).astype('category') if c == 'metric' else pw[c].astype('category')
        devs = pw[['panel', 'device', 'metric']].drop_duplicates().astype(str)
        # quirks: every per-breaker metric, per device series
        for m, d in data.items():
            for (pn, dv), g in d.groupby(['panel', 'device'], observed=True):
                g = g.sort_values('timestamp')
                if m == 'Potenza_attiva' or (m == 'Potenza' and 'Potenza_attiva' not in data):
                    q.add_times(to_seconds(g['timestamp']))
                x = g['value'].to_numpy(dtype=float)
                bad = None
                if m == 'Fattore_di_potenza':
                    bad = (x < -1) | (x > 1)
                elif m.startswith('Corrente') or m.startswith('Potenza'):
                    bad = x < -1
                q.add_values(m, x, phys_bad=bad)
        five = {}
        pwg = {k: v for k, v in pw.groupby(['panel', 'device', 'metric'], observed=True)}
        grp = {m: {k: v for k, v in d.groupby(['panel', 'device'], observed=True)} for m, d in data.items()
               if m in ('Fattore_di_potenza', 'Corrente_L1', 'Corrente_L2', 'Corrente_L3')}
        empty = pd.DataFrame({'timestamp': pd.Series([], dtype='datetime64[ns, UTC]'), 'value': pd.Series([], dtype=float)})
        for r in devs.itertuples():
            g = pwg[(r.panel, r.device, r.metric)].sort_values('timestamp')
            s = g.set_index('timestamp')['value']
            dt = np.diff(to_seconds(g['timestamp']))
            row = {'month': month, 'panel': r.panel, 'device': r.device, 'power_metric': r.metric,
                   'class_from_name': name_class(r.panel, r.device), 'n': len(g),
                   'dt_p50_s': float(np.median(dt)) if len(dt) else np.nan,
                   'P_kW_mean': s.mean(), 'P_kW_p5': s.quantile(.05), 'P_kW_p50': s.median(),
                   'P_kW_p95': s.quantile(.95), 'P_kW_max': s.max(), 'frac_zero': float((s == 0).mean()),
                   'cv': s.std() / s.mean() if s.mean() > 0 else np.nan}
            if 'Fattore_di_potenza' in data:
                fdev = grp['Fattore_di_potenza'].get((r.panel, r.device), empty)
                pf = fdev['value']
                ok = pf[(pf > 0) & (pf <= 1)]
                row.update({'PF_n': len(pf), 'PF_valid_frac': len(ok) / len(pf) if len(pf) else np.nan,
                            'PF_sentinel_frac': float((pf >= SENTINEL * 0.99).mean()) if len(pf) else np.nan,
                            'PF_eq_2_frac': float((pf == 2).mean()) if len(pf) else np.nan,
                            'PF_p5': ok.quantile(.05), 'PF_p50': ok.median(), 'PF_p95': ok.quantile(.95)})
                if r.panel in ('qe-cdz-1', 'qe-cdz-2') and len(ok) > 100:
                    j = pd.merge_asof(g[['timestamp', 'value']].sort_values('timestamp'),
                                      fdev[['timestamp', 'value']]
                                      .sort_values('timestamp').rename(columns={'value': 'pf'}),
                                      on='timestamp', tolerance=pd.Timedelta('30s'), direction='nearest').dropna()
                    j = j[(j.pf > 0) & (j.pf <= 1)]
                    pfx.append(j['value'].to_numpy())
                    pfy.append(j['pf'].to_numpy())
            if all(m in data for m in ('Corrente_L1', 'Corrente_L2', 'Corrente_L3')):
                cs = []
                for m in ('Corrente_L1', 'Corrente_L2', 'Corrente_L3'):
                    c = grp[m].get((r.panel, r.device), empty).set_index('timestamp')['value']
                    cs.append(c.resample('1min').mean())
                I = pd.concat(cs, axis=1).dropna().astype(float)
                I = I[(I > 0.5).all(axis=1)]
                if len(I) > 100:
                    avg = I.mean(axis=1)
                    imb = 100 * I.sub(avg, axis=0).abs().max(axis=1) / avg
                    row.update({'I_avg_A_mean': avg.mean(), 'imbalance_pct_p50': imb.median(),
                                'imbalance_pct_p95': imb.quantile(.95),
                                'phase_share_L1_L2_L3': ';'.join(f'{v:.3f}' for v in I.div(I.sum(axis=1), axis=0).mean())})
                    sp = s.resample('1min').mean().reindex(imb.index)
                    okk = sp.notna()
                    imbx.append(sp[okk].to_numpy())
                    imby.append(imb[okk].to_numpy())
            allrows.append(row)
            five[(r.panel, r.device)] = s.resample('5min').mean()
        F5 = pd.DataFrame(five)
        tot = {}
        for t in TOTS:
            d = load(month, t)
            if d is not None:
                tot[t] = d.set_index('timestamp')['value'].resample('5min').mean()
        T5 = pd.DataFrame(tot)
        groups = {
            'qe-cdz-1 (all breakers)': [c for c in F5.columns if c[0] == 'qe-cdz-1'],
            'qe-cdz-2 (all breakers)': [c for c in F5.columns if c[0] == 'qe-cdz-2'],
            'qe-cdz-1 + qe-cdz-2': [c for c in F5.columns if c[0] in ('qe-cdz-1', 'qe-cdz-2')],
            'qe-cdz-f cdz1..cdz6': [c for c in F5.columns if c[0] == 'qe-cdz-f' and c[1].startswith('cdz')],
            'marconi-a3 qe-cdz5 + qe-cdz-6': [c for c in F5.columns if c[0] == 'marconi-a3' and 'cdz' in c[1]],
            'marconi-a3 qe-20a-n + qe-20b-n': [c for c in F5.columns if c[0] == 'marconi-a3' and '20' in c[1]],
            'locali-interrato cdz-1-hiross + cdz-2-uniflair': [c for c in F5.columns if c[0] == 'locali-interrato'
                                                               and ('hiross' in c[1] or 'uniflair' in c[1])],
            'chillers f-a + f-c': [c for c in F5.columns if 'chiller' in c[1]],
            'qe-pc-a1 + a2 generale': [c for c in F5.columns if c[1] in ('generale-qpca1', 'generale-qpca2')],
            'pumps qe-pc-a1/a2 pompe': [c for c in F5.columns if 'pompe' in c[1]],
            'smartlink_180 + 181': [c for c in F5.columns if c[0].startswith('smartlink')],
        }
        for gname, cols in groups.items():
            if not cols:
                continue
            S = F5[cols].sum(axis=1, min_count=max(1, int(0.8 * len(cols))))
            for t in T5.columns:
                j = pd.concat([S, T5[t]], axis=1).dropna()
                if len(j) < 50:
                    continue
                j.columns = ['S', 'T']
                grp_rows.append({'month': month, 'group': gname, 'n_devices': len(cols), 'total': t,
                                 'group_mean_kW': j['S'].mean(), 'total_mean_kW': j['T'].mean(),
                                 'ratio_group_over_total': j.S.mean() / j['T'].mean() if j['T'].mean() else np.nan,
                                 'corr_5min': j.S.corr(j['T']), 'corr_5min_diff': j.S.diff().corr(j['T'].diff()),
                                 'n_5min': len(j)})
        print('done', month, flush=True)
    dv = pd.DataFrame(allrows)
    save_csv(dv, 'cineca_logics_device_summary.csv')
    gr = pd.DataFrame(grp_rows)
    save_csv(gr, 'cineca_logics_group_vs_totals.csv')
    best = gr.loc[gr.groupby(['month', 'group']).corr_5min.idxmax()]
    P.add('breaker_groups_vs_facility_totals', {f'{r.month} {r.group}': {
        'best_total': r.total, 'corr_5min': r.corr_5min, 'corr_5min_diff': r.corr_5min_diff,
        'ratio_group_over_that_total': r.ratio_group_over_total, 'group_mean_kW': r.group_mean_kW,
        'total_mean_kW': r.total_mean_kW} for r in best.itertuples()},
        'r / ratio / kW', SRC, 'Potenza_attiva / Potenza per panel/device; Tot, Tot_cdz, Tot_ict, Tot_chiller, '
        'Tot_qpompe, Tot_servizi', 'June 2021 and January 2022 (UTC)', len(gr),
        '5 min means per device, summed per group (>= 80 % of devices present), Pearson r with each facility total; '
        'the total with the highest r is reported (all pairs in cineca_logics_group_vs_totals.csv)',
        'Evidence for what the qe-cdz-1/2 breakers feed: compare their ratio and r with Tot_ict vs Tot_cdz.')
    for month in MONTHS:
        sub = gr[(gr.month == month) & (gr.group == 'qe-cdz-1 + qe-cdz-2')].set_index('total')
        cdzf = gr[(gr.month == month) & (gr.group == 'qe-cdz-f cdz1..cdz6')].set_index('total')
        if len(sub):
            P.add(f'qe_cdz_1_2_identity_{month}', {
                'sum_mean_kW': float(sub.group_mean_kW.iloc[0]),
                'vs_Tot_ict': sub.loc['Tot_ict', ['ratio_group_over_total', 'corr_5min', 'corr_5min_diff']].to_dict()
                if 'Tot_ict' in sub.index else None,
                'vs_Tot_cdz': sub.loc['Tot_cdz', ['ratio_group_over_total', 'corr_5min', 'corr_5min_diff']].to_dict()
                if 'Tot_cdz' in sub.index else None,
                'qe-cdz-f_cdz1-6_vs_Tot_cdz': cdzf.loc['Tot_cdz', ['ratio_group_over_total', 'corr_5min']].to_dict()
                if 'Tot_cdz' in cdzf.index else None},
                'kW / ratio / r', SRC, 'qe-cdz-1 i*, qe-cdz-2 qf_*; qe-cdz-f cdz1..cdz6; Tot_ict, Tot_cdz', month,
                int(dv[(dv.month == month) & dv.panel.isin(['qe-cdz-1', 'qe-cdz-2'])].shape[0]),
                '5 min means, group sums, mean ratio and Pearson r',
                'Tot_cdz is reproduced by qe-cdz-f cdz1..cdz6 (the Vertiv CRACs), not by qe-cdz-1/2, whose sum is '
                '12-23x Tot_cdz and does not track Tot_ict either (see qe_cdz_1_2_weather_dependence).')
    wx = {}
    for month in MONTHS:
        d = load(month, 'Potenza_attiva')
        d = d[d.panel.isin(['qe-cdz-1', 'qe-cdz-2'])]
        s10 = d.set_index('timestamp').groupby(['panel', 'device'], observed=True)['value'].resample('10min').mean()
        s10 = s10.unstack([0, 1])
        S = s10.sum(axis=1, min_count=int(0.8 * s10.shape[1]))
        w = pd.read_parquet(os.path.join(D, month, f'{month}__weather_pub__temp.parquet'))
        wt = w.set_index('timestamp')['value'].resample('10min').mean()
        j = pd.concat([S, wt], axis=1).dropna()
        j.columns = ['S', 'T']
        f = load(month, 'Fattore_di_potenza')
        f = f[f.panel.isin(['qe-cdz-1', 'qe-cdz-2'])]['value']
        hr = S.groupby(S.index.hour).mean()
        wx[month] = {'corr_10min_sum_vs_outdoor_temp': j.S.corr(j['T']),
                     'slope_kW_per_C': float(np.polyfit(j['T'], j.S, 1)[0]),
                     'sum_mean_kW': S.mean(), 'hour_of_day_profile_range_kW': float(hr.max() - hr.min()),
                     'PF_fraction_exactly_1': float((f == 1).mean())}
    P.add('qe_cdz_1_2_weather_dependence', wx, 'r / kW per C / kW / fraction', SRC + ' + weather_pub temp',
          'qe-cdz-1 i*, qe-cdz-2 qf_* Potenza_attiva; weather_pub temp; Fattore_di_potenza',
          'June 2021 and January 2022 (UTC)', len(wx),
          '10 min means; sum over breakers (>= 80 % present); Pearson r and OLS slope against outdoor temperature',
          'The qe-cdz-1/2 sum follows outdoor temperature (strongly in June) and is higher in summer, while it does '
          'not track Tot_ict or Tot_cdz: consistent with cooling equipment outside the Tot_cdz set (the panel name '
          'means "condizionamento"), not IT racks. Exact equipment is not documented. Their PF reads exactly 1.00 '
          'in >99.9 % of rows: a placeholder, not a measurement.')
    act = dv[(dv.P_kW_mean > 0.05) & (dv.n > 1000)]
    by = {}
    for cl, g in act.groupby('class_from_name'):
        by[cl] = {'n_device_months': len(g), 'P_kW_mean_p50': g.P_kW_mean.median(), 'P_kW_mean_min': g.P_kW_mean.min(),
                  'P_kW_mean_max': g.P_kW_mean.max(), 'cv_p50': g.cv.median(), 'PF_p50_median': g.PF_p50.median(),
                  'PF_p50_min': g.PF_p50.min(), 'PF_p50_max': g.PF_p50.max(),
                  'imbalance_pct_p50_median': g.imbalance_pct_p50.median() if 'imbalance_pct_p50' in g else None}
    P.add('device_stats_by_class', by, 'kW / PF / %', SRC, 'Potenza(_attiva), Fattore_di_potenza, Corrente_L1..L3',
          'June 2021 and January 2022', len(act),
          'per device-month: mean power, CV, median valid PF (0 < PF <= 1), median 1 min current imbalance '
          '(100*max|I_k-I_avg|/I_avg, all phases > 0.5 A); then summarised per name-based class',
          'Classes come from panel/device names only (see name_class() in the script) and are guesses except '
          'qe-cdz-f cdz1..cdz6, whose names match the Vertiv CRAC devices.')
    qc = act[act.panel.isin(['qe-cdz-1', 'qe-cdz-2'])]
    P.add('qe_cdz_breaker_stats', {'n_device_months': len(qc), 'P_kW_mean_p10': qc.P_kW_mean.quantile(.1),
                                   'P_kW_mean_p50': qc.P_kW_mean.median(), 'P_kW_mean_p90': qc.P_kW_mean.quantile(.9),
                                   'P_kW_max': qc.P_kW_max.max(), 'cv_p50': qc.cv.median(),
                                   'PF_p50_median': qc.PF_p50.median(), 'PF_p5_median': qc.PF_p5.median(),
                                   'imbalance_pct_p50_median': qc.imbalance_pct_p50.median(),
                                   'imbalance_pct_p95_median': qc.imbalance_pct_p95.median()},
          'kW / PF / %', SRC, 'qe-cdz-1 i*, qe-cdz-2 qf_*', 'June 2021 and January 2022', len(qc),
          'per breaker-month statistics, then quantiles across breakers')
    pfc = binned_curve(np.concatenate(pfx), np.concatenate(pfy), np.arange(0, 42.1, 2.0), min_n=50)
    pfc = pfc.rename(columns={'x_lo': 'kW_lo', 'x_hi': 'kW_hi', 'x_mid': 'kW_median', 'mean': 'PF_mean', 'std': 'PF_std',
                              'p10': 'PF_p10', 'p50': 'PF_p50', 'p90': 'PF_p90'})
    save_csv(pfc, 'cineca_qe_cdz_pf_vs_kw.csv')
    charts.append(chart('cineca_qe_cdz_pf_vs_kw.csv', 'CINECA qe-cdz-1/2 breakers: power factor vs power', 'kW_median',
                        ['PF_p10', 'PF_p50', 'PF_p90'], 'line',
                        'Potenza_attiva joined to the nearest Fattore_di_potenza within 30 s; valid PF only; 2 kW bins; '
                        'both months pooled. Flat at 1.00: the PF register on these breakers is a placeholder, so do '
                        'not use it as a PF-vs-load shape'))
    imc = binned_curve(np.concatenate(imbx), np.concatenate(imby), np.arange(0, 42.1, 2.0), min_n=50)
    imc = imc.rename(columns={'x_lo': 'kW_lo', 'x_hi': 'kW_hi', 'x_mid': 'kW_median', 'mean': 'imbalance_pct_mean',
                              'std': 'imbalance_pct_std', 'p10': 'imbalance_pct_p10', 'p50': 'imbalance_pct_p50',
                              'p90': 'imbalance_pct_p90'})
    save_csv(imc, 'cineca_breaker_imbalance_vs_kw.csv')
    charts.append(chart('cineca_breaker_imbalance_vs_kw.csv', 'CINECA 3-phase breakers: current imbalance vs power',
                        'kW_median', ['imbalance_pct_p10', 'imbalance_pct_p50', 'imbalance_pct_p90'], 'line',
                        '1 min means; all devices with Corrente_L1..L3 (qe-cdz-1/2, smartlink, qe-cdz-f, qe-pc-a1/a2) '
                        'below 42 kW; both months'))
    edges = np.arange(0, 42.1, 1.0)
    h = {'kW_lo': edges[:-1], 'kW_mid': edges[:-1] + 0.5}
    for month in MONTHS:
        vals = []
        for pn in ('qe-cdz-1', 'qe-cdz-2'):
            d = load(month, 'Potenza_attiva')
            vals.append(d[d.panel == pn]['value'].to_numpy())
        v = np.concatenate(vals)
        hh, _ = np.histogram(v, bins=edges)
        h[f'fraction_{month}'] = hh / hh.sum()
    save_csv(pd.DataFrame(h), 'cineca_qe_cdz_power_hist.csv')
    charts.append(chart('cineca_qe_cdz_power_hist.csv', 'CINECA qe-cdz-1/2 breaker power distribution', 'kW_mid',
                        [f'fraction_{m}' for m in MONTHS], 'hist', 'all raw ~61 s samples of the 28 breakers, 1 kW bins'))
    sent = dv.PF_sentinel_frac.mean()
    save_quirks('cineca-m100', 'logics_breaker', q.result(
        'June 2021 and January 2022 (UTC)',
        'Long format per metric (timestamp, value, panel, device); each metric file has its own timestamps, so join '
        'metrics by nearest time. Sampling ~61 s per device with gaps (dt stats from the power metric). '
        f'Fattore_di_potenza contains the sentinel {SENTINEL:.0f} ((2^31-1)/100, overflow/invalid; mean fraction '
        f'per device {sent:.3f}) and 2.00 on idle/spare breakers; PF rows are much sparser than power rows on many '
        'devices. Spare breakers (scorta*, emer-*) have ~33 rows per month, all 0. Units as metric names say '
        '(Potenza kW, Corrente A, Tensione/Volt V, Energia kWh); misure-quadro-mt Volt* is the MV side (~15 kV).',
        phys_desc='PF outside [-1,1] (incl. sentinel and 2.00); currents or powers < -1'))
    P.save()
    register_charts(charts, 'cineca_')


if __name__ == '__main__':
    main()
