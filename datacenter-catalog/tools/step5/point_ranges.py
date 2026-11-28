"""Typical value ranges per native point, for the Xeto handoff package.

Writes datacenter-catalog/xeto-handoff/point-ranges.csv with one row per
(source, native point, group): n, p1, p5, p50, p95, p99, min, max, share of
exact zeros, median sampling interval.  Values are NATIVE (before the
crosswalk's multiply_by).  Read-only on datacenter-catalog/acquired/.
Run: python3 -I point_ranges.py
"""
import csv, glob, io, os, re, zipfile
import numpy as np
import pandas as pd

ROOT = '/home/user/obc/datacenter-catalog'
ACQ = f'{ROOT}/acquired'
OUT = f'{ROOT}/xeto-handoff/point-ranges.csv'
rows = []


def add(source, group, name, unit, values, times=None, period=''):
    v = pd.to_numeric(pd.Series(values), errors='coerce').dropna().to_numpy(dtype=float)
    if v.size == 0:
        return
    q = np.percentile(v, [1, 5, 50, 95, 99])
    dt = ''
    if times is not None and len(times) > 2:
        t = pd.to_datetime(pd.Series(times), format='mixed', errors='coerce').dropna().sort_values().drop_duplicates()
        d = t.diff().dt.total_seconds().dropna()
        dt = float(np.median(d)) if len(d) else ''
    rows.append(dict(source=source, group=group, native_name=name, native_unit=unit, n=int(v.size),
                     p1=q[0], p5=q[1], p50=q[2], p95=q[3], p99=q[4], min=v.min(), max=v.max(),
                     zero_share=round(float((v == 0).mean()), 4), median_interval_s=dt, period=period))


# ---------------------------------------------------------------- CINECA
units = {}
for doc in glob.glob(f'{ACQ}/cineca-m100/docs/*.md'):
    for m in re.finditer(r'^\|([^|\n]+)\|[^|\n]*\|([^|\n]*)\|', open(doc).read(), re.M):
        units[m.group(1).strip()] = m.group(2).strip()
for f in sorted(glob.glob(f'{ACQ}/cineca-m100/*/*.parquet')):
    ym, plugin, metric = os.path.basename(f)[:-8].split('__', 2)
    d = pd.read_parquet(f)
    if 'value' not in d or not pd.api.types.is_numeric_dtype(d['value']):
        continue
    plug = plugin.replace('_pub', '')
    if plug == 'logics':
        for panel, g in d.groupby('panel'):
            add('CINECA M100', f'{plug} {ym} panel={panel}', metric, units.get(metric, ''), g['value'], g['timestamp'], ym)
    else:
        key = 'device' if 'device' in d else ('panel' if 'panel' in d else None)
        # interval per device/panel: use the first group's timestamps
        t = d[d[key] == d[key].iloc[0]]['timestamp'] if key else d['timestamp']
        add('CINECA M100', f'{plug} {ym}', metric, units.get(metric, units.get('PLC_PLC_Q101.' + metric, '')), d['value'], t, ym)
print('cineca', len(rows))

# ---------------------------------------------------------------- ORFEO
pdu = pd.concat([pd.read_parquet(f, columns=['timestamp', 'pdu', 'outlet_num', 'value_W']).astype({'pdu': 'category', 'outlet_num': 'category'}) for f in sorted(glob.glob(f'{ACQ}/orfeo/pdu_power_*.parquet'))])
first = pdu[(pdu.pdu == pdu.pdu.iloc[0]) & (pdu.outlet_num == pdu.outlet_num.iloc[0])]['timestamp']
add('ORFEO', 'all 195 outlets', 'value_W', 'W', pdu['value_W'], first, '2026-03-02..03-29')
act = pdu.groupby(['pdu', 'outlet_num'])['value_W'].transform('mean') >= 5
add('ORFEO', 'active outlets (mean >= 5 W)', 'value_W', 'W', pdu.loc[act, 'value_W'], None, '2026-03-02..03-29')
del pdu
em = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f'{ACQ}/orfeo/energy_meter_*.parquet'))])
for (desc, unit), g in em.groupby(['description', em['unit'].fillna('')]):
    add('ORFEO', 'building line meter', desc, unit, g['value'], g['timestamp'], '2026-03-02..03-29')
del em
print('orfeo', len(rows))

# ---------------------------------------------------------------- Kasetsart
k = pd.read_csv(f'{ACQ}/kasetsart/power_test.csv.gz')
k['t'] = pd.to_datetime(k['Timestamp'], dayfirst=True, errors='coerce')
for dev, g in k.groupby('dev_name'):
    for c in k.columns:
        if c in ('Timestamp', 'dev_name', 't') or not pd.api.types.is_numeric_dtype(k[c]):
            continue
        add('Kasetsart', dev, c, '', g[c], g['t'], '2018-05-16..07-10')
del k
print('kasetsart', len(rows))

# ---------------------------------------------------------------- LRZ
for name in sorted({os.path.basename(f).split('.', 1)[1][:-4] for f in glob.glob(f'{ACQ}/lrz-hpc-oda/rack0/*.csv')}):
    parts = [pd.read_csv(f) for f in sorted(glob.glob(f'{ACQ}/lrz-hpc-oda/rack*/rack*.{name}.csv'))]
    d = pd.concat(parts)
    add('LRZ HPC-ODA', 'racks 0-2 pooled', 'rackN.' + name, 'not stated', d['Value'],
        pd.to_datetime(parts[0]['Time'], unit='ns'), '2019-12-14..31')
print('lrz', len(rows))

# ---------------------------------------------------------------- Frontier
x = pd.read_excel(f'{ACQ}/frontier/frontier2023.xlsx', sheet_name='Frontier2023', header=None)
hdr, unit_row, body = x.iloc[0], x.iloc[1], x.iloc[2:]
for i in range(1, x.shape[1]):
    add('ORNL Frontier', 'facility', str(hdr[i]).strip(), str(unit_row[i]).strip(), body[i], body[0], '2023')
print('frontier', len(rows))

# ---------------------------------------------------------------- Google
g = pd.concat([pd.read_csv(f) for f in glob.glob(f'{ACQ}/google-powerdata-2019/*pdu*.csv.gz')])
for c in ['measured_power_util', 'production_power_util']:
    add('Google PowerData2019', '57 power domains pooled', c, 'fraction', g[c], None, '2019-05')
del g

# ---------------------------------------------------------------- INL
import zipfile as zf
z = zf.ZipFile(f'{ACQ}/inl-c3/c3.xlsx')
s = z.read('xl/worksheets/sheet1.xml').decode()
vals = [re.findall(r'<v>([^<]*)</v>', r) for r in re.findall(r'<row[^>]*>(.*?)</row>', s)[1:]]
vals = [v for v in vals if len(v) == 2]
add('INL C3', 'facility', 'IF-692 ... DC HPC Energy', 'kW (from number format)', [v[1] for v in vals],
    [v[0][:19] for v in vals], '2020-07..2026-01')

# ---------------------------------------------------------------- NTU TDC2.0 (February 2023, longterm test)
COLS = {
    'PM': ['Power', 'Voltage', 'Current', 'Power Factor', 'Energy'],
    'TH': ['Temp', 'Humidity'], 'ATH': ['Temp', 'Humidity'],
    'SAAV': ['Velocity'], 'SAT': ['Temperature'], 'DPS': ['Value'], 'T-': ['Temp'], 'PS-': ['Pressure'],
    '1P': ['Power', 'VoltValue', 'AmpValue', 'PF', 'Energy'], '3P': ['Power', 'L1', 'L2', 'L3', 'Energy'],
}
UNITS = {'Power': 'kW', 'Voltage': 'V', 'Current': 'A', 'Power Factor': 'fraction', 'Energy': 'kWh', 'Temp': '°C',
         'Humidity': '%', 'Velocity': 'm/s', 'Temperature': '°C', 'Value': 'not stated', 'Pressure': 'PSI',
         'VoltValue': 'V', 'AmpValue': 'A', 'PF': '%', 'L1': 'V', 'L2': 'V', 'L3': 'V'}


def kind(code):
    if code.startswith('PM'): return 'PM'
    if code.startswith('TH'): return 'TH'
    if code[1:] .startswith('ATH'): return 'ATH'
    if code.startswith('SAAV'): return 'SAAV'
    if code.startswith('SAT') and not code.startswith('SATH'): return 'SAT'
    if code.startswith('DPS'): return 'DPS'
    if code.startswith('T-'): return 'T-'
    if code.startswith('PS-'): return 'PS-'
    if code.endswith(('-CF',)) or code.startswith('DEHUM'): return '1P'
    if re.search(r'-(CM|CP\d|EF)$', code): return '3P'
    return None


zp = zipfile.ZipFile(f'{ACQ}/ntu-tdc2/TDC2.zip')
racks_outlets = {'R0502-PA', 'R0502-PB', 'R0602-PA', 'R0602-PB'}
acc = {}
for info in zp.infolist():
    n = info.filename
    if '/2023-02/' not in n or not n.endswith('.csv'):
        continue
    folder = n.split('/')[1]
    code = re.sub(r'-\d{4}-\d{2}-\d{2}\.csv$', '', n.rsplit('/', 1)[1])
    k = kind(code)
    if k is None:
        continue
    if k == 'PM' and code.startswith('PM') and not code.startswith('PM-') and folder not in racks_outlets:
        continue
    if k == 'SAT' and code.startswith('SATH'):
        k = 'ATH'
    cols = COLS[k]
    try:
        d = pd.read_csv(io.BytesIO(zp.read(n)), sep='\t', header=None)
    except Exception:
        continue
    d = d.iloc[:, :1 + len(cols)]
    d.columns = ['t'] + cols[:d.shape[1] - 1]
    if code.startswith('PM-'):
        grp = 'rPDU totals (all PDUs)'; pname = 'PM-Rxxxx-Px'
    elif k == 'PM':
        grp = 'rPDU outlets (R0502, R0602, A+B)'; pname = 'PMnn'
    elif k == 'TH':
        grp = 'rack sensors (all racks)'; pname = code
    else:
        grp = folder; pname = code
    for c in d.columns[1:]:
        acc.setdefault((grp, pname, c), []).append(d[[ 't', c]])
for (grp, pname, c), parts in sorted(acc.items()):
    d = pd.concat(parts)
    t = parts[0]['t'] if len(parts[0]) > 2 else None
    add('NTU TDC2.0', grp, f'{pname} col "{c}"', UNITS.get(c, ''), d[c], t, '2023-02 (longterm test)')
print('ntu', len(rows))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    for r in rows:
        w.writerow({k: (f'{v:.6g}' if isinstance(v, float) else v) for k, v in r.items()})
print('rows', len(rows), '->', OUT)
