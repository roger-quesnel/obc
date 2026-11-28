"""LRZ HPC-ODA (CooLMUC-3 infrastructure, racks 0-2): how the 21 power channels per rack relate.
powerA01..C05 (15), pb-powerA/B/C, cs1-power, cs2-power, rcu-power (and cool-power for reference).
Evidence by correlation and non-negative least squares (NNLS) on 1 min means: which channels sum
to which. Also quirks of the power-channel point class. Units are undocumented (W assumed, integers).

Inputs (read-only): acquired/lrz-hpc-oda/rackN/rackN.<sensor>.csv (Time = Unix ns UTC, Value).
Window: 2019-12-14 00:00:10 to 2019-12-31 22:59:50 UTC (Europe/Berlin = UTC+1).
Run: python3 -I lrz_power_analysis.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.optimize import nnls  # noqa: E402

from common import ACQ, Params, QuirkAcc, chart, register_charts, save_csv, save_quirks  # noqa: E402

D = os.path.join(ACQ, 'lrz-hpc-oda')
SRC = 'LRZ HPC-ODA infrastructure segment (Zenodo 4671477)'
PERIOD = '2019-12-14 00:00:10 to 2019-12-31 22:59:50 UTC'
CH15 = [f'power{L}{n:02d}' for L in 'ABC' for n in range(1, 6)]
PB = ['pb-powerA', 'pb-powerB', 'pb-powerC']
OTHER = ['cs1-power', 'cs2-power', 'rcu-power', 'cool-power']
P = Params('lrz_power.json')
charts = []


def fit(X, y, names):
    A = np.column_stack([X, np.ones(len(X))])
    coef, res = nnls(A, y)
    r2 = 1 - res ** 2 / ((y - y.mean()) ** 2).sum()
    resid = y - A @ coef
    return dict(zip(names + ['const'], coef)), float(r2), float(np.std(resid))


def main():
    q = QuirkAcc(10)
    rows, fits, corr_rows = [], {}, []
    for r in range(3):
        S = {}
        for c in CH15 + PB + OTHER:
            d = pd.read_csv(os.path.join(D, f'rack{r}', f'rack{r}.{c}.csv'))
            t = d['Time'].to_numpy(dtype=np.int64) / 1e9
            x = d['Value'].to_numpy(dtype=float)
            if c != 'cool-power':
                q.add_times(t)
                q.add_values('power_channel' if c in CH15 else c.replace('-power', '').replace('pb-powerA', 'pb')
                             .replace('pb-powerB', 'pb').replace('pb-powerC', 'pb'), x, phys_bad=x < 0)
            S[c] = pd.Series(x, index=pd.to_datetime(d['Time'], unit='ns'))
        W = pd.DataFrame(S)
        zero_rows = int((W[CH15].sum(axis=1) == 0).sum())
        m = W.resample('1min').mean().dropna()
        m = m[(m[CH15].sum(axis=1) > 0)]
        y_cs = (m['cs1-power'] + m['cs2-power']).to_numpy()
        f1 = fit(m[CH15].to_numpy(), m['cs1-power'].to_numpy(), CH15)
        f2 = fit(m[CH15 + PB + ['rcu-power']].to_numpy(), m['cs2-power'].to_numpy(), CH15 + PB + ['rcu-power'])
        g1 = [c for c in CH15 if c[-2:] in ('01', '02', '03')]
        g2 = [c for c in CH15 if c[-2:] in ('04', '05')]
        s1 = m[g1].sum(axis=1)
        s2 = m[g2].sum(axis=1) + m[PB].sum(axis=1) + m['rcu-power']
        tot = m[CH15].sum(axis=1) + m[PB].sum(axis=1) + m['rcu-power']
        r1 = m['cs1-power'] - s1
        r2 = m['cs2-power'] - s2
        rt = (m['cs1-power'] + m['cs2-power']) - tot
        Cm = m[CH15].corr()
        same_num = np.mean([Cm.loc[f'power{a}{n:02d}', f'power{b}{n:02d}'] for n in range(1, 6)
                            for a, b in (('A', 'B'), ('B', 'C'), ('A', 'C'))])
        same_let = np.mean([Cm.loc[f'power{L}{i:02d}', f'power{L}{j:02d}'] for L in 'ABC'
                            for i in range(1, 6) for j in range(i + 1, 6)])
        ph = {L: m[[c for c in CH15 if c[5] == L]].sum(axis=1) for L in 'ABC'}
        pb_vs_phase = {L: float(m[f'pb-power{L}'].corr(ph[L])) for L in 'ABC'}
        rows.append({'rack': r, 'cs1_mean': m['cs1-power'].mean(), 'cs2_mean': m['cs2-power'].mean(),
                     'sum15_mean': m[CH15].sum(axis=1).mean(), 'pb_sum_mean': m[PB].sum(axis=1).mean(),
                     'rcu_mean': m['rcu-power'].mean(), 'cool_power_mean': m['cool-power'].mean(),
                     'cs1_minus_units01_03_mean': r1.mean(), 'cs1_minus_units01_03_std': r1.std(),
                     'cs2_minus_units04_05_pb_rcu_mean': r2.mean(), 'cs2_minus_units04_05_pb_rcu_std': r2.std(),
                     'cs_total_minus_all_mean': rt.mean(), 'cs_total_minus_all_std': rt.std(),
                     'corr_same_unit_across_letters': same_num, 'corr_same_letter_across_units': same_let,
                     'pb_std': m[PB].std().mean(), 'phase_sum_A_mean': ph['A'].mean(), 'phase_sum_B_mean': ph['B'].mean(),
                     'phase_sum_C_mean': ph['C'].mean(), 'corr_pbA_vs_sum_A': pb_vs_phase['A'],
                     'corr_pbB_vs_sum_B': pb_vs_phase['B'], 'corr_pbC_vs_sum_C': pb_vs_phase['C'],
                     'corr_cs_total_vs_cool_power': float(pd.Series(y_cs, index=m.index).corr(m['cool-power'])),
                     'zero_rows_10s': zero_rows, 'n_1min': len(m)})
        fits[f'rack{r}'] = {'cs1_nnls_on_15': {'coef': f1[0], 'R2': f1[1], 'resid_std': f1[2]},
                            'cs2_nnls_on_15_pb_rcu': {'coef': f2[0], 'R2': f2[1], 'resid_std': f2[2]}}
        for c in CH15:
            corr_rows.append({'rack': r, 'channel': c, 'mean': m[c].mean(), 'std': m[c].std(),
                              'corr_with_cs1': m[c].corr(m['cs1-power']), 'corr_with_cs2': m[c].corr(m['cs2-power']),
                              'nnls_coef_cs1': f1[0][c], 'nnls_coef_cs2': f2[0][c]})
        print('done rack', r, flush=True)
    sm = pd.DataFrame(rows)
    save_csv(sm, 'lrz_rack_power_identities.csv')
    cr = pd.DataFrame(corr_rows)
    save_csv(cr, 'lrz_channel_to_cs_mapping.csv')
    charts.append(chart('lrz_channel_to_cs_mapping.csv', 'LRZ: NNLS weight of each power channel in cs1 and cs2',
                        'channel', ['nnls_coef_cs1', 'nnls_coef_cs2'], 'step',
                        'weights ~1 mark the channels that sum into that supply; one row per rack and channel',
                        group='rack'))
    P.add('lrz_power_hierarchy', {
        'cs1': 'sum of powerA01-03, powerB01-03, powerC01-03',
        'cs2': 'sum of powerA04-05, powerB04-05, powerC04-05 + pb-powerA + pb-powerB + pb-powerC + rcu-power',
        'rack_total': 'cs1 + cs2',
        'residual_cs1_mean_by_rack': list(sm.cs1_minus_units01_03_mean),
        'residual_cs1_std_by_rack': list(sm.cs1_minus_units01_03_std),
        'residual_cs2_mean_by_rack': list(sm.cs2_minus_units04_05_pb_rcu_mean),
        'residual_cs2_std_by_rack': list(sm.cs2_minus_units04_05_pb_rcu_std),
        'nnls_fits': fits},
        'W (assumed)', SRC, 'rackN.powerA01..C05, pb-powerA/B/C, cs1-power, cs2-power, rcu-power', PERIOD,
        int(sm.n_1min.sum()),
        '1 min means; NNLS of cs1 on the 15 channels and of cs2 on the 15 channels + pb + rcu (with intercept); '
        'then explicit residuals of the identities',
        'Evidence, not documentation: in every rack NNLS gives weight ~1 to exactly the channels listed and ~0 to '
        'the rest (R2 > 0.9999). Residual means/stds are a few W. Highly correlated channels of the same unit can '
        'trade weight in NNLS (e.g. rack1 cs1 weights 0.85-1.22); the explicit identity residuals settle it. '
        'cs2 matches its sum to floating-point precision and cs1 to < 7 W std: they are computed (virtual) points. '
        'rack1 has no pb load (pb channels read 0). Generator: compute cs1, cs2 and the rack total from the '
        'channels instead of simulating them.')
    P.add('lrz_channel_letters_and_numbers', {
        'corr_same_number_across_letters_by_rack': list(sm.corr_same_unit_across_letters),
        'corr_same_letter_across_numbers_by_rack': list(sm.corr_same_letter_across_units),
        'pb_channel_std_W_by_rack': list(sm.pb_std),
        'pb_sum_mean_W_by_rack': list(sm.pb_sum_mean),
        'phase_sum_mean_W_by_rack': [{L: row[f'phase_sum_{L}_mean'] for L in 'ABC'} for _, row in sm.iterrows()],
        'corr_pbX_vs_sum_of_X_channels_by_rack': [{L: row[f'corr_pb{L}_vs_sum_{L}'] for L in 'ABC'}
                                                  for _, row in sm.iterrows()]},
        'r / W', SRC, 'powerA01..C05, pb-powerA/B/C', PERIOD, 3,
        'mean pairwise Pearson r of 1 min means: same number nn across letters A/B/C vs same letter across numbers',
        'Same-number channels (A01, B01, C01) move together (r ~1) while numbers differ more: consistent with '
        'letters = the three phases and numbers = five supply units (inferred). pb-powerA/B/C are nearly constant '
        '(~320 W each, std < 1 W) and are not phase totals of the 15 channels (they are ~9x smaller and do not '
        'correlate with them); they add into cs2 together with rcu-power.')
    save_quirks('lrz-hpc-oda', 'power_channels', q.result(
        PERIOD,
        'One CSV per channel (Time Unix ns UTC, integer Value), 10 s, aligned timestamps across channels. Units '
        f'not documented (W assumed). 10 s rows where all 15 channels are 0: {int(sm.zero_rows_10s.sum())} across '
        '3 racks. value_resolution 1 (integers). pb channels are almost constant (long stuck runs at 1 W '
        'resolution) and are all 0 in rack1. cs1 and cs2 are derived sums of other channels (identity residual std '
        f'{sm.cs1_minus_units01_03_std.max():.2g} W for cs1, ~0 for cs2), so they carry no independent noise. '
        'Columns: power_channel = the 15 powerXnn; pb = pb-powerA/B/C; cs1, cs2, rcu.', phys_desc='value < 0'))
    P.save()
    register_charts(charts, 'lrz_')


if __name__ == '__main__':
    main()
