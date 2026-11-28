"""Kasetsart University DC (Bangkok): 3-phase meters on 2 CRACs and 2 rack load centres.
Phase balance, PF vs load, THD, neutral current vs imbalance, energy registers, and quirks
per dev_name.

Input (read-only): acquired/kasetsart/power_test.csv.gz. Timestamps DD/MM/YYYY HH:MM:SS,
Asia/Bangkok local (UTC+7, no DST), kept naive.
Run: python3 -I kasetsart_analysis.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common import (ACQ, Params, QuirkAcc, binned_curve, chart, register_charts,  # noqa: E402
                    rolling_median5, save_csv, save_quirks, to_seconds)

F = os.path.join(ACQ, 'kasetsart', 'power_test.csv.gz')
SRC = 'Kasetsart University DC power_test.csv.gz (Energy Informatics 2024)'
P = Params('kasetsart_meters.json')
charts = []
COUNTERS = ['Consumed_active_energy_kW', 'Consumed_active_energy_W', 'Consumed_apparent_energy_kVAh',
            'Consumed_apparent_energy_VAh', 'Consumed_inductive_reactive_energy_kvarhL',
            'Consumed_inductive_reactive_energy_varhL', 'Consumed_capacitive_reactive_energy_kvarhC',
            'Consumed_capacitive_reactive_energy_varhC', 'Consumed_CO2_emissions']
VLN = ['L1_Phase_voltage', 'L2_Phase_voltage', 'L3_Phase_voltage']
VLL = ['L1L2_Voltage', 'L2L3_Voltage', 'L3L1_Voltage']
IPH = ['L1_Current', 'L2_Current', 'L3_Current']
PFC = ['Threephase_Power_Factor', 'L1_Power_Factor', 'L2_Power_Factor', 'L3Power_Factor', 'Threephase_Cos']
THDV = ['L1_voltage__THD', 'L2_voltage__THD', 'L3_voltage__THD']
THDI = ['L1_current__THD', 'L2_current__THD', 'L3_current__THD']


def phys_bad(c, x):
    if c in VLN:
        return (x < 180) | (x > 260)
    if c in VLL:
        return (x < 320) | (x > 450)
    if c in PFC:
        return np.abs(x) > 1
    if c.startswith('Cos_L'):
        return np.abs(x) > 100
    if c == 'L1_Frequency':
        return (x < 45) | (x > 55)
    if c in IPH or c == 'Neutral_Current_N':
        return (x < 0) | (x > 200)
    if c.endswith('THD'):
        return (x < 0) | (x > 100)
    if c == 'Consumed_active_energy_W':
        return (x < 0) | (x >= 1000)
    if 'Power' in c or 'power' in c or 'Powe' in c:
        return x < -0.5
    return None


def clean_mask(g):
    ok = np.ones(len(g), dtype=bool)
    for c in VLN:
        ok &= g[c].between(180, 260).to_numpy()
    for c in VLL:
        ok &= g[c].between(320, 450).to_numpy()
    for c in ['Threephase_Power_Factor', 'L1_Power_Factor', 'L2_Power_Factor', 'L3Power_Factor']:
        ok &= (g[c].abs() <= 1).to_numpy()
    ok &= g['L1_Frequency'].between(45, 55).to_numpy()
    for c in IPH + ['Neutral_Current_N']:
        ok &= g[c].between(0, 200).to_numpy()
    for c in THDV + THDI:
        ok &= g[c].between(0, 100).to_numpy()
    ok &= g['Consumed_active_energy_W'].between(0, 999).to_numpy()
    ok &= (g['Active_Threephase_Power'] >= 0).to_numpy()
    return ok


def main():
    k = pd.read_csv(F)
    k['t'] = pd.to_datetime(k['Timestamp'], format='%d/%m/%Y %H:%M:%S')
    num = [c for c in k.columns if c not in ('Timestamp', 'dev_name', 't')]
    period = f"{k.t.min()} to {k.t.max()} Asia/Bangkok local"
    summary, pf_rows, in_rows, imb_rows = {}, [], [], []
    for dn, g in k.groupby('dev_name'):
        g = g.sort_values('t').reset_index(drop=True)
        dt = g.t.diff().dt.total_seconds().dropna()
        nominal = float(np.median(dt))
        q = QuirkAcc(nominal, counters=COUNTERS)
        q.add_times(to_seconds(g['t']))
        for c in num:
            x = g[c].to_numpy(dtype=float)
            pb = phys_bad(c, x)
            q.add_values(c, x, phys_bad=pb)
        ok = clean_mask(g)
        zero_rows = (g[VLN].sum(axis=1) == 0).to_numpy()
        bad_cols = {c: int(np.asarray(phys_bad(c, g[c].to_numpy(dtype=float))).sum())
                    for c in num if phys_bad(c, g[c].to_numpy(dtype=float)) is not None}
        gk = g[ok]
        noise_clean = {}
        for cname in ['Active_Threephase_Power', 'L1_Current', 'L2_Current', 'L3_Current', 'Neutral_Current_N',
                      'L1_Phase_voltage', 'Threephase_Power_Factor', 'L1_Frequency', 'L1_current__THD']:
            xx = gk[cname].to_numpy(dtype=float)
            rr = xx - rolling_median5(xx)
            md = np.nanmedian(np.abs(xx))
            noise_clean[cname] = float(np.nanstd(rr) / md) if md > 0 else None
        E = g['Consumed_active_energy_kW'] + g['Consumed_active_energy_W'] / 1000
        Ec = E[ok]
        dE = Ec.diff()
        resets = dE[dE < -1]
        # energy vs integrated power over clean consecutive rows without gaps > 3 nominal
        gc = g[ok]
        dth = gc.t.diff().dt.total_seconds()
        okint = (dth > 0) & (dth <= 3 * nominal) & (dE > -1) & (dE < 5)
        integ = float((gc['Active_Threephase_Power'].shift() * dth / 3600)[okint].sum())
        dEsum = float(dE[okint].sum())
        save_quirks('kasetsart', dn, q.result(
            period,
            f'One meter ({dn}) inside a long CSV holding 4 meters that are read in the same poll (timestamps equal '
            'or 1 s apart). Per meter dt is 30-31 s (~1/3 of steps) or 45-46 s (~2/3), sometimes 76-77 s; the '
            f'~15 s quoted in the catalog is not what the file shows (nominal set to the median, {nominal:.0f} s). '
            'Corrupted rows: register-shifted values (e.g. PF = 8.0, L3 voltage 1.96e7, '
            f'Cos_Lx 11040) and all-zero rows; noise_rel_std is over raw rows (inflated by them), see '
            f'noise_rel_std_clean_rows. Clean rows (all voltages, PFs, currents, THD, frequency and the Wh '
            f'sub-register plausible): {ok.mean():.4f} of rows; all-zero-voltage rows: {zero_rows.mean():.4f}. '
            'Energy is split into an integer kWh register (Consumed_active_energy_kW) and a 0-999 Wh sub-register '
            '(Consumed_active_energy_W): the Wh register "resets" every kWh by design; combined E = kWh + Wh/1000. '
            'Units differ between per-phase and three-phase columns: Lx_Apparent/Inductive/Capacitive_Power in VA/var, '
            'three-phase ones in kVA/kvar; Lx_Active_Power in kW; Cos_Lx in % (x100), PF columns as fractions; PF '
            'and Cos are negative on the ULC meters (CT orientation or capacitive load).',
            phys_desc='per column plausibility limits (V_LN 180-260, V_LL 320-450, |PF| <= 1, |Cos| <= 100, f 45-55 Hz, '
                      'I 0-200 A, THD 0-100, Wh sub-register 0-999, powers >= -0.5)',
            extra={'clean_row_fraction': float(ok.mean()), 'zero_voltage_row_fraction': float(zero_rows.mean()),
                   'noise_rel_std_clean_rows': noise_clean,
                   'combined_energy_kWh_decreases_gt_1kWh': int(len(resets)),
                   'combined_energy_decrease_sizes_kWh': resets.round(3).tolist()[:20]}))
        c = g[ok]
        I = c[IPH]
        Iavg = I.mean(axis=1)
        imb = 100 * I.sub(Iavg, axis=0).abs().max(axis=1) / Iavg
        Vn = c[VLN]
        vimb = 100 * Vn.sub(Vn.mean(axis=1), axis=0).abs().max(axis=1) / Vn.mean(axis=1)
        a, b, d_ = I.iloc[:, 0], I.iloc[:, 1], I.iloc[:, 2]
        in_th = np.sqrt(np.maximum(a ** 2 + b ** 2 + d_ ** 2 - a * b - b * d_ - d_ * a, 0))
        IN = c['Neutral_Current_N']
        pabs = c['Threephase_Power_Factor'].abs()
        Pk = c['Active_Threephase_Power']
        on = Pk > 1.0
        summary[dn] = {
            'kind': 'CRAC' if 'CRAC' in dn else 'rack_load_centre',
            'nominal_interval_s': nominal, 'clean_row_fraction': float(ok.mean()),
            'P_kW': {'mean': Pk.mean(), 'p5': Pk.quantile(.05), 'p50': Pk.median(), 'p95': Pk.quantile(.95),
                     'frac_below_1kW': float((Pk <= 1).mean())},
            'current_imbalance_pct': {'p50': imb[on].median(), 'p95': imb[on].quantile(.95), 'mean': imb[on].mean()},
            'phase_current_share': (I[on].div(I[on].sum(axis=1), axis=0).mean()).to_dict(),
            'phase_current_mean_A': I[on].mean().to_dict(),
            'voltage_unbalance_pct': {'p50': vimb.median(), 'p95': vimb.quantile(.95)},
            'V_LN_mean': Vn.mean().to_dict(), 'V_LN_spread_V_p50': float((Vn.max(axis=1) - Vn.min(axis=1)).median()),
            'abs_PF_3ph': {'p5': pabs[on].quantile(.05), 'p50': pabs[on].median(), 'p95': pabs[on].quantile(.95)},
            'PF_sign_negative_frac': float((c['Threephase_Power_Factor'] < 0).mean()),
            'THD_voltage_as_stored': {'p5': float(np.nanpercentile(c[THDV].to_numpy(), 5)),
                                      'p50': float(np.nanmedian(c[THDV].to_numpy())),
                                      'p95': float(np.nanpercentile(c[THDV].to_numpy(), 95))},
            'THD_current_as_stored': {ph: {'p5': c[ph][on].quantile(.05), 'p50': c[ph][on].median(),
                                           'p95': c[ph][on].quantile(.95)} for ph in THDI},
            'neutral_A': {'p50': IN[on].median(), 'p95': IN[on].quantile(.95)},
            'neutral_over_fundamental_vector_sum_p50': float((IN[on] / in_th[on]).replace(np.inf, np.nan).median()),
            'neutral_minus_vector_sum_A_p50': float((IN[on] - in_th[on]).median()),
            'corr_neutral_vs_vector_sum': float(IN[on].corr(in_th[on])),
            'sum_phase_P_minus_3ph_kW': {'mean': float((c.L1_Active_Power + c.L2_Active_Power + c.L3_Active_Power - Pk).mean()),
                                         'abs_p50': float((c.L1_Active_Power + c.L2_Active_Power + c.L3_Active_Power - Pk).abs().median())},
            'energy_dE_kWh_clean_intervals': dEsum, 'energy_integral_P_kWh': integ,
            'energy_drift_pct': 100 * (dEsum - integ) / integ if integ > 0 else None,
            'combined_energy_decreases_gt_1kWh': int(len(resets)),
            'frequency_Hz': {'p1': c.L1_Frequency.quantile(.01), 'p50': c.L1_Frequency.median(),
                             'p99': c.L1_Frequency.quantile(.99)},
            'bad_value_counts_by_column': {kk: v for kk, v in bad_cols.items() if v}}
        edges = np.arange(0, 50.1, 1.0) if 'CRAC' in dn else np.arange(0, 20.1, 0.5)
        cc = binned_curve(Pk, pabs, edges, min_n=30)
        cc.insert(0, 'dev_name', dn)
        pf_rows.append(cc)
        ci = binned_curve(in_th[on], IN[on], np.arange(0, 20.1, 0.5), min_n=30)
        ci.insert(0, 'dev_name', dn)
        in_rows.append(ci)
        cm = binned_curve(Pk, imb, edges, min_n=30)
        cm.insert(0, 'dev_name', dn)
        imb_rows.append(cm)
        print('done', dn, flush=True)
    pf = pd.concat(pf_rows).rename(columns={'x_lo': 'kW_lo', 'x_hi': 'kW_hi', 'x_mid': 'kW_median', 'mean': 'abs_PF_mean',
                                           'std': 'abs_PF_std', 'p10': 'abs_PF_p10', 'p50': 'abs_PF_p50',
                                           'p90': 'abs_PF_p90'})
    save_csv(pf, 'kasetsart_pf_vs_kw.csv')
    charts.append(chart('kasetsart_pf_vs_kw.csv', 'Kasetsart |three-phase PF| vs active power', 'kW_median',
                        ['abs_PF_p10', 'abs_PF_p50', 'abs_PF_p90'], 'line',
                        'clean rows only; 1 kW bins (CRAC) / 0.5 kW bins (load centres); |PF| because the ULC meters '
                        'report negative PF', group='dev_name'))
    ci = pd.concat(in_rows).rename(columns={'x_lo': 'IN_vector_A_lo', 'x_hi': 'IN_vector_A_hi',
                                           'x_mid': 'IN_vector_A_median', 'mean': 'IN_measured_A_mean',
                                           'std': 'IN_measured_A_std', 'p10': 'IN_measured_A_p10',
                                           'p50': 'IN_measured_A_p50', 'p90': 'IN_measured_A_p90'})
    save_csv(ci, 'kasetsart_neutral_vs_imbalance.csv')
    charts.append(chart('kasetsart_neutral_vs_imbalance.csv', 'Kasetsart measured neutral current vs fundamental vector sum',
                        'IN_vector_A_median', ['IN_measured_A_p10', 'IN_measured_A_p50', 'IN_measured_A_p90'], 'line',
                        'vector sum = sqrt(I1^2+I2^2+I3^2-I1I2-I2I3-I3I1) (120 deg apart, equal phase angles); excess '
                        'over the identity line = harmonics / unequal PF; clean rows with P > 1 kW', group='dev_name'))
    cm = pd.concat(imb_rows).rename(columns={'x_lo': 'kW_lo', 'x_hi': 'kW_hi', 'x_mid': 'kW_median',
                                            'mean': 'imbalance_pct_mean', 'std': 'imbalance_pct_std',
                                            'p10': 'imbalance_pct_p10', 'p50': 'imbalance_pct_p50',
                                            'p90': 'imbalance_pct_p90'})
    save_csv(cm, 'kasetsart_imbalance_vs_kw.csv')
    charts.append(chart('kasetsart_imbalance_vs_kw.csv', 'Kasetsart phase-current imbalance vs active power', 'kW_median',
                        ['imbalance_pct_p10', 'imbalance_pct_p50', 'imbalance_pct_p90'], 'line',
                        'imbalance = 100*max|I_k - I_avg|/I_avg, clean rows', group='dev_name'))
    P.add('meter_summary_by_device', summary, 'see keys (kW, %, A, V, Hz, kWh)', SRC,
          'Active_Threephase_Power, L1-L3_Current, Neutral_Current_N, Lx_Phase_voltage, Threephase_Power_Factor, '
          'Lx_voltage__THD, Lx_current__THD, Consumed_active_energy_kW/_W, L1_Frequency', period,
          int(len(k)), 'clean rows only (see quirks clean_row_fraction); "on" statistics use rows with P > 1 kW; '
          'imbalance = 100*max|I_k - I_avg|/I_avg; vector sum = fundamental neutral current for 120 deg phases',
          'THD unit not documented: voltage THD values ~0.08-0.16 and current THD ~0.7-2.5 are reported as stored '
          '(probably %). kW unit inferred (crosswalk). CRACs cycle: P spans ~0 to >40 kW.')
    P.save()
    register_charts(charts, 'kasetsart_')


if __name__ == '__main__':
    main()
