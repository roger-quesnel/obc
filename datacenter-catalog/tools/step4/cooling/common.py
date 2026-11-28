"""Shared helpers for the step-4 cooling and faults scripts.

Imported by scripts run as `python3 -I script.py`; each script inserts this
folder into sys.path explicitly (``-I`` does not add the script directory).
Inputs are only ever read; outputs go to synthetic-params/<area>/ and
synthetic-params/quirks/.
"""
import json
import math
import os

import numpy as np
import pandas as pd

ROOT = '/home/user/obc/datacenter-catalog'
ACQ = os.path.join(ROOT, 'acquired')
OUT = os.path.join(ROOT, 'synthetic-params')
QUIRKS = os.path.join(OUT, 'quirks')


def outdir(area):
    d = os.path.join(OUT, area)
    os.makedirs(d, exist_ok=True)
    return d


def _clean(o):
    """Make numpy / pandas objects JSON serialisable; NaN -> None."""
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return [_clean(v) for v in o.tolist()]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        f = float(o)
        if math.isnan(f) or math.isinf(f):
            return None
        return float(f'{f:.6g}')
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, (pd.Timestamp,)):
        return o.isoformat()
    return o


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        json.dump(_clean(obj), f, indent=1, ensure_ascii=False)
        f.write('\n')


def P(name, value, unit, source, points, period, n, method, notes=''):
    return {'name': name, 'value': value, 'unit': unit, 'source': source,
            'points': points, 'period': period, 'n': n, 'method': method,
            'notes': notes}


def write_params(area, fname, params):
    dump(os.path.join(outdir(area), fname), params)


def write_csv(area, fname, df):
    p = os.path.join(outdir(area), fname)
    df.to_csv(p, index=False, float_format='%.6g')
    return fname


def register_charts(area, entries):
    """Merge chart entries into synthetic-params/<area>/charts.json (key = file)."""
    p = os.path.join(outdir(area), 'charts.json')
    cur = []
    if os.path.exists(p):
        with open(p) as f:
            cur = json.load(f)
    keep = {e['file']: e for e in cur}
    for e in entries:
        keep[e['file']] = e
    dump(p, sorted(keep.values(), key=lambda e: e['file']))


def chart(file, title, x, y, kind, note='', group=None):
    e = {'file': file, 'title': title, 'x': x, 'y': list(y), 'kind': kind, 'note': note}
    if group:
        e['group'] = group
    return e


# --------------------------------------------------------------------------
# Quirks
# --------------------------------------------------------------------------

def _pct(a, qs):
    a = np.asarray(a, dtype=float)
    a = a[np.isfinite(a)]
    if a.size == 0:
        return {f'p{q}': None for q in qs}
    v = np.percentile(a, qs)
    return {f'p{q}': float(x) for q, x in zip(qs, v)}


def run_lengths(x):
    """Lengths of runs of exactly equal consecutive values (NaN breaks runs)."""
    x = np.asarray(x)
    if x.size == 0:
        return np.array([], dtype=int)
    same = np.zeros(x.size, dtype=bool)
    same[1:] = (x[1:] == x[:-1])
    starts = np.flatnonzero(~same)
    lens = np.diff(np.append(starts, x.size))
    return lens


def quirks_series(t_s, x, nominal_s, counter=False, decimals=4, hampel_k=8.0):
    """Quirk statistics for one series.

    t_s: timestamps as float seconds (any order); x: values (float).
    Returns a dict with the brief's keys (except period/notes) plus extras.
    """
    t_s = np.asarray(t_s, dtype='float64')
    x = np.asarray(x, dtype='float64')
    o = np.argsort(t_s, kind='stable')
    t_s, x = t_s[o], x[o]
    n = int(t_s.size)
    res = {'n': n, 'nan_count': int(np.isnan(x).sum())}
    if n < 3:
        res.update({'nominal_interval_s': nominal_s})
        return res
    dt = np.diff(t_s)
    res['nominal_interval_s'] = nominal_s
    res['dt_percentiles_s'] = _pct(dt, [1, 50, 99])
    gaps = dt[dt > 3 * nominal_s]
    res['gap_count'] = int(gaps.size)
    res['gap_length_s'] = ({'p50': float(np.percentile(gaps, 50)), 'p90': float(np.percentile(gaps, 90)),
                            'max': float(gaps.max())} if gaps.size else {'p50': None, 'p90': None, 'max': None})
    res['duplicate_timestamps'] = int((dt == 0).sum())
    xf = x[np.isfinite(x)]
    if xf.size == 0:
        res.update({'value_resolution': None, 'noise_rel_std': None,
                    'stuck_runs': {'max_run_samples': None, 'fraction_in_runs_ge_20': None},
                    'outliers': {'method': 'n/a (all NaN)', 'count': 0}})
        return res
    u = np.unique(np.round(xf, decimals))
    d = np.diff(u)
    d = d[d > 10 ** (-decimals) / 2]
    res['value_resolution'] = float(d.min()) if d.size else None
    res['distinct_values'] = int(u.size)
    res['range'] = [float(xf.min()), float(xf.max())]
    # noise: residual against centred rolling median of 5 samples
    s = pd.Series(x)
    med5 = s.rolling(5, center=True, min_periods=3).median()
    resid = (s - med5).to_numpy()
    mabs = float(np.nanmedian(np.abs(xf)))
    if mabs > 0:
        res['noise_rel_std'] = float(np.nanstd(resid) / mabs)
    else:
        res['noise_rel_std'] = None
    res['noise_abs_std'] = float(np.nanstd(resid))
    rl = run_lengths(x)
    res['stuck_runs'] = {'max_run_samples': int(rl.max()) if rl.size else 0,
                         'fraction_in_runs_ge_20': float(rl[rl >= 20].sum() / n) if rl.size else 0.0}
    if counter:
        dx = np.diff(xf)
        res['counter_resets'] = int((dx < 0).sum())
    # outliers: Hampel-type, residual vs centred rolling median(11), threshold
    # hampel_k * 1.4826 * global MAD of the residual (global MAD avoids zero
    # thresholds on flat stretches); a floor of 1 resolution step.
    med11 = s.rolling(11, center=True, min_periods=5).median()
    r11 = (s - med11).to_numpy()
    rf = r11[np.isfinite(r11)]
    if rf.size:
        nzr = rf[rf != 0]
        mad = 1.4826 * np.median(np.abs(nzr - np.median(nzr))) if nzr.size else 0.0
        floor = res['value_resolution'] or 0.0
        thr = max(hampel_k * mad, 3 * floor) if (mad > 0 or floor > 0) else np.inf
        cnt = int((np.abs(rf) > thr).sum()) if np.isfinite(thr) else 0
        res['outliers'] = {'method': f'|x - rolling_median(11)| > max({hampel_k:g}*1.4826*MAD(non-zero resid), 3*resolution); thr={thr:.4g}',
                           'count': cnt}
    else:
        res['outliers'] = {'method': 'hampel', 'count': 0}
    return res


def aggregate_quirks(per_point, nominal_s, period, notes, counter=False):
    """Combine per-point quirks into one point-class record (brief keys at top)."""
    pts = {k: v for k, v in per_point.items() if v.get('n', 0) >= 3}
    agg = {'nominal_interval_s': nominal_s}
    def med(key, sub=None):
        vals = []
        for v in pts.values():
            a = v.get(key)
            if sub is not None and isinstance(a, dict):
                a = a.get(sub)
            if a is not None:
                vals.append(a)
        return float(np.median(vals)) if vals else None
    def mx(key, sub=None):
        vals = []
        for v in pts.values():
            a = v.get(key)
            if sub is not None and isinstance(a, dict):
                a = a.get(sub)
            if a is not None:
                vals.append(a)
        return float(np.max(vals)) if vals else None
    def sm(key, sub=None):
        tot = 0
        for v in pts.values():
            a = v.get(key)
            if sub is not None and isinstance(a, dict):
                a = a.get(sub)
            if a is not None:
                tot += a
        return tot
    agg['dt_percentiles_s'] = {'p1': med('dt_percentiles_s', 'p1'), 'p50': med('dt_percentiles_s', 'p50'),
                               'p99': med('dt_percentiles_s', 'p99')}
    agg['gap_count'] = int(sm('gap_count'))
    agg['gap_length_s'] = {'p50': med('gap_length_s', 'p50'), 'p90': med('gap_length_s', 'p90'),
                           'max': mx('gap_length_s', 'max')}
    agg['duplicate_timestamps'] = int(sm('duplicate_timestamps'))
    agg['value_resolution'] = med('value_resolution')
    agg['noise_rel_std'] = med('noise_rel_std')
    agg['stuck_runs'] = {'max_run_samples': mx('stuck_runs', 'max_run_samples'),
                         'fraction_in_runs_ge_20': med('stuck_runs', 'fraction_in_runs_ge_20')}
    agg['counter_resets'] = int(sm('counter_resets')) if counter else None
    meths = sorted({v['outliers']['method'].split(';')[0] for v in pts.values()
                    if 'outliers' in v and not v['outliers']['method'].startswith('n/a')})
    agg['outliers'] = {'method': (meths[0] if meths else 'hampel') + ' (per point; count summed)',
                       'count': int(sum(v['outliers']['count'] for v in pts.values() if 'outliers' in v))}
    agg['period_examined'] = period
    agg['n'] = int(sm('n'))
    agg['notes'] = (notes + ' Aggregation across points: dt percentiles, gap p50/p90, resolution, noise and '
                    'stuck fraction are medians over points; gap max and max run are maxima; counts are sums. '
                    'Per-point values in per_point.')
    agg['per_point'] = per_point
    return agg


def write_quirks(source, pointclass, record):
    dump(os.path.join(QUIRKS, f'{source}__{pointclass}.json'), record)


def ts_seconds(ts):
    """pandas datetime Series/Index -> float seconds since epoch."""
    v = pd.to_datetime(ts)
    if getattr(v, 'dt', None) is not None:
        return v.dt.tz_localize(None).astype('datetime64[ns]').astype('int64').to_numpy() / 1e9 \
            if v.dt.tz is not None else v.astype('datetime64[ns]').astype('int64').to_numpy() / 1e9
    if v.tz is not None:
        v = v.tz_localize(None)
    return v.astype('datetime64[ns]').astype('int64').to_numpy() / 1e9


# --------------------------------------------------------------------------
# Event / run helpers
# --------------------------------------------------------------------------

def bool_runs(t_s, on, max_gap_s=None):
    """Runs of a boolean signal sampled at t_s (sorted).

    Returns DataFrame start_s, end_s, state, dur_s, censored (run touches the
    series edge or a data gap > max_gap_s, so its true length is unknown).
    end_s is the time of the first sample of the next run (or last sample).
    """
    t_s = np.asarray(t_s, dtype=float)
    on = np.asarray(on, dtype=bool)
    if t_s.size == 0:
        return pd.DataFrame(columns=['start_s', 'end_s', 'state', 'dur_s', 'censored'])
    brk = np.zeros(t_s.size, dtype=bool)
    brk[0] = True
    brk[1:] = on[1:] != on[:-1]
    gapb = np.zeros(t_s.size, dtype=bool)
    if max_gap_s is not None:
        gapb[1:] = np.diff(t_s) > max_gap_s
    brk |= gapb
    starts = np.flatnonzero(brk)
    ends_idx = np.append(starts[1:], t_s.size)  # exclusive
    rows = []
    for i, (a, b) in enumerate(zip(starts, ends_idx)):
        st = t_s[a]
        if b < t_s.size and not gapb[b]:
            en = t_s[b]
        else:
            en = t_s[b - 1]
        cens = (i == 0) or (b >= t_s.size) or gapb[a] or (b < t_s.size and gapb[b])
        rows.append((st, en, bool(on[a]), en - st, bool(cens)))
    return pd.DataFrame(rows, columns=['start_s', 'end_s', 'state', 'dur_s', 'censored'])


def hist_table(values, bins, label, unit):
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    h, e = np.histogram(values, bins=bins)
    return pd.DataFrame({f'{label}_bin_lo_{unit}': e[:-1], f'{label}_bin_hi_{unit}': e[1:],
                         f'{label}_bin_mid_{unit}': (e[:-1] + e[1:]) / 2, 'count': h,
                         'fraction': h / max(h.sum(), 1)})


def xcorr_lag(a, b, max_lag, step_s):
    """Lag (in samples) maximising corr(a[t], b[t+lag]); positive => b lags a.

    a, b equally sampled arrays (NaN allowed). Returns (best_lag, best_r, lags, rs).
    """
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    lags = np.arange(-max_lag, max_lag + 1)
    rs = []
    for L in lags:
        if L >= 0:
            x, y = a[:a.size - L], b[L:]
        else:
            x, y = a[-L:], b[:b.size + L]
        m = np.isfinite(x) & np.isfinite(y)
        if m.sum() < 30:
            rs.append(np.nan)
            continue
        xx, yy = x[m] - x[m].mean(), y[m] - y[m].mean()
        den = np.sqrt((xx ** 2).sum() * (yy ** 2).sum())
        rs.append(float((xx * yy).sum() / den) if den > 0 else np.nan)
    rs = np.array(rs)
    if np.all(~np.isfinite(rs)):
        return None, None, lags, rs
    i = int(np.nanargmax(rs))
    return int(lags[i]), float(rs[i]), lags, rs


def fopdt_fit(t, y, t_step=0.0):
    """Fit y(t) = y0 + K*(1-exp(-(t-t_step-theta)/tau)) for t >= t_step+theta (0 before).

    t in minutes relative to the step. Grid search over theta (0..60 min, 0.5 min)
    and tau (0.5..480 min); y0 and K are the closed-form least-squares solution
    for each (theta, tau). Returns dict y0, K, theta_min, tau_min, rmse, n.
    """
    t = np.asarray(t, float)
    y = np.asarray(y, float)
    m = np.isfinite(t) & np.isfinite(y)
    t, y = t[m], y[m]
    if t.size < 20:
        return None
    thetas = np.arange(0, 60.5, 0.5)
    taus = np.unique(np.concatenate([np.arange(0.5, 10, 0.5), np.arange(10, 60, 2), np.arange(60, 481, 10)]))
    n = t.size
    ym = y.mean()
    yc = y - ym
    syy = float((yc ** 2).sum())
    best = None
    for th in thetas:
        tt = (t - t_step - th)[:, None]
        g = np.where(tt > 0, 1 - np.exp(-np.clip(tt, 0, None) / taus[None, :]), 0.0)
        gm = g.mean(axis=0)
        gc = g - gm
        sgg = (gc ** 2).sum(axis=0)
        sgy = (gc * yc[:, None]).sum(axis=0)
        with np.errstate(divide='ignore', invalid='ignore'):
            sse = np.where(sgg > 0, syy - sgy ** 2 / sgg, syy)
        j = int(np.argmin(sse))
        if best is None or sse[j] < best[0]:
            K = sgy[j] / sgg[j] if sgg[j] > 0 else 0.0
            best = (float(sse[j]), th, taus[j], ym - K * gm[j], K)
    sse, th, ta, y0, K = best
    return {'y0': float(y0), 'K': float(K), 'theta_min': float(th), 'tau_min': float(ta),
            'rmse': float(np.sqrt(max(sse, 0) / n)), 'n': int(n)}
