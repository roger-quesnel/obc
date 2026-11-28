# Haystack crosswalk (step 3)

**Target: Xeto 5 specs** (decided 2026-11-28). The `xeto_*` columns are the mapping to use; the `haystack4_*` columns keep the Haystack 4 tags for reference only. Rack air sensors use the custom `rackFace` / `rackHeight` choices.

Maps every native point in the acquired sources to Project Haystack tags, units and scale factors.
- `haystack-crosswalk.csv`: 175 point rows. Columns: source, equip, native_name, native_unit, multiply_by, haystack_unit, **xeto_equip, xeto_spec, xeto_markers, xeto_slot**, confidence, notes, then haystack4_point_tags and haystack4_nonstandard_tags (reference). Xeto specs without a `ph::` prefix are defined in the lib `xeto-draft/com.example.dchall/`, which holds the source Woolly compiled and validated in SkySpark (`com.example.dchall` 0.4.0; see its `CHANGELOG.md`).
- `haystack-equip-model.csv`: 23 equipment templates: equip, **xeto_equip**, refs, notes, then haystack4_equip_tags (reference).
- `changes.csv`: a running log of every changed cell: source, native_name, field, old, new, revision. Revision 1 is the rules rewrite (commit `e2703a7` against `d066aca`, 166 → 174 rows, 50 changes). Revision 2 is the unit and valve fixes (against `e2703a7`, 29 changes). Revision 3 adds `xeto_slot` and marks the Kasetsart THD and `Cos_L1–3` units as inferred (against `535d184`, 129 changes; from this revision every column is compared). Revision 4 re-derives `xeto_slot` against lib 0.2.0 and makes six changes to match it (against `b39e1b7`, 46 changes): `load` is never emitted as a Xeto marker, removed and waste heat carry `thermal`, water flow carries its loop, discharge air pressure is `DischargeAirPressureSensor`, data-quality flags are `DataQualityFlag`, and LRZ `rcu-power` is in kW. Revision 5 follows lib 0.3.0 (against `1898b04`, 10 changes, 174 → 175 rows): power factor on a three-phase meter states its scope (`elecPfTrue`, or `elecPfDisplacement` for cos φ), the Kasetsart `Threephase_Power_Factor / Threephase_Cos` row is split in two, and the self-check now fails on rows that share a slot without being HMI copies or a documented alias. Revision 6 follows lib 0.4.0 (against `ba7f7cd`, 11 changes): CINECA `Allarme_on` moves to the new `summaryAlarm` slot, `Pos_valvola1 / _2` is marked unresolved as raw analog counts, and the `Tensione` and `Volt1–3` notes say which panels read line-to-line. Revision 7 (against `f22d9f2`, 6 changes) maps CINECA `Tensione` to `ElecAcLineToLineAvgRmsVoltageSensor` and the `lineToLineAvgVoltage` slot, which ends its slot collision with `Volt1–3`.
- `xeto-slot-gaps.csv`: the rows whose equip has a template but which have no slot in it, with the reason and, where one exists within two markers, the closest slot of the same type. Against lib 0.2.0 it lists two rows, CINECA `Humidity_Set_Point` and `Adjusted_Humidity`, which have no Haystack home.

**Regenerating.** Run `python3 -I crosswalk.py` from `tools/`. It reads `tools/xeto-vocab.csv`, exported from the target SkySpark (1,921 rows: specs, globals, units), which is the authority for the Xeto columns, and the equip templates in `xeto-draft/com.example.dchall/equips.xeto`, from which `xeto_slot` is derived. The script fails if any emitted spec, marker or unit is missing from that file, apart from five markers that are known not to be Haystack globals (`adjusted`, `pid`, `limit`, `utilization`, `production`); those are dropped and noted on the row.

Every tag was checked against the official Project Haystack defs (`lib:ph`, `lib:phIoT`, `lib:phIct` 4.0.0, from project-haystack.org/download/defs.json on 2026-11-28).
Tags not in those defs are listed per row in `nonstandard_tags` and summarised below. Native names and units are kept exactly as published.

## How to read the Xeto columns
`xeto_equip` and `xeto_spec` name the equip template and the point's type. `xeto_spec` is not the `spec` tag of the deployed record; `xeto_slot` is.

**`xeto_slot`** is the qname of the template slot the row deploys through, for example `com.example.dchall::RackPduOutlet.points.power`. It is what the generator writes into the point's `spec` tag.
- It is derived by rule: the slot in the row's `xeto_equip` template whose type and marker set equal the row's `xeto_spec` and `xeto_markers`. There is no fuzzy matching.
- A row that stands for several points lists every slot, separated by ` | ` (for example the three line currents, or compressors 1 and 2).
- A deployed equip has one point per slot, so two rows of one source may share a slot only when all but one are HMI copies (`hmi` tag) or the rows are a documented alias: the same reading in a second register, or extra probes or channels of the same quantity. The aliases are listed in `SLOT_ALIASES` in `tools/crosswalk.py`, each with its reason and a status. Seven are approved: NTU `SATHx`/`SAT1`, the three LRZ channel rows, and five CINECA groups (`Potenza`/`Mw`, `Energia`/`Mwh`, `Portata_attiva`/`Portata_1,2`, `Pos_valvola`/`Posizione_ty`, `Ore_lavoro`/`V_ore_tot`). A new entry starts as `proposed` and is printed on every run until it is confirmed. Any other shared slot fails the self-check.
- A row that stands for several points of one kind deploys one point per instance through the same slot (multi-instance): the CINECA `Alm_*` alarm bits through `RearDoorHxLoop.alarm`, like the pumps p101..p104 through `RdhxLoopPump`.
- Where two slots of a template have the same type and markers and differ only by name, a Haystack 4 tag selects between them (`SLOT_QUALIFIERS` in `tools/crosswalk.py`). The one case is `summary`: CINECA `Allarme_on` takes `RearDoorHxLoop.summaryAlarm`, and `Alm_*` takes `alarm`.
- It is blank where `xeto_equip` is a bare `ph::` type, which has no template (16 rows), and where the template has no slot for the point (2 rows); `xeto-slot-gaps.csv` lists the second group. The other 157 rows have a slot.
- The self-check fails if a slot's equip part differs from `xeto_equip`, if the slot is not in the lib source, or if the slot fixes a unit that differs from the row's `haystack_unit`.

**Instantiating points (confirmed by Woolly against the live SkySpark, 2026-11-28).** Always create an equip and its points through the equip template, with the `{graph, useSlotSpec}` options; never instantiate a bare point spec. A point deployed this way takes the slot's qname as its `spec` (for example `com.example.dchall::RdhxLoopPump.points.fault`), and that instantiates and validates with 0 errors even where the slot's type is abstract (`ph.points::AlarmSensor`, used for the pump-fault point).

## Equipment model

```
site
└─ dataCenter space (hall)
   ├─ rack equip ─────────────── spaceRef → hall
   │  ├─ elec panel rackPdu equip ── equipRef → rack, elecRef → upstream RPP/circuit, pduFeed:"A"|"B"
   │  │  └─ circuit outlet equip ──── elecRef → rPDU, outletNum:n
   │  │     └─ points: elec ac active power / volt / current / pf / active energy hisTotalized
   │  └─ server computer device ──── equipRef → rack, elecRef → [outlet A, outlet B]
   ├─ crac fcu equip (dxCooling for DX units) ── points: return/discharge air temp, humidity, sp, fan, compressor ...
   ├─ heatExchanger rdhx | rackCoolingUnit equip ── entering/leaving water temp, flow, valve, pumps
   └─ elec panel / ac elec meter submeter equips ── breakers, CRAC panels, facility totals
weatherStation ── outside air temp, humidity, dewPoint ...
```

Why this shape:
- **rack** is a standard Haystack 4 equip; **crac** is a standard subtype of `fcu`. The data-center chapter (docHaystack::DataCenters) models only `dataCenter` and `rack`.
- **Rack PDU**: Haystack 4.0.0 has no rack-PDU def. It is modelled as an `elec-panel` (it distributes power to outlets) with the custom marker `rackPdu`. An alternative is `ac-elec-meter submeter` if you prefer to treat it as a meter only.
- **Outlet**: modelled as a `circuit` equip, the standard Haystack 4 entity for one electrical circuit fed from a panel via `elecRef`, plus the custom marker `outlet`. The Haystack docs say circuit tags "have not yet been formalized", so expect to revisit this.
- **Outlet → server**: the server (or switch, storage) carries `elecRef` to the outlet(s) feeding it, the standard Haystack direction ("electricity flows from the referent to this entity"). In Xeto `elecRef` is a multi-ref, so a dual-PSU server lists both outlets.
- **Rack front/back sensors** use the custom choices `rackFace` (`rackFront`, `rackBack`) and `rackHeight` (`rackTop`, `rackMiddle`, `rackBottom`), on the Xeto point types `RackAirTempSensor` / `RackAirHumiditySensor`. A rack face is not a duct section, so the Haystack duct tags `inlet`/`exhaust` are not reused (decided 2026-11-28).
- **CRAC supply air** uses Haystack's `discharge` (Haystack has no `supply` tag).
- **Water loops**: Haystack uses `entering`/`leaving` relative to the equip. For a rear-door or rack cooling unit, the facility "supply" (Italian *mandata*) is `entering` and the "return" (*ritorno*) is `leaving`.
- **Phase tags**: per-line current uses `lineCurrent:"L1"`, line-to-neutral voltage uses `phaseVolt:"L1-N"`, and line-to-line voltage uses `lineVolt:"L1-L2"`. The older `phase` tag is deprecated in 4.0.0.
  - Watch for an inconsistency in the published defs: `phaseCurrent` is documented and enumerated as line-to-line. The crosswalk therefore avoids `phaseCurrent` and uses `lineCurrent` for currents.

## Non-standard tags used (review before loading into SkySpark)

| Tag | Kind | Used for |
|---|---|---|
| `rackPdu` | marker | rack PDU equip |
| `outlet` | marker | rPDU outlet circuit |
| `pduFeed` | str "A"/"B" | rPDU feed side (NTU PA/PB, ORFEO SX/DX) |
| `outletNum` | number | outlet index (NTU PM01..PM24, ORFEO outlet_num) |
| `outletPort` | str | ORFEO `port` label (pw, psu-dx, PSUa ...) |
| `rackFront`, `rackBack` (choice `rackFace`) | marker | rack air sensor on the cold-aisle (front) or hot-aisle (back) face |
| `rackTop`, `rackMiddle`, `rackBottom` (choice `rackHeight`) | marker | NTU rack sensor height |
| `rdhx` | marker | CINECA rear-door heat-exchanger loop |
| `rackCoolingUnit` | marker | LRZ per-rack warm-water unit |
| `coolingLoop` | marker | Frontier subloops |
| `primary`, `secondary` | marker | LRZ facility-side vs rack-side water |
| `suction`, `expansion` | marker | NTU refrigerant line sections (`discharge` and `liquid` already exist in Haystack) |
| `dehumidifier` | marker | CRAC dehumidifier power or utilisation (`humidifier` exists) |
| `displacement` | marker | cos φ (displacement power factor) where a meter also reports true power factor (Kasetsart `Cos_*`, `Threephase_Cos`); Xeto `elecPfDisplacement` |
| `remote` | marker | CINECA external air probes |
| `adjusted` | marker | CINECA Adjusted_Humidity |
| `differential` | marker | NTU cold-aisle differential pressure (could use `delta` instead) |
| `hmi`, `pid`, `limit` | marker | CINECA PLC duplicates, PID outputs, alarm limits |
| `summary` | marker | CINECA `Allarme_on`, the loop controller's summary alarm; selects the `summaryAlarm` slot and is not a Xeto marker |
| `itLoad`, `auxiliary` | marker | facility IT and auxiliary power totals |
| `pue`, `dcie` | marker | PUE and DCiE points (Haystack `efficiency` is defined for chillers only) |
| `utilization`, `production` | marker | Google normalised power domain points |
| `powerDomain` | marker | Google power domain (not a rack PDU) |
| `dataQuality` | marker | source quality flags (CINECA Bad_values/Comlost/Status, Google bad_* flags) |

If you have a project or site naming convention (for example a SkySpark `dcExt` library), substitute these names there. Everything else in `haystack4_point_tags` is a Haystack 4.0.0 def. For the Xeto 5 side, `xeto-handoff/README.md` lists every custom tag and choice the draft lib defines.

## Units and scaling
- `multiply_by` converts the native value to `haystack_unit` and is blank where no single multiplier applies (CINECA `Pos_valvola1 / _2`; the notes give the fitted formula). `haystack_unit` which uses Haystack unit-database symbols (`kW`, `kVAR`, `kWh`, `pf`, `%RH`, `°C`, `m³/h`, `gal/min`, `psi`, `Pa`, `bar`, `h`).
- **CINECA schneider** stores scaled integers: °C ×10, m³/h ×10 or ×50, % ×100. These are documented in `schneider.md` and handled in the CSV.
- **LRZ** units are not documented. The scales are inferred from value ranges and the rows are marked `confidence: inferred` or `unknown`:
  - temperatures ×1e-5 (warm-water inlet about 40 °C, setpoint 45 °C);
  - valve ×0.01 (%);
  - pressures ×0.01 (bar).
  - `cool-flow` ×0.01 (m³/h) and `cool-power` ×0.01 (kW, i.e. ×10 W); step 4 checked both with a heat balance (removed heat = 1.15 × flow × primary ΔT on all racks).
- **NTU**: rPDU PF is a fraction, but the single-phase meter PF (SensorGW-5) is in %.
- **Kasetsart** three-phase columns are kW / kVA / kvar with PF as a fraction, but the per-phase apparent and reactive columns are VA and var (×0.001), and `Cos_L1..L3` are in % (×0.01). Inferred from magnitudes and confirmed by the step 4 electrical analysis.
- **Kasetsart THD** is taken as % (×1); its unit is not documented by the source.
- **Dimensionless points** (PUE, DCiE, raw PID outputs) carry the unit `unitless`, because `ph::NumberPoint` requires a unit. The self-check fails on any `NumberPoint` row with a blank unit, except one whose unit is unresolved (NTU `DPSx`); that point cannot be instantiated until its unit is known.
- **Known unit doubts:** NTU refrigerant pressures are documented as PSI but read 9–24, implausibly low for a DX circuit. CINECA `Ore_lavoro_p10x` is documented as hours but counts minutes.
- **Google** values are fractions of domain capacity, not kW.

## Confidence column
- `documented`: name, meaning and unit come from the publisher's README, file-structure PDF, plugin doc, units row or schematic legend.
- `inferred`: meaning or unit is reasoned from value ranges or naming, including units that are not stated but whose scale was confirmed (LRZ by heat balance). Confirm before relying on it.
- `unresolved`: the documented unit is contradicted by the observed values, or no unit can be defended (NTU refrigerant pressures `PS-*`, cold-aisle `DPSx`). Map it, but treat it as an uncalibrated signal.

## Topology recoverable from the sources
| Source | Rack ↔ PDU | Outlet ↔ device | Cooling unit ↔ zone/sensors |
|---|---|---|---|
| NTU TDC2.0 | folder `R0501-PA` = rack R0501, feed A | outlet number only (no device names) | schematic: PCU-4 ↔ SATH1/RATH1/SAAV1/condenser-4, PCU-5 ↔ SATH2/RATH2/SAAV2/condenser-5; racks R05xx and R06xx face one cold aisle |
| ORFEO | PDU name `n-PDU-DX/SX-ArrayA-RackRR` | `connected_device` per outlet | none |
| CINECA | none | none | 6 CRACs in room F; RDHx loop with 2 panels and 4 pumps |
| LRZ | power channels per rack | none | one cooling unit per rack |
| Kasetsart | meters per load centre | none | CRAC3, CRAC4 meters |
