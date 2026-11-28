"""Read NTU TDC2.0 PDU-total files (PM-Rxxxx-PA/PB) from the zip into a cache.

Members: TDC2.0 Dataset/Rxxxx-Px/YYYY-MM/PM-Rxxxx-Px-YYYY-MM-DD.csv, headerless TAB:
time (Singapore local, naive), Power kW, Voltage V, Current A, PF (fraction), Energy kWh.
Cache: <LOAD_CACHE>/ntu_pm_totals.parquet (long: pdu, t_local naive, P_kW, V, I_A, PF, E_kWh).
Read-only on the zip (members are read in memory; nothing is extracted).
"""
import io
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import common as C

ZIP = os.path.join(C.ACQ, 'ntu-tdc2', 'TDC2.zip')
CACHE = os.path.join(C.CACHE, 'ntu_pm_totals.parquet')
COLS = ['P_kW', 'V', 'I_A', 'PF', 'E_kWh']


def load():
    if os.path.exists(CACHE):
        return pd.read_parquet(CACHE)
    z = zipfile.ZipFile(ZIP)
    pat = re.compile(r'/(R\d{4}-P[AB])/\d{4}-\d{2}/PM-(R\d{4}-P[AB])-(\d{4}-\d{2}-\d{2})\.csv$')
    names = sorted(n for n in z.namelist() if pat.search(n))
    parts = []
    bad = 0
    for i, n in enumerate(names):
        m = pat.search(n)
        raw = z.read(n)
        try:
            d = pd.read_csv(io.BytesIO(raw), sep='\t', header=None, names=['t'] + COLS,
                            dtype={c: 'float32' for c in COLS}, on_bad_lines='skip')
        except Exception as e:  # noqa
            print('fail', n, e)
            bad += 1
            continue
        d['t'] = pd.to_datetime(d['t'], format='%Y-%m-%d %H:%M:%S', errors='coerce')
        d['pdu'] = m.group(2)
        d['file_day'] = m.group(3)
        parts.append(d)
        if i % 500 == 0:
            print(i, len(names), n)
    df = pd.concat(parts, ignore_index=True)
    df['pdu'] = df['pdu'].astype('category')
    df['file_day'] = df['file_day'].astype('category')
    print('rows', len(df), 'failed files', bad, 'NaT', int(df.t.isna().sum()))
    df.to_parquet(CACHE)
    return df


if __name__ == '__main__':
    d = load()
    print(d.head())
    print(d.groupby('pdu', observed=True).P_kW.describe())
