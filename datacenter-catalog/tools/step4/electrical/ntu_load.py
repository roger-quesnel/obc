"""Cache NTU TDC2.0 rPDU outlet / PDU total / rack T+RH files for the
Longterm Reliability Test window into Parquet (scratch cache, not an output).

Window: 2023-01-17 00:00 .. 2023-02-14 00:00 Singapore local (28 full days,
first full day after the Longterm test start 2023-01-16 11:40 in test-plan.xlsx).
Reads members straight from the zip; nothing is extracted.
Run: python3 -I ntu_load.py
"""
import io
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common import ACQ, CACHE  # noqa: E402

ZIP = os.path.join(ACQ, 'ntu-tdc2', 'TDC2.zip')
DAYS = pd.date_range('2023-01-17', '2023-02-13', freq='D').strftime('%Y-%m-%d').tolist()
RACKS = [f'R05{i:02d}' for i in range(1, 7)] + [f'R06{i:02d}' for i in range(1, 7)]
OUTDIR = os.path.join(CACHE, 'ntu')
os.makedirs(OUTDIR, exist_ok=True)


def read_meter(z, folder, code, ncols):
    parts = []
    for d in DAYS:
        n = f'TDC2.0 Dataset/{folder}/{d[:7]}/{code}-{d}.csv'
        try:
            parts.append(z.read(n))
        except KeyError:
            continue
    if not parts:
        return None
    buf = b''.join(p if p.endswith(b'\n') else p + b'\n' for p in parts)
    df = pd.read_csv(io.BytesIO(buf), sep='\t', header=None)
    df = df.iloc[:, :ncols + 1]
    df[0] = pd.to_datetime(df[0], format='%Y-%m-%d %H:%M:%S')
    return df


def main():
    z = zipfile.ZipFile(ZIP)
    for r in RACKS:
        for feed in ('PA', 'PB'):
            folder = f'{r}-{feed}'
            fe = os.path.join(OUTDIR, f'elec_{folder}.parquet')
            ft = os.path.join(OUTDIR, f'th_{folder}.parquet')
            if os.path.exists(fe) and os.path.exists(ft):
                continue
            frames = []
            for code in [f'PM{k:02d}' for k in range(1, 25)] + [f'PM-{folder}']:
                df = read_meter(z, folder, code, 5)
                if df is None:
                    print('missing', folder, code)
                    continue
                df.columns = ['t', 'P', 'V', 'I', 'PF', 'E']
                for c in ['P', 'V', 'I', 'PF', 'E']:
                    df[c] = pd.to_numeric(df[c], errors='coerce').astype('float64')
                df['meter'] = 'TOTAL' if code.startswith('PM-') else code
                frames.append(df)
            e = pd.concat(frames, ignore_index=True)
            e['meter'] = e['meter'].astype('category')
            e.to_parquet(fe, index=False)
            th = []
            sensors = ['THFT', 'THFM', 'THFB', 'THBB'] if feed == 'PA' else ['THBM', 'THBT']
            for code in sensors:
                df = read_meter(z, folder, code, 2)
                if df is None:
                    print('missing', folder, code)
                    continue
                df.columns = ['t', 'T', 'RH']
                for c in ['T', 'RH']:
                    df[c] = pd.to_numeric(df[c], errors='coerce').astype('float64')
                df['sensor'] = code
                th.append(df)
            pd.concat(th, ignore_index=True).to_parquet(ft, index=False)
            print(folder, len(e), 'elec rows', sum(len(x) for x in th), 'th rows', flush=True)


if __name__ == '__main__':
    main()
