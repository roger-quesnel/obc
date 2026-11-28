"""INL C3 (IF-692 High Performance Computing Center, "DC HPC Energy"): hourly load shapes,
year-over-year growth, month-of-year profile, long-term level steps, 1-h steps, quirks.

Input : acquired/inl-c3/c3.xlsx (strict OOXML; parsed from xl/worksheets/sheet1.xml directly).
        Col A: ISO timestamp with float jitter (rounded to the hour). Cell style 2 = number format
        'yyyy-mm-dd hh:mm:ss "MDT"', style 4 = '... "MST"' -> wall-clock US/Mountain with an explicit DST flag.
        Col B: value, style 3 = number format '0.0"kW"' -> displayed as kW (hourly). Empty cells = shared string ''.
Output: synthetic-params/load/inl_*.{json,csv}; quirks/inl-c3__dc_hpc_power.json
"""
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import common as C

SRC = 'INL C3 c3.xlsx (IF-692 HPC Center, DC HPC Energy)'
TZ = 'America/Denver'
NATIVE = 3600.0
POINT = 'IF-692 IF-692 High Performance Computing Center DC HPC Energy'


def read():
    z = zipfile.ZipFile(os.path.join(C.ACQ, 'inl-c3', 'c3.xlsx'))
    s = z.read('xl/worksheets/sheet1.xml').decode()
    rows = re.findall(r'<row r="(\d+)"[^>]*>(.*?)</row>', s)
    out = []
    for r, body in rows[1:]:
        a = re.search(r'<c r="A\d+" s="(\d+)" t="d"><v>([^<]*)</v></c>', body)
        b = re.search(r'<c r="B\d+"([^>]*)><v>([^<]*)</v></c>', body)
        if not a:
            continue
        val = np.nan
        if b and 't="s"' not in b.group(1):
            val = float(b.group(2))
        out.append((int(r), a.group(1), a.group(2), val))
    d = pd.DataFrame(out, columns=['row', 'style', 'ts', 'kW'])
    d['wall_raw'] = pd.to_datetime(d.ts.str.slice(0, 26), format='ISO8601')
    d['wall'] = d.wall_raw.dt.round('1h')
    d['jitter_s'] = (d.wall_raw - d.wall).dt.total_seconds()
    d['dst'] = d['style'] == '2'
    off = np.where(d.dst, 6, 7)
    d['utc'] = (d.wall + pd.to_timedelta(off, unit='h')).dt.tz_localize('UTC')
    return d


def level_steps(daily, win=28, thr=0.08, sep=45):
    """Long-term level shifts: ratio of the median of the `win` days after day k to the median of the `win`
    days before it; local extrema with |ratio-1| > thr, at least `sep` days apart."""
    v = daily.to_numpy()
    n = len(v)
    ratio = np.full(n, np.nan)
    for k in range(win, n - win):
        b, a = v[k - win:k], v[k:k + win]
        if np.isfinite(b).sum() >= win * 0.7 and np.isfinite(a).sum() >= win * 0.7:
            ratio[k] = np.nanmedian(a) / np.nanmedian(b)
    dev = np.abs(ratio - 1)
    cand = [k for k in range(n) if np.isfinite(dev[k]) and dev[k] > thr]
    cand.sort(key=lambda k: -dev[k])
    chosen = []
    for k in cand:
        if all(abs(k - j) >= sep for j in chosen):
            chosen.append(k)
    chosen.sort()
    return [(daily.index[k], float(ratio[k]), float(np.nanmedian(v[k - win:k])), float(np.nanmedian(v[k:k + win])))
            for k in chosen], pd.Series(ratio, index=daily.index)


def main():
    d = read()
    period = f'{d.wall.iloc[0]} .. {d.wall.iloc[-1]} (US/Mountain wall clock)'
    # ---------------- quirks
    qa = C.QuirkAcc(NATIVE, decimals=6)
    qa.add(C.to_seconds(d.utc), d.kW.to_numpy())
    wall_dups = int(d.wall.duplicated().sum())
    utc_dups = int(d.utc.duplicated().sum())
    C.save_quirks('inl-c3', 'dc_hpc_power', qa.result(
        period, f'native name "{POINT}"; unit not stated in the header but the value cells carry number format 0.0"kW" '
                '(hourly mean kW; an hourly energy in kWh would be numerically equal). Timestamps are wall-clock '
                'US/Mountain with the cell style marking MDT vs MST; converted to UTC for dt statistics. '
                'Missing values are empty shared-string cells (nan_values).',
        {'timestamp_jitter_s_abs_max': float(d.jitter_s.abs().max()),
         'timestamp_jitter_s_values': sorted(set(np.round(d.jitter_s, 6).tolist()))[:5],
         'wall_clock_duplicates_at_DST_end': wall_dups, 'utc_duplicates': utc_dups,
         'missing_value_cells': int(d.kW.isna().sum()),
         'zero_values': int((d.kW == 0).sum()), 'negative_values': int((d.kW < 0).sum())}))
    s = pd.Series(d.kW.to_numpy(), index=pd.DatetimeIndex(d.utc)).sort_index()
    s = s[~s.index.duplicated()]
    full = s.reindex(pd.date_range(s.index[0], s.index[-1], freq='1h'))
    loc = full.tz_convert(TZ)
    P = C.Params('inl_load_params.json')
    how_rows = []

    # ---------------- per calendar year load shape (2021..2025 full years; 2020 and 2026 partial)
    yrows = []
    for y in range(2020, 2027):
        sy = loc[loc.index.year == y]
        if sy.notna().sum() < 24 * 20:
            continue
        st, hw, hourly, _ = C.load_shape(sy, TZ, NATIVE)
        cov = float(sy.notna().mean())
        yrows.append({'year': y, 'mean_kW': st['mean'], 'coverage': cov, 'n_hours': st['n_hours'],
                      'weekday_weekend_ratio': st['weekday_weekend_ratio'], 'peak_over_mean_hourly': st['peak_over_mean_hourly'],
                      'p5_hourly_norm': st['p5_hourly_norm'], 'p95_hourly_norm': st['p95_hourly_norm'],
                      'daily_mean_cv': st['daily_mean_cv'], 'hourly_cv': st['hourly_cv'],
                      'ac_1h': st['autocorr_hourly']['lag_1h'], 'ac_24h': st['autocorr_hourly']['lag_24h'],
                      'ac_168h': st['autocorr_hourly']['lag_168h'], 'diurnal_amplitude_weekday': st['diurnal_amplitude_weekday'],
                      'diurnal_peak_hour_weekday': st['diurnal_peak_hour_weekday'],
                      'p1_over_max_1h': st['idle_floor_p1_over_max_sub'], 'min_kW': float(sy.min()), 'max_kW': float(sy.max())})
        if y == 2025:
            C.shape_params(P, st, SRC, POINT, '2025-01-01..2025-12-31 local', st['n_hours'], TZ, 'inl.2025',
                           'US federal holidays not excluded (about 11 days/yr)')
            hw.insert(0, 'series', 'year_2025')
            how_rows.append(hw)
    Y = pd.DataFrame(yrows)
    Y['yoy_growth_pct'] = 100 * (Y.mean_kW / Y.mean_kW.shift(1) - 1)
    C.save_csv(Y, 'inl_yearly_stats.csv')
    fy = Y[(Y.year >= 2021) & (Y.year <= 2025)]
    cagr = (fy.mean_kW.iloc[-1] / fy.mean_kW.iloc[0]) ** (1 / (len(fy) - 1)) - 1
    P.add('inl.annual_mean_kW', dict(zip(Y.year.astype(str), Y.mean_kW)), 'kW', SRC, POINT, period, int(Y.n_hours.sum()),
          'mean of hourly values per calendar year (local); 2020 starts 07-18 and 2026 covers January only')
    P.add('inl.yoy_growth_pct', dict(zip(Y.year.astype(str), Y.yoy_growth_pct)), '%', SRC, POINT, period, len(Y),
          'annual mean / previous annual mean - 1 (partial years 2020, 2026 are not comparable)')
    P.add('inl.cagr_2021_2025_pct', 100 * cagr, '%/yr', SRC, POINT, '2021..2025', 5, '(mean2025/mean2021)^(1/4) - 1')
    # trailing-12-month growth at each month end (same-season comparison)
    mm = loc.resample('MS').mean()
    mcov = loc.resample('MS').count() / loc.resample('MS').size()
    mm[mcov < 0.8] = np.nan
    t12 = mm.rolling(12, min_periods=11).mean()
    g12 = 100 * (t12 / t12.shift(12) - 1)
    # month-of-year: ratio to centred 2x12 moving average (classical decomposition)
    ma = mm.rolling(12, center=True, min_periods=11).mean().rolling(2, min_periods=2).mean().shift(-1)
    ratio = mm / ma
    moy = ratio.groupby(ratio.index.month).agg(['mean', 'std', 'count'])
    # alternative: monthly mean / that calendar year's mean, full years only
    alt = []
    for y in range(2021, 2026):
        my = mm[mm.index.year == y]
        alt.append(my / my.mean())
    alt = pd.concat(alt)
    moy2 = alt.groupby(alt.index.month).agg(['mean', 'std', 'count'])
    M = pd.DataFrame({'month': range(1, 13), 'ratio_to_centred_MA_mean': moy['mean'].values,
                      'ratio_to_centred_MA_std': moy['std'].values, 'n_years_MA': moy['count'].values,
                      'ratio_to_year_mean_mean': moy2['mean'].values, 'ratio_to_year_mean_std': moy2['std'].values,
                      'n_years_full': moy2['count'].values})
    C.save_csv(M, 'inl_month_of_year.csv')
    P.add('inl.month_of_year_index', dict(zip(M.month.astype(str), M.ratio_to_centred_MA_mean)), 'ratio', SRC, POINT, period,
          int(M.n_years_MA.sum()), 'monthly mean / centred 2x12-month moving average, averaged over years (classical '
          'multiplicative decomposition, removes the growth trend); months with <80% coverage dropped',
          'see inl_month_of_year.csv for the per-month std across years and the ratio-to-calendar-year-mean variant')
    P.add('inl.month_of_year_amplitude', float(M.ratio_to_centred_MA_mean.max() - M.ratio_to_centred_MA_mean.min()), 'ratio',
          SRC, POINT, period, 12, 'max - min of the month-of-year index')
    monthly = pd.DataFrame({'month_start_local': mm.index.strftime('%Y-%m'), 'mean_kW': mm.values,
                            'coverage': mcov.values, 'trailing12_mean_kW': t12.values, 'trailing12_yoy_pct': g12.values,
                            'ratio_to_centred_MA': ratio.values})
    C.save_csv(monthly, 'inl_monthly.csv')

    # ---------------- dip episodes (maintenance windows / outages), hourly resolution
    # start: value < 0.7 x trailing 7-day median (excl. current hour) for >= 3 consecutive hours;
    # the baseline is then frozen at that trailing median and the episode lasts until the value stays
    # >= 0.9 x baseline for 24 consecutive hours (end = last hour below 0.9 x baseline).
    base = loc.rolling(168, min_periods=96).median().shift(1)
    v = loc.to_numpy()
    bv = base.to_numpy()
    idx = loc.index
    n = len(v)
    ep = []
    k = 0
    while k < n - 3:
        if np.isfinite(bv[k]) and all(np.isfinite(v[k + j]) and v[k + j] < 0.7 * bv[k] for j in range(3)):
            b0 = bv[k]
            j = k
            last_low = k
            ok_run = 0
            low_h = 0
            vmin = v[k]
            while j < n and ok_run < 24:
                if np.isfinite(v[j]):
                    if v[j] < 0.9 * b0:
                        last_low = j
                        ok_run = 0
                        low_h += int(v[j] < 0.7 * b0)
                        vmin = min(vmin, v[j])
                    else:
                        ok_run += 1
                j += 1
            seg = v[k:last_low + 1]
            ep.append({'start': idx[k], 'end': idx[last_low], 'span_h': last_low - k + 1, 'low_hours_lt_0.7': low_h,
                       'min_ratio': float(vmin / b0), 'mean_ratio': float(np.nanmean(seg) / b0),
                       'missing_hours': int((~np.isfinite(seg)).sum()), 'baseline_kW': float(b0)})
            k = j
        else:
            k += 1
    EP = pd.DataFrame(ep)
    EP['month'] = [t.month for t in EP.start]
    EP['start'] = EP.start.astype(str)
    EP['end'] = EP.end.astype(str)
    EP = EP.rename(columns={'low_hours_lt_0.7': 'low_hours'})
    C.save_csv(EP, 'inl_dip_episodes.csv')
    # month-of-year index again with dip-episode hours masked (seasonality without maintenance windows)
    keep = pd.Series(True, index=loc.index)
    for _, r in EP.iterrows():
        keep[(keep.index >= pd.Timestamp(r.start)) & (keep.index <= pd.Timestamp(r.end))] = False
    locm = loc.where(keep)
    mm2 = locm.resample('MS').mean()
    mc2 = locm.resample('MS').count() / locm.resample('MS').size()
    mm2[mc2 < 0.6] = np.nan
    ma2 = mm2.rolling(12, center=True, min_periods=11).mean().rolling(2, min_periods=2).mean().shift(-1)
    rt2 = (mm2 / ma2).groupby(mm2.index.month).agg(['mean', 'std', 'count'])
    M['ratio_to_centred_MA_dips_masked_mean'] = rt2['mean'].reindex(M.month).values
    M['ratio_to_centred_MA_dips_masked_std'] = rt2['std'].reindex(M.month).values
    M['n_years_dips_masked'] = rt2['count'].reindex(M.month).values
    C.save_csv(M, 'inl_month_of_year.csv')
    P.add('inl.month_of_year_index_dips_masked', dict(zip(M.month.astype(str), M.ratio_to_centred_MA_dips_masked_mean)),
          'ratio', SRC, POINT, period, int(M.n_years_dips_masked.sum()),
          'as inl.month_of_year_index but hours inside dip episodes are removed before the monthly means (months with <60% '
          'remaining coverage dropped)', 'use with inl.dip_episodes to generate maintenance windows separately')
    hours_in_dips = int((~keep).sum())
    P.add('inl.fraction_of_hours_in_dip_episodes', hours_in_dips / len(loc), 'fraction', SRC, POINT, period, len(loc),
          'hours between start and end of dip episodes / all hours')
    yrs = len(loc) / 8766.0
    P.add('inl.dip_episodes', {'per_year': len(EP) / yrs, 'n': len(EP),
                               'span_h_quantiles': {f'p{q}': float(EP.span_h.quantile(q / 100)) for q in (10, 50, 90, 100)},
                               'low_hours_quantiles': {f'p{q}': float(EP.low_hours.quantile(q / 100)) for q in (10, 50, 90, 100)},
                               'min_ratio_quantiles': {f'p{q}': float(EP.min_ratio.quantile(q / 100)) for q in (0, 10, 50, 90)},
                               'long_episodes_ge_72h': EP[EP.span_h >= 72][['start', 'span_h', 'min_ratio']].to_dict('records'),
                               'months_of_long_episodes': sorted(EP[EP.span_h >= 72].month.astype(int).tolist())},
          'count/yr, hours, ratio to baseline', SRC, POINT, period, len(EP),
          'start: hourly value < 0.7 x trailing 7-day median (excl. current hour) for >= 3 h; baseline frozen at start; '
          'end = last hour < 0.9 x baseline before 24 consecutive hours >= 0.9 x baseline; low_hours = hours < 0.7 x baseline',
          'recurring 1-3 week reductions to ~40-60% of baseline each autumn (Oct/Nov) look like annual maintenance; '
          'April 2021 shows a near-total shutdown (~50-100 kW)')

    # ---------------- long-term level steps (daily means, dip days masked)
    dg = loc.resample('1D')
    daily = dg.mean()
    daily[dg.count() < 20] = np.nan
    drel = daily / daily.rolling(28, min_periods=14).median().shift(1)
    masked = daily.where(~(drel < 0.85))
    steps, rat = level_steps(masked, win=42, thr=0.10, sep=60)
    srows = []
    for day, r, b, a in steps:
        # abruptness: hours for the hourly series (6-h rolling median) to move from 10% to 90% of the change within +-3 days
        seg = loc[(loc.index >= day - pd.Timedelta('3D')) & (loc.index < day + pd.Timedelta('3D'))].rolling(6, center=True).median()
        lo, hi = b + 0.1 * (a - b), b + 0.9 * (a - b)
        sgn = np.sign(a - b)
        try:
            t10 = seg[(seg - lo) * sgn >= 0].index[0]
            t90 = seg[(seg - hi) * sgn >= 0].index[0]
            rise_h = (t90 - t10).total_seconds() / 3600
        except IndexError:
            rise_h = np.nan
        srows.append({'date_local': day.strftime('%Y-%m-%d'), 'ratio_after_before': r, 'step_pct': 100 * (r - 1),
                      'median_before_kW': b, 'median_after_kW': a, 'rise_10_90_h_approx': rise_h})
    SD = pd.DataFrame(srows)
    C.save_csv(SD, 'inl_level_steps.csv')
    P.add('inl.level_steps', srows, 'date / ratio / kW / h', SRC, POINT, period, len(daily),
          'daily means with dip days masked (day < 0.85 x trailing 28-day median); ratio of the median of the 42 days after '
          'to the 42 days before each day; local extrema with |ratio-1| > 10%, >= 60 days apart; rise time 10-90% from a '
          '6-h rolling median of hourly values within +-3 days (NaN = not reached in the window, i.e. gradual)',
          'candidates for new-system installs or decommissions; causes are not documented in the data')
    P.add('inl.level_steps_rate', {'n_steps': len(srows), 'per_year': len(srows) / (len(daily) / 365.25),
                                   'up': int((SD.step_pct > 0).sum()) if len(SD) else 0,
                                   'down': int((SD.step_pct < 0).sum()) if len(SD) else 0,
                                   'median_abs_step_pct': float(SD.step_pct.abs().median()) if len(SD) else None},
          'count / per year / %', SRC, POINT, period, len(daily), 'from inl.level_steps')
    dd = pd.DataFrame({'date_local': daily.index.strftime('%Y-%m-%d'), 'mean_kW': daily.values,
                       'ratio_42d_after_before_dips_masked': rat.values, 'dip_day': (drel < 0.85).values})
    C.save_csv(dd, 'inl_daily.csv')

    # ---------------- hour-of-week over the full period, detrended by a centred 7-day mean
    trend = loc.rolling(168, center=True, min_periods=120).mean()
    det = (loc / trend).dropna()
    how = det.index.dayofweek * 24 + det.index.hour
    g = det.groupby(how)
    hw = pd.DataFrame({'series': 'full_period_detrended', 'hour_of_week': np.arange(168)})
    hw['dow'] = [C.DOW[h // 24] for h in hw.hour_of_week]
    hw['hour_local'] = hw.hour_of_week % 24
    hw['mean_norm'] = g.mean().reindex(hw.hour_of_week).values
    hw['p5_1h_norm'] = g.quantile(0.05).reindex(hw.hour_of_week).values
    hw['p95_1h_norm'] = g.quantile(0.95).reindex(hw.hour_of_week).values
    hw['n_hours'] = g.size().reindex(hw.hour_of_week).values
    how_rows.append(hw)
    wkd = det[det.index.dayofweek < 5].mean() / det[det.index.dayofweek >= 5].mean()
    P.add('inl.full_period.weekday_weekend_ratio_detrended', float(wkd), 'ratio', SRC, POINT, period, len(det),
          'hourly value / centred 168-h mean; mean Mon-Fri / mean Sat-Sun', 'US federal holidays not excluded')
    acf = {f'lag_{k}h': float(full.autocorr(k)) for k in (1, 24, 168)}
    P.add('inl.full_period.autocorr', acf, 'correlation', SRC, POINT, period, int(full.notna().sum()),
          'autocorrelation of the raw hourly series (includes the growth trend, so long lags are inflated)')
    acfd = {f'lag_{k}h': float(det.reindex(full.index.tz_convert(TZ)).autocorr(k)) for k in (1, 24, 168)}
    P.add('inl.full_period.autocorr_detrended', acfd, 'correlation', SRC, POINT, period, len(det),
          'autocorrelation of hourly value / centred 168-h mean')
    # ---------------- 1-h steps (native)
    hist_rows, ccdf_rows = [], []
    for lab, ser in (('1h', loc), ):
        so, r = C.step_stats(ser, lab)
        C.step_params(P, so, SRC, POINT, period, 'inl.full_period')
        h, c = C.step_hist_rows(r, 'inl.full_period', lab)
        hist_rows.append(h)
        ccdf_rows.append(c)
        big = r[r.abs() > 0.2]
        P.add('inl.full_period.large_1h_steps_examples', [{'t_local': str(t), 'dP_over_P': float(v)} for t, v in big.head(20).items()],
              'fraction', SRC, POINT, period, len(big), 'first 20 hourly steps with |dP/P| > 0.2')
    # 2025-only steps for comparison
    so, r = C.step_stats(loc[loc.index.year == 2025], '1h')
    C.step_params(P, so, SRC, POINT, '2025', 'inl.2025')
    h, c = C.step_hist_rows(r, 'inl.2025', '1h')
    hist_rows.append(h)
    ccdf_rows.append(c)
    P.save()
    C.save_csv(pd.concat(how_rows, ignore_index=True), 'inl_how_profiles.csv')
    C.save_csv(pd.concat(hist_rows, ignore_index=True), 'inl_step_hist.csv')
    C.save_csv(pd.concat(ccdf_rows, ignore_index=True), 'inl_step_ccdf.csv')
    C.register_charts([
        C.chart('inl_how_profiles.csv', 'INL C3 hour-of-week profile', 'hour_of_week', ['mean_norm', 'p5_1h_norm', 'p95_1h_norm'],
                'line', 'hour 0 = Monday 00:00 America/Denver; year_2025 normalised to its mean; full_period_detrended = '
                'hourly / centred 168-h mean', 'series'),
        C.chart('inl_monthly.csv', 'INL C3 monthly mean power and trailing-12-month growth', 'month_start_local',
                ['mean_kW', 'trailing12_mean_kW'], 'line', 'kW as displayed by the workbook number format'),
        C.chart('inl_month_of_year.csv', 'INL C3 month-of-year index (ratio to centred 12-month MA)', 'month',
                ['ratio_to_centred_MA_mean', 'ratio_to_year_mean_mean', 'ratio_to_centred_MA_dips_masked_mean'], 'line',
                'std across years in *_std columns; dips_masked removes maintenance/outage episodes'),
        C.chart('inl_yearly_stats.csv', 'INL C3 annual mean power and YoY growth', 'year', ['mean_kW', 'yoy_growth_pct'],
                'step', '2020 (from 07-18) and 2026 (January) are partial years'),
        C.chart('inl_daily.csv', 'INL C3 daily mean power with level-step detector ratio', 'date_local',
                ['mean_kW', 'ratio_42d_after_before_dips_masked'], 'line', 'steps in inl_level_steps.csv, dips in inl_dip_episodes.csv; two y scales'),
        C.chart('inl_step_hist.csv', 'INL C3 distribution of hourly relative steps dP/P', 'dP_over_P_bin_center',
                ['fraction_of_steps'], 'hist', 'full period vs 2025', 'series_lag'),
        C.chart('inl_step_ccdf.csv', 'INL C3 tail of hourly |dP/P|', 'abs_dP_over_P_threshold', ['fraction_exceeding'],
                'line', 'log-x suggested', 'series_lag'),
    ], 'inl_')
    print(Y.to_string())
    print(M.to_string())
    print(SD.to_string())
    print(EP.to_string())


if __name__ == '__main__':
    main()
