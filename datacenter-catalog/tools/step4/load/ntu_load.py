"""NTU TDC2.0: PDU-total load shapes (Longterm Reliability Test window), IT-load response
to the cooling setpoint experiments, step statistics, and quirks of the PM-Rxxxx-Px files.

Input : TDC2.zip PM-Rxxxx-PA/PB members (via ntu_read.py cache), docs/.../test-plan.xlsx.
Output: synthetic-params/load/ntu_*.{json,csv}; quirks/ntu-tdc2__pdu_total_*.json
Time  : file timestamps are naive Singapore local time (UTC+8 assumed, no DST).
"""
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import openpyxl
import pandas as pd

import common as C
import ntu_read

SRC = 'NTU TDC2.0 (doi:10.21979/N9/BLBQ2T) PM-Rxxxx-Px PDU totals'
TZ = 'Asia/Singapore'
NATIVE = 30.0
PLAN = os.path.join(C.ACQ, 'ntu-tdc2', 'docs', 'TDC2.0 Dataset', 'test-plan.xlsx')
LT_START = pd.Timestamp('2023-01-16 11:40')  # Longterm Reliability Test start (test-plan)
HOLIDAYS = ['2023-01-23', '2023-01-24']       # Chinese New Year (Mon) and in-lieu day (Tue), Singapore


def phases():
    wb = openpyxl.load_workbook(PLAN, read_only=True, data_only=True)
    rows = []
    for sheet, spcol, other in (('Temperature-Control-Test', 2, 3), ('RH-Control-Test', 2, 3),
                                ('Airflow-Control-Test', 2, 3)):
        ws = wb[sheet]
        vals = [r for r in ws.iter_rows(values_only=True) if r and isinstance(r[0], datetime.datetime)]
        for i, r in enumerate(vals):
            start = pd.Timestamp(r[0])
            end = r[1]
            if end is None:
                end = pd.Timestamp(vals[i + 1][0]) if i + 1 < len(vals) else None
            elif isinstance(end, str):
                end = pd.to_datetime(end, dayfirst=True)
            else:
                end = pd.Timestamp(end)
            rows.append({'test': sheet, 'start': start, 'end': end, 'setpoint_C': float(r[spcol]),
                         'other_setting': r[other]})
    ws = wb['Longterm Reliability Test']
    r = [x for x in ws.iter_rows(values_only=True) if x and isinstance(x[1], str) and x[1][:1].isdigit()][0]
    rows.append({'test': 'Longterm Reliability Test', 'start': pd.to_datetime(r[1], dayfirst=True), 'end': None,
                 'setpoint_C': float(r[3]), 'other_setting': f'fan {r[4]}, containment {r[5]}'})
    ph = pd.DataFrame(rows)
    ph = pd.concat([pd.DataFrame([{'test': 'pre-test (no plan entry)', 'start': pd.Timestamp('2022-09-01'),
                                   'end': ph.start.iloc[0], 'setpoint_C': np.nan, 'other_setting': None}]), ph],
                   ignore_index=True)
    return ph


def main():
    d = ntu_read.load()
    data_end = d.t.max()
    ph = phases()
    ph.loc[ph.end.isna(), 'end'] = data_end
    pdus = sorted(d.pdu.cat.categories)
    per = {p: g.sort_values('t') for p, g in d.groupby('pdu', observed=True)}
    period_full = f'{d.t.min()} .. {data_end} (Singapore local)'

    # ---------------- quirks (full period, 24 PDU totals)
    for col, pc, counter, note in (
            ('P_kW', 'pdu_total_power', False, 'Power kW; R0501-PB and R0601-PB read 0.000 throughout; R0501-PA/R0601-PA ~0.007 kW (empty racks)'),
            ('V', 'pdu_total_voltage', False, 'Voltage V'), ('I_A', 'pdu_total_current', False, 'Current A'),
            ('PF', 'pdu_total_pf', False, 'PF as fraction'), ('E_kWh', 'pdu_total_energy', True, 'Energy kWh counter')):
        qa = C.QuirkAcc(NATIVE, counter=counter, decimals=4)  # cache is float32; files carry <= 3 decimals
        for p in pdus:
            g = per[p]
            qa.add(C.to_seconds(g.t), g[col].to_numpy())
        C.save_quirks('ntu-tdc2', pc, qa.result(
            period_full, f'{note}. 24 files PM-Rxxxx-PA/PB, one series per PDU over 2022-09-01..2023-02-28; '
                         'timestamps 1 s resolution, samples near :00/:30 with +-1 s jitter. Native names: PM-<rack>-<PA|PB> columns 2-6.'))

    # ---------------- 1-min grid of per-PDU means, total IT
    wide = pd.DataFrame({p: per[p].set_index('t').P_kW.resample('1min').mean() for p in pdus})
    wide_f = wide.interpolate(limit=5, limit_area='inside')
    tot = wide_f.sum(axis=1, min_count=len(pdus))
    tot.index = tot.index.tz_localize(TZ)
    active = [p for p in pdus if per[p].P_kW.mean() > 0.05]

    # ---------------- Longterm window shapes
    lt0 = (LT_START + pd.Timedelta('20min')).tz_localize(TZ)  # 12:00 local
    lt_tot = tot[tot.index >= lt0]
    period_lt = f'{lt0.isoformat()} .. {lt_tot.index[-1].isoformat()} (Longterm Reliability Test, setpoint 29 C, fan 0.7)'
    P = C.Params('ntu_load_params.json')
    how_rows, hist_rows, ccdf_rows = [], [], []
    st, hw, hourly, tenmin = C.load_shape(lt_tot, TZ, 60.0, HOLIDAYS)
    pts = 'sum of PM-R05xx/R06xx-PA/PB Power kW (24 PDUs), 1-min means'
    C.shape_params(P, st, SRC, pts, period_lt, int(lt_tot.notna().sum()), TZ, 'ntu.it_total',
                   'holidays excluded from weekday group: 2023-01-23, 2023-01-24 (Chinese New Year)')
    hw.insert(0, 'series', 'it_total')
    how_rows.append(hw)
    for rule, lab in (('1min', '1min'), ('10min', '10min'), ('1h', '1h')):
        m = lt_tot if rule == '1min' else C.bin_means(lt_tot, rule, 60.0)
        so, r = C.step_stats(m, lab)
        C.step_params(P, so, SRC, pts, period_lt, 'ntu.it_total')
        h, c = C.step_hist_rows(r, 'ntu.it_total', lab)
        hist_rows.append(h)
        ccdf_rows.append(c)
    prow = []
    for p in pdus:
        g = per[p]
        s = g.set_index('t').P_kW
        s.index = s.index.tz_localize(TZ)
        s = s[s.index >= lt0]
        rec = {'pdu': p, 'mean_kW': float(s.mean()), 'max_kW': float(s.max()), 'min_kW': float(s.min())}
        if p in active:
            sp, hwp, _, tm = C.load_shape(s, TZ, NATIVE, HOLIDAYS)
            ss, r = C.step_stats(tm, '10min')
            ssn, rn = C.step_stats(s, 'native_30s')
            rec.update({'weekday_weekend_ratio': sp['weekday_weekend_ratio'], 'peak_over_mean_hourly': sp['peak_over_mean_hourly'],
                        'peak_over_mean_native': sp['peak_over_mean_native'], 'daily_mean_cv': sp['daily_mean_cv'],
                        'hourly_cv': sp['hourly_cv'], 'ac_1h': sp['autocorr_hourly']['lag_1h'],
                        'ac_24h': sp['autocorr_hourly']['lag_24h'], 'ac_168h': sp['autocorr_hourly']['lag_168h'],
                        'diurnal_amplitude_weekday': sp['diurnal_amplitude_weekday'],
                        'p1_over_max_10min': sp['idle_floor_p1_over_max_sub'], 'step10_std': ss['std'],
                        'step30s_std': ssn['std'], 'step30s_q0.999_abs': float(rn.abs().quantile(0.999))})
            hwp.insert(0, 'series', p)
            how_rows.append(hwp)
        prow.append(rec)
    pp = pd.DataFrame(prow)
    C.save_csv(pp, 'ntu_per_pdu_stats_longterm.csv')
    act = pp[pp.pdu.isin(active)]
    dist = {c: {f'p{int(q*100)}': float(act[c].quantile(q)) for q in (0, 0.25, 0.5, 0.75, 1.0)}
            for c in act.columns if c not in ('pdu',)}
    P.add('ntu.pdu.stat_distribution_longterm', dist, 'per-stat', SRC, 'PM-Rxxxx-Px Power kW (native 30 s)', period_lt,
          len(act), 'min/quartiles/max across the active PDUs (mean > 0.05 kW) of each per-PDU statistic',
          f'inactive (empty-rack) PDUs: {sorted(set(pdus) - set(active))}')
    P.add('ntu.pdu.active_count', len(active), 'PDUs', SRC, 'PM-Rxxxx-Px', period_full, len(pdus),
          'PDUs with mean Power > 0.05 kW', 'R0501-PA/R0601-PA read ~0.007 kW (meter self-load?), R0501-PB/R0601-PB read 0')

    # ---------------- setpoint experiments: IT power per phase
    rows = []
    for _, r in ph.iterrows():
        a, b = r.start + pd.Timedelta('2h'), r.end
        means = {p: per[p].P_kW[(per[p].t >= a) & (per[p].t < b)].mean() for p in pdus}
        rows.append({'test': r.test, 'start_local': r.start, 'end_local': r.end, 'setpoint_C': r.setpoint_C,
                     'other_setting': r.other_setting, 'hours': (b - a).total_seconds() / 3600,
                     'it_total_kW': float(np.nansum(list(means.values()))),
                     'n_pdus_with_data': int(sum(np.isfinite(list(means.values()))))})
    pt = pd.DataFrame(rows)
    # gaps between plan entries (unplanned periods)
    C.save_csv(pt, 'ntu_setpoint_phases_it_power.csv')
    fit = {}
    for name, sub in [('all_phases', pt.dropna(subset=['setpoint_C']))] + \
            [(t, g) for t, g in pt.dropna(subset=['setpoint_C']).groupby('test') if len(g) >= 3]:
        x, y = sub.setpoint_C.to_numpy(), sub.it_total_kW.to_numpy()
        k, c0 = np.polyfit(x, y, 1)
        rr = np.corrcoef(x, y)[0, 1]
        fit[name] = {'slope_kW_per_C': float(k), 'intercept_kW': float(c0), 'r': float(rr), 'n_phases': int(len(sub)),
                     'slope_pct_per_C_of_mean': float(100 * k / y.mean()), 'mean_kW': float(y.mean())}
    P.add('ntu.it_total.vs_cooling_setpoint', fit, 'kW per degC', SRC, 'sum of 24 PDU Power kW; test-plan setpoints',
          period_full, int(len(pt)), 'least-squares line of phase-mean IT power (sum of per-PDU means from start+2 h to next start) vs the phase temperature setpoint',
          'Temperature test: fan 85%; RH test: dehumidifier setpoint varies; Airflow test: CRAC fan 0.7. The response is consistent with server fans speeding up at warm inlet air.')
    # per-boundary steps
    tot10 = C.bin_means(tot, '10min', 60.0)
    brow = []
    for i in range(1, len(ph)):
        b = ph.start.iloc[i].tz_localize(TZ)
        sp0, sp1 = ph.setpoint_C.iloc[i - 1], ph.setpoint_C.iloc[i]
        before = tot[(tot.index >= b - pd.Timedelta('6h')) & (tot.index < b)].mean()
        after = tot[(tot.index >= b + pd.Timedelta('6h')) & (tot.index < b + pd.Timedelta('12h'))].mean()
        # time to 63% of the step (10-min means, within 12 h), only for |step| > 0.1 kW
        t63 = np.nan
        if np.isfinite(before) and np.isfinite(after) and abs(after - before) > 0.1:
            seg = tot10[(tot10.index >= b) & (tot10.index < b + pd.Timedelta('12h'))]
            target = before + 0.632 * (after - before)
            hit = seg[(seg - target) * np.sign(after - before) >= 0]
            if len(hit):
                t63 = (hit.index[0] - b).total_seconds() / 60.0
        brow.append({'boundary_local': ph.start.iloc[i], 'test': ph.test.iloc[i], 'setpoint_before_C': sp0,
                     'setpoint_after_C': sp1, 'd_setpoint_C': sp1 - sp0, 'it_before_kW_6h': before,
                     'it_after_kW_6to12h': after, 'd_it_kW': after - before, 't63_min': t63})
    bd = pd.DataFrame(brow)
    C.save_csv(bd, 'ntu_setpoint_boundary_steps.csv')
    ok = bd.dropna(subset=['d_setpoint_C', 'd_it_kW'])
    k, c0 = np.polyfit(ok.d_setpoint_C, ok.d_it_kW, 1)
    P.add('ntu.it_total.step_response_to_setpoint_change',
          {'slope_kW_per_C': float(k), 'intercept_kW': float(c0), 'r': float(np.corrcoef(ok.d_setpoint_C, ok.d_it_kW)[0, 1]),
           'n_boundaries': int(len(ok)), 't63_min_median': float(ok.t63_min.median()),
           't63_min_p25_p75': [float(ok.t63_min.quantile(0.25)), float(ok.t63_min.quantile(0.75))],
           'n_with_t63': int(ok.t63_min.notna().sum())},
          'kW per degC; minutes', SRC, 'sum of 24 PDU Power kW', period_full, int(len(ok)),
          'change of IT total (mean 6-12 h after minus mean 6 h before each plan boundary) regressed on the setpoint change; '
          't63 = first 10-min mean past 63% of that change', 'single small testbed (~14 kW); fans only, workload appears constant')

    P.save()
    C.save_csv(pd.concat(how_rows, ignore_index=True), 'ntu_how_profiles.csv')
    C.save_csv(pd.concat(hist_rows, ignore_index=True), 'ntu_step_hist.csv')
    C.save_csv(pd.concat(ccdf_rows, ignore_index=True), 'ntu_step_ccdf.csv')
    dm = tot.resample('1D').mean()
    dd = pd.DataFrame({'date_local': dm.index.strftime('%Y-%m-%d'), 'it_total_kW': dm.values})
    # attach the active setpoint at local noon
    noon = [pd.Timestamp(x) + pd.Timedelta('12h') for x in dd.date_local]
    sp = []
    for t in noon:
        m = ph[(ph.start <= t) & (ph.end > t)]
        sp.append(m.setpoint_C.iloc[-1] if len(m) else np.nan)
    dd['setpoint_C_at_noon'] = sp
    C.save_csv(dd, 'ntu_daily_it_total.csv')
    C.register_charts([
        C.chart('ntu_how_profiles.csv', 'NTU TDC2 hour-of-week IT load (Longterm Reliability Test)', 'hour_of_week',
                ['mean_norm', 'p5_10min_norm', 'p95_10min_norm'], 'line',
                'hour 0 = Monday 00:00 Asia/Singapore; series = it_total and each active PDU', 'series'),
        C.chart('ntu_setpoint_phases_it_power.csv', 'NTU IT total power vs cooling setpoint (phase means)', 'setpoint_C',
                ['it_total_kW'], 'scatter', 'one point per test-plan phase; colour by test', 'test'),
        C.chart('ntu_setpoint_boundary_steps.csv', 'NTU change in IT power vs change in setpoint at each plan boundary',
                'd_setpoint_C', ['d_it_kW'], 'scatter', '6 h before vs 6-12 h after each boundary'),
        C.chart('ntu_daily_it_total.csv', 'NTU daily mean IT total and setpoint', 'date_local',
                ['it_total_kW', 'setpoint_C_at_noon'], 'line', 'two y scales needed'),
        C.chart('ntu_step_hist.csv', 'NTU distribution of relative IT-load steps dP/P', 'dP_over_P_bin_center',
                ['fraction_of_steps'], 'hist', 'filter by lag', 'series_lag'),
        C.chart('ntu_step_ccdf.csv', 'NTU tail of |dP/P|', 'abs_dP_over_P_threshold', ['fraction_exceeding'], 'line',
                'log-x suggested; filter by lag', 'series_lag'),
    ], 'ntu_')
    print(pt.to_string())
    print(bd.to_string())
    print(fit)


if __name__ == '__main__':
    main()
