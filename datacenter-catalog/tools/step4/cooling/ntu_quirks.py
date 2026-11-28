"""Quirks for NTU TDC2.0 SensorGW-1..5 (CRAC air, refrigerant, CRAC power).

Run: python3 -I ntu_quirks.py   (optional env NTU_CACHE=<dir> to cache parsed files)
All six months 2022-09..2023-02 are read (local SGT timestamps, naive).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import ntu_load as N
from common import aggregate_quirks, quirks_series, write_quirks

PERIOD = '2022-09-01..2023-02-28 (Singapore local time, all days present in the zip)'

GW = {
    'SensorGW-1': ['SAAV1', 'SAAV2', 'SAT1'],
    'SensorGW-2': ['SATH1', 'SATH2', 'RATH1', 'RATH2', 'OATH1', 'OATH2', 'DPS1', 'DPS2', 'DPS3'],
    'SensorGW-3': ['T-SL-1', 'T-SL-2', 'T-DL-1', 'T-DL-2', 'T-LL-1', 'T-EL-1',
                   'PS-SL-1', 'PS-DL-1', 'PS-DL-2', 'PS-LL-1', 'PS-EL-1'],
    'SensorGW-5': ['PCU-4-P-CM', 'PCU-4-P-CP1', 'PCU-4-P-CP2', 'PCU-4-P-EF', 'PCU-4-P-CF',
                   'PCU-5-P-CM', 'PCU-5-P-CP1', 'PCU-5-P-CP2', 'PCU-5-P-EF', 'PCU-5-P-CF', 'DEHUM01'],
}
GW['SensorGW-4'] = GW['SensorGW-3']

CLASSES = {}


def add(cls, key, q):
    CLASSES.setdefault(cls, {})[key] = q


spike_stats = {}
for gw, codes in GW.items():
    for code in codes:
        d = N.read_code(gw, code)
        if d.empty:
            continue
        t = N.tsec(d['ts'])
        for col in d.columns[1:]:
            x = d[col].to_numpy(dtype=float)
            key = f'{gw}/{code}/{col}'
            if gw == 'SensorGW-1':
                cls = 'SensorGW-1_supply_air_velocity' if code.startswith('SAAV') else 'SensorGW-1_supply_air_temperature'
            elif gw == 'SensorGW-2':
                if code.startswith('DPS'):
                    cls = 'SensorGW-2_differential_pressure'
                else:
                    cls = 'SensorGW-2_air_temperature' if col == 't_degC' else 'SensorGW-2_air_humidity'
            elif gw in ('SensorGW-3', 'SensorGW-4'):
                cls = 'SensorGW-3-4_refrigerant_temperature' if code.startswith('T-') else 'SensorGW-3-4_refrigerant_pressure'
            else:
                if col == 'p_W':
                    cls = 'SensorGW-5_power'
                elif col == 'e_kWh':
                    cls = 'SensorGW-5_energy'
                elif col.endswith('_V'):
                    cls = 'SensorGW-5_voltage'
                else:
                    cls = 'SensorGW-5_current_pf'
            q = quirks_series(t, x, 30, counter=(col == 'e_kWh'), decimals=3)
            if gw in ('SensorGW-3', 'SensorGW-4'):
                _, bad = N.despike(pd.Series(x))
                q['glitch_spikes'] = {'method': '|x - rolling_median(9)| > max(3, 0.5*|median|)',
                                      'count': int(bad.sum()), 'per_day': float(bad.sum() / max((t[-1] - t[0]) / 86400, 1)),
                                      'median_excess': float(np.nanmedian((pd.Series(x) - pd.Series(x).rolling(9, center=True, min_periods=3).median())[bad])) if bad.any() else None}
                spike_stats[key] = q['glitch_spikes']
            if code == 'T-DL-2':
                q['saturation_at_60_fraction'] = float(np.mean(np.isclose(x[np.isfinite(x)], 60.0)))
            add(cls, key, q)
        print(gw, code, len(d))

NOTES = {
    'SensorGW-1_supply_air_velocity': ('SAAV1/SAAV2 contain "-" tokens (no reading), read as NaN: about 3 % of SAAV1 '
                                       'and 30 % of SAAV2 samples. Values bimodal (~0.7-1.3 m/s and ~2.3-2.7 m/s), '
                                       'jumping between levels from sample to sample (so the Hampel outlier count is mostly level switches).'),
    'SensorGW-1_supply_air_temperature': ('SAT1, 0.01 degC resolution (values like 20.87, 20.91: ~0.04 degC ADC steps). '
                                          'The Hampel outlier count is dominated by genuine ~2-3 degC supply-air dips each time '
                                          'compressor CP2 cycles (about once per duty hour), not by sensor glitches.'),
    'SensorGW-2_air_temperature': ('SATH/RATH/OATH temperatures, 0.1 degC steps. Index 1/2 appear to belong to '
                                   'PCU-4/PCU-5 (RATH of the running unit reads warmer).'),
    'SensorGW-2_air_humidity': 'Integer %RH in the second column of SATH/RATH/OATH files.',
    'SensorGW-2_differential_pressure': ('DPS1-3, unit not stated (0.1 resolution; DPS3 goes negative). Values carry '
                                         'float artefacts such as 7.300000000000001.'),
    'SensorGW-3-4_refrigerant_temperature': ('Isolated glitch readings ~80-110 units above the true value occur '
                                             '40-90 times a day per probe (see glitch_spikes per point); T-DL-2 '
                                             'saturates at exactly 60.0 degC (sensor range cap); occasional "-" '
                                             'tokens on T-DL-1/2. SensorGW-3 = PCU-4, SensorGW-4 = PCU-5.'),
    'SensorGW-3-4_refrigerant_pressure': ('Same glitch spikes as the temperatures. PS-SL-1 of PCU-5 reads 0.0 psi '
                                          'for long stretches while the compressor runs (dead channel). Units psi '
                                          '(gauge assumed); 0.1-0.3 psi steps.'),
    'SensorGW-5_power': ('Integer watts. Idle compressors read 40-300 W (crankcase heaters / controls), so ON must '
                         'be detected with a threshold (1000 W used). DEHUM01 starts 2022-10-03. The Hampel outlier '
                         'count reflects CP2 on/off switching (~4.5 kW steps lasting ~3 min), i.e. real transitions.'),
    'SensorGW-5_energy': 'kWh counters with 0.1 kWh resolution; counter_resets counts decreases.',
    'SensorGW-5_voltage': 'Phase voltages L1/L2/L3 (three-phase meters) or V (single-phase), 0.01 V.',
    'SensorGW-5_current_pf': 'Single-phase meters only (CF, DEHUM01): current A and PF in percent (integer).',
}
for cls, per in CLASSES.items():
    rec = aggregate_quirks(per, 30, PERIOD, NOTES.get(cls, ''), counter=(cls == 'SensorGW-5_energy'))
    write_quirks('ntu-tdc2', cls, rec)
print('done')
