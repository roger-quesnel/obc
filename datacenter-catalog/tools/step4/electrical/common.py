"""Shared helpers for the step-4 electrical analyses.

Read-only on inputs. Writes parameters, curve CSVs, charts.json entries and
quirks files under datacenter-catalog/synthetic-params/.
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
OUT = os.path.join(CATALOG, 'synthetic-params', 'electrical')
QUIRKS = os.path.join(CATALOG, 'synthetic-params', 'quirks')
CACHE = os.environ.get(
    'ELEC_CACHE',
    '/tmp/claude-0/-home-user-obc/4fb74a16-8380-54c0-971f-07ea8a340b4f/scratchpad/elec_cache')
os.makedirs(OUT, exist_ok=True)
os.makedirs(QUIRKS, exist_ok=True)
os.makedirs(CACHE, exist_ok=True)


def _clean(v):
    """Make numpy / pandas values JSON serialisable, NaN -> None."""
    if isinstance(v, dict):
        return {str(k): _clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, np.ndarray, pd.Series)):
        return [_clean(x) for x in list(v)]
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        f = float(v)
        if math.isnan(f) or math.isinf(f):
            return None
        return float(f'{f:.6g}')
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, pd.Timestamp):
        return v.isoformat()
    return v


class Params:
    def __init__(self, fname):
        self.fname = fname
        self.items = []

    def add(self, name, value, unit, source, points, period, n, method, notes=''):
        self.items.append(_clean({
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


def register_charts(entries, prefix):
    """Replace charts.json entries whose file starts with prefix."""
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


def chart(file, title, x, y, kind, note, group=None):
    d = {'file': file, 'title': title, 'x': x, 'y': list(y), 'kind': kind, 'note': note}
    if group:
        d['group'] = group
    return d


# ---------------------------------------------------------------- quirks ----

def to_seconds(ts):
    """Datetime Series/Index (any unit, tz-aware or naive) -> float seconds since epoch."""
    ts = pd.Series(ts)
    if getattr(ts.dt, 'tz', None) is not None:
        ts = ts.dt.tz_convert('UTC').dt.tz_localize(None)
    return ts.astype('datetime64[ns]').astype('int64').to_numpy() / 1e9


def run_lengths(x):
    """Lengths of runs of identical consecutive values (NaN breaks runs)."""
    x = np.asarray(x)
    if len(x) == 0:
        return np.array([], dtype=int)
    same = np.zeros(len(x), dtype=bool)
    same[1:] = (x[1:] == x[:-1])
    starts = np.flatnonzero(~same)
    return np.diff(np.append(starts, len(x)))


def value_resolution(x, decimals=7):
    u = np.unique(np.round(x[np.isfinite(x)].astype(float), decimals))
    if len(u) < 2:
        return None
    d = np.diff(u)
    d = d[d > 10 ** (-decimals)]
    return float(d.min()) if len(d) else None


def rolling_median5(x):
    return pd.Series(x).rolling(5, center=True, min_periods=3).median().to_numpy()


class QuirkAcc:
    """Accumulates per-series quirk statistics for one point class.

    Timing statistics come from the timestamps (seconds, float); value
    statistics are kept per value column.
    """

    def __init__(self, nominal_s, counters=(), outlier_k=8.0, dt_round=3):
        self.nominal = nominal_s
        self.counters = set(counters)
        self.k = outlier_k
        self.dt_round = dt_round
        self.dt_counter = collections.Counter()
        self.gaps = []
        self.dups = 0
        self.nonmono = 0
        self.n_series = 0
        self.n_samples = 0
        self.t_min = None
        self.t_max = None
        self.col = collections.defaultdict(lambda: {
            'res': [], 'noise': [], 'maxrun': 0, 'in_runs20': 0, 'n': 0,
            'resets': 0, 'reset_sizes': [], 'outl': 0, 'phys': 0})

    def add_times(self, t):
        t = np.asarray(t, dtype=float)
        self.n_series += 1
        self.n_samples += len(t)
        if len(t) < 2:
            return
        raw = np.diff(t)
        self.nonmono += int((raw < 0).sum())
        ts = np.sort(t)
        dt = np.diff(ts)
        self.dups += int((dt == 0).sum())
        r = np.round(dt, self.dt_round)
        u, c = np.unique(r, return_counts=True)
        for a, b in zip(u, c):
            self.dt_counter[float(a)] += int(b)
        g = dt[dt > 3 * self.nominal]
        self.gaps.extend(g.tolist())
        lo, hi = ts[0], ts[-1]
        self.t_min = lo if self.t_min is None else min(self.t_min, lo)
        self.t_max = hi if self.t_max is None else max(self.t_max, hi)

    def add_values(self, name, x, phys_bad=None, skip_noise=False):
        x = np.asarray(x, dtype=float)
        c = self.col[name]
        fin = np.isfinite(x)
        c['n'] += int(fin.sum())
        res = value_resolution(x)
        if res is not None:
            c['res'].append(res)
        rl = run_lengths(x)
        if len(rl):
            c['maxrun'] = max(c['maxrun'], int(rl.max()))
            c['in_runs20'] += int(rl[rl >= 20].sum())
        if name in self.counters:
            d = np.diff(x[fin])
            tol = res if res else 0
            neg = d < -tol
            c['resets'] += int(neg.sum())
            c['reset_sizes'].extend((-d[neg]).tolist())
        rm = rolling_median5(x)
        r = x - rm
        med = np.nanmedian(np.abs(x))
        if not skip_noise and name not in self.counters and med > 0:
            c['noise'].append(float(np.nanstd(r) / med))
        if name not in self.counters:
            rr = r[np.isfinite(r)]
            if len(rr):
                mad = 1.4826 * np.median(np.abs(rr - np.median(rr)))
                s = max(mad, res or 0.0, 1e-12)
                c['outl'] += int((np.abs(rr) > self.k * s).sum())
        if phys_bad is not None:
            c['phys'] += int(np.asarray(phys_bad).sum())

    def _dt_quantile(self, q):
        if not self.dt_counter:
            return None
        ks = np.array(sorted(self.dt_counter))
        cs = np.array([self.dt_counter[k] for k in ks], dtype=float)
        cum = np.cumsum(cs) / cs.sum()
        return float(ks[np.searchsorted(cum, q)])

    def result(self, period, notes, extra=None, tz='UTC', phys_desc=''):
        g = np.array(self.gaps)
        out = {
            'nominal_interval_s': self.nominal,
            'dt_percentiles_s': {'p1': self._dt_quantile(0.01),
                                 'p50': self._dt_quantile(0.5),
                                 'p99': self._dt_quantile(0.99)},
            'gap_count': int(len(g)),
            'gap_length_s': ({'p50': float(np.percentile(g, 50)),
                              'p90': float(np.percentile(g, 90)),
                              'max': float(g.max())} if len(g) else
                             {'p50': None, 'p90': None, 'max': None}),
            'duplicate_timestamps': int(self.dups),
        }
        res, noise, stuck, resets, outl = {}, {}, {}, {}, {}
        for name, c in self.col.items():
            res[name] = (float(np.median(c['res'])) if c['res'] else None)
            if c['res'] and min(c['res']) < np.median(c['res']):
                res[name + '_min_over_series'] = float(min(c['res']))
            noise[name] = ({'median_over_series': float(np.median(c['noise'])),
                            'p10': float(np.percentile(c['noise'], 10)),
                            'p90': float(np.percentile(c['noise'], 90)),
                            'n_series': len(c['noise'])} if c['noise'] else None)
            stuck[name] = {'max_run_samples': c['maxrun'],
                           'fraction_in_runs_ge_20': (c['in_runs20'] / c['n'] if c['n'] else None)}
            if name in self.counters:
                rs = np.array(c['reset_sizes'])
                resets[name] = {'count': c['resets'],
                                'drop_size_median': (float(np.median(rs)) if len(rs) else None),
                                'drop_size_max': (float(rs.max()) if len(rs) else None)}
            else:
                outl[name] = c['outl']
            if c['phys']:
                outl[name + '_physically_impossible'] = c['phys']
        one = len(self.col) == 1
        k0 = next(iter(self.col)) if one else None
        out['value_resolution'] = res[k0] if one else res
        out['noise_rel_std'] = noise[k0] if one else noise
        out['stuck_runs'] = stuck[k0] if one else stuck
        out['counter_resets'] = resets if resets else None
        out['outliers'] = {
            'method': (f'residual r = x - centred rolling median(5); outlier if |r| > {self.k} * '
                       'max(1.4826*MAD(r), value_resolution), per series' +
                       (('; physically impossible: ' + phys_desc) if phys_desc else '')),
            'count': outl}
        out['period_examined'] = period
        out['n'] = {'series': self.n_series, 'samples': self.n_samples}
        nm = f'; non-monotonic timestamp steps in file order: {self.nonmono}' if self.nonmono else ''
        out['notes'] = notes + nm
        if extra:
            out.update(extra)
        return _clean(out)


def save_quirks(source, pointclass, d):
    path = os.path.join(QUIRKS, f'{source}__{pointclass}.json')
    with open(path, 'w') as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
    print('wrote', path)


def binned_curve(x, y, edges, min_n=20, qs=(0.1, 0.5, 0.9)):
    """Return DataFrame of binned statistics of y vs x."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    idx = np.digitize(x, edges) - 1
    rows = []
    for i in range(len(edges) - 1):
        m = idx == i
        if m.sum() < min_n:
            continue
        yy = y[m]
        r = {'x_lo': edges[i], 'x_hi': edges[i + 1], 'x_mid': float(np.median(x[m])),
             'n': int(m.sum()), 'mean': float(yy.mean()), 'std': float(yy.std())}
        for q in qs:
            r[f'p{int(q * 100)}'] = float(np.quantile(yy, q))
        rows.append(r)
    return pd.DataFrame(rows)


def lagged_xcorr(a, b, max_lag):
    """corr(a[t], b[t+lag]) for lag in [-max_lag, max_lag] (samples).
    Positive best lag means b follows a."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    out = []
    for L in range(-max_lag, max_lag + 1):
        if L >= 0:
            x, y = a[:len(a) - L], b[L:]
        else:
            x, y = a[-L:], b[:len(b) + L]
        ok = np.isfinite(x) & np.isfinite(y)
        if ok.sum() < 10:
            out.append(np.nan)
            continue
        out.append(np.corrcoef(x[ok], y[ok])[0, 1])
    return np.arange(-max_lag, max_lag + 1), np.array(out)
