"""ORNL Frontier 2023: compute-power load shape (10 min), monthly seasonality of coolant temps/flows,
waste heat, accessory power and PUE, step statistics, quirks.

Input : acquired/frontier/frontier2023.xlsx sheet Frontier2023 (via frontier_read.py cache).
Time  : naive wall clock; the 2023-03-12 02:00-02:50 rows are absent and 2023-11-05 01:00-01:50 appears once,
        so the clock is US/Eastern local with DST (assumed America/New_York; the repeated hour is missing).
        574 timestamps carry ms jitter and are rounded to 10 min.
Units : row 2 of the sheet (degC, gpm, MW, '-'). Total = Compute + accessory and PUE = Total / Compute exactly.
No outdoor weather is in the workbook and none was downloaded: outdoor relations cannot be measured here.
Output: synthetic-params/load/frontier_*.{json,csv}; quirks/frontier__*.json
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import common as C
import frontier_read

SRC = 'ORNL Frontier HPC & facility data 2023 (Figshare 24391240)'
TZ = 'America/New_York'
NATIVE = 600.0
HOLIDAYS = ['2023-01-02', '2023-01-16', '2023-02-20', '2023-05-29', '2023-06-19', '2023-07-04', '2023-09-04',
            '2023-10-09', '2023-11-10', '2023-11-23', '2023-12-25']  # US federal holidays (observed dates)
CP = 'Frontier Compute Power'
AP = 'Frontier Facility accessory Power'
TP = 'Frontier Total Power'
PUE = 'Power Usage Effectiveness'
SUP = 'Overall Coolant Supply Temp'
RET = ['SubLoop1-Coolant Return Temp', 'SubLoop2-Coolant Return Temp', 'SubLoop3-Coolant Return Temp',
       'Overall-average Coolant Return Temp']
FLO = ['SubLoop1-Coolant FLow', 'SubLoop2-Coolant FLow', 'SubLoop3-Coolant FLow', 'Overall Coolant FLow']
WH = ['SubLoop1_WasteHeat', 'SubLoop2_WasteHeat', 'SubLoop3_WasteHeat', 'Overall_WasteHeat']


def main():
    d, units = frontier_read.load()
    jitter = int((d.t != d.t.dt.round('10min')).sum())
    d['t'] = d.t.dt.round('10min')
    loc_idx = pd.DatetimeIndex(d.t).tz_localize(TZ, ambiguous=True, nonexistent='shift_forward')
    d.index = loc_idx
    tsec = C.to_seconds(loc_idx)
    period = f'{d.t.iloc[0]} .. {d.t.iloc[-1]} (US/Eastern wall clock)'

    # ---------------- quirks
    for pc, cols, note in (('coolant_return_temp', RET, 'degC; SubLoop1-3 + Overall-average (Overall-average has 122 blanks)'),
                           ('coolant_supply_temp', [SUP], 'degC'),
                           ('coolant_flow', FLO, 'gpm; SubLoop1-3 + Overall'),
                           ('waste_heat', WH, 'MW; SubLoop1-3 + Overall (derived from flow x dT per the readme description)'),
                           ('compute_power', [CP], 'MW, "Frontier HPC Power demand"'),
                           ('accessory_power', [AP], 'MW, "Data Center accessory power demand"'),
                           ('total_power', [TP], 'MW; equals Compute + accessory exactly (derived)'),
                           ('pue', [PUE], 'dimensionless; equals Total/Compute exactly (derived)')):
        qa = C.QuirkAcc(NATIVE, decimals=6)
        rep = {}
        for c in cols:
            x = d[c].to_numpy()
            qa.add(tsec, x)
            eq = x[1:] == x[:-1]
            mins = d.t.dt.minute.to_numpy()[1:]
            rep[c] = {'fraction_equal_to_previous': float(eq.mean()),
                      'by_minute_of_hour': {int(k): float(eq[mins == k].mean()) for k in (0, 10, 20, 30, 40, 50)}}
        held = pc in ('compute_power', 'accessory_power', 'total_power', 'pue')
        C.save_quirks('frontier', pc, qa.result(
            period, f'{note}. Native columns: {cols}. Gaps measured on UTC-converted times (the DST-end repeated hour '
                    'is absent -> one 70-min gap on 2023-11-05). Many 6-16 h gaps in May-June 2023.'
                    + (' About 1/3 of the 10-min values repeat the previous value and almost never at :00/:30: the power '
                       'columns look like a 15-min source sample-and-held onto the 10-min grid (effective interval 15 min).'
                       if held else ''),
            {'timestamps_with_ms_jitter': jitter, 'rows': len(d), 'consecutive_repeats': rep,
             'effective_interval_s': 900.0 if held else 600.0}))

    P = C.Params('frontier_load_params.json')
    s = d[CP].astype(float)
    st, hw, hourly, tm = C.load_shape(s, TZ, NATIVE, HOLIDAYS)
    pts = f'{CP} (MW)'
    C.shape_params(P, st, SRC, pts, period, int(s.notna().sum()), TZ, 'frontier.compute',
                   f'US federal holidays excluded from weekday group: {HOLIDAYS}')
    hw.insert(0, 'series', 'compute_power_2023')
    how_rows = [hw]
    hist_rows, ccdf_rows = [], []
    # power is a 15-min source held on a 10-min grid: also give 10-min steps without the exact repeats and 30-min steps
    snr = s.tz_convert(TZ)
    snr = snr[snr.diff() != 0]
    for m, lab in ((tm, '10min'), (snr, '10min_nonrepeat'), (C.bin_means(s.tz_convert(TZ), '30min', NATIVE), '30min'),
                   (hourly, '1h')):
        so, r = C.step_stats(m, lab)
        C.step_params(P, so, SRC, pts, period, 'frontier.compute')
        h, c = C.step_hist_rows(r, 'frontier.compute', lab)
        hist_rows.append(h)
        ccdf_rows.append(c)
        if lab == '10min':
            big = r[r.abs() > 0.2]
            # cluster large steps that are within 1 h of each other
            ev = []
            for t, v in big.items():
                if ev and (t - ev[-1]['t_last']).total_seconds() <= 3600:
                    ev[-1]['t_last'] = t
                    ev[-1]['n'] += 1
                    ev[-1]['max_abs'] = max(ev[-1]['max_abs'], abs(v))
                else:
                    ev.append({'t_first': t, 't_last': t, 'n': 1, 'max_abs': abs(v), 'sign_first': int(np.sign(v))})
            P.add('frontier.compute.large_steps_10min', {
                'n_steps_gt_0.2': int(len(big)), 'n_clusters_1h': len(ev),
                'clusters_per_week': len(ev) / (so['covered_days'] / 7),
                'cluster_max_abs_quantiles': {f'p{q}': float(np.percentile([e['max_abs'] for e in ev], q)) for q in (10, 50, 90, 100)} if ev else None,
                'first_10': [{'t_local': str(e['t_first']), 'n': e['n'], 'max_abs': e['max_abs'], 'sign_first': e['sign_first']} for e in ev[:10]]},
                'count / fraction', SRC, pts, period, so['n'],
                '10-min steps with |dP/P_prev| > 0.2; clusters = such steps within 1 h of the previous one')
    # monthly compute-power shape stats (to show how shape varies through the year)
    mrows = []
    for mo in range(1, 13):
        sm = s[s.index.month == mo]
        if sm.notna().sum() < 1000:
            continue
        sti, _, _, tmi = C.load_shape(sm, TZ, NATIVE, HOLIDAYS)
        ss, _ = C.step_stats(tmi, '10min')
        mrows.append({'month': mo, 'mean_MW': sti['mean'], 'weekday_weekend_ratio': sti['weekday_weekend_ratio'],
                      'peak_over_mean_hourly': sti['peak_over_mean_hourly'], 'daily_mean_cv': sti['daily_mean_cv'],
                      'hourly_cv': sti['hourly_cv'], 'p1_over_max_10min': sti['idle_floor_p1_over_max_sub'],
                      'step10_std': ss['std'], 'step10_gt0.2_per_day': ss['abs_exceed_per_day']['gt_0.2']})
    MS = pd.DataFrame(mrows)

    # ---------------- monthly seasonality (all columns)
    cols = [SUP] + RET + FLO + WH + [CP, AP, TP, PUE]
    g = d[cols].groupby(d.index.month)
    mon = g.mean()
    mon.columns = [f'{c} ({units.get(c, "").strip("() ").replace(" ", "")})' for c in mon.columns]
    mon.insert(0, 'n_10min_rows', g.size().values)
    mon.insert(1, 'coverage', g.size().values / (pd.Series([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31], index=range(1, 13)) * 144).values)
    e = d[[CP, AP, TP]].groupby(d.index.month).sum()
    mon['PUE_energy_weighted (-)'] = (e[TP] / e[CP]).values
    mon['accessory_over_compute (-)'] = (e[AP] / e[CP]).values
    mon['waste_heat_over_compute (-)'] = (d[WH[-1]].groupby(d.index.month).sum() / e[CP]).values
    mon['return_avg_minus_supply_C (degC)'] = (d[RET[-1]] - d[SUP]).groupby(d.index.month).mean().values
    mon['supply_temp_p95 (degC)'] = d[SUP].groupby(d.index.month).quantile(0.95).values
    mon = mon.reset_index().rename(columns={'index': 'month', 't': 'month'})
    mon.columns = ['month'] + list(mon.columns[1:])
    mon = mon.merge(MS.add_prefix('compute_').rename(columns={'compute_month': 'month'}), on='month', how='left')
    C.save_csv(mon, 'frontier_monthly.csv')
    P.add('frontier.monthly_means', mon.set_index('month').to_dict(orient='index'), 'see column names', SRC,
          ', '.join(cols), period, len(d), 'calendar-month means of the 10-min rows (local); PUE_energy_weighted = sum Total / sum Compute; '
          'compute_* = per-month load-shape stats of Compute Power', 'May and June have many 6-16 h gaps (coverage column)')
    yr = {'PUE_energy_weighted': float(d[TP].sum() / d[CP].sum()), 'PUE_mean_10min': float(d[PUE].mean()),
          'accessory_MW_mean': float(d[AP].mean()), 'compute_MW_mean': float(d[CP].mean()),
          'supply_temp_C_mean': float(d[SUP].mean()), 'waste_heat_over_compute': float(d[WH[-1]].sum() / d[CP].sum())}
    P.add('frontier.annual_summary', yr, 'mixed', SRC, ', '.join([CP, AP, TP, PUE, SUP, WH[-1]]), period, len(d), 'whole-year means / ratios')
    amp = {c: float(mon[c].max() - mon[c].min()) for c in mon.columns if c not in ('month', 'n_10min_rows', 'coverage')}
    P.add('frontier.monthly_amplitude', amp, 'column units', SRC, ', '.join(cols), period, 12, 'max - min of the 12 monthly means')
    # relations: accessory and PUE vs month, compute, supply temperature (supply temp is NOT outdoor temp)
    H = d[[CP, AP, PUE, SUP] + RET[-1:] + WH[-1:]].resample('1h').mean().dropna()
    X = np.column_stack([np.ones(len(H)), H[CP], H[SUP]])
    beta, *_ = np.linalg.lstsq(X, H[AP].to_numpy(), rcond=None)
    pred = X @ beta
    r2 = 1 - ((H[AP] - pred) ** 2).sum() / ((H[AP] - H[AP].mean()) ** 2).sum()
    P.add('frontier.accessory_power_model', {'intercept_MW': float(beta[0]), 'per_MW_compute': float(beta[1]),
                                             'per_degC_supply': float(beta[2]), 'r2': float(r2),
                                             'corr_accessory_compute': float(H[AP].corr(H[CP])),
                                             'corr_accessory_supply_temp': float(H[AP].corr(H[SUP]))},
          'MW, MW/MW, MW/degC', SRC, f'{AP} ~ {CP} + {SUP}', period, len(H),
          'least squares on hourly means', 'supply temperature is a proxy for heat-rejection conditions, not outdoor weather '
          '(no outdoor data in the workbook)')
    X2 = np.column_stack([np.ones(len(H)), 1.0 / H[CP], H[SUP]])
    b2, *_ = np.linalg.lstsq(X2, H[PUE].to_numpy(), rcond=None)
    pr2 = X2 @ b2
    r22 = 1 - ((H[PUE] - pr2) ** 2).sum() / ((H[PUE] - H[PUE].mean()) ** 2).sum()
    P.add('frontier.pue_model', {'intercept': float(b2[0]), 'per_1_over_compute_MW': float(b2[1]), 'per_degC_supply': float(b2[2]),
                                 'r2': float(r22), 'corr_pue_compute': float(H[PUE].corr(H[CP])),
                                 'corr_pue_supply_temp': float(H[PUE].corr(H[SUP]))},
          '-, MW, 1/degC', SRC, f'{PUE} ~ 1/{CP} + {SUP}', period, len(H),
          'least squares on hourly means (PUE = 1 + accessory/compute, so 1/compute carries the fixed accessory load)')
    # waste heat vs compute
    k, c0 = np.polyfit(H[CP], H[WH[-1]], 1)
    P.add('frontier.waste_heat_vs_compute', {'slope': float(k), 'intercept_MW': float(c0), 'r': float(H[CP].corr(H[WH[-1]]))},
          'MW/MW', SRC, f'{WH[-1]} ~ {CP}', period, len(H), 'least squares on hourly means')
    # supply temperature diurnal profile (proxy of heat-rejection weather): hour-of-day by season
    sup = d[SUP].resample('1h').mean()
    hod = sup.groupby([sup.index.month, sup.index.hour]).mean().unstack()
    hodn = hod.sub(hod.mean(axis=1), axis=0)
    P.add('frontier.supply_temp_diurnal_amplitude_by_month', {int(m): float(hodn.loc[m].max() - hodn.loc[m].min()) for m in hodn.index},
          'degC', SRC, SUP, period, int(sup.notna().sum()), 'max - min of the mean hour-of-day profile per month')
    P.save()
    C.save_csv(pd.concat(how_rows, ignore_index=True), 'frontier_how_profiles.csv')
    C.save_csv(pd.concat(hist_rows, ignore_index=True), 'frontier_step_hist.csv')
    C.save_csv(pd.concat(ccdf_rows, ignore_index=True), 'frontier_step_ccdf.csv')
    dd = d[[CP, AP, PUE, SUP, WH[-1]]].resample('1D').mean()
    dd.columns = ['compute_MW', 'accessory_MW', 'PUE', 'supply_temp_C', 'waste_heat_MW']
    dd = dd.rename_axis('date_local').reset_index()
    dd['date_local'] = dd.date_local.dt.strftime('%Y-%m-%d')
    C.save_csv(dd, 'frontier_daily.csv')
    C.register_charts([
        C.chart('frontier_how_profiles.csv', 'Frontier compute power hour-of-week profile (2023)', 'hour_of_week',
                ['mean_norm', 'p5_10min_norm', 'p95_10min_norm'], 'line', 'hour 0 = Monday 00:00 US/Eastern; normalised to annual mean'),
        C.chart('frontier_monthly.csv', 'Frontier monthly means: PUE and accessory power', 'month',
                ['Power Usage Effectiveness (-)', 'PUE_energy_weighted (-)', 'Frontier Facility accessory Power (MW)'], 'line',
                'two y scales; coverage column shows May/June gaps'),
        C.chart('frontier_monthly.csv', 'Frontier monthly coolant temperatures', 'month',
                ['Overall Coolant Supply Temp (degC)', 'Overall-average Coolant Return Temp (degC)', 'SubLoop1-Coolant Return Temp (degC)',
                 'SubLoop2-Coolant Return Temp (degC)', 'SubLoop3-Coolant Return Temp (degC)'], 'line', ''),
        C.chart('frontier_monthly.csv', 'Frontier monthly coolant flows', 'month',
                ['SubLoop1-Coolant FLow (gpm)', 'SubLoop2-Coolant FLow (gpm)', 'SubLoop3-Coolant FLow (gpm)', 'Overall Coolant FLow (gpm)'],
                'line', ''),
        C.chart('frontier_monthly.csv', 'Frontier monthly compute power and waste heat', 'month',
                ['Frontier Compute Power (MW)', 'Overall_WasteHeat (MW)'], 'line', ''),
        C.chart('frontier_daily.csv', 'Frontier daily means', 'date_local', ['compute_MW', 'waste_heat_MW', 'supply_temp_C'], 'line',
                'mixed units'),
        C.chart('frontier_step_hist.csv', 'Frontier compute power distribution of relative steps dP/P', 'dP_over_P_bin_center',
                ['fraction_of_steps'], 'hist', 'filter by lag', 'series_lag'),
        C.chart('frontier_step_ccdf.csv', 'Frontier tail of |dP/P|', 'abs_dP_over_P_threshold', ['fraction_exceeding'], 'line',
                'log-x suggested; filter by lag', 'series_lag'),
    ], 'frontier_')
    print(mon.T.to_string())


if __name__ == '__main__':
    main()
