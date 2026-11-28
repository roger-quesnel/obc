"""Shared helpers for the step-4 LOAD analyses (load shapes, seasonality, steps).

Read-only on inputs. Writes parameters (JSON lists of parameter objects), curve
CSVs and charts.json entries under synthetic-params/load/, and quirks files
under synthetic-params/quirks/.

Run scripts as `python3 -I tools/step4/load/<script>.py`; each script inserts
its own directory on sys.path to import this module.
"""
import collections
import json
import math
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
ACQ = os.path.join(CATALOG, 'acquired')
OUT = os.path.join(CATALOG, 'synthetic-params', 'load')
QUIRKS = os.path.join(CATALOG, 'synthetic-params', 'quirks')
CACHE = os.environ.get(
    'LOAD_CACHE',
    '/tmp/claude-0/-home-user-obc/4fb74a16-8380-54c0-971f-07ea8a340b4f/scratchpad/load_cache')
for _d in (OUT, QUIRKS, CACHE):
    os.makedirs(_d, exist_ok=True)


# ----------------------------------------------------------------- output ---

def clean(v):
    """JSON-safe conversion; NaN/inf -> None; floats to 6 significant digits."""
    if isinstance(v, dict):
        return {str(k): clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, np.ndarray, pd.Series, pd.Index)):
        return [clean(x) for x in list(v)]
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        f = float(v)
        if math.isnan(f) or math.isinf(f):
            return None
        return float(f'{f:.6g}')
    if isinstance(v, pd.Timestamp):
        return v.isoformat()
    return v


class Params:
    """A list of parameter objects saved as one JSON file in OUT."""

    def __init__(self, fname):
        self.fname = fname
        self.items = []

    def add(self, name, value, unit, source, points, period, n, method, notes=''):
        self.items.append(clean({
            'name': name, 'value': value, 'unit': unit, 'source': source,
            'points': points, 'period': period, 'n': n, 'method': method,
            'notes': notes}))

    def save(self):
        path = os.path.join(OUT, self.fname)
        with open(path, 'w') as f:
            json.dump(self.items, f, indent=1, ensure_ascii=False)
        print('wrote', path, len(self.items), 'params')


def save_csv(df, fname):
    path = os.path.join(OUT, fname)
    df.to_csv(path, index=False, float_format='%.6g')
    print('wrote', path, len(df), 'rows')


def chart(file, title, x, y, kind, note, group=None):
    d = {'file': file, 'title': title, 'x': x, 'y': list(y), 'kind': kind, 'note': note}
    if group:
        d['group'] = group
    return d


def register_charts(entries, prefix):
    """Replace the charts.json entries whose file name starts with prefix."""
    path = os.path.join(OUT, 'charts.json')
    cur = []
    if os.path.exists(path):
        with open(path) as f:
            cur = json.load(f)
    cur = [c for c in cur if not c['file'].startswith(prefix)]
    cur.extend(entries)
    cur.sort(key=lambda c: c['file'])
    with open(path, 'w') as f:
        json.dump(cur, f, indent=1, ensure_ascii=False)
    print('charts.json now has', len(cur), 'entries')


def save_quirks(source, pointclass, d):
    path = os.path.join(QUIRKS, f'{source}__{pointclass}.json')
    with open(path, 'w') as f:
        json.dump(clean(d), f, indent=1, ensure_ascii=False)
    print('wrote', path)


# ----------------------------------------------------------------- quirks ---

def to_seconds(t):
    """Datetime-like Series/Index (naive or tz-aware, any resolution) -> float seconds since epoch."""
    t = pd.DatetimeIndex(t)
    if t.tz is not None:
        t = t.tz_convert('UTC').tz_localize(None)
    return t.as_unit('ns').asi8 / 1e9


def run_lengths(x):
    """Lengths of runs of identical consecutive values (NaN breaks runs)."""
    x = np.asarray(x)
    if len(x) == 0:
        return np.array([], dtype=int)
    same = np.zeros(len(x), dtype=bool)
    same[1:] = (x[1:] == x[:-1])
    starts = np.flatnonzero(~same)
    return np.diff(np.append(starts, len(x)))


def value_resolution(x, decimals=9):
    x = np.asarray(x, dtype=float)
    u = np.unique(np.round(x[np.isfinite(x)], decimals))
    if len(u) < 2:
        return None
    d = np.diff(u)
    d = d[d > 10 ** (-decimals)]
    return float(d.min()) if len(d) else None


class QuirkAcc:
    """Accumulates quirk statistics over one or more series of a point class.

    add(t_seconds, values) per series (each series = one native point over the
    examined period, time-ordered as stored). Timing stats are pooled; value
    stats are pooled (resolution = min; noise = median over series; runs =
    max / pooled fraction; resets and outliers summed).
    """

    def __init__(self, nominal_s, counter=False, outlier_k=8.0, dt_round=3, decimals=9):
        self.decimals = decimals  # rounding before value_resolution (float32 sources: use the file's precision)
        self.nominal = float(nominal_s)
        self.counter = counter
        self.k = outlier_k
        self.dt_round = dt_round
        self.dt_counter = collections.Counter()
        self.gaps = []
        self.dups = 0
        self.nonmono = 0
        self.n_series = 0
        self.n = 0
        self.res = []
        self.noise = []
        self.maxrun = 0
        self.in_runs20 = 0
        self.resets = 0
        self.reset_sizes = []
        self.outl = 0
        self.nan = 0
        self.const_series = 0
        self.maxrun_nonconst = 0

    def add(self, t, x):
        t = np.asarray(t, dtype=float)
        x = np.asarray(x, dtype=float)
        self.n_series += 1
        self.n += len(t)
        self.nan += int((~np.isfinite(x)).sum())
        if len(t) >= 2:
            self.nonmono += int((np.diff(t) < 0).sum())
            order = np.argsort(t, kind='stable')
            t = t[order]
            x = x[order]
            dt = np.diff(t)
            self.dups += int((dt == 0).sum())
            r = np.round(dt, self.dt_round)
            u, c = np.unique(r, return_counts=True)
            for a, b in zip(u, c):
                self.dt_counter[float(a)] += int(b)
            self.gaps.extend(dt[dt > 3 * self.nominal].tolist())
        fin = np.isfinite(x)
        res = value_resolution(x, self.decimals)
        if res is not None:
            self.res.append(res)
        rl = run_lengths(x)
        if len(rl):
            self.maxrun = max(self.maxrun, int(rl.max()))
            self.in_runs20 += int(rl[rl >= 20].sum())
            if len(rl) == 1:
                self.const_series += 1
            else:
                self.maxrun_nonconst = max(self.maxrun_nonconst, int(rl.max()))
        if self.counter:
            d = np.diff(x[fin])
            tol = res if res else 0
            neg = d < -tol
            self.resets += int(neg.sum())
            self.reset_sizes.extend((-d[neg]).tolist())
            return
        rm = pd.Series(x).rolling(5, center=True, min_periods=3).median().to_numpy()
        rsd = x - rm
        med = np.nanmedian(np.abs(x)) if fin.any() else np.nan
        if med and med > 0:
            self.noise.append(float(np.nanstd(rsd) / med))
        rr = rsd[np.isfinite(rsd)]
        if len(rr):
            mad = 1.4826 * np.median(np.abs(rr - np.median(rr)))
            s = max(mad, res or 0.0, 1e-12)
            self.outl += int((np.abs(rr) > self.k * s).sum())

    def _dtq(self, q):
        if not self.dt_counter:
            return None
        ks = np.array(sorted(self.dt_counter))
        cs = np.array([self.dt_counter[k] for k in ks], dtype=float)
        cum = np.cumsum(cs) / cs.sum()
        return float(ks[np.searchsorted(cum, q)])

    def result(self, period, notes='', extra=None):
        g = np.array(self.gaps) if self.gaps else np.array([])
        d = {
            'nominal_interval_s': self.nominal,
            'dt_percentiles_s': {'p1': self._dtq(0.01), 'p50': self._dtq(0.5), 'p99': self._dtq(0.99)},
            'gap_count': int(len(g)),
            'gap_length_s': ({'p50': float(np.percentile(g, 50)), 'p90': float(np.percentile(g, 90)),
                              'max': float(g.max())} if len(g) else {'p50': None, 'p90': None, 'max': None}),
            'duplicate_timestamps': int(self.dups),
            'value_resolution': (float(min(self.res)) if self.res else None),
            'noise_rel_std': (float(np.median(self.noise)) if self.noise else None),
            'stuck_runs': {'max_run_samples': int(self.maxrun),
                           'fraction_in_runs_ge_20': (self.in_runs20 / self.n if self.n else None)},
            'counter_resets': (int(self.resets) if self.counter else None),
            'outliers': ({'method': 'none (counter)', 'count': None} if self.counter else
                         {'method': f'|x - rolling_median5| > {self.k:g} x max(1.4826*MAD of residual, value_resolution), per series',
                          'count': int(self.outl)}),
            'period_examined': period,
            'n': int(self.n),
            'notes': notes,
        }
        more = {'n_series': self.n_series, 'non_monotonic_steps': self.nonmono, 'nan_values': self.nan,
                'constant_series': self.const_series, 'max_run_samples_nonconstant_series': self.maxrun_nonconst}
        if self.noise:
            more['noise_rel_std_p10_p90_over_series'] = [float(np.percentile(self.noise, 10)),
                                                         float(np.percentile(self.noise, 90))]
        if self.res:
            more['value_resolution_mode_over_series'] = float(pd.Series(np.round(self.res, 9)).mode().iloc[0])
        if self.counter and self.reset_sizes:
            more['reset_size_p50'] = float(np.median(self.reset_sizes))
            more['reset_size_max'] = float(np.max(self.reset_sizes))
        d['extra'] = more
        if extra:
            d['extra'].update(extra)
        return d


# ------------------------------------------------------------ load shapes ---

DOW = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']


def bin_means(s, rule, native_s, min_cov=0.5):
    """Means over fixed bins of a tz-aware series; bins with < min_cov of the
    expected native samples are NaN. Returns a full regular grid."""
    rule_s = pd.Timedelta(rule).total_seconds()
    g = s.resample(rule)
    m = g.mean()
    c = g.count()
    exp = max(1.0, rule_s / native_s)
    m[c < min_cov * exp] = np.nan
    return m


def load_shape(s, tz, native_s, holidays=(), name='', min_day_cov=0.9):
    """Load-shape statistics of one series.

    s: float Series on a tz-aware DatetimeIndex (any tz), native samples (NaN or
    missing = no data). Shapes use LOCAL time (tz). holidays: iterable of
    'YYYY-MM-DD' local dates excluded from the weekday group.
    Returns (stats dict, how DataFrame, hourly Series, tenmin Series).
    """
    s = s.dropna()
    s = s.tz_convert(tz)
    hourly = bin_means(s, '1h', native_s)
    sub = '10min' if native_s <= 600 else '1h'
    tenmin = bin_means(s, sub, native_s) if native_s <= 600 else hourly
    mean = float(hourly.mean())
    hn = hourly / mean
    tn = tenmin / mean
    idx = hn.index
    how = idx.dayofweek * 24 + idx.hour
    hol = set(holidays)
    dates = pd.Index(idx.strftime('%Y-%m-%d'))
    is_hol = dates.isin(list(hol))
    is_wkend = idx.dayofweek >= 5
    prof = hn.groupby(how).agg(['mean', 'count'])
    tidx = tn.index
    thow = tidx.dayofweek * 24 + tidx.hour
    q = tn.groupby(thow).quantile([0.05, 0.95]).unstack()
    hw = pd.DataFrame({'hour_of_week': np.arange(168)})
    hw['dow'] = [DOW[h // 24] for h in hw.hour_of_week]
    hw['hour_local'] = hw.hour_of_week % 24
    hw['mean_norm'] = prof['mean'].reindex(hw.hour_of_week).to_numpy()
    hw[f'p5_{sub}_norm'] = q[0.05].reindex(hw.hour_of_week).to_numpy()
    hw[f'p95_{sub}_norm'] = q[0.95].reindex(hw.hour_of_week).to_numpy()
    hw['n_hours'] = prof['count'].reindex(hw.hour_of_week).fillna(0).astype(int).to_numpy()
    wd = hn[(~is_wkend) & (~is_hol)].mean()
    we = hn[is_wkend].mean()
    hol_mean = hn[is_hol & (~is_wkend)].mean() if is_hol.any() else np.nan
    # daily means: local days with >= min_day_cov coverage of the native samples
    dg = s.resample('1D')
    dm = dg.mean()
    dc = dg.count()
    dm = dm[dc >= min_day_cov * 86400.0 / native_s]  # DST days (23/25 h) treated as 24 h
    # hour-of-day (weekday, non-holiday) for diurnal amplitude
    hod_wd = hn[(~is_wkend) & (~is_hol)].groupby(idx[(~is_wkend) & (~is_hol)].hour).mean()
    hod_we = hn[is_wkend].groupby(idx[is_wkend].hour).mean()
    full = hourly  # regular hourly grid incl. NaN
    ac = {f'lag_{k}h': float(full.autocorr(lag=k)) if full.notna().sum() > k + 10 else None
          for k in (1, 24, 168)}
    st = {
        'mean': mean,
        'n_hours': int(hourly.notna().sum()),
        'n_days_full': int(len(dm)),
        'weekday_weekend_ratio': float(wd / we) if we and np.isfinite(we) else None,
        'weekday_mean_norm': float(wd),
        'weekend_mean_norm': float(we) if np.isfinite(we) else None,
        'holiday_weekday_mean_norm': float(hol_mean) if np.isfinite(hol_mean) else None,
        'peak_over_mean_hourly': float(hourly.max() / mean),
        'peak_over_mean_sub': float(tenmin.max() / mean),
        'peak_over_mean_native': float(s.max() / mean),
        'min_over_mean_hourly': float(hourly.min() / mean),
        'p5_hourly_norm': float(hn.quantile(0.05)),
        'p95_hourly_norm': float(hn.quantile(0.95)),
        'p5_sub_norm': float(tn.quantile(0.05)),
        'p95_sub_norm': float(tn.quantile(0.95)),
        'daily_mean_cv': float(dm.std() / dm.mean()) if len(dm) > 2 else None,
        'hourly_cv': float(hourly.std() / mean),
        'diurnal_amplitude_weekday': float(hod_wd.max() - hod_wd.min()) if len(hod_wd) else None,
        'diurnal_peak_hour_weekday': int(hod_wd.idxmax()) if len(hod_wd) else None,
        'diurnal_trough_hour_weekday': int(hod_wd.idxmin()) if len(hod_wd) else None,
        'diurnal_amplitude_weekend': float(hod_we.max() - hod_we.min()) if len(hod_we) else None,
        'autocorr_hourly': ac,
        'sub_resolution': sub,
        'idle_floor_p1_over_max_sub': float(tenmin.quantile(0.01) / tenmin.max()),
        'min_over_max_sub': float(tenmin.min() / tenmin.max()),
        'p1_over_p99_sub': float(tenmin.quantile(0.01) / tenmin.quantile(0.99)),
    }
    return st, hw, hourly, tenmin


STEP_THRESH = (0.01, 0.02, 0.05, 0.10, 0.20, 0.50)
STEP_Q = (0.001, 0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99, 0.999)


def step_stats(m, label, floor_frac=0.05):
    """Distribution of relative changes between consecutive bin means.

    m: regular-grid Series of bin means (NaN = missing). rel = (m_k - m_{k-1}) / m_{k-1},
    only where both bins exist and m_{k-1} > floor_frac * mean(m).
    """
    mean = m.mean()
    prev = m.shift(1)
    rel = (m - prev) / prev
    ok = prev.notna() & m.notna() & (prev > floor_frac * mean)
    r = rel[ok]
    a = r.abs()
    span_days = (m.index[-1] - m.index[0]).total_seconds() / 86400.0 if len(m) > 1 else np.nan
    # covered time = sum of the actual intervals of the steps used, each capped at 3x the median interval
    dts = pd.Series(m.index, index=m.index).diff().dt.total_seconds()
    cap = 3 * dts.median() if len(dts) > 1 else np.nan
    cover_days = float(dts[ok].clip(upper=cap).sum() / 86400.0) if len(m) > 1 else np.nan
    out = {
        'lag': label,
        'n': int(len(r)),
        'std': float(r.std()),
        'mad_scaled': float(1.4826 * (r - r.median()).abs().median()),
        'quantiles': {f'q{q:g}': float(r.quantile(q)) for q in STEP_Q},
        'abs_exceed_fraction': {f'gt_{t:g}': float((a > t).mean()) for t in STEP_THRESH},
        'abs_exceed_per_day': {f'gt_{t:g}': float((a > t).sum() / cover_days) for t in STEP_THRESH},
        'up_fraction_of_gt_0.2': float((r[a > 0.2] > 0).mean()) if (a > 0.2).any() else None,
        'median_abs_size_of_gt_0.2': float(a[a > 0.2].median()) if (a > 0.2).any() else None,
        'covered_days': float(cover_days),
        'span_days': float(span_days),
    }
    return out, r


HIST_EDGES = np.round(np.arange(-0.2, 0.2001, 0.005), 4)
CCDF_X = np.round(np.logspace(-3, 0, 31), 6)


def step_hist_rows(r, series, lag):
    """Tidy histogram rows (fraction per bin, tails reported as edge bins) and CCDF rows."""
    rr = np.clip(r.to_numpy(), HIST_EDGES[0] + 1e-9, HIST_EDGES[-1] - 1e-9)
    h, _ = np.histogram(rr, bins=HIST_EDGES)
    centers = (HIST_EDGES[:-1] + HIST_EDGES[1:]) / 2
    hist = pd.DataFrame({'series': series, 'lag': lag, 'series_lag': f'{series} @{lag}',
                         'dP_over_P_bin_center': np.round(centers, 4),
                         'fraction_of_steps': h / max(1, len(rr))})
    a = np.abs(r.to_numpy())
    ccdf = pd.DataFrame({'series': series, 'lag': lag, 'series_lag': f'{series} @{lag}', 'abs_dP_over_P_threshold': CCDF_X,
                         'fraction_exceeding': [(a > x).mean() if len(a) else np.nan for x in CCDF_X]})
    return hist, ccdf


def shape_params(P, st, src, points, period, n_native, tz, prefix, holidays_note=''):
    """Add the standard load-shape parameter objects for one series."""
    loc = f'local time {tz}'
    P.add(f'{prefix}.weekday_weekend_ratio', st['weekday_weekend_ratio'], 'ratio', src, points, period,
          st['n_hours'], f'mean of hourly means Mon-Fri (holidays excluded) / mean of hourly means Sat-Sun; {loc}',
          holidays_note)
    P.add(f'{prefix}.peak_over_mean', {'hourly': st['peak_over_mean_hourly'], st['sub_resolution']: st['peak_over_mean_sub'],
                                       'native': st['peak_over_mean_native']}, 'ratio', src, points, period,
          n_native, 'max of bin means (hourly / sub-hourly / native samples) divided by mean of hourly means')
    P.add(f'{prefix}.envelope_p5_p95', {'hourly': [st['p5_hourly_norm'], st['p95_hourly_norm']],
                                        st['sub_resolution']: [st['p5_sub_norm'], st['p95_sub_norm']]},
          'fraction of period mean', src, points, period, st['n_hours'],
          'p5 and p95 of bin means divided by period mean (whole period, all hours)')
    P.add(f'{prefix}.daily_mean_cv', st['daily_mean_cv'], 'ratio', src, points, period, st['n_days_full'],
          f'std/mean of local-day means over days with >=90% native coverage; {loc}')
    P.add(f'{prefix}.hourly_cv', st['hourly_cv'], 'ratio', src, points, period, st['n_hours'],
          'std/mean of hourly means')
    P.add(f'{prefix}.autocorr', st['autocorr_hourly'], 'correlation', src, points, period, st['n_hours'],
          'Pearson autocorrelation of the hourly-mean series at lags 1 h, 24 h, 168 h (pairwise complete)')
    P.add(f'{prefix}.diurnal', {'amplitude_weekday': st['diurnal_amplitude_weekday'],
                                'peak_hour_weekday': st['diurnal_peak_hour_weekday'],
                                'trough_hour_weekday': st['diurnal_trough_hour_weekday'],
                                'amplitude_weekend': st['diurnal_amplitude_weekend']},
          'fraction of period mean / local hour', src, points, period, st['n_hours'],
          f'max-min of mean hour-of-day profile of normalised hourly means; {loc}')
    P.add(f'{prefix}.idle_floor', {'p1_over_max': st['idle_floor_p1_over_max_sub'], 'min_over_max': st['min_over_max_sub'],
                                   'p1_over_p99': st['p1_over_p99_sub']}, 'ratio', src, points, period, n_native,
          f'on {st["sub_resolution"]} bin means: p1/max, min/max, p1/p99')
    P.add(f'{prefix}.mean', st['mean'], 'native unit', src, points, period, st['n_hours'], 'mean of hourly means')


def step_params(P, so, src, points, period, prefix):
    P.add(f'{prefix}.steps_{so["lag"]}', {k: so[k] for k in ('std', 'mad_scaled', 'quantiles', 'abs_exceed_fraction',
                                                              'abs_exceed_per_day', 'up_fraction_of_gt_0.2',
                                                              'median_abs_size_of_gt_0.2')},
          'fraction (dP/P_prev)', src, points, period, so['n'],
          f'relative change between consecutive {so["lag"]} bin means, (P_k - P_k-1)/P_k-1, bins with >=50% native coverage; '
          f'P_k-1 < 5% of mean excluded; per_day = count / covered days ({so["covered_days"]:.1f})')
