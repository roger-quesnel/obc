"""Reader for the NTU TDC2.0 zip (members read directly, never extracted).

Files are headerless TAB, first field "YYYY-MM-DD HH:MM:SS" (Singapore local,
UTC+8 assumed; kept as naive local time). Non-numeric tokens ("-") -> NaN.
Optional cache: set env NTU_CACHE=<dir> to store parsed series as parquet
(speeds up re-runs; inputs are never modified).
"""
import io
import os
import zipfile

import numpy as np
import pandas as pd

ZIP = '/home/user/obc/datacenter-catalog/acquired/ntu-tdc2/TDC2.zip'
ROOTP = 'TDC2.0 Dataset'
MONTHS = ['2022-09', '2022-10', '2022-11', '2022-12', '2023-01', '2023-02']

COLS = {
    'SAAV': ['v_ms'], 'SAT1': ['t_degC'], 'DPS': ['dp'],
    'TH': ['t_degC', 'rh_pct'],  # SATH/RATH/OATH and rack THxx
    'T-': ['t_degC'], 'PS-': ['p_psi'],
    'P1': ['p_W', 'v_V', 'i_A', 'pf_pct', 'e_kWh'],          # single phase (CF, DEHUM01)
    'P3': ['p_W', 'l1_V', 'l2_V', 'l3_V', 'e_kWh'],          # three phase
    'PM': ['p_kW', 'v_V', 'i_A', 'pf', 'e_kWh'],
}

_z = None
_names = None


def zf():
    global _z
    if _z is None:
        _z = zipfile.ZipFile(ZIP)
    return _z


def colnames(code):
    if code.startswith('SAAV'):
        return COLS['SAAV']
    if code == 'SAT1':
        return COLS['SAT1']
    if code.startswith('DPS'):
        return COLS['DPS']
    if code.startswith(('SATH', 'RATH', 'OATH', 'TH')):
        return COLS['TH']
    if code.startswith('T-'):
        return COLS['T-']
    if code.startswith('PS-'):
        return COLS['PS-']
    if code.endswith('-P-CF') or code == 'DEHUM01':
        return COLS['P1']
    if '-P-' in code:
        return COLS['P3']
    if code.startswith('PM'):
        return COLS['PM']
    raise ValueError(code)


def members(folder, code, months=MONTHS, days=None):
    global _names
    if _names is None:
        _names = set(zf().namelist())
    names = _names
    out = []
    for m in months:
        y, mo = m.split('-')
        for d in range(1, 32):
            day = f'{m}-{d:02d}'
            if days is not None and day not in days:
                continue
            n = f'{ROOTP}/{folder}/{m}/{code}-{day}.csv'
            if n in names:
                out.append(n)
    return out


def read_code(folder, code, months=MONTHS, days=None, cache=True):
    """Concatenate all daily files of one code. Returns DataFrame with ts + value cols."""
    cdir = os.environ.get('NTU_CACHE')
    key = None
    if cdir and cache and days is None:
        os.makedirs(cdir, exist_ok=True)
        key = os.path.join(cdir, f'{folder}__{code}__{months[0]}_{months[-1]}.parquet')
        if os.path.exists(key):
            return pd.read_parquet(key)
    cols = ['ts'] + colnames(code)
    parts = []
    for n in members(folder, code, months, days):
        raw = zf().read(n)
        if not raw.strip():
            continue
        d = pd.read_csv(io.BytesIO(raw), sep='\t', header=None, dtype=str)
        d = d.iloc[:, :len(cols)]
        d.columns = cols[:d.shape[1]]
        parts.append(d)
    if not parts:
        return pd.DataFrame(columns=cols)
    d = pd.concat(parts, ignore_index=True)
    d['ts'] = pd.to_datetime(d['ts'], format='%Y-%m-%d %H:%M:%S', errors='coerce')
    for c in cols[1:]:
        if c in d:
            d[c] = pd.to_numeric(d[c], errors='coerce').astype('float64')
    d = d.dropna(subset=['ts']).sort_values('ts', kind='stable').reset_index(drop=True)
    if key:
        d.to_parquet(key, index=False)
    return d


def tsec(ts):
    return pd.to_datetime(ts).astype('datetime64[ns]').astype('int64').to_numpy() / 1e9


def despike(s, window=9, abs_floor=3.0, rel=0.5):
    """Mask glitch samples: |x - centred rolling median(window)| > max(abs_floor, rel*|median|).

    Tuned on the SensorGW-3/4 refrigerant probes, which emit isolated readings
    ~80-100 units above the true value (40-90 per day).
    """
    med = s.rolling(window, center=True, min_periods=3).median()
    bad = (s - med).abs() > np.maximum(abs_floor, rel * med.abs())
    return s.where(~bad), bad
