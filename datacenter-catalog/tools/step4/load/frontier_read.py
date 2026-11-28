"""Read acquired/frontier/frontier2023.xlsx sheet Frontier2023 (row 1 headers, row 2 units, then 10-min
rows) into a parquet cache. Read-only on the workbook."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openpyxl
import pandas as pd

import common as C

XLSX = os.path.join(C.ACQ, 'frontier', 'frontier2023.xlsx')
CACHE = os.path.join(C.CACHE, 'frontier2023.parquet')


def load():
    if os.path.exists(CACHE):
        d = pd.read_parquet(CACHE)
        units = pd.read_parquet(CACHE.replace('.parquet', '_units.parquet'))
        return d, dict(zip(units.col, units.unit))
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    ws = wb['Frontier2023']
    it = ws.iter_rows(values_only=True)
    hdr = [h.strip() if isinstance(h, str) else h for h in next(it)]
    unit = next(it)
    ncol = sum(1 for h in hdr if h)
    rows = [r[:ncol] for r in it if r and r[0] is not None]
    d = pd.DataFrame(rows, columns=hdr[:ncol])
    d = d.rename(columns={'Date/Time': 't'})
    for c in d.columns[1:]:
        d[c] = pd.to_numeric(d[c], errors='coerce')
    d['t'] = pd.to_datetime(d['t'])
    d.to_parquet(CACHE)
    units = pd.DataFrame({'col': hdr[:ncol], 'unit': [str(u).strip() if u is not None else '' for u in unit[:ncol]]})
    units.to_parquet(CACHE.replace('.parquet', '_units.parquet'))
    return d, dict(zip(units.col, units.unit))


if __name__ == '__main__':
    d, u = load()
    print(d.shape, u)
    print(d.head())
    print(d.describe().T)
