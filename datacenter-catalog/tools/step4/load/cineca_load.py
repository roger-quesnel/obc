"""CINECA Marconi100 facility totals (logics_pub): IT load shape (Tot_ict), June-vs-January
seasonality of PUE and overhead ratios vs outdoor temperature (weather_pub temp), steps, quirks.

Input : acquired/cineca-m100/<21-06|22-01>/<yy-mm>__logics_pub__{Tot,Tot_ict,Tot_cdz,Tot_chiller,Tot_qpompe,
        Tot_servizi,Pue}.parquet (panel 'generals'; device 'pue' = whole site, Pue also 'pue_sala_n'),
        <yy-mm>__weather_pub__temp.parquet (10 min, degC).
Units : kW for Tot*, PUE dimensionless (docs/logics.md). Timestamps UTC; shapes in Europe/Rome.
Output: synthetic-params/load/cineca_*.{json,csv}; quirks/cineca-m100__logics_<metric>.json
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import common as C

SRC = 'CINECA Marconi100 ExaData logics_pub (Zenodo 7589131 / 7589942)'
TZ = 'Europe/Rome'
NATIVE = 61.0
MONTHS = {'21-06': ['2021-06-02'], '22-01': ['2022-01-06']}  # Festa della Repubblica (Wed), Epiphany (Thu); 01-01 is a Saturday
METRICS = ['Tot', 'Tot_ict', 'Tot_cdz', 'Tot_chiller', 'Tot_qpompe', 'Tot_servizi', 'Pue']
BASE = os.path.join(C.ACQ, 'cineca-m100')


def rd(mon, metric, device='pue'):
    d = pd.read_parquet(os.path.join(BASE, mon, f'{mon}__logics_pub__{metric}.parquet'))
    d = d[d.device == device].sort_values('timestamp')
    return d.set_index('timestamp').value.astype(float)


def clean(s, lo_frac=0.3, hi_frac=3.0):
    """Drop dropouts/glitches: values < lo_frac or > hi_frac x the monthly median."""
    med = s.median()
    bad = (s < lo_frac * med) | (s > hi_frac * med)
    return s[~bad], int(bad.sum())


def main():
    # ---------------- quirks for the facility totals (both months, raw values)
    for metric in ['Tot', 'Tot_ict', 'Tot_cdz', 'Tot_chiller', 'Tot_qpompe', 'Pue']:
        qa = C.QuirkAcc(NATIVE, decimals=4)
        devs = ['pue', 'pue_sala_n'] if metric == 'Pue' else ['pue']
        extra = {}
        for mon in MONTHS:
            for dev in devs:
                s = rd(mon, metric, dev)
                qa.add(C.to_seconds(s.index), s.to_numpy())
                med = s.median()
                extra[f'{mon}_{dev}'] = {'n': len(s), 'median': float(med), 'zeros': int((s == 0).sum()),
                                         'below_0.3x_median': int((s < 0.3 * med).sum()),
                                         'above_3x_median': int((s > 3 * med).sum())}
        C.save_quirks('cineca-m100', f'logics_{metric}', qa.result(
            '2021-06-01..06-30 and 2022-01-01..01-31 (UTC)',
            f'logics_pub {metric}, panel generals, device(s) {devs}; unit '
            f'{"dimensionless" if metric == "Pue" else "kW"}; rows are not time-ordered in the parquet; nominal ~61 s '
            '(per-month dt in extra). Dropouts to 0 and glitch spikes (e.g. Pue 565 in 22-01) present; see extra.',
            {'per_month_device': extra}))

    P = C.Params('cineca_load_params.json')
    how_rows, hist_rows, ccdf_rows, hourly_tabs, seas = [], [], [], [], []
    for mon, hol in MONTHS.items():
        raw = {m: rd(mon, m) for m in METRICS}
        cl, nbad = {}, {}
        for m in METRICS:
            cl[m], nbad[m] = clean(raw[m])
        w = pd.read_parquet(os.path.join(BASE, mon, f'{mon}__weather_pub__temp.parquet')).sort_values('timestamp')
        temp = w.set_index('timestamp').value.astype(float)
        period = f'{raw["Tot_ict"].index[0].isoformat()} .. {raw["Tot_ict"].index[-1].isoformat()}'
        ict = cl['Tot_ict']
        st, hw, hourly, tm = C.load_shape(ict, TZ, NATIVE, hol)
        pfx = f'cineca.{mon}.Tot_ict'
        C.shape_params(P, st, SRC, 'logics_pub Tot_ict (panel generals, device pue), kW', period, len(ict), TZ, pfx,
                       f'holidays excluded from weekday group: {hol}; {nbad["Tot_ict"]} dropout/glitch samples removed (<0.3x or >3x median)')
        hw.insert(0, 'series', f'{mon}_Tot_ict')
        how_rows.append(hw)
        for m_, lab in ((ict.tz_convert(TZ), 'native_1min'), (tm, '10min'), (hourly, '1h')):
            so, r = C.step_stats(m_, lab)
            C.step_params(P, so, SRC, 'Tot_ict', period, pfx)
            h, c = C.step_hist_rows(r, f'cineca.{mon}.Tot_ict', lab)
            hist_rows.append(h)
            ccdf_rows.append(c)
        # hourly table of all totals + temp
        H = pd.DataFrame({m: C.bin_means(cl[m].tz_convert(TZ), '1h', NATIVE) for m in METRICS})
        H['temp_C'] = C.bin_means(temp.tz_convert(TZ), '1h', 600.0)
        H['Tot_over_ict'] = H.Tot / H.Tot_ict
        for m in ('Tot_cdz', 'Tot_chiller', 'Tot_qpompe', 'Tot_servizi'):
            H[f'{m}_over_ict'] = H[m] / H.Tot_ict
        H['residual_over_ict'] = (H.Tot - H.Tot_ict - H.Tot_cdz - H.Tot_chiller - H.Tot_qpompe - H.Tot_servizi.fillna(0)) / H.Tot_ict
        H['month'] = mon
        hourly_tabs.append(H)
        rec = {'month': mon, 'Tot_ict_kW': H.Tot_ict.mean(), 'Tot_kW': H.Tot.mean(), 'Pue_reported': H.Pue.mean(),
               'Tot_over_ict': (H.Tot.mean() / H.Tot_ict.mean()),
               'Tot_cdz_kW': H.Tot_cdz.mean(), 'Tot_chiller_kW': H.Tot_chiller.mean(), 'Tot_qpompe_kW': H.Tot_qpompe.mean(),
               'Tot_servizi_kW': H.Tot_servizi.mean(),
               'cdz_over_ict': H.Tot_cdz.mean() / H.Tot_ict.mean(), 'chiller_over_ict': H.Tot_chiller.mean() / H.Tot_ict.mean(),
               'qpompe_over_ict': H.Tot_qpompe.mean() / H.Tot_ict.mean(),
               'residual_over_ict': H.residual_over_ict.mean(),
               'temp_mean_C': temp.mean(), 'temp_p5_C': temp.quantile(0.05), 'temp_p95_C': temp.quantile(0.95),
               'n_hours': int(H.Tot_ict.notna().sum())}
        seas.append(rec)
        # within-month hourly regressions vs outdoor temperature
        for y in ('Pue', 'Tot_over_ict', 'Tot_chiller_over_ict', 'Tot_cdz_over_ict', 'Tot_ict'):
            ok = H[[y, 'temp_C']].dropna()
            k, c0 = np.polyfit(ok.temp_C, ok[y], 1)
            P.add(f'cineca.{mon}.{y}_vs_outdoor_temp', {'slope_per_C': float(k), 'intercept': float(c0),
                                                        'r': float(np.corrcoef(ok.temp_C, ok[y])[0, 1])},
                  f'{"kW" if y == "Tot_ict" else "ratio"} per degC', SRC, f'{y}; weather_pub temp', period, len(ok),
                  'least squares on hourly means within the month (local time)')
    S = pd.DataFrame(seas)
    C.save_csv(S, 'cineca_seasonal_summary.csv')
    HH = pd.concat(hourly_tabs)
    out = HH.reset_index().rename(columns={'timestamp': 'hour_local'})
    out['hour_local'] = out.hour_local.astype(str)
    C.save_csv(out, 'cineca_hourly_totals_temp.csv')
    for _, r in S.iterrows():
        P.add(f'cineca.{r.month}.seasonal_summary', {k: r[k] for k in S.columns if k != 'month'}, 'kW / ratio / degC', SRC,
              'Tot, Tot_ict, Tot_cdz, Tot_chiller, Tot_qpompe, Tot_servizi, Pue (device pue); weather_pub temp',
              r.month, int(r.n_hours), 'means of hourly means (after dropout removal); ratios = ratio of monthly means; '
              'residual = Tot - ict - cdz - chiller - qpompe - servizi')
    # pooled (both months) relations vs outdoor temperature
    for y in ('Pue', 'Tot_over_ict', 'Tot_chiller_over_ict', 'Tot_cdz_over_ict'):
        ok = HH[[y, 'temp_C']].dropna()
        k, c0 = np.polyfit(ok.temp_C, ok[y], 1)
        # binned curve
        P.add(f'cineca.pooled.{y}_vs_outdoor_temp', {'slope_per_C': float(k), 'intercept': float(c0),
                                                     'r': float(np.corrcoef(ok.temp_C, ok[y])[0, 1])},
              'ratio per degC', SRC, f'{y}; weather_pub temp', 'June 2021 + January 2022', len(ok),
              'least squares on hourly means of both months pooled', 'two months only: confounded with any other seasonal change (e.g. free-cooling mode, IT load level)')
    bins = np.arange(-4, 37, 2)
    HH['temp_bin_C'] = pd.cut(HH.temp_C, bins, labels=(bins[:-1] + 1)).astype(float)
    cur = HH.groupby('temp_bin_C')[['Pue', 'Tot_over_ict', 'Tot_chiller_over_ict', 'Tot_cdz_over_ict', 'Tot_qpompe_over_ict']].agg(['mean', 'count'])
    cur.columns = [f'{a}_{b}' for a, b in cur.columns]
    cur = cur.reset_index()
    cur = cur[cur.Pue_count >= 3]
    C.save_csv(cur, 'cineca_overhead_vs_outdoor_temp.csv')
    P.add('cineca.Pue_reported_vs_Tot_over_ict', float((HH.Pue - HH.Tot_over_ict).median()), 'PUE units', SRC,
          'Pue (device pue) vs Tot/Tot_ict', 'both months', int(HH[['Pue', 'Tot_over_ict']].dropna().shape[0]),
          'median hourly difference between the reported PUE and Tot/Tot_ict')
    P.save()
    C.save_csv(pd.concat(how_rows, ignore_index=True), 'cineca_how_profiles.csv')
    C.save_csv(pd.concat(hist_rows, ignore_index=True), 'cineca_step_hist.csv')
    C.save_csv(pd.concat(ccdf_rows, ignore_index=True), 'cineca_step_ccdf.csv')
    C.register_charts([
        C.chart('cineca_how_profiles.csv', 'CINECA M100 Tot_ict hour-of-week profile, June 2021 vs January 2022',
                'hour_of_week', ['mean_norm', 'p5_10min_norm', 'p95_10min_norm'], 'line',
                'hour 0 = Monday 00:00 Europe/Rome; each month normalised to its own mean', 'series'),
        C.chart('cineca_overhead_vs_outdoor_temp.csv', 'CINECA overhead ratios vs outdoor temperature (2 degC bins)',
                'temp_bin_C', ['Pue_mean', 'Tot_over_ict_mean', 'Tot_chiller_over_ict_mean', 'Tot_cdz_over_ict_mean'],
                'line', 'hourly means of June 2021 and January 2022 pooled; bins with >=3 hours'),
        C.chart('cineca_hourly_totals_temp.csv', 'CINECA hourly PUE vs outdoor temperature', 'temp_C', ['Pue'], 'scatter',
                'one point per hour; colour by month', 'month'),
        C.chart('cineca_seasonal_summary.csv', 'CINECA June vs January means', 'month',
                ['Pue_reported', 'cdz_over_ict', 'chiller_over_ict', 'qpompe_over_ict'], 'step', 'two rows: 21-06, 22-01'),
        C.chart('cineca_step_hist.csv', 'CINECA Tot_ict distribution of relative steps dP/P', 'dP_over_P_bin_center',
                ['fraction_of_steps'], 'hist', 'filter by lag', 'series_lag'),
        C.chart('cineca_step_ccdf.csv', 'CINECA Tot_ict tail of |dP/P|', 'abs_dP_over_P_threshold', ['fraction_exceeding'],
                'line', 'log-x suggested; filter by lag', 'series_lag'),
    ], 'cineca_')
    print(S.T.to_string())


if __name__ == '__main__':
    main()
