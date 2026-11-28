"""Frontier (ORNL, 2023, 10-min): coupling of coolant waste heat to compute power.

Run: python3 -I frontier_wasteheat.py
Timestamps are taken as local (US/Eastern assumed, as in the brief); only lags
and ratios are computed, so the time zone does not matter here.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import openpyxl
import pandas as pd

from common import ACQ, P, chart, register_charts, write_csv, write_params, xcorr_lag

AREA = 'cooling'
SRC = 'Frontier 2023 (frontier2023.xlsx, sheet Frontier2023)'
wb = openpyxl.load_workbook(os.path.join(ACQ, 'frontier', 'frontier2023.xlsx'), read_only=True, data_only=True)
ws = wb['Frontier2023']
rows = list(ws.iter_rows(values_only=True))
hdr = [str(h).strip() if h is not None else f'col{i}' for i, h in enumerate(rows[0])]
units = rows[1]
df = pd.DataFrame(rows[2:], columns=hdr)
df = df[[c for c in hdr if not c.startswith('col')]]
df['Date/Time'] = pd.to_datetime(df['Date/Time'], errors='coerce')
df = df.dropna(subset=['Date/Time']).set_index('Date/Time').sort_index()
df = df.apply(pd.to_numeric, errors='coerce')
cp = 'Frontier Compute Power'
wh = 'Overall_WasteHeat'
rt = 'Overall-average Coolant Return Temp'
st = 'Overall Coolant Supply Temp'
fl = 'Overall Coolant FLow'
g = df.resample('10min').mean()
res = {}
xrows = []
hp = g - g.rolling(36, center=True, min_periods=12).mean()  # 6 h high-pass
for tgt in [wh, rt, fl, st]:
    bl, br, lags, rs = xcorr_lag(hp[cp].to_numpy(), hp[tgt].to_numpy(), 12, 600)
    bl0, br0, _, rs0 = xcorr_lag(g[cp].to_numpy(), g[tgt].to_numpy(), 12, 600)
    res[f'{cp}->{tgt}'] = {'best_lag_min_highpass': bl * 10 if bl is not None else None, 'r_highpass': br,
                           'r_at_lag0_highpass': float(rs[12]), 'best_lag_min_raw': bl0 * 10 if bl0 is not None else None,
                           'r_raw': br0}
    for L, a, b in zip(lags, rs, rs0):
        xrows.append((int(L) * 10, f'{cp}->{tgt}', a, b))
ok = g[[cp, wh]].dropna()
ok = ok[(ok[cp] > 0) & (ok[wh] > 0)]
b = np.polyfit(ok[cp], ok[wh], 1)
res['waste_heat_vs_compute_power'] = {'slope_MW_per_MW': float(b[0]), 'intercept_MW': float(b[1]),
                                      'r': float(ok[cp].corr(ok[wh])),
                                      'ratio_median': float((ok[wh] / ok[cp]).median()),
                                      'ratio_p10_p90': [float((ok[wh] / ok[cp]).quantile(.1)), float((ok[wh] / ok[cp]).quantile(.9))],
                                      'n_10min': int(len(ok))}
# 10-min noise of waste heat relative to compute power (waste heat is computed from flow x dT)
res['wasteheat_10min_step_std_MW'] = float(g[wh].diff().std())
res['compute_10min_step_std_MW'] = float(g[cp].diff().std())
res['coolant_supply_temp_pcts_degC'] = {f'p{q}': float(g[st].quantile(q / 100)) for q in [1, 50, 99]}
res['coolant_return_minus_supply_pcts_degC'] = {f'p{q}': float((g[rt] - g[st]).quantile(q / 100)) for q in [1, 50, 99]}
write_csv(AREA, 'frontier_compute_wasteheat_xcorr.csv',
          pd.DataFrame(xrows, columns=['lag_min', 'series', 'r_highpass', 'r_raw']))
write_params(AREA, 'frontier_wasteheat.json', [P(
    'frontier_wasteheat_coupling', res, 'MW / min / degC', SRC, [cp, wh, rt, st, fl],
    f'{g.index.min()}..{g.index.max()}', int(len(ok)),
    'Cross-correlation of 10-min means over lags +/-120 min, raw and after removing a centred 6 h rolling mean; '
    'OLS of Overall_WasteHeat on Frontier Compute Power.',
    'At 10-min resolution the waste-heat response appears within the same or next sample; finer lags cannot be '
    'resolved. Waste heat is a derived flow x dT quantity and is much noisier than compute power.')])
register_charts(AREA, [chart('frontier_compute_wasteheat_xcorr.csv',
                             'Frontier: cross-correlation of compute power with waste heat and coolant temperatures',
                             'lag_min', ['r_highpass', 'r_raw'], 'line',
                             '10-min data; positive lag = target lags compute power', group='series')])

# Quirks for the Frontier columns are written by another area (quirks/frontier__*.json); not duplicated here.
print('done', res['waste_heat_vs_compute_power'])
