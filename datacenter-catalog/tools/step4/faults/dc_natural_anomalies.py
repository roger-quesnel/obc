"""Merge the naturally occurring anomalies found in the data-centre sources into
one table: synthetic-params/faults/dc_natural_anomalies.csv (+ a JSON summary).

Inputs are the per-source event lists written by the cooling scripts
(dc_anomalies_cineca_vertiv.csv, dc_anomalies_cineca_schneider.csv,
dc_anomalies_ntu.csv, dc_anomalies_lrz.csv) plus the CSIRO data defects found
here. Run after the cooling scripts: python3 -I dc_natural_anomalies.py
"""
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cooling'))
import numpy as np
import pandas as pd

from common import ACQ, OUT, P, write_csv, write_params

AREA = 'faults'
parts = []
for f in sorted(glob.glob(os.path.join(OUT, AREA, 'dc_anomalies_*.csv'))):
    d = pd.read_csv(f)
    if 'tz' not in d:
        d['tz'] = 'UTC'
    parts.append(d)
A = pd.concat(parts, ignore_index=True)

# CSIRO AHU9 defects (office AHU, listed for completeness)
raw = pd.read_parquet(os.path.join(ACQ, 'csiro-ahu-faults', 'AHU9.parquet'))
z = (raw == 0).all(axis=1)
for ts in raw.index[z]:
    A.loc[len(A)] = ['csiro-ahu-faults', 'all columns', 'AHU9', str(ts), None, 'all-zero row (dropout)',
                     'every column reads 0', 'local (AEST)']
A.loc[len(A)] = ['csiro-ahu-faults', 'AHU9ahuMaTemp', 'AHU9', str(raw.index.min()), str(raw.index.max()),
                 'duplicated column', 'AHU9ahuMaTemp equals AHU9ahuSaTemp in every row', 'local (AEST)']
A = A.sort_values(['source', 'start']).reset_index(drop=True)
write_csv(AREA, 'dc_natural_anomalies.csv', A)

summ = {}
for (src, typ), g in A.groupby(['source', 'type']):
    summ[f'{src} / {typ}'] = {'count': int(len(g)), 'points': sorted(g['point'].astype(str).unique().tolist())[:8],
                              'first': str(g['start'].min()), 'last': str(g['start'].max())}
write_params(AREA, 'dc_natural_anomalies.json', [P(
    'dc_natural_anomalies_summary', summ, 'count', 'CINECA M100, NTU TDC2.0, LRZ HPC-ODA, CSIRO AHU9',
    sorted(A['point'].astype(str).unique().tolist())[:40], 'see per-source periods', int(len(A)),
    'Rules: setpoint change = any change of a setpoint point between consecutive samples; data gap = no samples '
    'for > 10 min (CINECA vertiv), > 1 h (weather), > 2 min (LRZ) or >= 30 min (NTU 1-min grid); point dropout = '
    'NaN for >= 1 h while sibling points report; sudden change = 1-min mean of Return_Air_Temperature moves >= '
    '1.5 degC (events >= 30 min apart); alarm = run of an Alm_*/Allarme_* point > 0; pump set change / panel '
    'switch-over = change of the running-pump bit pattern / of the panel with Start_impianto = 1; zero dropout = '
    'meter reads exactly 0.',
    'Times are in the tz column (CINECA and LRZ UTC; NTU Singapore local; CSIRO local). Pump rotations and '
    'panel switch-overs are scheduled operations, listed because a generator should reproduce them.')])
print('done', len(A))
