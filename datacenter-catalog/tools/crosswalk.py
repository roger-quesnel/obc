"""Build the Haystack 4.0.0 crosswalk for the acquired data center sources.

Writes datacenter-catalog/haystack-crosswalk.csv (points) and
datacenter-catalog/haystack-equip-model.csv (equipment). Tags are checked
against the Project Haystack defs (lib:ph/phIoT/phIct 4.0.0) downloaded to
tools/haystack/defs.json; any tag not defined there is reported in the
`nonstandard_tags` column so it can be reviewed before use in SkySpark.
"""
import collections, csv, itertools, json, re, sys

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
E('all', 'rPDU outlet', 'circuit outlet', 'elecRef->rack PDU, equipRef->rack PDU, outletNum:<n>',
  'Haystack circuit = an electrical circuit with its breaker; an outlet is the closest standard equip. Custom: outlet marker, outletNum.')
E('all', 'IT device', 'server computer device', 'elecRef->[outlet A, outlet B] (standard; elecRef is a multi-ref in Xeto), equipRef->rack, spaceRef, siteRef', 'Standard pattern: the consumer references the outlet(s) that feed it. Replaces the earlier custom servesRef.')

# ---------------------------------------------------------------- ORFEO
S = 'ORFEO (Zenodo 19456383, 19453592)'
E(S, 'rack PDU', 'elec panel rackPdu', 'pdu column e.g. "1-PDU-DX-Array1-Rack01": DX/SX = right/left feed -> pduFeed; ArrayN-RackNN -> rack',
  '15 PDUs, 30 s. Rack and feed parsed from the PDU name.')
E(S, 'rPDU outlet', 'circuit outlet', 'outlet_num -> outletNum; connected_device -> device rec whose elecRef lists this outlet; port (pw, psu-dx, psu-01, PSUa ...) -> custom str outletPort', '195 outlets.')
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
E(S, 'rack', 'rack', 'R0501..R0506, R0601..R0606 (12 racks)', 'From folder names and testbed schematic SD-NTUTDC20-220804. Xeto: DcRack with RackAirTempSensor / RackAirHumiditySensor points (rackFace, rackHeight choices).')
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
    face = 'rackFront' if code[2] == 'F' else 'rackBack'
    height = {'top': 'rackTop', 'middle': 'rackMiddle', 'bottom': 'rackBottom'}[pos.split()[1]]
    P(S, 'rack', f'{code} col Temp', '°C', 1, '°C', f'sensor air temp {face} {height}', 'documented',
      f'Rack {pos} sensor. Front = cold aisle (server intake), back = hot aisle (exhaust). Rack face and height use the custom choices rackFace (rackFront/rackBack) and rackHeight (rackTop/rackMiddle/rackBottom), decided 2026-11-28.')
    P(S, 'rack', f'{code} col Humidity', '%', 1, '%RH', f'sensor air humidity {face} {height}', 'documented', '')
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
    ('PS-SL-x', 'sensor refrig pressure suction', 'PSI (documented; values 9-24 are implausibly low for a DX circuit in psi - unit unresolved)', 'psi', 'Pressure Sensor, Suction Line'),
    ('PS-DL-x', 'sensor refrig pressure discharge', 'PSI', 'psi', 'Pressure Sensor, Discharge Line'),
    ('PS-LL-x', 'sensor refrig pressure liquid', 'PSI', 'psi', 'Pressure Sensor, Liquid Line'),
    ('PS-EL-x', 'sensor refrig pressure expansion', 'PSI', 'psi', 'Pressure Sensor, Expansion Line'),
    ('DPSx', 'sensor air pressure differential', 'not stated', 'Pa?', 'Differential Pressure Sensor at cold aisle (DPS1-3). Unit not given in file-structure PDF.'),
]:
    P(S, 'CRAC (PCU-4, PCU-5)' if not code.startswith('DPS') else 'data hall', code, nunit, 1, hu, tags,
      'inferred' if ('not stated' in nunit or 'unresolved' in nunit) else 'documented',
      note + ('. Step 4: values (off 9-18, running 13-24) are implausibly low for psi; unit unresolved. Probes also show 40-90 glitch spikes per day (+80-110).' if code.startswith('PS-') else ''))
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
      'vertiv.md; 10 s per device. Ext_Air_Sensor_* documented as "exit air" remote probes (`remote` custom marker), but step 4 found Ext_Air_Sensor_C tracks outdoor temperature (r 0.82-0.90) and Ext_Air_Sensor_B is all NaN.' if 'Ext_' in native else 'vertiv.md; 10 s per device.')
E(S, 'RDHx water loop (panels Q101, Q102)', 'heatExchanger rdhx', 'panel column -> equip; pumps p101..p104 and valves ty141/ty142 as sub-equips (pump-motor, valve)',
  'Schneider PLC for the rear-door heat-exchanger liquid circuit. Two redundant panels. rdhx is custom.')
# Optional 6th and 7th fields: confidence and a note for that row only.
for native, unit, sc, hu, tags, *more in [
    ('Temp_mandata', '°C (x10)', 0.1, '°C', 'sensor entering water temp'),
    ('T_mandata_hmi', '°C (x10)', 0.1, '°C', 'sensor entering water temp hmi'),
    ('Temp_ritorno', '°C (x10)', 0.1, '°C', 'sensor leaving water temp'),
    ('T_ritorno_hmi', '°C (x10)', 0.1, '°C', 'sensor leaving water temp hmi'),
    ('Delta_temp', '°C (x10)', 0.1, '°C', 'sensor water temp delta'),
    ('Set_temperatura', '°C (x10)', 0.1, '°C', 'sp entering water temp'),
    ('Portata_attiva', 'm3/h (x10)', 0.1, 'm³/h', 'sensor water flow'),
    ('Portata_1 / Portata_2', 'm3/h (x50)', 0.02, 'm³/h', 'sensor water flow'),
    ('Portata_1_hmi / Portata_2_hmi', 'm3/h (x10)', 0.1, 'm³/h', 'sensor water flow hmi'),
    ('Pos_valvola1 / Pos_valvola_2', 'raw analog counts', '', '%', 'sensor valve water', 'unresolved',
     'Raw analog position feedback, not % x100 as schneider.md states (x0.01 reads about 7 points high). Fitted against Posizione_ty141 / ty142 at p5, p50 and p95 in both months: '
     'valve 1 % = (raw - 2137) / (9952 - 2137) x 100; valve 2 % = (raw - 2207) / (9975 - 2207) x 100 (the Min_ana_pos / Max_ana_pos registers). '
     'No single multiplier applies, so multiply_by is blank. Deploy Posizione_ty141 / ty142 as the valve position.'),
    ('Posizione_ty141 / ty142', '%', 1, '%', 'sensor valve water'),
    ('Out_pid_val', '(raw)', 1, 'unitless', 'cmd valve water pid'),
    ('Out_pid_pompe', '(raw)', 1, 'unitless', 'cmd pump pid'),
    ('Rif_inverter', '% (x100)', 0.01, '%', 'cmd pump vfd speed'),
    ('In_marcia_p101..p104 / P10x_in_marcia', '(bool int)', 1, '', 'sensor pump run'),
    ('P10x_fault', '(bool int)', 1, '', 'sensor pump alarm'),
    ('Alm_* (e.g. Alm_max_t_mandata, Alm_min_portata, Alm_TY141)', '(bool int)', 1, '', 'sensor alarm', 'documented',
     'Stands for one point per alarm bit; each deploys through the alarm slot (multi-instance, like the pumps).'),
    ('Allarme_on', '(bool int)', 1, '', 'sensor alarm summary', 'documented',
     'Summary alarm of the loop controller. summary: custom marker that selects the summaryAlarm slot.'),
    ('Max_t_mandata / Min_t_mandata / Max_t_ritorno', '°C (x10)', 0.1, '°C', 'sp water temp alarm limit'),
    ('Ore_lavoro_p10x', 'hours (documented) but counts MINUTES (equals Min_lavoro_p10x, step 4)', 1/60, 'h', 'sensor pump run hisTotalized'),
    ('V_ore_tot_p10x', 'hours', 1, 'h', 'sensor pump run hisTotalized'),
]:
    conf, own = more or ('documented', '')
    P(S, 'RDHx water loop (panels Q101, Q102)', 'PLC_PLC_Q101.' + native, unit, sc, hu, tags, conf,
      (own + ' ' if own else '') + 'schneider.md. mandata = supply to the doors (entering the RDHx), ritorno = return (leaving). Metric set changes between months. hmi, pid, limit: custom markers.')
E(S, 'electrical panels and meters (qe-cdz-1, qe-cdz-2, smartlink_180/181 ...)', 'elec panel / ac elec meter submeter', 'panel column -> elec-panel; device column (i10, i11 ...) -> circuit with ac-elec-meter points; elecRef->panel',
  'Logics Modbus multimeters, ~61 s. 53 devices on 4 panels in 22-01. qe-cdz = CRAC panels.')
# Voltage location on the logics meters, from the values each panel reports.
# Tensione is a single unlabelled register that reads line-to-line on every
# panel: it is the representative line-to-line value (tag lineAvg), not L1-L2.
_TENSIONE_LOC = ('Single unlabelled voltage register. It reads 384-407 V on every panel that reports it, which is line-to-line, so it is taken as the representative '
                 'line-to-line value and deploys through lineToLineAvgVoltage. A panel whose single register read about 221 V would be line-to-neutral and would use '
                 'lineAvgVoltage; none does in the acquired months (the smartlink panels, about 221 V, report Volt1-3). The generator picks per panel from the data.')
# The mapping of Volt1-3 shows the line-to-neutral slots; which slots a panel
# deploys through depends on the values it reports.
_VOLT123_LOC = ('Voltage location differs by panel: Volt1-3 on the qe-cdz and qe-pc panels read about 400 V, which is line-to-line, so deploy them through '
                'l1l2/l2l3/l3l1Voltage; Volt1-3 on the smartlink panels read about 221 V, which is line-to-neutral, so deploy them through l1/l2/l3Voltage. '
                'The generator selects per panel from the data.')
# Optional 6th field: a note for that row only.
for native, unit, sc, hu, tags, *more in [
    ('Potenza_attiva / Potenza', 'kW', 1, 'kW', 'sensor elec ac active power'),
    ('Corrente', 'A', 1, 'A', 'sensor elec ac current'),
    ('Corrente_L1 / L2 / L3', 'A', 1, 'A', 'sensor elec ac current lineCurrent:"L1"|"L2"|"L3"'),
    ('Tensione', 'V', 1, 'V', 'sensor elec ac volt lineAvg', _TENSIONE_LOC),
    ('Volt1 / Volt2 / Volt3', 'not stated', 1, 'V', 'sensor elec ac volt phaseVolt:"L1-N"|"L2-N"|"L3-N"', _VOLT123_LOC),
    ('Fattore_di_potenza', 'COS', 1, 'pf', 'sensor elec ac pf'),
    ('Frequenza', 'Hz', 1, 'Hz', 'sensor elec ac freq'),
    ('Energia', 'kWh', 1, 'kWh', 'sensor elec ac active energy hisTotalized'),
    ('Mw', 'MW', 1000, 'kW', 'sensor elec ac active power'),
    ('Mwh', 'MWh', 1000, 'kWh', 'sensor elec ac active energy hisTotalized'),
    ('Mvar', 'MVAR', 1000, 'kVAR', 'sensor elec ac reactive power'),
    ('Mvarh', 'MVARh', 1000, 'kVARh', 'sensor elec ac reactive energy hisTotalized'),
    ('Tot', 'kW', 1, 'kW', 'sensor elec ac active power total siteMeter'),
    ('Tot_ict', 'kW', 1, 'kW', 'sensor elec ac active power total itLoad'),
    ('Tot_cdz', 'kW', 1, 'kW', 'sensor elec ac active power total crac'),
    ('Tot_chiller', 'kW', 1, 'kW', 'sensor elec ac active power total chiller'),
    ('Tot_qpompe', 'kW', 1, 'kW', 'sensor elec ac active power total pump'),
    ('Tot_servizi', 'kW', 1, 'kW', 'sensor elec ac active power total auxiliary'),
    ('Pue / pue', '(ratio)', 1, 'unitless', 'sensor pue efficiency'),
    ('Dcie', '(ratio)', 1, 'unitless', 'sensor dcie efficiency'),
    ('Bad_values / Comlost / Status', 'flag', 1, '', 'sensor alarm dataQuality'),
]:
    P(S, 'electrical panels and meters', native, unit, sc, hu, tags, 'inferred' if unit == 'not stated' else 'documented',
      (more[0] + ' ' if more else '') + 'logics.md. Totals (Tot*) are facility-level and belong on a site-level meter/rollup equip. Watch pue outliers.')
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
    ('cool-flow', 'not stated (130, max 180)', 0.01, 'm³/h', 'sensor water flow primary', 'inferred'),
    ('cool-valve', 'not stated (1000..10000)', 0.01, '%', 'sensor valve water', 'inferred'),
    ('cool-power', 'not stated (median 810)', 0.01, 'kW (removed heat)', 'sensor water cool power', 'inferred'),
    ('rcu-power', 'not stated (median 130)', 0.001, 'kW', 'sensor elec ac active power', 'inferred'),
]:
    P(S, 'rack cooling unit', 'rackN.' + native, nunit, sc if sc is not None else '', hu, tags, conf,
      'Units undocumented in the readme; scales inferred from value ranges (warm-water inlet ~40 °C, setpoint 45 °C). cool-flow (x0.01 m³/h, primary side) and cool-power (x10 W) checked by heat balance: cool-power = 1.15 x flow x primary delta-T on all racks (step 4 cooling). Confirm before use. primary/secondary are custom markers (Xeto: primaryLoop/secondaryLoop).')
for native, tags in [('powerA01..A05 / B01..B05 / C01..C05', 'sensor elec ac active power'),
                     ('pb-powerA / pb-powerB / pb-powerC', 'sensor elec ac active power'),
                     ('cs1-power / cs2-power', 'sensor elec ac active power')]:
    P(S, 'rack PDU / power channels', 'rackN.' + native, 'not stated (W assumed)', 0.001, 'kW', tags, 'inferred',
      'DCDB PDU plugin. powerXnn read as 15 PDU channels (A/B/C x 01..05); pb- as power-bus phases A/B/C; cs as chassis supplies. Meaning of letters inferred, not documented.')

# ---------------------------------------------------------------- Kasetsart
S = 'Kasetsart DC energy (raw.githubusercontent.com/cchantra/energydata power_test.csv.gz)'
E(S, 'CRAC power meters (ADB1_CRAC3, ADB1_CRAC4)', 'ac elec meter submeter', 'equipRef->crac (electrical meter of the CRAC)', 'Circutor 3-phase meters, ~15 s; dev_name column.')
E(S, 'rack load-centre meters (UDB1_ULC_5, UDB2_ULC_6)', 'ac elec meter submeter', 'elecRef->UPS distribution board; feeds racks', 'ULC = UPS load centre feeding racks (per paper).')
# (native name, native unit, multiply_by, target unit, Haystack 4 tags).  The x0.01 on
# Cos_L1..L3 converts % to a power-factor fraction; THD stays in % (x1).
# The meters report true power factor (*_Power_Factor) and cos-phi (Cos_*,
# Threephase_Cos) as separate registers; cos-phi rows carry the custom marker
# `displacement` (Xeto: elecPfDisplacement).
for native, unit, sc, hu, tags in [
    ('Active_Threephase_Power', 'kW (inferred: CRAC4 p50 19.4 = sum of L1..L3 kW)', 1, 'kW', 'sensor elec ac active power'),
    ('L1_Active_Power / L2_ / L3_', 'kW (inferred: p50 5.96-7.28 on CRAC4)', 1, 'kW', 'sensor elec ac active power phasePower:"L1"|"L2"|"L3"'),
    ('Apparent_threephase_power', 'kVA (inferred: p50 21.0)', 1, 'kVA', 'sensor elec ac apparent power'),
    ('L1_Apparent_Power / L2 / L3', 'VA (inferred: p50 7840 on CRAC4; multiply 0.001 for kVA)', 0.001, 'kVA', 'sensor elec ac apparent power phasePower:"L1"|"L2"|"L3"'),
    ('L1_Inductive_Power / L2 / L3', 'var (inferred: p50 2520; multiply 0.001 for kVAR)', 0.001, 'kVAR', 'sensor elec ac reactive power phasePower:"L1"|"L2"|"L3" inductive'),
    ('L1_Capacitive_Power / L2 / L3', 'var (inferred: p50 2520; multiply 0.001 for kVAR)', 0.001, 'kVAR', 'sensor elec ac reactive power phasePower:"L1"|"L2"|"L3" capacitive'),
    ('Inductive_Threephase_power', 'kvar (inferred: p50 7.04)', 1, 'kVAR', 'sensor elec ac reactive power inductive'),
    ('Capacitive_Threephase_Powe', 'kvar (inferred: p50 7.04)', 1, 'kVAR', 'sensor elec ac reactive power capacitive'),
    ('L1_Current / L2_Current / L3_Current', 'A', 1, 'A', 'sensor elec ac current lineCurrent:"L1"|"L2"|"L3"'),
    ('Neutral_Current_N', 'A', 1, 'A', 'sensor elec ac current neutral'),
    ('L1_Phase_voltage / L2 / L3', 'V', 1, 'V', 'sensor elec ac volt phaseVolt:"L1-N"|"L2-N"|"L3-N"'),
    ('L1L2_Voltage / L2L3_Voltage / L3L1_Voltage', 'V', 1, 'V', 'sensor elec ac volt lineVolt:"L1-L2"|"L2-L3"|"L3-L1"'),
    ('Threephase_Power_Factor', '(ratio; negative on ULC meters)', 1, 'pf', 'sensor elec ac pf'),
    ('Threephase_Cos', '(ratio; negative on ULC meters)', 1, 'pf', 'sensor elec ac pf displacement'),
    ('L1_Power_Factor / L2_Power_Factor / L3Power_Factor', '(ratio; signed)', 1, 'pf', 'sensor elec ac pf phasePf:"L1"|"L2"|"L3"'),
    ('Cos_L1 / Cos_L2 / Cos_L3', '% (inferred: p50 92-97; multiply 0.01)', 0.01, 'pf', 'sensor elec ac pf displacement phasePf:"L1"|"L2"|"L3"'),
    ('L1_Frequency', 'Hz', 1, 'Hz', 'sensor elec ac freq'),
    ('L1/L2/L3_voltage__THD, L1/L2/L3_current__THD', '% (inferred: not documented; values 0.08-2.4)', 1, '%', 'sensor elec ac volt|current thd'),
    ('Consumed_active_energy_kW (+ _W)', 'kWh (+ Wh remainder)', 1, 'kWh', 'sensor elec ac active energy hisTotalized'),
    ('Maximum_demand_kW_III', 'kW', 1, 'kW', 'sensor elec ac active demand'),
    ('Maximum_demand_kVA_III', 'kVA', 1, 'kVA', 'sensor elec ac apparent demand'),
    ('Maximum_demand_I_L1 / I_L2 / I_L3', 'A', 1, 'A', 'sensor elec ac current demand lineCurrent:"L1"|"L2"|"L3"'),
    ('Maximum_demand_I_AVG', 'A', 1, 'A', 'sensor elec ac current demand lineAvg'),
]:
    P(S, 'CRAC / load-centre meters', native, unit, sc, hu, tags, 'inferred' if 'inferred' in unit else 'documented',
      'Column names as in power_test.csv.gz. Polled every 30-31 s or 45-46 s per meter (not ~15 s). 2.3-2.7 % of rows are register-shifted. PF sign negative on ULC meters (CT orientation). Per-phase columns use VA/var/% while three-phase columns use kVA/kvar/fraction.')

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
    ('Power Usage Effectiveness', '-', 1, 'unitless', 'sensor pue efficiency'),
]:
    P(S, 'cooling loop / facility', native, unit, sc, hu, tags, 'documented', 'Units from row 2 of sheet Frontier2023. Total Power and PUE are derived.')

# ---------------------------------------------------------------- Google
S = 'Google PowerData2019 (gs://powerdata_2019)'
E(S, 'power domain ("pdu" in Google terms: ~300-2,800 machines incl. floor cooling)', 'elec panel powerDomain', 'cell column + pdu column -> equip; machine_to_pdu_mapping -> servers', 'Not a rack PDU. Model as a large elec-panel with custom powerDomain marker.')
P(S, 'power domain', 'measured_power_util', 'fraction of domain capacity [0,1]', 100, '%', 'sensor elec ac active power utilization', 'documented', 'Normalised; no absolute kW. 5 min. time = microseconds from trace start.')
P(S, 'power domain', 'production_power_util', 'fraction [0,1]', 100, '%', 'sensor elec ac active power utilization production', 'documented', '')
P(S, 'power domain', 'bad_measurement_data / bad_production_power_data', 'bool', 1, '', 'sensor dataQuality', 'documented', '')



# ---------------------------------------------------------------- Xeto 5 mapping
# Rule-based translation of each row's Haystack 4 tags to a Project Haystack
# Xeto 5 spec or to a spec in the draft lib com.example.dchall.  The authority
# for which spec names, marker names and unit symbols exist is xeto-vocab.csv,
# exported from the target SkySpark (columns name, kind, lib, qname).

# A. Vocabulary from the target SkySpark (hard error if missing)
try:
    _vf = open('xeto-vocab.csv', newline='')
except OSError:
    sys.exit('xeto-vocab.csv not found in the working directory: export it from the target SkySpark first')
VOCAB = {k: set() for k in ('spec', 'global', 'unit')}
for row in csv.DictReader(_vf):
    VOCAB[row['kind']].add(row['name'])
_vf.close()
_DEFINED = VOCAB['global']

# Equip templates and their point slots, read from the validated lib source.
# xeto_slot is the slot a row deploys through; its qname is the `spec` tag of
# the deployed point (instantiate through the template with {graph, useSlotSpec}).
LIB = 'com.example.dchall'
_LIB_SRC = f'{OUT}/xeto-draft/{LIB}/equips.xeto'

def read_templates(path):
    """{template: {slot: {'type', 'notHaystack', 'markers', 'unit'}}} for specs with a points query."""
    try:
        lines = open(path, encoding='utf-8').read().split('\n')
    except OSError:
        sys.exit(f'{path} not found: the validated lib source is needed for xeto_slot')
    out, tpl, in_points, slot = {}, None, False, None
    for ln in lines:
        m = re.match(r'^([A-Z][A-Za-z0-9]*): [A-Za-z0-9]+(?: <[^>]*>)? \{$', ln)
        if m:
            tpl, in_points, slot = m.group(1), False, None
            continue
        if tpl is None:
            continue
        if ln == '}':
            tpl = None
        elif ln == '  points: Query {':
            in_points = True; out[tpl] = {}
        elif in_points and ln == '  }':
            in_points = False
        elif in_points and ln.strip().startswith('//'):
            continue                             # doc comment on a slot
        elif in_points:
            m = re.match(r'^    ([a-z][A-Za-z0-9]*): ([A-Z][A-Za-z0-9]*)\?( <notHaystack>)?( \{)?$', ln)
            if m:
                out[tpl][m.group(1)] = {'type': m.group(2), 'notHaystack': bool(m.group(3)), 'markers': set(), 'unit': ''}
                slot = m.group(1) if m.group(4) else None
            elif slot and ln == '    }':
                slot = None
            elif slot:
                m = re.match(r'^      ([a-z][A-Za-z0-9]*)(?:: (.+))?$', ln)
                if not m:
                    sys.exit(f'{path}: cannot parse slot line {ln!r}')
                if m.group(2) is None:
                    out[tpl][slot]['markers'].add(m.group(1))
                elif m.group(1) == 'unit':
                    out[tpl][slot]['unit'] = m.group(2).strip('"')
            elif ln.strip():
                sys.exit(f'{path}: cannot parse points line {ln!r}')
    if not out:
        sys.exit(f'{path}: no equip templates found')
    return out

TEMPLATES = read_templates(_LIB_SRC)
# Templates whose power-factor slots state the scope (ph.elec::ElecPfScope).
# ph.elec reads a power factor with no scope as true power factor, so
# elecPfTrue is only stated where the template states it.
_PF_SCOPED = {t for t, slots in TEMPLATES.items() if any('elecPfTrue' in sl['markers'] for sl in slots.values())}

# Qualities the lib states only in a slot's name, not in its markers (lib 0.4.0:
# RearDoorHxLoop.alarm and .summaryAlarm have the same type and no markers).
# Among the slots that match a row by type and markers, those whose name starts
# with the word are taken only by rows carrying the Haystack 4 tag of that name;
# rows without the tag take the others.
SLOT_QUALIFIERS = ['summary']

def slot_for(equip, spec, markers, tags=()):
    """Slots of template `equip` whose type and marker set equal the row's.

    Returns (slot names, reason, closest slot of the same type).  A row that stands for several points
    (L1|L2|L3, or two specs) must find a slot for every one of them.  No fuzzy
    matching: a difference in markers leaves the slot blank and is reported.
    """
    slots = TEMPLATES.get(equip)
    if slots is None:
        return [], '', ''                       # bare ph:: type: no template
    nh = spec.endswith(' <notHaystack>')
    types = [s.strip() for s in spec.replace(' <notHaystack>', '').split(' | ')]
    toks = markers.replace(',', ' ').split()
    fixed = {x for x in toks if '|' not in x}
    alts = [x.split('|') for x in toks if '|' in x]
    combos = [fixed | set(c) for c in itertools.product(*alts)]
    found, missing = [], 0
    for ty in types:
        for ms in combos:
            hits = [n for n, s in slots.items() if s['type'] == ty and s['notHaystack'] == nh and s['markers'] == ms]
            for q in SLOT_QUALIFIERS:
                named = [h for h in hits if h.startswith(q)]
                if named:
                    hits = named if q in tags else [h for h in hits if h not in named]
            found += [h for h in hits if h not in found]
            missing += not hits
    if found and not missing:
        return found, '', ''
    same_type = [n for n, s in slots.items() if s['type'] in types and s['notHaystack'] == nh]
    if found:
        return [], 'only some of the points this row stands for have a slot', ' | '.join(found)
    if not same_type:
        return [], f'no slot of this type in {equip}', ''
    want = fixed | {a for alt in alts for a in alt}
    near = max(same_type, key=lambda n: (len(slots[n]['markers'] & want), -len(slots[n]['markers'] ^ want)))
    plus, minus = sorted(slots[near]['markers'] - want), sorted(want - slots[near]['markers'])
    diff = '; '.join(x for x in ['slot adds ' + ' '.join(plus) if plus else '', 'row adds ' + ' '.join(minus) if minus else ''] if x)
    # the closest slot is a hint only, and only when it is at most two markers away
    return [], f'no slot with these markers in {equip}', f'{near} ({diff})' if len(plus) + len(minus) <= 2 else ''

EQUIP_X = [('CRAC power meters', 'ThreePhaseMeter'), ('CRAC / load-centre meters', 'ThreePhaseMeter'), ('subloop', 'ph::HeatExchanger'), ('outlet', 'RackPduOutlet'), ('rPDU', 'RackPdu'), ('rack PDU', 'RackPdu'), ('power channels', 'RackPdu'),
           ('CRAC', 'DxCrac'), ('RDHx', 'RearDoorHxLoop'), ('rack cooling unit', 'RackCoolingUnit'),
           ('weather', 'ph::WeatherStation'), ('cooling loop', 'ph::HeatExchanger'), ('power domain', 'ph::ElecPanel'),
           ('building line meter', 'ThreePhaseMeter'), ('panels and meters', 'ThreePhaseMeter'), ('load-centre', 'ThreePhaseMeter'),
           ('data hall', 'ph::DataCenter'), ('rack', 'DcRack')]

def xeto_equip(equip):
    for k, v in EQUIP_X:
        if k.lower() in equip.lower():
            return v
    return 'ph::Equip'

# B. Electrical builder
# 'condenser' added to the prompt's list so condenser-fan power stays distinct from evaporator-fan power
EXTRAS = ['compressor', 'evaporator', 'condenser', 'fan', 'itLoad', 'auxiliary', 'crac', 'chiller', 'pump', 'dehumidifier']
LINES = 'elecL1|elecL2|elecL3'
LINE_TO_LINE = 'elecL1L2|elecL2L3|elecL3L1'
# locations a spec name can encode (the composed name then carries no location marker)
NAME_LOC = {'neutral': 'Neutral', 'elecLineAvg': 'LineAvg', 'elecLineToLineAvg': 'LineToLineAvg'}

def _join(*parts):
    return ' '.join(p for p in parts if p)

# Haystack 4 tags that are never carried onto a Xeto marker list: point / his
# are implied by the spec, and ph `load` is a chiller load-factor marker, not a
# generic "output" marker.
_NOT_MARKERS = {'point', 'his', 'load'}

def _generic(T, *drop):
    return ' '.join(sorted(T - _NOT_MARKERS - set(drop)))

def elec_spec(T, vals, equip=''):
    extras = ' '.join(m for m in EXTRAS if m in T)
    direction = 'export' if ('capacitive' in T or 'leading' in T) else 'import'
    if 'neutral' in T:
        loc = 'neutral'
    elif ('lineAvg' in T and 'current' in T) or 'phaseAvg' in T:
        loc = 'elecLineAvg'
    elif 'lineAvg' in T and 'volt' in T:
        loc = 'elecLineToLineAvg'
    elif 'lineVolt' in vals:
        loc = LINE_TO_LINE
    elif any(k in vals for k in ('lineCurrent', 'phaseVolt', 'phasePower', 'phasePf')):
        loc = LINES
    else:
        loc = 'total'
    total = 'Total' if loc == 'total' else ''

    # frequency: ElecAcFreqSensor has no location slot
    if 'freq' in T:
        return 'ElecAcFreqSensor', extras
    # THD: one quality sensor per measured quantity.  A THD reading is per line,
    # so with no location tag the location defaults to the lines (keeps the
    # Kasetsart L1/L2/L3 THD row as it was).
    if 'thd' in T:
        specs = ([s for q, s in (('volt', 'ElecAcQualityVoltageSensor'), ('current', 'ElecAcQualityCurrentSensor')) if q in T]
                 or ['ElecAcQualityVoltageSensor'])
        return ' | '.join(specs), _join('elecThd', LINES if loc == 'total' else loc, extras)
    if 'pf' in T:
        # cos-phi is displacement power factor; anything else is true power factor
        scope = 'elecPfDisplacement' if 'displacement' in T else 'elecPfTrue' if equip in _PF_SCOPED else ''
        if loc == 'total' and 'ElecAcTotalPfSensor' in VOCAB['spec']:
            return 'ElecAcTotalPfSensor', _join(scope, extras)
        return 'ElecAcPfSensor', _join(loc, scope, extras)
    if 'demand' in T and 'current' in T:
        cand = 'ElecAc' + total + 'CurrentDemandSensor'
        if loc == 'total' and cand in VOCAB['spec']:
            return cand, extras
        return 'ElecAcCurrentDemandSensor', _join(loc, extras)
    if 'current' in T or 'volt' in T:
        q = 'Current' if 'current' in T else 'Voltage'
        cand = 'ElecAc' + NAME_LOC.get(loc, '') + 'Rms' + q + 'Sensor'
        if loc in NAME_LOC and cand in VOCAB['spec']:
            return cand, extras
        # the Rms anchor needs a location marker; a single-phase voltage with
        # no location tag keeps elecL1 (line to neutral)
        locm = 'elecL1' if (q == 'Voltage' and loc == 'total') else loc
        return 'ElecAcRms' + q + 'Sensor', _join(locm, extras)
    kind = 'Energy' if 'energy' in T else 'Demand' if 'demand' in T else 'Power' if 'power' in T else None
    if kind is None:
        return 'NumberPoint <notHaystack>', _generic(T)
    quantity = 'Reactive' if 'reactive' in T else 'Apparent' if 'apparent' in T else 'Active'
    has_dir = not (quantity == 'Apparent' and kind in ('Power', 'Energy'))
    cand = 'ElecAc' + total + (direction.title() if has_dir else '') + quantity + kind + 'Sensor'
    if loc == 'total' and cand in VOCAB['spec']:
        return cand, extras
    return 'ElecAc' + quantity + kind + 'Sensor', _join(direction if has_dir else '', loc, extras)

def xeto_spec(tags, equip=''):
    T = set(tagset(tags)); vals = dict(x.split(':', 1) for x in tags.split() if ':' in x)
    if 'elec' in T:
        # normalised utilisation is not an electrical quantity spec
        if 'utilization' in T:
            return 'NumberPoint <notHaystack>', 'sensor elec power ' + ' '.join(m for m in ['production', 'utilization'] if m in T)
        return elec_spec(T, vals, equip)
    if 'weather' in T:
        for k, v in [('dewPoint', 'WeatherDewPointPoint'), ('humidity', 'WeatherHumidityPoint'), ('pressure', 'WeatherAtmosphericPressurePoint'),
                     ('wind', 'WeatherWindSpeedPoint'), ('cloudage', 'WeatherCloudagePoint'), ('temp', 'WeatherTempPoint')]:
            if k in T: return v, ''
    if 'dataQuality' in T:
        return 'DataQualityFlag', ''            # lib spec: BoolPoint <notHaystack> {sensor, dataQuality}
    if 'cool' in T and 'power' in T:            # removed / waste heat is thermal power, not electrical
        return 'NumberPoint <notHaystack>', _generic(T | {'thermal'}, 'efficiency')
    if {'pue', 'dcie', 'pid', 'limit'} & T:
        return 'NumberPoint <notHaystack>', _generic(T, 'efficiency')
    if 'refrig' in T:
        sec = next((s for s in ['suction', 'discharge', 'liquid', 'expansion'] if s in T), '')
        return ('RefrigTempSensor' if 'temp' in T else 'RefrigPressureSensor'), sec
    if 'air' in T and ('temp' in T or 'humidity' in T):
        h = 'humidity' in T; sp = 'sp' in T
        if 'rackFront' in T or 'rackBack' in T:
            return ('RackAirHumiditySensor' if h else 'RackAirTempSensor'), ', '.join(m for m in ['rackFront', 'rackBack', 'rackTop', 'rackMiddle', 'rackBottom'] if m in T)
        if 'remote' in T: return ('RemoteAirHumiditySensor' if h else 'RemoteAirTempSensor'), ''
        if 'outside' in T: return ('OutsideAirHumiditySensor' if h else 'OutsideAirTempSensor'), ''
        if 'return' in T:
            if h: return ('DuctAirHumiditySp' if sp else 'DuctAirHumiditySensor'), 'return'
            return ('ReturnAirTempSp' if sp else 'ReturnAirTempSensor'), ''
        if 'discharge' in T:
            if h: return ('DischargeAirHumiditySp' if sp else 'DischargeAirHumiditySensor'), ''
            return ('DischargeAirTempSp' if sp else 'DischargeAirTempSensor'), ''
        return ('NumberPoint <notHaystack>', _generic(T)) if h else (('AirTempSp' if sp else 'AirTempSensor'), '')
    if 'air' in T and 'velocity' in T: return 'NumberPoint <notHaystack>', 'sensor air velocity discharge'
    if 'air' in T and 'pressure' in T:
        if 'filter' in T: return 'AirPressureSensor', 'filter delta'                       # C3
        if 'differential' in T: return 'NumberPoint <notHaystack>', 'sensor air pressure delta'
        return 'DischargeAirPressureSensor', ''   # sugar for DuctAirPressureSensor {discharge}
    loop = 'primaryLoop' if 'primary' in T else 'secondaryLoop' if 'secondary' in T else ''
    if 'water' in T and 'temp' in T:
        sec = 'entering' if 'entering' in T else 'leaving' if 'leaving' in T else ''
        if 'economizer' in T: return 'WaterTempSensor', 'cool'                             # C1
        if 'delta' in T: return 'NumberPoint <notHaystack>', 'sensor water temp delta'     # C7 (unit in D)
        if not sec: return 'WaterTempSensor', ''
        return ('PipeWaterTempSp' if 'sp' in T else 'PipeWaterTempSensor'), ', '.join(x for x in [sec, loop, 'avg' if 'avg' in T else ''] if x)
    if 'water' in T and 'pressure' in T:
        return 'PipeWaterPressureSensor', ', '.join(x for x in ['entering' if 'entering' in T else 'leaving', 'secondaryLoop' if 'secondary' in T else ''] if x)
    if 'water' in T and 'flow' in T:
        return 'PipeWaterFlowSensor', ', '.join(x for x in ['entering', loop, 'total' if 'total' in T else ''] if x)
    if 'valve' in T:   # C1: free cooling -> cool; carry through cool / reheat / heat
        return 'WaterValveModulatingSensor', ' '.join(m for m in ('cool', 'reheat', 'heat') if m in T or (m == 'cool' and 'economizer' in T))
    if 'fan' in T and 'speed' in T: return 'DischargeFanSpeedModulatingCmd', ''
    if 'pump' in T and 'run' in T and 'hisTotalized' in T: return 'RuntimeSensor', ''     # C4
    if 'pump' in T and 'run' in T: return 'MotorRunSensor', ''                             # C4 (equip carries pump, C6)
    if 'pump' in T and 'speed' in T: return 'MotorSpeedModulatingCmd', 'pump'
    if 'pump' in T and 'alarm' in T: return 'AlarmSensor', 'motor'                         # C5
    if 'alarm' in T: return 'CoolingAlarmSensor', ''
    if 'compressor' in T and 'load' in T: return 'CoolModulatingSensor', 'compressor'
    if 'reheat' in T and 'load' in T: return 'HeatModulatingSensor', 'reheat'              # C2
    if 'economizer' in T and 'enable' in T: return 'BoolPoint <notHaystack>', 'sensor cool enable'  # C1
    return 'NumberPoint <notHaystack>', _generic(T)

# Keep only markers defined in the target SkySpark vocabulary.  Undefined
# markers are dropped and noted; the point's dis name carries that meaning.
def keep_defined(markers):
    out, dropped = [], []
    for part in re.split(r'(\s*,\s*|\s+)', markers):
        tok = part.strip(', ')
        alts = tok.split('|') if tok else []
        if alts and all(re.fullmatch(r'[a-z][A-Za-z0-9]*', a) for a in alts) and not all(a in _DEFINED for a in alts):
            dropped.append(tok); continue
        out.append(part)
    s = re.sub(r'\s+', ' ', ''.join(out)).strip(' ,')
    s = re.sub(r'\s*,\s*,', ',', s)
    return s, ' '.join(dropped)

# D. Unit normalisation helper
def norm_unit(u, T):
    u = u.strip()
    if u.endswith('?'):                       # unit not known (e.g. 'Pa?')
        return ''
    u = re.sub(r'\s*\(.*\)\s*$', '', u)       # drop trailing annotation, e.g. 'kW (removed heat)'
    if u == 'h':
        u = 'hr'
    if u in ('var', 'kvar'):
        u = 'kVAR'
    if 'delta' in T and u == '°C':
        u = 'Δ°C'
    return u

# Markers the rules emit that are known not to be Haystack globals.  Any other
# marker missing from the vocabulary means the export is incomplete: fail
# rather than silently dropping it.
EXPECTED_DROPS = {'adjusted', 'pid', 'limit', 'utilization', 'production'}
_dropped_all = set()
_slot_gaps = []

for r in points:
    r['xeto_equip'] = xeto_equip(r['equip'])
    T = set(tagset(r['point_tags']))
    if (T & {'itLoad', 'pue', 'dcie', 'auxiliary', 'siteMeter'} or (r['source'].startswith('CINECA') and r['native_name'].startswith(('Tot', 'Pue', 'Dcie')))
            or ('Frontier' in r['source'] and 'elec' in T)):
        r['xeto_equip'] = 'HallPowerRollup'
    if r['source'].startswith('CINECA') and 'pump' in T and ('run' in T or 'alarm' in T):   # C6
        r['xeto_equip'] = 'RdhxLoopPump'
    s, m = xeto_spec(r['point_tags'], r['xeto_equip'])
    m, dropped = keep_defined(m)
    _dropped_all.update(dropped.split())
    if dropped:
        r['notes'] = (r['notes'] + ' ' if r['notes'] else '') + f'Xeto: marker(s) {dropped} not in xeto-vocab.csv globals, dropped; use dis to carry the meaning.'
    r['xeto_spec'] = s
    r['xeto_markers'] = m
    names, why, near = slot_for(r['xeto_equip'], s, m, T)
    r['xeto_slot'] = ' | '.join(f"{LIB}::{r['xeto_equip']}.points.{n}" for n in names)
    if r['xeto_equip'] in TEMPLATES and not names:
        _slot_gaps.append(dict(source=r['source'].split(' (')[0], native_name=r['native_name'], xeto_equip=r['xeto_equip'],
                               xeto_spec=s, xeto_markers=m, reason=why, closest_slot_of_same_type=near))
    # D. units and confidence
    r['haystack_unit'] = norm_unit(str(r['haystack_unit']), T)
    # 'unresolved' only where the documented unit is contradicted by the observed
    # values.  A unit that is merely 'not stated' but whose scale was inferred
    # and confirmed (LRZ, CINECA Volt1-3) keeps 'inferred'.
    if 'unresolved' in r['native_unit'] or r['native_name'].startswith(('PS-', 'DPS')):
        r['confidence'] = 'unresolved'

# F. Self-check against the target vocabulary
_errors = []
for r in points:
    for alt in r['xeto_spec'].replace(' <notHaystack>', '').split(' | '):
        if alt.strip() not in VOCAB['spec']:
            _errors.append(f"spec {alt.strip()!r} not in vocab: {r['native_name']}")
    for tok in r['xeto_markers'].replace('|', ' ').replace(',', ' ').split():
        if tok not in VOCAB['global']:
            _errors.append(f"marker {tok!r} not in vocab: {r['native_name']}")
    if r['haystack_unit'] != '' and r['haystack_unit'] not in VOCAB['unit']:
        _errors.append(f"unit {r['haystack_unit']!r} not in vocab: {r['native_name']}")
    # ph::NumberPoint requires a unit (use 'unitless' for dimensionless values).
    # The only exemption is a point whose unit is genuinely unknown (confidence
    # 'unresolved'): it cannot be instantiated until the unit is settled.
    if r['xeto_spec'].startswith('NumberPoint') and r['haystack_unit'] == '' and r['confidence'] != 'unresolved':
        _errors.append(f"NumberPoint with a blank unit: {r['native_name']}")
    if 'load' in r['xeto_markers'].replace('|', ' ').replace(',', ' ').split():
        _errors.append(f"`load` on a Xeto marker list: {r['native_name']}")
for r in points:
    for q in filter(None, r['xeto_slot'].split(' | ')):
        pre = f"{LIB}::{r['xeto_equip']}.points."
        if not q.startswith(pre):
            _errors.append(f"xeto_slot {q!r} does not belong to xeto_equip {r['xeto_equip']!r}: {r['native_name']}")
        elif q[len(pre):] not in TEMPLATES.get(r['xeto_equip'], {}):
            _errors.append(f"xeto_slot {q!r} is not a slot in the lib source: {r['native_name']}")
        else:
            # a slot that fixes a unit must get that unit from the crosswalk
            su = TEMPLATES[r['xeto_equip']][q[len(pre):]]['unit']
            if su not in ('', r['haystack_unit']):
                _errors.append(f"unit {r['haystack_unit']!r} differs from slot {q[len(pre):]} {su!r}: {r['native_name']}")
# Shared slots.  A deployed equip has one point per slot, so two rows of one
# source may deploy through the same slot only when all but one of them are
# HMI copies (hmi tag) or the rows are a documented alias below.  Anything
# else is two different quantities on one slot (as true power factor and
# cos-phi were before lib 0.3.0, and the summary alarm and the alarm bits
# before 0.4.0) and fails.  A new entry starts as 'proposed' and is printed
# on every run until it is confirmed.
# (source prefix, native names, why the rows may share a slot, status)
SLOT_ALIASES = [
    ('NTU', {'SATHx Temp', 'SAT1 Temperature'},
     'two supply-air probes of the same CRAC', 'approved'),
    ('CINECA', {'Potenza_attiva / Potenza', 'Mw'},
     'active power; the register name depends on the meter model', 'approved'),
    ('CINECA', {'Energia', 'Mwh'},
     'active energy; the register name depends on the meter model', 'approved'),
    ('LRZ', {'rackN.powerA01..A05 / B01..B05 / C01..C05', 'rackN.pb-powerA / pb-powerB / pb-powerC', 'rackN.cs1-power / cs2-power'},
     'PDU channels, power-bus phases and chassis supplies, all read as rack PDU power (inferred)', 'approved'),
    # Found by this check in revision 5 and confirmed against the acquired data
    # (xeto-handoff/point-ranges.csv): the same sensor in several registers.
    ('CINECA', {'PLC_PLC_Q101.Portata_attiva', 'PLC_PLC_Q101.Portata_1 / Portata_2'},
     'Portata_attiva repeats the active flow sensor (same percentiles as Portata_2_hmi in both months)', 'approved'),
    ('CINECA', {'PLC_PLC_Q101.Pos_valvola1 / Pos_valvola_2', 'PLC_PLC_Q101.Posizione_ty141 / ty142'},
     'raw analog feedback and scaled % of the same valve position', 'approved'),
    ('CINECA', {'PLC_PLC_Q101.Ore_lavoro_p10x', 'PLC_PLC_Q101.V_ore_tot_p10x'},
     'the same run-hours counter, in minutes and in hours', 'approved'),
]
_by_slot = collections.defaultdict(list)
for r in points:
    for q in filter(None, r['xeto_slot'].split(' | ')):
        _by_slot[(r['source'], q)].append(r)
_alias_used = set()
for (src, q), rs in _by_slot.items():
    names = {r['native_name'] for r in rs if 'hmi' not in tagset(r['point_tags'])}
    if len(names) < 2:
        continue
    hit = [i for i, a in enumerate(SLOT_ALIASES) if src.startswith(a[0]) and names <= a[1]]
    if hit:
        _alias_used.update(hit)
    else:
        _errors.append(f"rows share slot {q.split('::')[1]} and are neither HMI copies nor a documented alias: {sorted(names)}")
for i, a in enumerate(SLOT_ALIASES):
    if i not in _alias_used:
        _errors.append(f'alias {sorted(a[1])} is listed but its rows do not share a slot')
for tok in sorted(_dropped_all - EXPECTED_DROPS):
    _errors.append(f'marker {tok!r} is emitted by the rules but is not a global in xeto-vocab.csv (incomplete export?)')
if not 172 <= len(points) <= 176:
    _errors.append(f'expected 172-176 point rows, got {len(points)}')
if _errors:
    print('SELF-CHECK FAILED:', *_errors, sep='\n  ')
    sys.exit(1)

# ---------------------------------------------------------------- write
# Target is Xeto 5 (decided 2026-11-28); Haystack 4 tags are kept for reference.
PCOLS = ['source', 'equip', 'native_name', 'native_unit', 'multiply_by', 'haystack_unit',
         'xeto_equip', 'xeto_spec', 'xeto_markers', 'xeto_slot', 'confidence', 'notes',
         'haystack4_point_tags', 'haystack4_nonstandard_tags']
for r in points:
    r['haystack4_point_tags'] = r.pop('point_tags')
    r['haystack4_nonstandard_tags'] = r.pop('nonstandard_tags')
for e in equips:
    e['xeto_equip'] = xeto_equip(e['equip']) if e['source'] != 'all' else {
        'site / hall': 'ph::Site', 'data hall': 'ph::DataCenter', 'rack': 'DcRack', 'rack PDU (rPDU)': 'RackPdu',
        'rPDU outlet': 'RackPduOutlet', 'IT device': 'ph::ServerComputer (or other ph::Device)'}.get(e['equip'], '')
    e['haystack4_equip_tags'] = e.pop('equip_tags')
    e['haystack4_nonstandard_tags'] = e.pop('nonstandard_tags')
ECOLS = ['source', 'equip', 'xeto_equip', 'refs', 'notes', 'haystack4_equip_tags', 'haystack4_nonstandard_tags']
with open(f'{OUT}/haystack-crosswalk.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=PCOLS); w.writeheader(); w.writerows(points)
with open(f'{OUT}/haystack-equip-model.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=ECOLS); w.writeheader(); w.writerows(equips)
# Rows whose equip has a template but which have no slot in it, and why
with open(f'{OUT}/xeto-slot-gaps.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['source', 'native_name', 'xeto_equip', 'xeto_spec', 'xeto_markers', 'reason', 'closest_slot_of_same_type'])
    w.writeheader(); w.writerows(_slot_gaps)
_filled = sum(1 for r in points if r['xeto_slot'])
_bare = sum(1 for r in points if r['xeto_equip'] not in TEMPLATES)
print(f'xeto_slot: {_filled} rows filled; {_bare} blank (bare ph:: equip, no template); {len(_slot_gaps)} blank (template has no matching slot, see xeto-slot-gaps.csv)')
print(f"shared slots: {sum(a[3] == 'approved' for a in SLOT_ALIASES)} approved alias groups; {sum(a[3] == 'proposed' for a in SLOT_ALIASES)} proposed, awaiting confirmation")
for a in SLOT_ALIASES:
    if a[3] == 'proposed':
        print(f'  {sorted(a[1])}: {a[2]}')
allns = sorted({t for r in points + equips for t in r['haystack4_nonstandard_tags'].split() if t})
print(len(points), 'point rows;', len(equips), 'equip rows')
print('markers dropped (not in vocabulary):', ' '.join(sorted(_dropped_all)) or 'none')
print('non-standard tags used:', ' '.join(allns))
