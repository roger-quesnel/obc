# Haystack 5 / Xeto modelling decisions, for Woolly to review

**Status, 2026-11-28:** reviewed. The outcomes are in `../xeto-draft/com.example.dchall/CHANGELOG.md`, and the lib in that folder is the validated source (0.2.0). The text below is the original request, kept as a record.

The draft lib `com.example.dchall` and the crosswalk rest on the decisions below. They were made outside SkySpark, against the Project Haystack Xeto sources at github.com/Project-Haystack/xeto, commit `2bbe854` (2026-11-20, `ph` libs 5.0.0, maturity alpha), and have not been compiled or validated.

**Review request:** for each decision, answer **agree**, **change** (to what, and why) or **can't tell** (what is missing). Base each answer on the libs actually installed in this SkySpark. Report the findings before changing anything. Decisions marked *owner-decided* were made by the model owner; review them for technical problems only.

| # | Decision | Status |
|---|---|---|
| D1 | Lib name `com.example.dchall` (placeholder, kept for now) | owner-decided |
| D2 | Depend on `sys`, `ph`, `ph.points`, `ph.points.x`, `ph.elec`, `ph.elec.x` | review |
| D3 | Rack PDU = `RackPdu : ElecPanel` + `rackPdu` | review |
| D4 | Outlet = `RackPduOutlet : Circuit` + `outlet`, `outletNum`, `outletPort` | review |
| D5 | Outlet → IT device via the device's `elecRef`; device → rack via `equipRef` | review |
| D6 | PDU branch = `RackPduBranch : Circuit`; breaker trip as `BoolPoint <notHaystack>` | review |
| D7 | A/B feed as a choice `pduFeed` (`pduFeedA` / `pduFeedB`) | review |
| D8 | Rack air sensors: `RackAirTempSensor` / `RackAirHumiditySensor` with choices `rackFace`, `rackHeight` | owner-decided |
| D9 | Electrical point specs for outlets, PDUs and meters | review |
| D10 | PDU environmental probe: `EnclosureAirTempSensor` + new `EnclosureAirHumiditySensor` | review |
| D11 | DX CRAC = `DxCrac : Crac` + `dxCooling`, with its points | review |
| D12 | CINECA Vertiv units (DX plus free cooling) also mapped to `DxCrac` | review |
| D13 | Rear-door water loop = `RearDoorHxLoop : HeatExchanger` + `rdhx` | review |
| D14 | Per-rack liquid unit = `RackCoolingUnit : HeatExchanger` with `primaryLoop` / `secondaryLoop` | review |
| D15 | Facility rollup = `HallPowerRollup : AcElecMeter` with load-class markers; PUE/DCiE as `<notHaystack>` | review |
| D16 | Feeders, breakers, load centres = `ThreePhaseMeter : AcElecMeter` | review |
| D17 | Data-quality flags = `DataQualityFlag : BoolPoint <notHaystack>` + `dataQuality` | review |
| D18 | Unit overrides on standard specs | review |
| D19 | Use of `<notHaystack>` for 19 points | review |
| D20 | Custom globals and choices (list in `README.md` §Decisions 2) | owner-decided (names) |
| D21 | Haystack 4 → Xeto 5 translation rules used for the crosswalk | review |

---

## D2. Dependencies
- **Choice:** `ph.points.x` and `ph.elec.x` are used for their sugar specs, for example `DischargeAirTempSensor`, `ChilledWaterEnteringTempSensor`, `ElecAcTotalImportActivePowerSensor` and `ElecAcTotalPfSensor`.
- **Why:** shorter, more specific types. `ph.doc::EquipTemplates` lists both libs as building blocks for templates.
- **Risk:** the `.x` libs are labelled experimental or sugar; `ph.elec.x` was created 18 May 2026.
- **Question:** are these libs installed here, at a version compatible with `ph` 5.0.0? If not, which base spec plus markers should replace each sugar spec?

## D3. Rack PDU as `ElecPanel`
- **Choice:** `RackPdu : ElecPanel { rackPdu, pduFeed: PduFeed?, points: {...} }`, where `ElecPanel` is `ph::ElecPanel : Panel`, documented as the "physical housing for electrical circuits, fuses, and breakers".
- **Why:** a rack PDU distributes power to outlet circuits and contains breakers. Its own points are inlet totals plus per-line and per-branch values.
- **Alternatives:**
  - `AcElecMeter`: it does meter its inlet, but that loses the panel→circuit structure.
  - `Equip`.
  - A product-specific equip template per vendor, as in `ph.doc::EquipTemplates`.
- **Question:** is `ElecPanel` right for a rack-mounted power strip? Should the inlet metering be a separate `AcElecMeter` child equip?

## D4. Outlet as `Circuit`
- **Choice:** `RackPduOutlet : Circuit { outlet, outletNum: Number?, outletPort: Str?, points: {...} }`. Its `elecRef` and `equipRef` both point to the `RackPdu`.
- **Why:** `ph::Circuit` is "electrical circuit and its associated components such as breakers"; one outlet is one circuit fed from the panel.
- **Caveat:** `ph.doc::ElecPanels` says circuit tags "have not yet been formalized".
- **Question:** does `Circuit` fit a single receptacle, and should an outlet be its own equip at all? The alternative is outlet points directly on the `RackPdu` with an `outletNum` tag. The model owner wants every outlet as a point; one equip per outlet gives 24–48 equips per PDU.

## D5. Outlet → IT device, device → rack
- **Choice:** the IT device carries `elecRef` to the outlet(s) feeding it. A dual-PSU server lists both, e.g. `elecRef: [@outletA, @outletB]`. The device's `equipRef` points to the rack.
- **Why:**
  - `ph::PhEntity.elecRef` is `FedByRef <medium:Elec>`; `sys.refs::FedByRef` is a `MultiRef`, and "electricity flows from the referent to this entity".
  - `ph.doc::DataCenters` text says contained devices use `equipRef`. Its example uses `rackRef`, which is not defined anywhere in the libs.
- **Question:** is a list literal valid for a MultiRef in Xeto instance syntax, as used in `examples.xeto`? Is `equipRef` from a `Device` to an `Equip` allowed (it is `ContainedByRef?` on `Equip`; check that `Device` accepts it)?

## D6. PDU branch
- **Choice:** `RackPduBranch : Circuit` with:
  - `current: ElecAcRmsCurrentSensor? { total }`
  - `tripped: BoolPoint? <notHaystack> { sensor, enum: "closed,tripped" }`
- **Question:** is there a standard spec for breaker or overcurrent-protector state? Is `total` the right `elecLocation` for a single branch current?

## D7. Feed A/B as a choice
- **Choice:** `PduFeed: Choice`, with `PduFeedA: PduFeed { pduFeedA }` and `PduFeedB: PduFeed { pduFeedB }`, plus the global `*pduFeed: PduFeed`.
- **Alternative:** `*pduFeed: Str` with values "A"/"B".
- **Question:** is a choice idiomatic here? Is declaring both the choice global and the marker globals correct, or redundant?

## D8. Rack air sensors (owner-decided)
- **Choice:** `RackAirTempSensor : AirTempSensor { rackFace: RackFace, rackHeight: RackHeight? }` and `RackAirHumiditySensor : AirHumiditySensor { ... }`. `AirHumiditySensor` is `<abstract>` in `ph.points`, so a concrete subtype is needed.
- **Why:** the duct-section tags `inlet`/`exhaust` were not reused, because a rack face is not a duct section (`ph.doc::EquipTemplates`: "a wrong standard type is worse than `notHaystack`").
- **Question (technical only):** do the slot declarations and the marker narrowing in `DcRack.points` (e.g. `{ rackFront, rackTop, unit: "°C" }`) compile? Should `rackHeight` be required?

## D9. Electrical point specs

| Point | Spec + narrowing |
|---|---|
| outlet / PDU / meter active power | `ElecAcTotalImportActivePowerSensor` (direction `import` assumed everywhere) |
| per-line power | `ElecAcActivePowerSensor { import, elecL1 }` |
| outlet current | `ElecAcRmsCurrentSensor { total }` |
| per-line current | `ElecAcRmsCurrentSensor { elecL1 }`, etc. |
| outlet voltage (single-phase L-N) | `ElecAcRmsVoltageSensor { elecL1 }` |
| line-to-line voltage | `ElecAcRmsVoltageSensor { elecL1L2 }`, etc. |
| PF | `ElecAcTotalPfSensor`; per line `ElecAcPfSensor { elecL1 }` |
| energy | `ElecAcTotalImportActiveEnergySensor` |

**Questions:**
- For a single-phase outlet, is `elecL1` right for voltage and `total` for current, or should both use the same location?
- Is `import` right for loads, or is `absolute` (`ElecAbsolute`) better where the meter cannot tell direction? ORFEO's line meter reports negative cos φ with negative reactive power.
- Does narrowing with a choice marker inside a `points:` slot body (`{ elecL1 }`) satisfy the `elecLocation` slot, or must it be `elecLocation: ElecL1`?

## D10. PDU probe humidity
- **Choice:** `EnclosureAirHumiditySensor : AirHumiditySensor { enclosure }`, the companion of `ph.points::EnclosureAirTempSensor`, which has no humidity counterpart.
- **Question:** is there a standard spec that already covers this?

## D11. `DxCrac` points
- **Choice:** `DxCrac : Crac { dxCooling, points: {...} }`. `dxCooling` is the marker of `ph::DxCoolingProcess`.

  | Point | Spec |
  |---|---|
  | supply air | `DischargeAirTempSensor` / `DischargeAirTempSp` |
  | return air | `ReturnAirTempSensor` / `ReturnAirTempSp` |
  | return humidity | `DuctAirHumiditySensor { return }` (no sugar spec exists) |
  | fan | `DischargeFanSpeedModulatingCmd` |
  | compressor output | `CoolModulatingSensor { compressor }` |
  | free-cooling valve | `WaterValveModulatingSensor { economizer }` |
  | free-cooling fluid temperature | `WaterTempSensor { economizer }` |
  | refrigerant | `RefrigTempSensor` / `RefrigPressureSensor` + choice `refrigLine` |
  | component power | `ElecAcTotalImportActivePowerSensor` with `compressor` / `evaporator fan` / `condenser fan` markers, on the CRAC |
  | dehumidifier / humidifier / reheat output | `NumberPoint <notHaystack>` |

- **Questions:**
  - Is `dxCooling` set correctly as a bare marker on the equip, or should it be the choice slot `coolingProcess: DxCoolingProcess`?
  - Should component power meters be child `AcElecMeter` equips (`equipRef` → CRAC) instead of points on the CRAC?
  - Is `economizer` right for a free-cooling coil valve?
  - Do standard specs exist for dehumidifier, humidifier or reheat output?
  - `refrigLine` reuses the `ph` marker `discharge` (a `DuctSection` marker) for the refrigerant discharge line. Does that clash with `DuctSection` choice validation on refrigerant points?

## D12. CINECA Vertiv units
- **Choice:** all six units map to `DxCrac`. cdz1–4 also have a free-cooling (glycol) coil.
- **Alternative:** add `chilledWaterCooling` or another process marker for the free-cooling side, as a `multiChoice`.
- **Question:** what is the right way to express DX + free cooling on one `Crac`?

## D13. Rear-door water loop
- **Choice:** `RearDoorHxLoop : HeatExchanger { rdhx, points: {...} }`. The PLC's supply water (into the doors) is `ChilledWaterEnteringTempSensor` and its return is `ChilledWaterLeavingTempSensor`.
  - Flow: `ChilledWaterFlowSensor`.
  - Valves: `ChilledWaterValveModulatingSensor`.
  - Pump speed: `MotorSpeedModulatingCmd { pump }`.
  - Alarm: `CoolingAlarmSensor : AlarmSensor { cool }`.
- **Questions:**
  - Is `HeatExchanger` right for a loop serving many rear doors, or should each door be a `HeatExchanger` under a loop or plant equip?
  - Should the 4 pumps be `ph::Pump` equips with `MotorRunSensor` points?
  - Is "chilled" right for 16–18 °C supply water, or is `CoolWater` (`ph::CoolWater`) better?

## D14. Per-rack liquid cooling unit (LRZ)
- **Choice:** `RackCoolingUnit : HeatExchanger { rackCoolingUnit }`, using the standard `primaryLoop` / `secondaryLoop` (`PlantLoop` choice) with `entering` / `leaving` on `PipeWaterTempSensor`, plus pressures, flow and valve. Removed heat is `NumberPoint <notHaystack> { sensor, water, cool, power }`.
- **Question:** is `PlantLoop` appropriate on a non-plant heat exchanger? Is there a standard spec for thermal power (heat removed)?

## D15. Facility rollup and PUE
- **Choice:** `HallPowerRollup : AcElecMeter` with `ElecAcTotalImportActivePowerSensor` points narrowed by the `itLoad`, `crac`, `chiller`, `pump` and `auxiliary` markers. `pue` and `dcie` are `NumberPoint <notHaystack>`.
- **Alternatives:**
  - Model the totals as computed or synthetic points (`ph.doc::Synthetics`) on the site or `DataCenter` space.
  - Use `submeterOf` on real meters and compute the totals.
- **Question:** which pattern does this SkySpark use for derived facility KPIs?

## D16. `ThreePhaseMeter`
- **Choice:** `ThreePhaseMeter : AcElecMeter`, with per-line current and voltage, line-to-line voltage, neutral current, frequency, total power, reactive and apparent power, PF and energy.
- **Question:** should `phaseCount` (`ph::PhaseCount`) be fixed to three-phase on this spec?

## D17. Data-quality flags
- **Choice:** `DataQualityFlag : BoolPoint <notHaystack> { sensor, dataQuality }`.
- **Question:** does SkySpark have a native way to carry source-quality flags (point status, `curStatus`/`hisStatus`) that should be used instead?

## D18. Units
- **Choice:** override standard default units: `°C` (default `°F`), `m³/h` for flow (default `cfm` or gpm), `bar` and `Pa` for pressure (default `inH₂O`), `kW`, `kWh`, `kVA`, `kVAR`.
- **Question:** are the overrides written correctly (`unit: "°C"` in the slot body), and are `m³/h`, `bar` and `°C` the exact unit names in this SkySpark's unit database?

## D19. `<notHaystack>` points (19)
- **Points:** PUE, DCiE, PID outputs, alarm limits, adjusted humidity, cold-aisle differential pressure, supply-air velocity, removed heat, Google utilisation, CRAC dehumidifier, humidifier and reheat outputs.
- **Question:** which of these have a standard spec in the installed libs?

## D21. Haystack 4 → Xeto 5 translation rules
- **Rules:** `tools/crosswalk.py` (in the zip as a read-only reference; it reads files from the build environment and won't run as is), function `xeto_spec`, maps each point's Haystack 4 tag set to a Xeto spec plus narrowing markers. Examples:
  - `volt` → `voltage`;
  - `lineCurrent:"L1"` → `elecL1`;
  - `phaseVolt:"L1-N"` → `elecL1`;
  - `lineVolt:"L1-L2"` → `elecL1L2`;
  - `phaseAvg` → `ElecAcLineAvgRmsVoltageSensor`.
- **Markers dropped:** five markers not defined in `ph` or the approved globals (`adjusted`, `pid`, `limit`, `utilization`, `production`).
- **Question:** spot-check the `xeto_spec` / `xeto_markers` columns in `haystack-crosswalk.csv`, especially the electrical rows and the refrigerant and water rows, and flag any wrong mapping.
