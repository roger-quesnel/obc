"""CINECA M100 Vertiv CRACs (cdz1..cdz6): control behaviour, cycling, staging,
free cooling vs weather, load/cooling lags. Also writes quirks for vertiv_pub
and weather_pub.

Run: python3 -I cineca_vertiv.py
Inputs (read-only): acquired/cineca-m100/<21-06|22-01>/*vertiv_pub*, *weather_pub*,
logics_pub Tot_ict / Tot_cdz / Tot_chiller.
Timestamps are UTC in the files; local time (Europe/Rome) is used for hour-of-day.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

from common import (ACQ, P, aggregate_quirks, bool_runs, chart, hist_table, quirks_series,
                    register_charts, write_csv, write_params, write_quirks, xcorr_lag)

AREA = 'cooling'
SRC = 'CINECA M100 ExaData vertiv_pub / weather_pub / logics_pub'
BASE = os.path.join(ACQ, 'cineca-m100')
MONTHS = ['21-06', '22-01']
DEVS = ['cdz1', 'cdz2', 'cdz3', 'cdz4', 'cdz5', 'cdz6']
TZ = 'Europe/Rome'


def fpath(m, plugin, metric):
    return os.path.join(BASE, m, f'{m}__{plugin}__{metric}.parquet')


def raw(m, metric, plugin='vertiv_pub'):
    return pd.read_parquet(fpath(m, plugin, metric))


def wide(m, metric):
    d = raw(m, metric)
    w = d.pivot_table(index='timestamp', columns='device', values='value', aggfunc='first', dropna=False)
    return w.sort_index().reindex(columns=DEVS).astype('float64')


def period_of(m):
    return {'21-06': '2021-06-01..2021-06-30 (UTC)', '22-01': '2022-01-01..2022-01-31 (UTC)'}[m]


def tsec(idx):
    return idx.tz_convert('UTC').tz_localize(None).astype('datetime64[ns]').astype('int64').to_numpy() / 1e9


params = []
charts = []

# --------------------------------------------------------------------------
# 0. Quirks for vertiv_pub and weather_pub
# --------------------------------------------------------------------------
VCLASSES = {
    'vertiv_air_temperature': ['Return_Air_Temperature', 'Supply_Air_Temperature',
                               'Ext_Air_Sensor_A_Temperature', 'Ext_Air_Sensor_C_Temperature',
                               'Ext_Air_Sensor_B_Temperature'],
    'vertiv_humidity': ['Return_Humidity', 'Adjusted_Humidity', 'Ext_Air_Sensor_A_Humidity',
                        'Ext_Air_Sensor_C_Humidity', 'Ext_Air_Sensor_B_Humidity'],
    'vertiv_setpoints': ['Actual_Return_Air_Temperature_Set_Point', 'Supply_Air_Temperature_Set_Point',
                         'Humidity_Set_Point', 'Actual_Return_Humidity_Set_Point'],
    'vertiv_fan_speed': ['Fan_Speed'],
    'vertiv_compressor_utilization': ['Compressor_Utilization'],
    'vertiv_free_cooling': ['Free_Cooling_Valve_Open_Position', 'Free_Cooling_Status',
                            'Free_Cooling_Fluid_Temperature'],
    'vertiv_filter_pressure': ['Filter_Pressure_Drop'],
    'vertiv_unused_constant': ['Dehumidifier_Utilization', 'Humidifier_Utilization', 'Reheat_Utilization',
                               'Hot_Water___Hot_Gas_Valve_Open_Position', 'Underflow_Static_Pressure'],
}
VNOTES = {
    'vertiv_air_temperature': ('Timestamps are aligned to 10 s multiples and shared by all 6 devices. Values are '
                               'float32 with 0.1 degC steps (e.g. 25.799999). Ext_Air_Sensor_B_* is all NaN for all '
                               'devices; Ext_Air_Sensor_C_* is NaN for cdz5/cdz6. Ext_Air_Sensor_C_Temperature '
                               'tracks weather_pub temp (Pearson r 0.82-0.90 on 10-min means, Jan values -1.8..16.8 '
                               'degC), so despite the doc text "exit air" it behaves as an outdoor-air probe. '
                               'Files are not time-sorted on disk.'),
    'vertiv_humidity': 'Return_Humidity and Adjusted_Humidity are identical series. 0.1 %RH steps.',
    'vertiv_setpoints': ('Setpoints are constant within June 2021 (return 27 degC, supply 15 degC cdz1-4 / 18 degC '
                         'cdz5-6); in Jan 2022 the return setpoint changes (24/25/27 degC). '
                         'Actual_Return_Humidity_Set_Point is all NaN. Stuck-run statistics are meaningless for '
                         'setpoints (they are constant by design).'),
    'vertiv_fan_speed': 'Integer percent, floor 60 %, ceiling 100 %.',
    'vertiv_compressor_utilization': ('cdz1, cdz5, cdz6 report only 0/25/50/75/100 (4 capacity steps); cdz2-4 report '
                                      'intermediate integer values (modulating). Long runs of 0 are normal (off).'),
    'vertiv_free_cooling': ('Free_Cooling_Status is a 0/1 flag with many NaN samples for cdz1-3 (coverage 3-98 %); '
                            'cdz5/cdz6 never use free cooling (valve 0, status 0). Valve position is integer percent.'),
    'vertiv_filter_pressure': 'Even-integer Pa steps (2 Pa).',
    'vertiv_unused_constant': ('All-zero for every device and both months (features not enabled); generate as '
                               'constant 0 or omit.'),
}
for cls, metrics in VCLASSES.items():
    per = {}
    for m in MONTHS:
        for met in metrics:
            if not os.path.exists(fpath(m, 'vertiv_pub', met)):
                continue
            d = raw(m, met)
            for dev, g in d.groupby('device'):
                t = g['timestamp'].dt.tz_localize(None).astype('datetime64[ns]').astype('int64').to_numpy() / 1e9
                per[f'{m}/{met}/{dev}'] = quirks_series(t, g['value'].to_numpy(dtype=float), 10,
                                                        decimals=3)
    rec = aggregate_quirks(per, 10, ', '.join(period_of(m) for m in MONTHS), VNOTES[cls])
    write_quirks('cineca-m100', cls, rec)
print('vertiv quirks done')

WCLASSES = {'weather_temperature': ['temp', 'feels_like', 'dew_point'],
            'weather_other': ['humidity', 'pressure', 'clouds', 'uvi', 'visibility', 'wind_deg', 'wind_speed']}
for cls, metrics in WCLASSES.items():
    per = {}
    for m in MONTHS:
        for met in metrics:
            d = raw(m, met, 'weather_pub')
            t = d['timestamp'].dt.tz_localize(None).astype('datetime64[ns]').astype('int64').to_numpy() / 1e9
            per[f'{m}/{met}'] = quirks_series(t, d['value'].to_numpy(dtype=float), 600, decimals=3)
    rec = aggregate_quirks(per, 600, ', '.join(period_of(m) for m in MONTHS),
                           'OpenWeatherMap "current" values for Casalecchio di Reno, nominal 10 min. Timestamps '
                           'are not aligned to the 10-min grid (seconds jitter). The value only changes when the '
                           'provider refreshes, so runs of identical values are normal. Files are not time-sorted.')
    write_quirks('cineca-m100', cls, rec)
print('weather quirks done')

# --------------------------------------------------------------------------
# Load wide frames
# --------------------------------------------------------------------------
NEED = ['Return_Air_Temperature', 'Actual_Return_Air_Temperature_Set_Point', 'Supply_Air_Temperature',
        'Supply_Air_Temperature_Set_Point', 'Fan_Speed', 'Compressor_Utilization',
        'Free_Cooling_Valve_Open_Position', 'Free_Cooling_Status', 'Free_Cooling_Fluid_Temperature',
        'Ext_Air_Sensor_A_Temperature', 'Ext_Air_Sensor_C_Temperature']
W = {m: {k: wide(m, k) for k in NEED} for m in MONTHS}
WX = {m: raw(m, 'temp', 'weather_pub').sort_values('timestamp').set_index('timestamp')['value'].astype(float)
      for m in MONTHS}

err_hist_rows = []
sup_hist_rows = []
summary = {}
fan_rows = []
trans = {}
for m in MONTHS:
    w = W[m]
    rat, rsp = w['Return_Air_Temperature'], w['Actual_Return_Air_Temperature_Set_Point']
    sat, ssp = w['Supply_Air_Temperature'], w['Supply_Air_Temperature_Set_Point']
    comp, fcv, fan = w['Compressor_Utilization'], w['Free_Cooling_Valve_Open_Position'], w['Fan_Speed']
    err = rat - rsp
    serr = sat - ssp
    active = (comp > 0) | (fcv > 0)
    for d in DEVS:
        e = err[d].dropna()
        se_act = serr[d][active[d]].dropna()
        summary[f'{m}/{d}'] = {
            'return_sp_values_degC': sorted(rsp[d].dropna().unique().tolist()),
            'supply_sp_values_degC': sorted(ssp[d].dropna().unique().tolist()),
            'return_err_pcts_degC': {f'p{q}': float(np.percentile(e, q)) for q in [1, 5, 25, 50, 75, 95, 99]},
            'return_err_mean_degC': float(e.mean()), 'return_err_std_degC': float(e.std()),
            'supply_err_active_pcts_degC': ({f'p{q}': float(np.percentile(se_act, q)) for q in [5, 25, 50, 75, 95]}
                                            if len(se_act) else None),
            'supply_minus_return_median_degC': float((sat[d] - rat[d]).median()),
            'frac_comp_on': float((comp[d] > 0).mean()), 'frac_fc_valve_open': float((fcv[d] > 0).mean()),
            'frac_active': float(active[d].mean()),
            'fan_pcts_pct': {f'p{q}': float(np.nanpercentile(fan[d], q)) for q in [5, 25, 50, 75, 95, 99]},
            'fan_frac_at_60': float((fan[d] == 60).mean()),
            'n': int(e.size)}
        h = hist_table(e, np.arange(-8, 12.01, 0.1), 'err', 'degC')
        for _, r in h.iterrows():
            if r['count']:
                err_hist_rows.append((round(r['err_bin_mid_degC'], 2), f'{m} {d}', r['fraction'], int(r['count'])))
        if len(se_act):
            h = hist_table(se_act, np.arange(-6, 16.01, 0.25), 'err', 'degC')
            for _, r in h.iterrows():
                if r['count']:
                    sup_hist_rows.append((round(r['err_bin_mid_degC'], 3), f'{m} {d}', r['fraction'], int(r['count'])))
        # fan vs return error (binned 0.25 degC)
        df = pd.DataFrame({'err': err[d], 'fan': fan[d], 'comp': comp[d], 'fcv': fcv[d]}).dropna()
        df['bin'] = (np.floor(df['err'] / 0.25) * 0.25 + 0.125).round(3)
        g = df.groupby('bin').agg(n=('fan', 'size'), fan_mean=('fan', 'mean'), comp_mean=('comp', 'mean'),
                                  comp_on=('comp', lambda s: (s > 0).mean()), fcv_mean=('fcv', 'mean'),
                                  fcv_open=('fcv', lambda s: (s > 0).mean()))
        g = g[g['n'] >= 60]
        for b, r in g.iterrows():
            fan_rows.append((b, f'{m} {d}', r['n'], r['fan_mean'], r['comp_mean'], r['comp_on'], r['fcv_mean'], r['fcv_open']))
        # transitions of compressor on/off: return error at switch-on / switch-off
        t = tsec(comp.index)
        on = (comp[d] > 0).to_numpy()
        ok = comp[d].notna().to_numpy()
        idx_on = np.flatnonzero(ok[1:] & ok[:-1] & on[1:] & ~on[:-1]) + 1
        idx_off = np.flatnonzero(ok[1:] & ok[:-1] & ~on[1:] & on[:-1]) + 1
        ev = err[d].to_numpy()
        fo = (fcv[d] > 0).to_numpy()
        fo_on = np.flatnonzero(fo[1:] & ~fo[:-1]) + 1
        fo_off = np.flatnonzero(~fo[1:] & fo[:-1]) + 1
        trans[f'{m}/{d}'] = {
            'comp_on_events': int(idx_on.size), 'comp_off_events': int(idx_off.size),
            'return_err_at_comp_on_median_degC': float(np.nanmedian(ev[idx_on])) if idx_on.size else None,
            'return_err_at_comp_off_median_degC': float(np.nanmedian(ev[idx_off])) if idx_off.size else None,
            'fc_open_events': int(fo_on.size), 'fc_close_events': int(fo_off.size),
            'return_err_at_fc_open_median_degC': float(np.nanmedian(ev[fo_on])) if fo_on.size else None,
            'return_err_at_fc_close_median_degC': float(np.nanmedian(ev[fo_off])) if fo_off.size else None}

ehist = pd.DataFrame(err_hist_rows, columns=['return_air_error_degC', 'series', 'fraction', 'count'])
write_csv(AREA, 'cineca_vertiv_return_air_error_hist.csv', ehist)
charts.append(chart('cineca_vertiv_return_air_error_hist.csv',
                    'CINECA CRAC return-air control error (Return_Air_Temperature - Actual_Return_Air_Temperature_Set_Point)',
                    'return_air_error_degC', ['fraction'], 'hist', '0.1 degC bins, 10 s samples; one series per unit-month',
                    group='series'))
shist = pd.DataFrame(sup_hist_rows, columns=['supply_air_error_degC', 'series', 'fraction', 'count'])
write_csv(AREA, 'cineca_vertiv_supply_air_error_hist.csv', shist)
charts.append(chart('cineca_vertiv_supply_air_error_hist.csv',
                    'CINECA CRAC supply-air error (Supply_Air_Temperature - Supply_Air_Temperature_Set_Point), cooling active only',
                    'supply_air_error_degC', ['fraction'], 'hist',
                    'Samples with Compressor_Utilization > 0 or Free_Cooling_Valve_Open_Position > 0; 0.25 degC bins',
                    group='series'))
fant = pd.DataFrame(fan_rows, columns=['return_air_error_degC', 'series', 'n', 'fan_speed_mean_pct',
                                       'compressor_util_mean_pct', 'compressor_on_fraction', 'fc_valve_mean_pct',
                                       'fc_valve_open_fraction'])
write_csv(AREA, 'cineca_vertiv_output_vs_return_error.csv', fant)
charts.append(chart('cineca_vertiv_output_vs_return_error.csv',
                    'CINECA CRAC fan speed and compressor/free-cooling output vs return-air error',
                    'return_air_error_degC', ['fan_speed_mean_pct', 'compressor_util_mean_pct', 'fc_valve_mean_pct'],
                    'line', '0.25 degC bins of error, bins with >= 60 samples (10 min)', group='series'))

pooled = {}
for m in MONTHS:
    e = (W[m]['Return_Air_Temperature'] - W[m]['Actual_Return_Air_Temperature_Set_Point']).stack().dropna()
    pooled[m] = {f'p{q}': float(np.percentile(e, q)) for q in [1, 5, 25, 50, 75, 95, 99]}
    pooled[m]['std'] = float(e.std())
params.append(P('cineca_return_air_error_pooled', pooled, 'degC', SRC,
                ['Return_Air_Temperature', 'Actual_Return_Air_Temperature_Set_Point'],
                'June 2021; Jan 2022', int(sum(W[m]['Return_Air_Temperature'].notna().sum().sum() for m in MONTHS)),
                'Return_Air_Temperature - Actual_Return_Air_Temperature_Set_Point on 10 s samples, pooled across cdz1..6',
                'The return-air setpoint is NOT tracked tightly: most units sit 1-4 degC below (June, SP 27) or around '
                '(Jan, SP 24-25) the setpoint while cdz4 sits 3-4 degC above. The error distribution is a per-unit '
                'offset (placement in the room) plus slow drift, not a symmetric control band.'))
params.append(P('cineca_crac_control_summary_per_unit', summary, 'mixed (see keys)', SRC,
                ['Return_Air_Temperature', 'Actual_Return_Air_Temperature_Set_Point', 'Supply_Air_Temperature',
                 'Supply_Air_Temperature_Set_Point', 'Compressor_Utilization', 'Free_Cooling_Valve_Open_Position',
                 'Fan_Speed'], 'June 2021; Jan 2022', int(sum(v['n'] for v in summary.values())),
                'Per unit-month percentiles on 10 s samples. active = Compressor_Utilization>0 or FC valve>0.',
                'Supply_Air_Temperature_Set_Point (15 or 18 degC) is never reached by idle units; supply minus return '
                'median is the effective coil delta-T.'))
params.append(P('cineca_switching_thresholds', trans, 'degC (return-air error at the event)', SRC,
                ['Compressor_Utilization', 'Free_Cooling_Valve_Open_Position', 'Return_Air_Temperature'],
                'June 2021; Jan 2022', int(sum(v['comp_on_events'] + v['comp_off_events'] for v in trans.values())),
                'Return-air error (RAT - return SP) at the 10 s sample where the compressor goes 0->>0 (on) and >0->0 '
                '(off), and where the FC valve opens/closes; medians per unit-month.',
                'Effective hysteresis = err_at_on - err_at_off. If the on/off errors are similar the unit is not '
                'switching on its own return sensor (supervisory/teamwork control).'))

# --------------------------------------------------------------------------
# Compressor cycling
# --------------------------------------------------------------------------
cyc = {}
dur_rows = []
lev = {}
for m in MONTHS:
    comp = W[m]['Compressor_Utilization']
    t = tsec(comp.index)
    hours = (t[-1] - t[0]) / 3600
    for d in DEVS:
        x = comp[d].to_numpy()
        ok = np.isfinite(x)
        runs = bool_runs(t[ok], x[ok] > 0, max_gap_s=60)
        full = runs[~runs['censored']]
        on_d = full[full['state']]['dur_s'] / 60
        off_d = full[~full['state']]['dur_s'] / 60
        n_on = int(runs['state'].sum())
        cyc[f'{m}/{d}'] = {
            'on_cycles': n_on, 'cycles_per_hour': n_on / hours,
            'on_min_pcts': {f'p{q}': float(np.percentile(on_d, q)) for q in [5, 25, 50, 75, 95]} if len(on_d) else None,
            'off_min_pcts': {f'p{q}': float(np.percentile(off_d, q)) for q in [5, 25, 50, 75, 95]} if len(off_d) else None,
            'min_on_min': float(on_d.min()) if len(on_d) else None,
            'min_off_min': float(off_d.min()) if len(off_d) else None,
            'frac_on': float((x[ok] > 0).mean())}
        for v in on_d:
            dur_rows.append((m, d, 'on', v))
        for v in off_d:
            dur_rows.append((m, d, 'off', v))
        xo = x[ok & (x > 0)]
        if xo.size:
            vc = pd.Series(np.round(xo)).value_counts(normalize=True)
            lev[f'{m}/{d}'] = {str(int(k)): float(v) for k, v in vc.sort_index().items() if v >= 0.005}
            # level changes while on
            dx = np.diff(x[ok])
            ch = (dx != 0) & (x[ok][1:] > 0) & (x[ok][:-1] > 0)
            lev[f'{m}/{d}']['level_changes_while_on_per_on_hour'] = float(ch.sum() / max(xo.size * 10 / 3600, 1e-9))

dur = pd.DataFrame(dur_rows, columns=['month', 'device', 'state', 'dur_min'])
bins = np.unique(np.concatenate([[0, 0.5, 1, 2, 3, 5, 7.5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 240, 360, 480, 720,
                                  1440, 2880, 10080, 50000]]))
rows = []
for (st), g in dur.groupby('state'):
    for m in MONTHS:
        gg = g[g['month'] == m]
        h, e = np.histogram(gg['dur_min'], bins=bins)
        for lo, hi, c in zip(e[:-1], e[1:], h):
            rows.append((lo, hi, st, m, c, c / max(h.sum(), 1)))
dh = pd.DataFrame(rows, columns=['dur_bin_lo_min', 'dur_bin_hi_min', 'state', 'month', 'count', 'fraction'])
dh['series'] = dh['month'] + ' ' + dh['state']
write_csv(AREA, 'cineca_vertiv_compressor_onoff_duration_hist.csv', dh)
charts.append(chart('cineca_vertiv_compressor_onoff_duration_hist.csv',
                    'CINECA CRAC compressor on/off run durations (all 6 units pooled)', 'dur_bin_lo_min',
                    ['fraction'], 'hist', 'Uncensored runs only; on = Compressor_Utilization > 0; log-spaced bins in minutes',
                    group='series'))
params.append(P('cineca_compressor_cycling', cyc, 'cycles/h, minutes', SRC, ['Compressor_Utilization'],
                'June 2021; Jan 2022', int(len(dur)),
                'on = Compressor_Utilization > 0 at 10 s; runs split at data gaps > 60 s; runs touching an edge or gap '
                'are censored and excluded from duration stats but counted in cycles.',
                'Minimum on/off times are the shortest uncensored runs (10 s resolution); they show the controller has '
                'no hard minimum run time below ~1 min for some units.'))
params.append(P('cineca_compressor_capacity_levels', lev, 'fraction of on-time at each % level', SRC,
                ['Compressor_Utilization'], 'June 2021; Jan 2022', None,
                'Value counts of round(Compressor_Utilization) while > 0, levels >= 0.5 % of on-time shown; '
                'level_changes_while_on_per_on_hour counts 10 s changes between non-zero levels.',
                'cdz1/5/6: 25 % capacity steps; cdz2-4: modulating 12..100 %.'))

# --------------------------------------------------------------------------
# Fan speed dynamics
# --------------------------------------------------------------------------
fanp = {}
for m in MONTHS:
    fan = W[m]['Fan_Speed']
    err = W[m]['Return_Air_Temperature'] - W[m]['Actual_Return_Air_Temperature_Set_Point']
    comp = W[m]['Compressor_Utilization']
    for d in DEVS:
        x = fan[d].dropna()
        dx = x.diff().dropna()
        nz = dx[dx != 0].abs()
        hours = len(x) * 10 / 3600
        r1 = x.resample('1min').mean()
        r1c = r1 - r1.mean()
        acf = [1.0]
        for L in range(1, 241):
            acf.append(float(r1c.autocorr(L)))
        acf = np.array(acf)
        below = np.flatnonzero(acf < 1 / np.e)
        df = pd.DataFrame({'fan': fan[d], 'err': err[d], 'comp': comp[d]}).dropna()
        hi = df[df['fan'] > 60]
        slope = None
        if len(hi) > 100 and hi['err'].std() > 0:
            slope = float(np.polyfit(hi['err'], hi['fan'], 1)[0])
        fanp[f'{m}/{d}'] = {
            'changes_per_hour': float((dx != 0).sum() / hours),
            'abs_step_pcts_pct': {f'p{q}': float(np.percentile(nz, q)) for q in [50, 90, 99]} if len(nz) else None,
            'acf_1e_time_min': float(below[0]) if below.size else '>240',
            'corr_fan_vs_return_err': float(df['fan'].corr(df['err'])),
            'corr_fan_vs_comp': float(df['fan'].corr(df['comp'])),
            'slope_fan_per_degC_err_when_fan_gt_60': slope,
            'frac_at_60': float((x == 60).mean()), 'frac_at_100': float((x == 100).mean())}
params.append(P('cineca_fan_speed_dynamics', fanp, 'mixed (pct, min, 1/h)', SRC,
                ['Fan_Speed', 'Return_Air_Temperature', 'Compressor_Utilization'], 'June 2021; Jan 2022', None,
                'changes_per_hour: 10 s samples where Fan_Speed changes; abs_step: size of non-zero changes; '
                'acf_1e_time: lag (min) where the autocorrelation of 1-min means drops below 1/e; slope: OLS of fan '
                'on return error using samples with fan > 60 %.',
                'Fan speed sits at the 60 % floor most of the time and rises in steps of a few % when the unit cools.'))

# --------------------------------------------------------------------------
# Staging / rotation
# --------------------------------------------------------------------------
stage = {}
stage_rows = []
for m in MONTHS:
    comp = W[m]['Compressor_Utilization']
    fcv = W[m]['Free_Cooling_Valve_Open_Position']
    ok = comp.notna().all(axis=1) & fcv.notna().all(axis=1)
    c_on = (comp[ok] > 0)
    a_on = (comp[ok] > 0) | (fcv[ok] > 0)
    for lab, s in [('compressor_on', c_on), ('cooling_active', a_on)]:
        vc = s.sum(axis=1).value_counts(normalize=True).sort_index()
        stage[f'{m}/{lab}_units_distribution'] = {str(int(k)): float(v) for k, v in vc.items()}
        for k, v in vc.items():
            stage_rows.append((int(k), f'{m} {lab}', float(v)))
    # rotation: changes of the set of compressor-on units; lead unit per day
    key = c_on.astype(int).astype(str).agg(''.join, axis=1)
    chg = (key != key.shift()).sum() - 1
    lt = c_on.index.tz_convert(TZ)
    daily = c_on.groupby(lt.date).mean()
    lead = daily.idxmax(axis=1)
    stage[f'{m}/compressor_set_changes_per_day'] = float(chg / (len(key) * 10 / 86400))
    stage[f'{m}/daily_lead_unit'] = {str(k): v for k, v in lead.items()}
    stage[f'{m}/share_of_compressor_on_time'] = {d: float(c_on[d].mean()) for d in DEVS}
    stage[f'{m}/units_with_comp_on_every_day'] = [d for d in DEVS if (daily[d] > 0).all()]
stg = pd.DataFrame(stage_rows, columns=['units_on', 'series', 'fraction'])
write_csv(AREA, 'cineca_vertiv_staging_units_on.csv', stg)
charts.append(chart('cineca_vertiv_staging_units_on.csv', 'CINECA: number of CRACs (of 6) running at once',
                    'units_on', ['fraction'], 'hist',
                    'compressor_on: Compressor_Utilization > 0; cooling_active: compressor on or FC valve open; 10 s samples',
                    group='series'))
params.append(P('cineca_crac_staging', stage, 'fraction of time / units', SRC,
                ['Compressor_Utilization', 'Free_Cooling_Valve_Open_Position'], 'June 2021; Jan 2022', None,
                'Count of units with output > 0 at each 10 s timestamp (only timestamps where all 6 report). '
                'Lead unit = unit with the largest compressor-on fraction per local (Europe/Rome) day.',
                'No sign of a timed lead/lag rotation in these months: the same units carry the compressor load every '
                'day (see daily_lead_unit), so rotation, if any, is slower than a month.'))

# --------------------------------------------------------------------------
# Free cooling vs outdoor temperature
# --------------------------------------------------------------------------
fc_rows = []
fcp = {}
for m in MONTHS:
    wx = WX[m].resample('10min').mean()
    fcv = W[m]['Free_Cooling_Valve_Open_Position'].resample('10min').mean()
    fco = (W[m]['Free_Cooling_Valve_Open_Position'] > 0).astype(float).where(W[m]['Free_Cooling_Valve_Open_Position'].notna()).resample('10min').mean()
    comp = W[m]['Compressor_Utilization'].resample('10min').mean()
    flu = W[m]['Free_Cooling_Fluid_Temperature'].resample('10min').mean()
    df = pd.DataFrame({'T_out': wx,
                       'fcv_mean_cdz1_4': fcv[DEVS[:4]].mean(axis=1),
                       'fc_open_frac_cdz1_4': fco[DEVS[:4]].mean(axis=1),
                       'comp_mean_all': comp.mean(axis=1),
                       'comp_sum_all': comp.sum(axis=1, min_count=6),
                       'fluid_mean_cdz1_4': flu[DEVS[:4]].mean(axis=1)}).dropna()
    fcp[m] = {'T_out_pcts_degC': {f'p{q}': float(np.percentile(df['T_out'], q)) for q in [5, 50, 95]},
              'fc_valve_mean_pct_cdz1_4': float(df['fcv_mean_cdz1_4'].mean()),
              'fc_open_frac_cdz1_4': float(df['fc_open_frac_cdz1_4'].mean()),
              'compressor_util_mean_pct_all': float(df['comp_mean_all'].mean()),
              'corr_fcv_vs_Tout': float(df['fcv_mean_cdz1_4'].corr(df['T_out'])),
              'corr_comp_vs_Tout': float(df['comp_mean_all'].corr(df['T_out'])),
              'per_unit_fc_open_frac': {d: float((W[m]['Free_Cooling_Valve_Open_Position'][d] > 0).mean()) for d in DEVS},
              'n_10min': int(len(df))}
    df['bin'] = np.floor(df['T_out'] / 2) * 2 + 1
    g = df.groupby('bin').agg(n=('T_out', 'size'), fcv=('fcv_mean_cdz1_4', 'mean'), fco=('fc_open_frac_cdz1_4', 'mean'),
                              comp=('comp_mean_all', 'mean'), flu=('fluid_mean_cdz1_4', 'mean'))
    for b, r in g[g['n'] >= 6].iterrows():
        fc_rows.append((b, m, r['n'], r['fcv'], r['fco'], r['comp'], r['flu']))
fct = pd.DataFrame(fc_rows, columns=['outdoor_temp_degC', 'month', 'n_10min', 'fc_valve_mean_pct',
                                     'fc_open_fraction', 'compressor_util_mean_pct', 'fc_fluid_temp_degC'])
write_csv(AREA, 'cineca_vertiv_freecooling_vs_outdoor.csv', fct)
charts.append(chart('cineca_vertiv_freecooling_vs_outdoor.csv',
                    'CINECA free-cooling valve and compressor use vs outdoor temperature (weather_pub temp)',
                    'outdoor_temp_degC', ['fc_valve_mean_pct', 'compressor_util_mean_pct'], 'line',
                    '10-min means, 2 degC bins (>= 1 h of data); FC valve averaged over cdz1-4 (cdz5-6 have none)',
                    group='month'))
params.append(P('cineca_free_cooling_by_season', fcp, 'pct / fraction', SRC,
                ['Free_Cooling_Valve_Open_Position', 'Compressor_Utilization', 'temp (weather_pub)'],
                'June 2021 (summer); Jan 2022 (winter)', int(sum(v['n_10min'] for v in fcp.values())),
                '10-min means of vertiv points joined to weather_pub temp; FC stats over cdz1-4.',
                'Only two months are available, so "season" = June vs January. In January cdz4 runs on free cooling '
                '100 % of the time and compressor use collapses.'))

# --------------------------------------------------------------------------
# Load -> cooling lags (logics Tot_ict, Tot_cdz, Tot_chiller)
# --------------------------------------------------------------------------
lagp = {}
xc_rows = []
for m in MONTHS:
    L = {}
    for k in ['Tot_ict', 'Tot_cdz', 'Tot_chiller']:
        s = raw(m, k, 'logics_pub').sort_values('timestamp').set_index('timestamp')['value'].astype(float)
        s = s[s > 0]  # zeros are dropouts (Jan 2022)
        L[k] = s.resample('1min').mean().interpolate(limit=3)
    rat = W[m]['Return_Air_Temperature'].mean(axis=1).resample('1min').mean()
    compsum = W[m]['Compressor_Utilization'].sum(axis=1, min_count=6).resample('1min').mean()
    df = pd.DataFrame({'ict': L['Tot_ict'], 'cdz': L['Tot_cdz'], 'chil': L['Tot_chiller'], 'rat': rat,
                       'comp': compsum})
    hp = df - df.rolling(180, center=True, min_periods=60).mean()  # 3 h high-pass
    for tgt in ['cdz', 'rat', 'comp', 'chil']:
        bl, br, lags, rs = xcorr_lag(hp['ict'].to_numpy(), hp[tgt].to_numpy(), 120, 60)
        bl0, br0, _, rs0 = xcorr_lag(df['ict'].to_numpy(), df[tgt].to_numpy(), 120, 60)
        lagp[f'{m}/Tot_ict->{tgt}'] = {'best_lag_min_highpass': bl, 'r_highpass': br,
                                       'r_at_lag0_highpass': float(rs[120]),
                                       'best_lag_min_raw': bl0, 'r_raw': br0}
        for l_, r_, r0_ in zip(lags, rs, rs0):
            xc_rows.append((int(l_), f'{m} Tot_ict->{tgt}', r_, r0_))
    # hourly regression Tot_cdz ~ Tot_ict + T_out
    h = df.resample('1h').mean()
    h['T_out'] = WX[m].resample('1h').mean()
    h = h.dropna(subset=['ict', 'cdz', 'T_out'])
    A = np.vstack([np.ones(len(h)), h['ict'], h['T_out']]).T
    coef, *_ = np.linalg.lstsq(A, h['cdz'].to_numpy(), rcond=None)
    pred = A @ coef
    r2 = 1 - ((h['cdz'] - pred) ** 2).sum() / ((h['cdz'] - h['cdz'].mean()) ** 2).sum()
    A2 = A
    coef2, *_ = np.linalg.lstsq(A2, h['chil'].fillna(h['chil'].mean()).to_numpy(), rcond=None)
    lagp[f'{m}/hourly_regression_Tot_cdz_kW'] = {'intercept': float(coef[0]), 'per_kW_ict': float(coef[1]),
                                                 'per_degC_outdoor': float(coef[2]), 'r2': float(r2), 'n_hours': int(len(h))}
    lagp[f'{m}/hourly_regression_Tot_chiller_kW'] = {'intercept': float(coef2[0]), 'per_kW_ict': float(coef2[1]),
                                                     'per_degC_outdoor': float(coef2[2])}
    lagp[f'{m}/means_kW'] = {'Tot_ict': float(df['ict'].mean()), 'Tot_cdz': float(df['cdz'].mean()),
                             'Tot_chiller': float(df['chil'].mean())}
xc = pd.DataFrame(xc_rows, columns=['lag_min', 'series', 'r_highpass', 'r_raw'])
write_csv(AREA, 'cineca_load_cooling_xcorr.csv', xc)
charts.append(chart('cineca_load_cooling_xcorr.csv',
                    'CINECA cross-correlation of IT power (Tot_ict) with CRAC power, mean return air, compressor sum, chiller power',
                    'lag_min', ['r_highpass'], 'line',
                    '1-min means, 3 h rolling-mean removed; positive lag = target lags Tot_ict', group='series'))
params.append(P('cineca_load_to_cooling_lag', lagp, 'min / r / kW per unit', SRC,
                ['Tot_ict', 'Tot_cdz', 'Tot_chiller', 'Return_Air_Temperature', 'Compressor_Utilization', 'temp'],
                'June 2021; Jan 2022', None,
                'Cross-correlation over lags -120..+120 min of 1-min means; "highpass" removes a centred 3 h rolling '
                'mean from both series first. Regression: OLS on hourly means.',
                'Logics totals are sampled about once per 61-63 s. Zero values in Jan 2022 (meter dropouts) removed.'))

# --------------------------------------------------------------------------
# Operator setpoint change 2022-01-27 ~15:47 UTC (cdz1-4 25->24, cdz5-6 24->27): real step response
# --------------------------------------------------------------------------
from common import fopdt_fit
T0 = pd.Timestamp('2022-01-27 15:47:00', tz='UTC')
w = W['22-01']
seg = {k: w[k].loc[T0 - pd.Timedelta(hours=2): T0 + pd.Timedelta(hours=12)].resample('1min').mean()
       for k in ['Return_Air_Temperature', 'Actual_Return_Air_Temperature_Set_Point', 'Supply_Air_Temperature',
                 'Compressor_Utilization', 'Free_Cooling_Valve_Open_Position', 'Fan_Speed']}
rel = ((seg['Return_Air_Temperature'].index - T0).total_seconds() / 60).round().astype(int)
sp_rows = []
sp_fit = {}
for d in DEVS:
    for i_, tm in enumerate(rel):
        sp_rows.append((int(tm), d) + tuple(float(seg[k][d].iloc[i_]) for k in seg))
    y = seg['Return_Air_Temperature'][d]
    pre = y[rel < 0].mean()
    fin = y[(rel >= 600) & (rel <= 720)].mean()
    f = fopdt_fit(rel[(rel >= -60) & (rel <= 720)].to_numpy(float), y[(rel >= -60) & (rel <= 720)].to_numpy())
    spo = seg['Actual_Return_Air_Temperature_Set_Point'][d]
    sp_fit[d] = {'sp_before_degC': float(spo[rel < 0].median()), 'sp_after_degC': float(spo[rel > 5].median()),
                 'rat_before_degC': float(pre), 'rat_10_12h_degC': float(fin), 'rat_change_degC': float(fin - pre),
                 'fopdt': f,
                 'compressor_mean_pct_before_after': [float(seg['Compressor_Utilization'][d][rel < 0].mean()),
                                                      float(seg['Compressor_Utilization'][d][rel >= 60].mean())],
                 'fc_valve_mean_pct_before_after': [float(seg['Free_Cooling_Valve_Open_Position'][d][rel < 0].mean()),
                                                    float(seg['Free_Cooling_Valve_Open_Position'][d][rel >= 60].mean())]}
spd = pd.DataFrame(sp_rows, columns=['t_from_change_min', 'device', 'return_air_temp_degC', 'return_air_sp_degC',
                                     'supply_air_temp_degC', 'compressor_util_pct', 'fc_valve_pct', 'fan_speed_pct'])
write_csv(AREA, 'cineca_vertiv_setpoint_change_20220127.csv', spd)
charts.append(chart('cineca_vertiv_setpoint_change_20220127.csv',
                    'CINECA CRACs: response to the operator return-air setpoint change of 2022-01-27 15:47 UTC',
                    't_from_change_min', ['return_air_temp_degC', 'return_air_sp_degC'], 'line',
                    'cdz1-4: 25 -> 24 degC, cdz5-6: 24 -> 27 degC; 1-min means', group='device'))
params.append(P('cineca_setpoint_change_response_20220127', sp_fit, 'degC / min / %', SRC,
                ['Return_Air_Temperature', 'Actual_Return_Air_Temperature_Set_Point', 'Compressor_Utilization',
                 'Free_Cooling_Valve_Open_Position'], '2022-01-27 13:47..2022-01-28 03:47 UTC', len(DEVS),
                'FOPDT fit (grid search) of 1-min Return_Air_Temperature on -60..+720 min around the change; '
                'before = 2 h before, after = 10-12 h after.',
                'One operator event only; the room is shared, so each unit sees the others\' changes too.'))

# --------------------------------------------------------------------------
# Natural anomalies (setpoint changes, collector gaps, status dropouts, jumps)
# --------------------------------------------------------------------------
an = []
for m in MONTHS:
    for met in ['Actual_Return_Air_Temperature_Set_Point', 'Supply_Air_Temperature_Set_Point', 'Humidity_Set_Point']:
        w = W[m].get(met)
        if w is None:
            w = wide(m, met)
        for d in DEVS:
            s = w[d].dropna()
            ch = s.ne(s.shift()) & s.shift().notna()
            for ts in s.index[ch]:
                prev = s.shift()[ts]
                an.append(('cineca-m100 vertiv_pub', met, d, str(ts), None, 'setpoint change',
                           f'{prev:g} -> {s[ts]:g}'))
    # collector gaps: no vertiv sample for any device for > 10 min
    idx = W[m]['Return_Air_Temperature'].index
    t = tsec(idx)
    dt = np.diff(t)
    for k in np.flatnonzero(dt > 600):
        an.append(('cineca-m100 vertiv_pub', 'all points', 'cdz1..cdz6', str(idx[k]), str(idx[k + 1]), 'data gap',
                   f'{dt[k] / 60:.0f} min without samples'))
    # Free_Cooling_Status missing for > 1 h while other points report
    fs = W[m]['Free_Cooling_Status']
    for d in DEVS[:4]:
        nan = fs[d].isna()
        if nan.all():
            continue
        runs = bool_runs(t, nan.to_numpy(), max_gap_s=600)
        for _, r in runs[runs['state'] & (runs['dur_s'] >= 3600)].iterrows():
            an.append(('cineca-m100 vertiv_pub', 'Free_Cooling_Status', d, str(pd.Timestamp(r['start_s'], unit='s', tz='UTC')),
                       str(pd.Timestamp(r['end_s'], unit='s', tz='UTC')), 'point dropout (NaN)',
                       f'{r["dur_s"] / 3600:.1f} h of NaN while other points report'))
    # sudden return-air jumps: 1-min mean changes by >= 1.5 degC
    r1 = W[m]['Return_Air_Temperature'].resample('1min').mean()
    jump = r1.diff().abs()
    for d in DEVS:
        js = jump[d][jump[d] >= 1.5]
        last = None
        for ts, v in js.items():
            if last is not None and ts - last < pd.Timedelta(minutes=30):
                continue
            an.append(('cineca-m100 vertiv_pub', 'Return_Air_Temperature', d, str(ts), None, 'sudden change',
                       f'1-min mean changed by {r1[d].diff()[ts]:+.1f} degC'))
            last = ts
    # logics totals: zero readings (meter dropouts)
    for k in ['Tot_ict', 'Tot_cdz', 'Tot']:
        s = raw(m, k, 'logics_pub').sort_values('timestamp').set_index('timestamp')['value']
        z = (s <= 0)
        if z.any():
            tt = tsec(s.index)
            runs = bool_runs(tt, z.to_numpy(), max_gap_s=600)
            for _, r in runs[runs['state']].iterrows():
                an.append(('cineca-m100 logics_pub', k, 'generals/pue', str(pd.Timestamp(r['start_s'], unit='s', tz='UTC')),
                           str(pd.Timestamp(r['end_s'], unit='s', tz='UTC')), 'zero reading (dropout)',
                           f'{r["dur_s"] / 60:.0f} min at 0'))
    wx = WX[m]
    tt = tsec(wx.index)
    dt = np.diff(tt)
    for k in np.flatnonzero(dt > 3600):
        an.append(('cineca-m100 weather_pub', 'temp', 'site', str(wx.index[k]), str(wx.index[k + 1]), 'data gap',
                   f'{dt[k] / 60:.0f} min without samples'))
A = pd.DataFrame(an, columns=['source', 'point', 'equip', 'start', 'end', 'type', 'detail'])
A['tz'] = 'UTC'
write_csv('faults', 'dc_anomalies_cineca_vertiv.csv', A)

write_params(AREA, 'cineca_vertiv.json', params)
register_charts(AREA, charts)
print('done', len(A), 'anomalies')
