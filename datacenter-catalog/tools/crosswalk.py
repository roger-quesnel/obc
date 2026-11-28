"""Build the Haystack 4.0.0 crosswalk for the acquired data center sources.

Writes datacenter-catalog/haystack-crosswalk.csv (points) and
datacenter-catalog/haystack-equip-model.csv (equipment). Tags are checked
against the Project Haystack defs (lib:ph/phIoT/phIct 4.0.0) downloaded to
tools/haystack/defs.json; any tag not defined there is reported in the
`nonstandard_tags` column so it can be reviewed before use in SkySpark.
"""
import csv, json, re, sys

DEFS = json.load(open('/home/user/tools/haystack/defs.json'))
KNOWN = set()
for r in DEFS['rows']:
    n = r['def']
    n = n.get('val') if isinstance(n, dict) else n
    n = n.lstrip('^')
    KNOWN.add(n)
    KNOWN.update(n.split('-'))  # conjunct parts
# Tags that are core value tags, not defs-listed markers in this export
KNOWN.update({'dis', 'id', 'kind', 'unit', 'his', 'point', 'equip', 'tz', 'siteRef', 'equipRef', 'spaceRef'})

OUT = '/home/user/obc/datacenter-catalog'
points = []
equips = []


def tagset(s):
    # names only; values like lineCurrent:"L1" -> lineCurrent; a|b alternatives -> a, b
    out = []
    for t in s.split():
        name = t.split(':')[0]
        if ':' in t:
            out.append(name)
        else:
            out.extend(x for x in name.split('|') if x)
    return out


def P(source, equip, native, nunit, scale, unit, tags, conf, notes=''):
    nonstd = sorted({t for t in tagset(tags) if t not in KNOWN})
    points.append(dict(source=source, equip=equip, native_name=native, native_unit=nunit,
                       multiply_by=scale, haystack_unit=unit, point_tags='point his ' + tags,
                       nonstandard_tags=' '.join(nonstd), confidence=conf, notes=notes))


def E(source, equip, tags, refs, notes=''):
    nonstd = sorted({t for part in tags.split('/') for t in tagset(part) if t not in KNOWN})
    equips.append(dict(source=source, equip=equip, equip_tags='equip ' + tags, refs=refs,
                       nonstandard_tags=' '.join(nonstd), notes=notes))

# ---------------------------------------------------------------- shared model
E('all', 'site / hall', 'site', 'tz:"<IANA zone of the source site>"',
  'One site per source facility.')
E('all', 'data hall', 'dataCenter space', 'siteRef', 'Haystack docHaystack::DataCenters: dataCenter is a space.')
E('all', 'rack', 'rack', 'spaceRef->data hall, siteRef', 'rack is a Haystack 4 equip. The Haystack docs example puts rackRef on servers, but rackRef is NOT in the 4.0.0 defs; use equipRef->rack.')
E('all', 'rack PDU (rPDU)', 'elec panel rackPdu', 'equipRef->rack, elecRef->upstream RPP/circuit, spaceRef, siteRef',
  'No rack-PDU def in Haystack 4.0.0. Modelled as elec-panel (it houses outlets/breakers) plus custom marker rackPdu. Feed side: custom str pduFeed:"A"|"B".')
E('all', 'rPDU outlet', 'circuit outlet', 'elecRef->rack PDU, equipRef->rack PDU, outletNum:<n>, servesRef->IT device',
  'Haystack circuit = an electrical circuit with its breaker; an outlet is the closest standard equip. Custom: outlet marker, outletNum, servesRef (to the server/computer device).')
E('all', 'IT device', 'server computer device', 'equipRef->rack, spaceRef, siteRef', 'Haystack 4 server-computer is a device; outlet->device link via custom servesRef.')

# ---------------------------------------------------------------- ORFEO
S = 'ORFEO (Zenodo 19456383, 19453592)'
E(S, 'rack PDU', 'elec panel rackPdu', 'pdu column e.g. "1-PDU-DX-Array1-Rack01": DX/SX = right/left feed -> pduFeed; ArrayN-RackNN -> rack',
  '15 PDUs, 30 s. Rack and feed parsed from the PDU name.')
E(S, 'rPDU outlet', 'circuit outlet', 'outlet_num -> outletNum; connected_device -> servesRef; port (pw, psu-dx, psu-01, PSUa ...) -> custom str outletPort', '195 outlets.')
P(S, 'rPDU outlet', 'value_W', 'W', 0.001, 'kW', 'sensor elec ac active power', 'documented', 'Integer watts per outlet every 30 s; Haystack prefUnit for active-power is kW (W also valid).')
E(S, 'building line meter', 'ac elec meter submeter', 'elecRef->utility, siteRef', 'description e.g. "... Basovizza Linea Orfeo 2"; 3-phase line feeding the hall.')
for native, unit, tags, sc, hu in [
    ('P. attiva', 'W', 'sensor elec ac active power', 0.001, 'kW'),
    ('P. reattiva', 'VAr', 'sensor elec ac reactive power', 0.001, 'kVAR'),
    ('Cosphi', '(none)', 'sensor elec ac pf', 1, 'pf'),
    ('Tensione L1-N / L2-N / L3-N', 'V', 'sensor elec ac volt phaseVolt:"L1-N"|"L2-N"|"L3-N"', 1, 'V'),
    ('Tensione L1-L2 / L2-L3 / L3-L1', 'V', 'sensor elec ac volt lineVolt:"L1-L2"|"L2-L3"|"L3-L1"', 1, 'V'),
    ('Corrente L1 / L2 / L3', 'A', 'sensor elec ac current lineCurrent:"L1"|"L2"|"L3"', 1, 'A'),
    ('T. stellata', 'V', 'sensor elec ac volt phaseAvg', 1, 'V'),
    ('T. concatenata', 'V', 'sensor elec ac volt lineAvg', 1, 'V'),
    ('C. trifase', 'A', 'sensor elec ac current lineAvg', 1, 'A'),
    ('Totalizzatore Attiva', 'Wh', 'sensor elec ac active energy hisTotalized', 0.001, 'kWh'),
]:
    P(S, 'building line meter', native + ' <line name>', unit, sc, hu, tags, 'documented' if unit != '(none)' else 'inferred',
      'unit column in file; "T. stellata"/"T. concatenata"/"C. trifase" read as star (L-N) voltage, delta (L-L) voltage, three-phase current (Italian meter labels; averages inferred).')

# ---------------------------------------------------------------- NTU TDC2.0
S = 'NTU TDC2.0 (doi:10.21979/N9/BLBQ2T)'
E(S, 'rack', 'rack', 'R0501..R0506, R0601..R0606 (12 racks)', 'From folder names and testbed schematic SD-NTUTDC20-220804.')
E(S, 'rack PDU', 'elec panel rackPdu', 'Rxxxx-PA -> pduFeed:"A", Rxxxx-PB -> pduFeed:"B"; equipRef->rack', 'Schematic legend: "Power rPDU-A (24x Power Meter for Server)". Vendor: Clever Power rPDU.')
E(S, 'rPDU outlet', 'circuit outlet', 'PM01..PM24 -> outletNum 1..24', '24 sockets per PDU, A and B feeds.')
for col, nunit, tags, sc, hu in [
    ('Power', 'kW', 'sensor elec ac active power', 1, 'kW'),
    ('Voltage', 'V', 'sensor elec ac volt', 1, 'V'),
    ('Current', 'A', 'sensor elec ac current', 1, 'A'),
    ('Power Factor', '(fraction)', 'sensor elec ac pf', 1, 'pf'),
    ('Energy', 'kWh', 'sensor elec ac active energy hisTotalized', 1, 'kWh'),
]:
    P(S, 'rPDU outlet', f'PMnn-YYYY-MM-DD.csv col "{col}"', nunit, sc, hu, tags, 'documented',
      'Headerless TAB file: Date Time, Power, Voltage, Current, Power Factor, Energy (data_csv_file_structures.pdf). 30 s at :00/:30.')
    P(S, 'rack PDU', f'PM-Rxxxx-Px-YYYY-MM-DD.csv col "{col}"', nunit, sc, hu, tags + ' total', 'documented',
      'Aggregate meter per PDU; same columns as outlets. `total` marker distinguishes it from outlet points.')
for code, pos in [('THFT', 'front top'), ('THFM', 'front middle'), ('THFB', 'front bottom'),
                  ('THBT', 'back top'), ('THBM', 'back middle'), ('THBB', 'back bottom')]:
    sect = 'inlet' if code[2] == 'F' else 'exhaust'
    P(S, 'rack', f'{code} col Temp', '°C', 1, '°C', f'sensor air temp {sect} rackPos:"{pos.split()[1]}"', 'documented',
      f'Rack {pos} sensor. Front = cold-aisle inlet, back = hot-aisle exhaust (Haystack ductSection inlet/exhaust reused for rack faces). rackPos custom str.')
    P(S, 'rack', f'{code} col Humidity', '%', 1, '%RH', f'sensor air humidity {sect} rackPos:"{pos.split()[1]}"', 'documented', '')
E(S, 'CRAC (PCU-4, PCU-5)', 'crac fcu dxCooling', 'spaceRef->hall; PCU-4 -> SensorGW-3 refrigerant sensors + SATH1/RATH1/SAAV1/OATH1(condenser-4); PCU-5 -> SensorGW-4 + SATH2/RATH2/SAAV2/OATH2(condenser-5)',
  'Schematic legend: "PCU-x Precision Cooling Unit". DX units with remote condensers; mapping of gateways to units read from the schematic wiring.')
for code, tags, nunit, hu, note in [
    ('SATHx Temp', 'sensor discharge air temp', '°C', '°C', 'Supply Air Temperature & Humidity Sensor'),
    ('SATHx Humidity', 'sensor discharge air humidity', '%', '%RH', ''),
    ('RATHx Temp', 'sensor return air temp', '°C', '°C', 'Return Air Temperature & Humidity Sensor'),
    ('RATHx Humidity', 'sensor return air humidity', '%', '%RH', ''),
    ('SAAVx Velocity', 'sensor discharge air velocity', 'm/s', 'm/s', 'Supply Air Velocity Sensor'),
    ('SAT1 Temperature', 'sensor discharge air temp', '°C', '°C', 'Supply Air Temperature #1 (SensorGW-1)'),
    ('OATHx Temp', 'sensor outside air temp', '°C', '°C', 'Outside air at condenser x; also usable as weather'),
    ('OATHx Humidity', 'sensor outside air humidity', '%', '%RH', ''),
    ('T-SL-x', 'sensor refrig temp suction', '°C', '°C', 'Temperature Sensor, Suction Line'),
    ('T-DL-x', 'sensor refrig temp discharge', '°C', '°C', 'Temperature Sensor, Discharge Line (Haystack `discharge` is a duct section; reused for the refrigerant line)'),
    ('T-LL-x', 'sensor refrig temp liquid', '°C', '°C', 'Temperature Sensor, Liquid Line'),
    ('T-EL-x', 'sensor refrig temp expansion', '°C', '°C', 'Temperature Sensor, Expansion Line'),
    ('PS-SL-x', 'sensor refrig pressure suction', 'PSI', 'psi', 'Pressure Sensor, Suction Line'),
    ('PS-DL-x', 'sensor refrig pressure discharge', 'PSI', 'psi', 'Pressure Sensor, Discharge Line'),
    ('PS-LL-x', 'sensor refrig pressure liquid', 'PSI', 'psi', 'Pressure Sensor, Liquid Line'),
    ('PS-EL-x', 'sensor refrig pressure expansion', 'PSI', 'psi', 'Pressure Sensor, Expansion Line'),
    ('DPSx', 'sensor air pressure differential', 'not stated', 'Pa?', 'Differential Pressure Sensor at cold aisle (DPS1-3). Unit not given in file-structure PDF.'),
]:
    P(S, 'CRAC (PCU-4, PCU-5)' if not code.startswith('DPS') else 'data hall', code, nunit, 1, hu, tags,
      'inferred' if 'not stated' in nunit else 'documented', note)
for code, eq, tags, cols in [
    ('PCU-x-P-CM', 'CRAC main', 'sensor elec ac active power', 'three-phase: Power W, L1/L2/L3 V, Energy kWh'),
    ('PCU-x-P-CP1 / CP2', 'compressor 1/2', 'sensor elec ac active power compressor', 'three-phase'),
    ('PCU-x-P-EF', 'evaporator fan', 'sensor elec ac active power evaporator fan', 'three-phase'),
    ('PCU-x-P-CF', 'condenser fans', 'sensor elec ac active power condenser fan', 'single phase: Power W, V, A, PF %, Energy kWh'),
    ('DEHUM01', 'dehumidifier', 'sensor elec ac active power dehumidifier', 'single phase'),
]:
    P(S, 'CRAC (PCU-4, PCU-5)', code + ' col Power', 'W', 0.001, 'kW', tags, 'documented',
      f'Schematic legend: Power Meter, {eq}. Columns: {cols}. Also map Energy (kWh) -> elec ac active energy hisTotalized; L1..L3 (V) -> phaseVolt; PF (%) x0.01 -> pf.')
P(S, 'CRAC (PCU-4, PCU-5)', 'test-plan.xlsx setpoint schedule', '°C / % / fan fraction', 1, '°C', 'sp discharge air temp', 'documented',
  'Not a sensor file: experiment schedule (Temperature-, RH-, Airflow-Control and Longterm tests, 2022-09-05..2023-01-16+). Load as a historized setpoint/cmd point built from the schedule.')

# ---------------------------------------------------------------- CINECA M100
S = 'CINECA M100 ExaData (vertiv_pub, schneider_pub, logics_pub, weather_pub)'
E(S, 'CRAC (cdz1..cdz6)', 'crac fcu', 'device column -> equip; spaceRef->room F (Marconi100)', 'Vertiv units read over their REST API, 10 s. Free-cooling (glycol) circuit present.')
for native, unit, tags, hu in [
    ('Return_Air_Temperature', '°C', 'sensor return air temp', '°C'),
    ('Actual_Return_Air_Temperature_Set_Point', '°C', 'sp return air temp', '°C'),
    ('Supply_Air_Temperature', '°C', 'sensor discharge air temp', '°C'),
    ('Supply_Air_Temperature_Set_Point', '°C', 'sp discharge air temp', '°C'),
    ('Return_Humidity', '%RH', 'sensor return air humidity', '%RH'),
    ('Actual_Return_Humidity_Set_Point', '%RH', 'sp return air humidity', '%RH'),
    ('Humidity_Set_Point', '%RH', 'sp air humidity', '%RH'),
    ('Adjusted_Humidity', '%', 'sensor air humidity adjusted', '%RH'),
    ('Fan_Speed', '%', 'cmd discharge fan vfd speed', '%'),
    ('Compressor_Utilization', '%', 'sensor compressor load', '%'),
    ('Dehumidifier_Utilization', '%', 'sensor dehumidifier load', '%'),
    ('Humidifier_Utilization', '%', 'sensor humidifier load', '%'),
    ('Reheat_Utilization', '%', 'sensor reheat load', '%'),
    ('Free_Cooling_Valve_Open_Position', '%', 'sensor economizer valve', '%'),
    ('Free_Cooling_Fluid_Temperature', '°C', 'sensor economizer water temp', '°C'),
    ('Free_Cooling_Status', '(enum)', 'sensor economizer enable', ''),
    ('Hot_Water___Hot_Gas_Valve_Open_Position', '%', 'sensor reheat valve', '%'),
    ('Filter_Pressure_Drop', 'Pa', 'sensor filter air pressure delta', 'Pa'),
    ('Underflow_Static_Pressure', 'Pa', 'sensor discharge air pressure', 'Pa'),
    ('Ext_Air_Sensor_A/B/C_Temperature', '°C', 'sensor air temp remote', '°C'),
    ('Ext_Air_Sensor_A/B/C_Humidity', '%RH', 'sensor air humidity remote', '%RH'),
]:
    P(S, 'CRAC (cdz1..cdz6)', native, unit, 1, hu, tags, 'documented',
      'vertiv.md; 10 s per device. Ext_Air_Sensor_* described as "exit air" remote probes; `remote` custom marker.' if 'Ext_' in native else 'vertiv.md; 10 s per device.')
E(S, 'RDHx water loop (panels Q101, Q102)', 'heatExchanger rdhx', 'panel column -> equip; pumps p101..p104 and valves ty141/ty142 as sub-equips (pump-motor, valve)',
  'Schneider PLC for the rear-door heat-exchanger liquid circuit. Two redundant panels. rdhx is custom.')
for native, unit, sc, hu, tags in [
    ('Temp_mandata', '°C (x10)', 0.1, '°C', 'sensor entering water temp'),
    ('T_mandata_hmi', '°C (x10)', 0.1, '°C', 'sensor entering water temp hmi'),
    ('Temp_ritorno', '°C (x10)', 0.1, '°C', 'sensor leaving water temp'),
    ('T_ritorno_hmi', '°C (x10)', 0.1, '°C', 'sensor leaving water temp hmi'),
    ('Delta_temp', '°C (x10)', 0.1, '°C', 'sensor water temp delta'),
    ('Set_temperatura', '°C (x10)', 0.1, '°C', 'sp entering water temp'),
    ('Portata_attiva', 'm3/h (x10)', 0.1, 'm³/h', 'sensor water flow'),
    ('Portata_1 / Portata_2', 'm3/h (x50)', 0.02, 'm³/h', 'sensor water flow'),
    ('Portata_1_hmi / Portata_2_hmi', 'm3/h (x10)', 0.1, 'm³/h', 'sensor water flow hmi'),
    ('Pos_valvola1 / Pos_valvola_2', '% (x100)', 0.01, '%', 'sensor valve water'),
    ('Posizione_ty141 / ty142', '%', 1, '%', 'sensor valve water'),
    ('Out_pid_val', '(raw)', 1, '', 'cmd valve water pid'),
    ('Out_pid_pompe', '(raw)', 1, '', 'cmd pump pid'),
    ('Rif_inverter', '% (x100)', 0.01, '%', 'cmd pump vfd speed'),
    ('In_marcia_p101..p104 / P10x_in_marcia', '(bool int)', 1, '', 'sensor pump run'),
    ('P10x_fault', '(bool int)', 1, '', 'sensor pump alarm'),
    ('Alm_* (e.g. Alm_max_t_mandata, Alm_min_portata, Alm_TY141)', '(bool int)', 1, '', 'sensor alarm'),
    ('Allarme_on', '(bool int)', 1, '', 'sensor alarm'),
    ('Max_t_mandata / Min_t_mandata / Max_t_ritorno', '°C (x10)', 0.1, '°C', 'sp water temp alarm limit'),
    ('Ore_lavoro_p10x / V_ore_tot_p10x', 'hours', 1, 'h', 'sensor pump run hisTotalized'),
]:
    P(S, 'RDHx water loop (panels Q101, Q102)', 'PLC_PLC_Q101.' + native, unit, sc, hu, tags, 'documented',
      'schneider.md. mandata = supply to the doors (entering the RDHx), ritorno = return (leaving). Metric set changes between months. hmi, pid, limit: custom markers.')
E(S, 'electrical panels and meters (qe-cdz-1, qe-cdz-2, smartlink_180/181 ...)', 'elec panel / ac elec meter submeter', 'panel column -> elec-panel; device column (i10, i11 ...) -> circuit with ac-elec-meter points; elecRef->panel',
  'Logics Modbus multimeters, ~61 s. 53 devices on 4 panels in 22-01. qe-cdz = CRAC panels.')
for native, unit, sc, hu, tags in [
    ('Potenza_attiva / Potenza', 'kW', 1, 'kW', 'sensor elec ac active power'),
    ('Corrente', 'A', 1, 'A', 'sensor elec ac current'),
    ('Corrente_L1 / L2 / L3', 'A', 1, 'A', 'sensor elec ac current lineCurrent:"L1"|"L2"|"L3"'),
    ('Tensione', 'V', 1, 'V', 'sensor elec ac volt'),
    ('Volt1 / Volt2 / Volt3', 'not stated', 1, 'V', 'sensor elec ac volt phaseVolt:"L1-N"|"L2-N"|"L3-N"'),
    ('Fattore_di_potenza', 'COS', 1, 'pf', 'sensor elec ac pf'),
    ('Frequenza', 'Hz', 1, 'Hz', 'sensor elec ac freq'),
    ('Energia', 'kWh', 1, 'kWh', 'sensor elec ac active energy hisTotalized'),
    ('Mw / Mwh / Mvar / Mvarh', 'MW / MWh / MVAR / MVARh', 1000, 'kW / kWh / kVAR / kVARh', 'sensor elec ac active|reactive power|energy'),
    ('Tot', 'kW', 1, 'kW', 'sensor elec ac active power total siteMeter'),
    ('Tot_ict', 'kW', 1, 'kW', 'sensor elec ac active power total itLoad'),
    ('Tot_cdz', 'kW', 1, 'kW', 'sensor elec ac active power total crac'),
    ('Tot_chiller', 'kW', 1, 'kW', 'sensor elec ac active power total chiller'),
    ('Tot_qpompe', 'kW', 1, 'kW', 'sensor elec ac active power total pump'),
    ('Tot_servizi', 'kW', 1, 'kW', 'sensor elec ac active power total auxiliary'),
    ('Pue / pue', '(ratio)', 1, '', 'sensor pue efficiency'),
    ('Dcie', '(ratio)', 1, '', 'sensor dcie efficiency'),
    ('Bad_values / Comlost / Status', 'flag', 1, '', 'sensor alarm dataQuality'),
]:
    P(S, 'electrical panels and meters', native, unit, sc, hu, tags, 'inferred' if unit == 'not stated' else 'documented',
      'logics.md. Totals (Tot*) are facility-level and belong on a site-level meter/rollup equip. Watch pue outliers.')
E(S, 'weather', 'weatherStation', 'siteRef: weatherStationRef on site', 'OpenWeatherMap current values for Casalecchio di Reno, 10 min.')
for native, unit, tags in [('temp', '°C', 'weather outside air temp'), ('humidity', '%', 'weather outside air humidity'),
                           ('dew_point', '°C', 'weather outside air dewPoint'), ('pressure', 'hPa', 'weather outside air pressure'),
                           ('wind_speed', 'm/s', 'weather wind velocity'), ('clouds', '%', 'weather cloudage')]:
    P(S, 'weather', native, unit, 1, unit, 'sensor ' + tags, 'documented', 'weather.md (10 min). Not on-site measurement.')

# ---------------------------------------------------------------- LRZ
S = 'LRZ HPC-ODA CooLMUC-3 infrastructure (Zenodo 4671477)'
E(S, 'rack (rack0..rack2)', 'rack', 'spaceRef', '3 racks, 10 s, 2019-12-14..31. Time = Unix ns.')
E(S, 'rack cooling unit (warm-water, per rack)', 'heatExchanger rackCoolingUnit', 'equipRef->rack', 'SNMP-polled rack cooling unit of the warm-water system (custom rackCoolingUnit). Primary = facility side, secondary = rack side (inferred).')
for native, nunit, sc, hu, tags, conf in [
    ('cool-priInletTemp', 'not stated (e.g. 4050000)', 1e-5, '°C', 'sensor entering water temp primary', 'inferred'),
    ('cool-priReturnTemp', 'not stated', 1e-5, '°C', 'sensor leaving water temp primary', 'inferred'),
    ('cool-secInletTemp', 'not stated', 1e-5, '°C', 'sensor entering water temp secondary', 'inferred'),
    ('cool-secReturnTemp', 'not stated', 1e-5, '°C', 'sensor leaving water temp secondary', 'inferred'),
    ('cool-setTemp', 'not stated (4500000)', 1e-5, '°C', 'sp entering water temp secondary', 'inferred'),
    ('cool-secInletPres', 'not stated (170)', 0.01, 'bar', 'sensor entering water pressure secondary', 'inferred'),
    ('cool-secReturnPres', 'not stated (120)', 0.01, 'bar', 'sensor leaving water pressure secondary', 'inferred'),
    ('cool-flow', 'not stated (130, max 180)', None, '?', 'sensor water flow', 'unknown'),
    ('cool-valve', 'not stated (1000..10000)', 0.01, '%', 'sensor valve water', 'inferred'),
    ('cool-power', 'not stated (median 810)', None, 'W? (removed heat)', 'sensor water cool power', 'unknown'),
    ('rcu-power', 'not stated (median 130)', 1, 'W', 'sensor elec ac active power', 'inferred'),
]:
    P(S, 'rack cooling unit', 'rackN.' + native, nunit, sc if sc is not None else '', hu, tags, conf,
      'Units undocumented in the readme; scale inferred from value ranges (warm-water inlet ~40 °C, setpoint 45 °C). Confirm before use. primary/secondary are custom markers.')
for native, tags in [('powerA01..A05 / B01..B05 / C01..C05', 'sensor elec ac active power'),
                     ('pb-powerA / pb-powerB / pb-powerC', 'sensor elec ac active power'),
                     ('cs1-power / cs2-power', 'sensor elec ac active power')]:
    P(S, 'rack PDU / power channels', 'rackN.' + native, 'not stated (W assumed)', 0.001, 'kW', tags, 'inferred',
      'DCDB PDU plugin. powerXnn read as 15 PDU channels (A/B/C x 01..05); pb- as power-bus phases A/B/C; cs as chassis supplies. Meaning of letters inferred, not documented.')

# ---------------------------------------------------------------- Kasetsart
S = 'Kasetsart DC energy (raw.githubusercontent.com/cchantra/energydata power_test.csv.gz)'
E(S, 'CRAC power meters (ADB1_CRAC3, ADB1_CRAC4)', 'ac elec meter submeter', 'equipRef->crac (electrical meter of the CRAC)', 'Circutor 3-phase meters, ~15 s; dev_name column.')
E(S, 'rack load-centre meters (UDB1_ULC_5, UDB2_ULC_6)', 'ac elec meter submeter', 'elecRef->UPS distribution board; feeds racks', 'ULC = UPS load centre feeding racks (per paper).')
for native, unit, tags in [
    ('Active_Threephase_Power', 'kW (inferred from magnitudes 4.8-19 per CRAC)', 'sensor elec ac active power'),
    ('L1_Active_Power / L2_ / L3_', 'kW (inferred)', 'sensor elec ac active power phasePower:"L1"|"L2"|"L3"'),
    ('Apparent_threephase_power', 'kVA (inferred)', 'sensor elec ac apparent power'),
    ('L1_Apparent_Power / L2 / L3', 'kVA (inferred)', 'sensor elec ac apparent power phasePower:"L1"|"L2"|"L3"'),
    ('Inductive_Threephase_power / Capacitive_Threephase_Powe', 'kvar (inferred)', 'sensor elec ac reactive power'),
    ('L1_Current / L2_Current / L3_Current', 'A', 'sensor elec ac current lineCurrent:"L1"|"L2"|"L3"'),
    ('Neutral_Current_N', 'A', 'sensor elec ac current neutral'),
    ('L1_Phase_voltage / L2 / L3', 'V', 'sensor elec ac volt phaseVolt:"L1-N"|"L2-N"|"L3-N"'),
    ('L1L2_Voltage / L2L3_Voltage / L3L1_Voltage', 'V', 'sensor elec ac volt lineVolt:"L1-L2"|"L2-L3"|"L3-L1"'),
    ('Threephase_Power_Factor / Threephase_Cos', '(ratio; negative on ULC meters)', 'sensor elec ac pf'),
    ('L1_Power_Factor / L2_Power_Factor / L3Power_Factor / Cos_L1..L3', '(ratio)', 'sensor elec ac pf phasePf:"L1"|"L2"|"L3"'),
    ('L1_Frequency', 'Hz', 'sensor elec ac freq'),
    ('L1/L2/L3_voltage__THD, L1/L2/L3_current__THD', '%', 'sensor elec ac volt|current thd'),
    ('Consumed_active_energy_kW (+ _W)', 'kWh (+ Wh remainder)', 'sensor elec ac active energy hisTotalized'),
    ('Maximum_demand_kW_III / kVA_III / I_L1..I_AVG', 'kW / kVA / A', 'sensor elec ac demand'),
]:
    P(S, 'CRAC / load-centre meters', native, unit, 1, '', tags, 'inferred' if 'inferred' in unit else 'documented',
      'Column names as in power_test.csv.gz. Paper notes counter resets/negative values. PF sign negative on ULC meters (CT orientation).')

# ---------------------------------------------------------------- Frontier
S = 'ORNL Frontier HPC & facility data (Figshare 24391240)'
E(S, 'cooling subloops 1-3 (facility warm-water loop)', 'heatExchanger coolingLoop', 'equipRef->plant', 'Units row in file. 10 min, 2023. Subloops of the Frontier cooling system (CDU-level detail not given). coolingLoop custom.')
for native, unit, sc, hu, tags in [
    ('SubLoopN-Coolant Return Temp', 'deg C', 1, '°C', 'sensor leaving water temp'),
    ('SubLoopN-Coolant FLow', 'gpm', 1, 'gal/min', 'sensor water flow'),
    ('Overall-average Coolant Return Temp', 'deg C', 1, '°C', 'sensor leaving water temp avg'),
    ('Overall Coolant Supply Temp', 'deg C', 1, '°C', 'sensor entering water temp'),
    ('Overall Coolant FLow', 'gpm', 1, 'gal/min', 'sensor water flow total'),
    ('SubLoopN_WasteHeat / Overall_WasteHeat', 'MW', 1000, 'kW', 'sensor water cool power'),
    ('Frontier Compute Power', 'MW', 1000, 'kW', 'sensor elec ac active power itLoad'),
    ('Frontier Facility accessory Power', 'MW', 1000, 'kW', 'sensor elec ac active power auxiliary'),
    ('Frontier Total Power', 'MW', 1000, 'kW', 'sensor elec ac active power total'),
    ('Power Usage Effectiveness', '-', 1, '', 'sensor pue efficiency'),
]:
    P(S, 'cooling loop / facility', native, unit, sc, hu, tags, 'documented', 'Units from row 2 of sheet Frontier2023. Total Power and PUE are derived.')

# ---------------------------------------------------------------- Google
S = 'Google PowerData2019 (gs://powerdata_2019)'
E(S, 'power domain ("pdu" in Google terms: ~300-2,800 machines incl. floor cooling)', 'elec panel powerDomain', 'cell column + pdu column -> equip; machine_to_pdu_mapping -> servers', 'Not a rack PDU. Model as a large elec-panel with custom powerDomain marker.')
P(S, 'power domain', 'measured_power_util', 'fraction of domain capacity [0,1]', 100, '%', 'sensor elec ac active power utilization', 'documented', 'Normalised; no absolute kW. 5 min. time = microseconds from trace start.')
P(S, 'power domain', 'production_power_util', 'fraction [0,1]', 100, '%', 'sensor elec ac active power utilization production', 'documented', '')
P(S, 'power domain', 'bad_measurement_data / bad_production_power_data', 'bool', 1, '', 'sensor dataQuality', 'documented', '')

# ---------------------------------------------------------------- write
with open(f'{OUT}/haystack-crosswalk.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(points[0])); w.writeheader(); w.writerows(points)
with open(f'{OUT}/haystack-equip-model.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(equips[0])); w.writeheader(); w.writerows(equips)
allns = sorted({t for r in points + equips for t in r['nonstandard_tags'].split() if t})
print(len(points), 'point rows;', len(equips), 'equip rows')
print('non-standard tags used:', ' '.join(allns))
