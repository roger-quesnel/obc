"""NTU TDC2.0: does rack exhaust temperature follow rack power, and with what lag?

The Longterm window has almost no load change (10 min power steps < 0.1 kW), so this
script uses the FULL dataset (2022-09-01..2023-02-28, Singapore local) for four racks
with the largest power variation (R0503, R0504, R0506, R0602): PDU totals PA+PB and the
six T sensors, 1 min means. Event-triggered averages around the largest power steps
(top 0.5 % of |10-min mean step|, events >= 90 min apart), normalised per kW of step.
Also: hourly rack kW vs inlet (front mean) temperature, to test the reverse path
(inlet temperature -> server fan power).
Run: python3 -I ntu_thermal_events.py
"""
import io
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common import ACQ, Params, binned_curve, chart, register_charts, save_csv  # noqa: E402

ZIP = os.path.join(ACQ, 'ntu-tdc2', 'TDC2.zip')
SRC = 'NTU TDC2.0 (doi:10.21979/N9/BLBQ2T), TDC2.zip'
PERIOD = '2022-09-01 to 2023-02-28 Asia/Singapore (full dataset; includes setpoint experiments)'
RACKS = ['R0503', 'R0504', 'R0506', 'R0602']
SENS = [('THFT', 'PA'), ('THFM', 'PA'), ('THFB', 'PA'), ('THBB', 'PA'), ('THBM', 'PB'), ('THBT', 'PB')]
P = Params('ntu_thermal_events.json')
charts = []


def series(z, names, folder, code, col=1):
    pat = re.compile(rf'/{folder}/\d{{4}}-\d{{2}}/{re.escape(code)}-\d{{4}}-\d{{2}}-\d{{2}}\.csv$')
    parts = [z.read(n) for n in names if pat.search(n)]
    df = pd.read_csv(io.BytesIO(b''.join(p if p.endswith(b'\n') else p + b'\n' for p in parts)),
                     sep='\t', header=None, usecols=[0, col])
    df.columns = ['t', 'x']
    df['t'] = pd.to_datetime(df['t'], format='%Y-%m-%d %H:%M:%S')
    s = df.set_index('t')['x'].sort_index()
    s = s[~s.index.duplicated()]
    return s.resample('1min').mean()


def main():
    z = zipfile.ZipFile(ZIP)
    names = z.namelist()
    ev_rows, kv_x, kv_y, kv_r, summ = [], [], [], [], []
    for r in RACKS:
        T = pd.DataFrame({s: series(z, names, f'{r}-{f}', s) for s, f in SENS})
        T['P'] = series(z, names, f'{r}-PA', f'PM-{r}-PA') + series(z, names, f'{r}-PB', f'PM-{r}-PB')
        front = T[['THFT', 'THFM', 'THFB']].mean(axis=1)
        back = T[['THBT', 'THBM', 'THBB']].mean(axis=1)
        dT = back - front
        Pw = T['P']
        m10 = Pw.rolling(10).mean()
        st = m10.shift(-10) - m10
        thr = st.abs().quantile(0.995)
        cand = st[st.abs() > thr].index
        ev, last = [], None
        for t in cand:
            if last is None or (t - last) > pd.Timedelta('90min'):
                ev.append(t)
                last = t
        resp = []
        for t in ev:
            a, b = t - pd.Timedelta('30min'), t + pd.Timedelta('60min')
            if a < Pw.index[0] or b > Pw.index[-1]:
                continue
            seg = pd.DataFrame({'P': Pw.loc[a:b], 'front': front.loc[a:b], 'back': back.loc[a:b], 'dT': dT.loc[a:b]})
            if len(seg) != 91 or seg.isna().mean().max() > 0.2:
                continue
            size = st.loc[t]
            base = seg.iloc[:20].mean()
            resp.append(((seg - base) / size).to_numpy())
        R = np.array(resp)
        m = np.nanmean(R, axis=0)
        lags = np.arange(-30, 61)
        df = pd.DataFrame({'rack': r, 'lag_min': lags, 'P_per_kW_step': m[:, 0], 'front_C_per_kW_step': m[:, 1],
                           'back_C_per_kW_step': m[:, 2], 'dT_C_per_kW_step': m[:, 3], 'n_events': len(R)})
        ev_rows.append(df)
        h = T.assign(front=front, back=back).resample('1h').mean().dropna()
        kv_x.append(h.front.to_numpy())
        kv_y.append(h.P.to_numpy())
        kv_r += [r] * len(h)
        post = df[(df.lag_min >= 20) & (df.lag_min <= 60)]
        summ.append({'rack': r, 'step_threshold_kW': thr, 'n_events': len(R),
                     'front_C_per_kW_20_60min': post.front_C_per_kW_step.mean(),
                     'back_C_per_kW_20_60min': post.back_C_per_kW_step.mean(),
                     'dT_C_per_kW_20_60min': post.dT_C_per_kW_step.mean(),
                     'corr_1h_P_front': h.P.corr(h.front),
                     'slope_W_per_C_P_vs_front': 1000 * np.polyfit(h.front, h.P, 1)[0]})
        print('done', r, len(R), 'events', flush=True)
    ev = pd.concat(ev_rows)
    save_csv(ev, 'ntuevt_power_step_response.csv')
    charts.append(chart('ntuevt_power_step_response.csv', 'NTU temperatures around rack power steps (per kW of step)',
                        'lag_min', ['P_per_kW_step', 'front_C_per_kW_step', 'back_C_per_kW_step', 'dT_C_per_kW_step'],
                        'line', 'event-triggered mean, baseline = mean of -30..-11 min; step = change of 10 min mean '
                                'power at lag 0; top 0.5 % steps per rack, >= 90 min apart', group='rack'))
    sm = pd.DataFrame(summ)
    save_csv(sm, 'ntuevt_summary.csv')
    rows = []
    for r, x, y in zip(RACKS, kv_x, kv_y):
        c = binned_curve(x, y, np.arange(18, 40.1, 1.0), min_n=10)
        c.insert(0, 'rack', r)
        rows.append(c)
    kv = pd.concat(rows).rename(columns={'x_lo': 'front_C_lo', 'x_hi': 'front_C_hi', 'x_mid': 'front_C_median',
                                        'mean': 'rack_kW_mean', 'std': 'rack_kW_std', 'p10': 'rack_kW_p10',
                                        'p50': 'rack_kW_p50', 'p90': 'rack_kW_p90'})
    save_csv(kv, 'ntuevt_rack_kw_vs_inlet.csv')
    charts.append(chart('ntuevt_rack_kw_vs_inlet.csv', 'NTU rack power vs rack inlet (front) temperature', 'front_C_median',
                        ['rack_kW_p50'], 'line', 'hourly means over the full dataset, 1 C bins', group='rack'))
    P.add('power_step_thermal_response', sm.set_index('rack').to_dict(orient='index'), 'C per kW of step / W per C',
          SRC, 'PM-Rxxxx-PA + PB Power; THFT/THFM/THFB, THBT/THBM/THBB Temp', PERIOD, int(sm.n_events.sum()),
          'event-triggered average (see script docstring); *_20_60min = mean response 20..60 min after the step',
          f'After a power step the inlet (front) temperature moves by {sm.front_C_per_kW_20_60min.min():.1f}..'
          f'{sm.front_C_per_kW_20_60min.max():.1f} C per kW, about as much as the exhaust '
          f'({sm.back_C_per_kW_20_60min.min():.1f}..{sm.back_C_per_kW_20_60min.max():.1f} C/kW), so dT changes only '
          f'{sm.dT_C_per_kW_20_60min.min():.2f}..{sm.dT_C_per_kW_20_60min.max():.2f} C/kW and the inlet already moves '
          'during the step: the largest power steps here coincide with inlet temperature changes (setpoint tests, '
          'CRAC cycling; plausibly server fans), not IT load steps. A clean power -> exhaust lag cannot be isolated '
          'from this data; ntuevt_power_step_response.csv shows the shapes.')
    P.add('rack_power_vs_inlet_temperature', {r: {'corr_1h': a, 'slope_W_per_C': b} for r, a, b in
                                              zip(sm.rack, sm.corr_1h_P_front, sm.slope_W_per_C_P_vs_front)},
          'W/C', SRC, 'rack Power vs mean(THFT,THFM,THFB)', PERIOD, len(sm),
          'OLS of hourly rack kW on hourly front mean temperature over the full dataset',
          'Mixed signs: confounded by slow load drift over the 6 months; R0504 shows a clear rise above ~30 C inlet '
          '(see ntuevt_rack_kw_vs_inlet.csv).')
    P.save()
    register_charts(charts, 'ntuevt_')


if __name__ == '__main__':
    main()
