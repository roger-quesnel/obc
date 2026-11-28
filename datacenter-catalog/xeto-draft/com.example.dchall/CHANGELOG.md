# com.example.dchall - change log

## 0.4.0 (2026-11-28) - summary alarm on the rear-door loop

- RearDoorHxLoop: +summaryAlarm (CoolingAlarmSensor) for the controller
  summary alarm (CINECA Allarme_on).  `alarm` stays the per-condition bit
  (Alm_max_t_mandata, Alm_min_portata, Alm_TY141, ...): the generator
  deploys one `alarm` point per bit, the same multi-instance pattern as
  RdhxLoopPump for p101..p104.  Additive; 0.3.0 recs still validate.
- Crosswalk aliases confirmed (same sensor, several registers): waterFlow
  (Portata_attiva / Portata_1,2 / _hmi), valve1,2 (Pos_valvola / Posizione_ty),
  runtime (Ore_lavoro / V_ore_tot), l1Voltage (Tensione / Volt1-3).
- Crosswalk data corrections (CINECA): Pos_valvola1/2 are raw counts, not
  % x100 - treat Posizione_ty141/142 as the deployable point and mark
  Pos_valvola unresolved; Tensione and Volt1-3 read 384-407 V on the qe-cdz
  and qe-pc panels, i.e. line-to-line, so the generator must pick the
  l1l2/l2l3/l3l1 slots there and the l1/l2/l3 slots only on smartlink.

## 0.3.0 (2026-11-28) - true vs displacement power factor

Kasetsart meters report both true power factor (L1_Power_Factor, Threephase_
Power_Factor) and cos-phi (Cos_L1..L3, Threephase_Cos).  They are different
quantities and cannot share a slot.

- ThreePhaseMeter: totalPf, l1Pf, l2Pf, l3Pf now carry `elecPfTrue`
  (ph.elec::ElecPfTrue).  Additive: existing recs still validate.
- ThreePhaseMeter: +totalDisplacementPf, l1DisplacementPf, l2DisplacementPf,
  l3DisplacementPf with `elecPfDisplacement` (ph.elec::ElecPfDisplacement).
- Crosswalk rule: `*_Power_Factor` -> true PF slots; `Cos_*` -> displacement
  PF slots.  Split the Kasetsart `Threephase_Power_Factor / Threephase_Cos`
  row into two.

## 0.2.0 (2026-11-28) - close the crosswalk slot gaps

Every point in haystack-crosswalk.csv that targets a lib equip now has a
template slot (xeto_slot).  Only rows on bare ph:: equips and the two
CINECA humidity rows with no Haystack home stay unslotted.

- ThreePhaseMeter: +33 slots - totalCurrent, lineAvgCurrent, lineAvgVoltage,
  lineToLineAvgVoltage, l1/l2/l3 Power, ApparentPower, ReactivePower,
  ExportReactivePower, Pf, VoltageThd, CurrentThd; totalExportReactivePower,
  totalActiveDemand, totalApparentDemand, l1/l2/l3/lineAvg CurrentDemand,
  dataQuality.
- RackPdu: +totalCurrent (NTU PM-Rxxxx-Px Current).  CINECA Corrente deploys
  through ThreePhaseMeter.totalCurrent.
- DxCrac: +outsideAirTemp, outsideAirHumidity (NTU OATHx), dischargeAirPressure
  (CINECA Underflow_Static_Pressure), dehumidifierPower (NTU DEHUM01),
  freeCoolingEnabled (CINECA Free_Cooling_Status), reheatValve (CINECA
  Hot_Water___Hot_Gas_Valve_Open_Position).
- RearDoorHxLoop: +valvePidOutput, pumpPidOutput, waterTempLimitSp (CINECA
  Out_pid_val, Out_pid_pompe, Max/Min_t_*).
- RackCoolingUnit: waterFlow renamed primaryWaterFlow and moved to
  primaryLoop; the LRZ step-4 heat balance puts cool-flow on the facility
  side.  BREAKING for any rec already deployed from 0.1.0 waterFlow.
- Crosswalk-side rules (not lib changes): drop `load` from the dehumidifier /
  humidifier utilisation rows (ph `load` is a chiller load-factor marker);
  add `thermal` to LRZ cool-power; add `primaryLoop` to LRZ cool-flow;
  LRZ rcu-power is W, multiply_by 0.001.
- examples.xeto is sample data, not part of the built lib.  The xeto CLI
  compiles every .xeto in the folder and its instance refs do not pass the
  CLI, so keep it as examples.xeto.txt in a source tree; load it with
  ioReadXeto().
- Upstream ph.elec quantity-choice conflict (see 0.1.0 below) now also
  applies to the new per-line apparent / reactive slots and totalApparentDemand.

## 0.1.0 (2026-11-28) - vs. the handoff draft

Compiled and validated in SkySpark against ph / ph.points / ph.points.x /
ph.elec / ph.elec.x 5.0.0.  Validation: examples.xeto (18 recs) and a test
rack (DcRack + 2 RackPdu x 24 RackPduOutlet + dual-PSU ServerComputer +
DxCrac with all 32 points; 415 recs) = 0 errors from this lib.

## Syntax / compile fixes
- C0  examples.xeto: MultiRef list syntax is `elecRef: { @a, @b }`; the draft's
      `[@a, @b]` is a parse error.
- All `points: { ... }` queries are written `points: Query { ... }`.  The
      SkySpark companion-lib importer needs the explicit type; the Xeto
      compiler accepts both and they are equivalent.
- Pump equips declare only standard ph slots; no new names needed.

## Review changes (all approved)
- C1  DxCrac.freeCoolingValve / freeCoolingFluidTemp: `economizer` -> `cool`.
      `economizer` is a DuctSection marker (fresh-air duct), wrong on a water
      coil; `cool` + water = ph::CoolWater ("relatively cool water without
      active chilling").
- C2  DxCrac.reheatOutput: NumberPoint <notHaystack> -> HeatModulatingSensor { reheat }.
- C3  DxCrac.filterPressureDrop: added `delta` (AirPressureSensor is static
      pressure; a filter drop is a differential).
- C4  DxCrac doc: units with a free-cooling coil add `waterCooling` on the
      instance (coolingProcess is multiChoice).  Spec unchanged.
- C5  CINECA run-hour counters -> RuntimeSensor (unit hr), not MotorRunSensor.
- C6  New RdhxLoopPump : Pump { run: MotorRunSensor?, fault: AlarmSensor? {motor},
      runtime: RuntimeSensor? }.  Pumps p101..p104 are child equips of the loop.
- C7  RearDoorHxLoop temps: Chilled* specs -> PipeWaterTempSensor/Sp { entering |
      leaving } to match the crosswalk (16-18 C supply water is not chilled water).
      Also added deltaWaterTemp (NumberPoint <notHaystack>, unit Delta-C) for
      PLC Delta_temp, and unit m3/h on waterFlow.
- C8  RackCoolingUnit.removedHeat: added `thermal` marker.
- C9  ThreePhaseMeter: added `threePhase` (ph::ThreePhaseCount).  Also added
      totalReactiveEnergy (ElecAcTotalImportReactiveEnergySensor, kVARh) for
      CINECA Mvarh; dropped `total` from freq (ElecAcFreqSensor has no location slot).
- C10 Units: `h` -> `hr`; `var`/`kvar` -> `kVAR` (only these exist in unitdb).
- C11 CINECA Free_Cooling_Status: BoolPoint, not NumberPoint (crosswalk only).
- C12 Delta_temp: see C7 (kept <notHaystack>; a WaterTempSensor with a
      differential unit fails the temperature quantity check).

## Physical limits added (minVal / maxVal)
- Humidity %RH 0..100: RackAirHumiditySensor, EnclosureAirHumiditySensor,
      RemoteAirHumiditySensor.
- Power factor: outlets and rack PDUs 0..1 (unsigned sources); ThreePhaseMeter
      -1..1 (ORFEO/Kasetsart report signed cos-phi).
- Cumulative energy >= 0: all *Energy points.
- >= 0: frequency, air velocity, filter pressure drop, water flow, removed heat,
      pump runtime.
- 0..100 %: dehumidifier / humidifier output.
- PUE >= 1; DCiE 0..1.
- Not added (unit unresolved, per README): NTU refrigerant pressures, DPSx.
- Already provided by ph.elec: current >= 0, voltage >= 0, import power >= 0.

## Upstream issue (not fixable in this lib)
- ph.elec.x::ElecAcTotalApparentPowerSensor, ElecAcTotalImportReactivePowerSensor
  and ElecAcTotalImportReactiveEnergySensor fail validation on their own:
  "Conflicting choice ph::Quantity: ApparentPower, ElecPower" (and the
  reactive equivalents).  The ph.elec base spec stamps ElecPower while the
  apparent/reactive subtypes stamp their own Quantity.  Every apparent /
  reactive point in this lib will report that one error until ph 5.0.0 is
  fixed; active power, energy, PF, current and voltage are clean.

## Crosswalk rows to correct (haystack-crosswalk.csv, not applied to the CSV)
- Kasetsart L1/L2/L3_Inductive_Power -> ElecAcReactivePowerSensor { import, elecLn }
- Kasetsart Capacitive_* -> ElecAcTotalExportReactivePowerSensor
- Kasetsart L1/L2/L3 PF and Cos_L1..L3 -> elecL1|elecL2|elecL3 (not all elecL1)
- Kasetsart Maximum_demand kVA -> ElecAcTotalImportApparentDemandSensor;
  I_L1..I_AVG -> ElecAcCurrentDemandSensor
- CINECA Mw/Mwh/Mvar/Mvarh -> split into 4 rows (active power, active energy,
  reactive power, reactive energy)
- CINECA Ore_lavoro / V_ore_tot -> RuntimeSensor, unit hr, on RdhxLoopPump
- CINECA In_marcia / P10x_fault -> RdhxLoopPump.run / .fault
- CINECA Free_Cooling_Status -> BoolPoint
- CINECA free-cooling valve / fluid temp -> marker `cool`, not `economizer`
- CINECA Reheat_Utilization -> HeatModulatingSensor { reheat }
- NTU PS-* refrigerant pressures: keep psi, mark confidence unresolved
