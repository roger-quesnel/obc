# Xeto handoff package (step 5)

This package gives Woolly, or anyone authoring the Xeto specs inside SkySpark, everything measured outside SkySpark about the data center hall model. It has five parts:

| File | What it is |
|---|---|
| `../xeto-draft/com.example.dchall/` | **Unvalidated** Xeto lib draft. `lib.xeto` (pragma), `globals.xeto` (custom tags and choices), `equips.xeto` (equipment specs with their points, plus concrete point types), `examples.xeto` (instances modelled on NTU rack R0501 and CRAC PCU-4). |
| `../haystack-crosswalk.csv` | 166 native points from 7 real sources. Each has its unit, scale factor (`multiply_by`), the Xeto mapping (`xeto_equip`, `xeto_spec`, `xeto_markers`) and confidence. Haystack 4 tags are kept at the end for reference only. |
| `../haystack-equip-model.csv` | Equipment templates with their Xeto equip spec and the refs between them (site, hall, rack, rack PDU, outlet, IT device, CRAC, loops, meters, weather). |
| `point-ranges.csv` | 1,248 rows of typical values per native point and source: p1/p5/p50/p95/p99, min/max, share of zeros, median sampling interval. **Values are native, before `multiply_by`.** |
| `DECISIONS.md` | The 21 Haystack 5 / Xeto modelling decisions behind the draft, each with rationale, `ph` source references, alternatives and a review question. **Woolly reviews these first.** |

Measured behaviour (load shapes, electrical relationships, control dynamics, fault templates, data quirks) is in `../synthetic-params/README.md`. It informs the generator, not the specs.

## How the draft was made
- Written against the Project Haystack Xeto sources at github.com/Project-Haystack/xeto, commit `2bbe854` (2026-11-20). These are the `ph` libs version **5.0.0, maturity alpha**: `ph`, `ph.points`, `ph.points.x`, `ph.elec`, `ph.elec.x`.
- **Checked:**
  - every referenced spec exists in those sources, and none is `<abstract>` except where `ph.doc::EquipTemplates` itself uses `NumberPoint`/`BoolPoint <notHaystack>`;
  - every marker used is a global in `ph` or in the draft;
  - no custom global redeclares a `ph` global.
- **Not checked:** compilation, slot-override rules, choice narrowing inside `points:` slots, the instance syntax for MultiRef lists, and anything specific to your SkySpark version and its installed libs. **Compile and validate before use.**

## Decisions for you (before compiling)
1. **Lib name. DECIDED 2026-11-28:** keep `com.example.dchall` for now. It is a placeholder; replace it with a reverse-DNS prefix you own before publishing (`doc.xeto::Libs`).
2. **Custom tags. APPROVED AS PROPOSED 2026-11-28.** These are the only non-`ph` tags the lib and crosswalk use; renaming them after deployment orphans records:
   - **Equipment and loads:** `rackPdu`, `outlet`, `outletNum`, `outletPort`, `rdhx`, `rackCoolingUnit`, `itLoad`, `auxiliary`, `pue`, `dcie`, `hmi`, `dataQuality`, `remote`, `dehumidifier`.
   - **Rack and refrigerant positions:** the choices `rackFace` (`rackFront`/`rackBack`), `rackHeight` (`rackTop`/`rackMiddle`/`rackBottom`) and `refrigLine` (`suction`/`discharge`/`liquid`/`expansion`).
   - **Feeds:** the choice `pduFeed` (`pduFeedA`/`pduFeedB`).
   - Markers outside this list that the crosswalk's earlier tag rules produced (`adjusted`, `pid`, `limit`, `utilization`, `production`) were dropped from `xeto_markers`. They sat only on generic `NumberPoint <notHaystack>` points, whose `dis` name carries that meaning; each affected row's `notes` say so.
3. **Rack air sensors. DECIDED 2026-11-28:** the custom `rackFace` (`rackFront`/`rackBack`) and `rackHeight` (`rackTop`/`rackMiddle`/`rackBottom`) choices, in both the draft and the crosswalk. The duct-section tags `inlet`/`exhaust` are not reused.
4. **Outlet → server link.** Both use the standard `elecRef`: the server lists the outlet(s) feeding it. `elecRef` is a `FedByRef` (MultiRef), so a dual-PSU server lists both. The earlier custom `servesRef` was dropped.
5. **Server → rack.** `equipRef` to the rack, as `ph.doc::DataCenters` describes. Its example shows a `rackRef` tag that is not defined anywhere in the libs.
6. **Haystack 4 vs Xeto 5. DECIDED 2026-11-28: Xeto 5.** Use `xeto_spec` + `xeto_markers`; the crosswalk's Haystack 4 tags are reference only. For electrical points, the Haystack 4 tags (`volt`, `lineCurrent:"L1"`, `phaseVolt:"L1-N"`) become, in Xeto 5:
   - `voltage`;
   - `elecLocation` choice markers (`elecL1`, `elecL1L2`, `total`, ...);
   - `elecDirection` (`import`);
   - specs such as `ElecAcRmsCurrentSensor` / `ElecAcTotalImportActivePowerSensor`.

7. **Unresolved units.** Confirm or exclude these points before setting ranges:
   - NTU refrigerant pressures: documented PSI, but they read 9–24.
   - NTU cold-aisle `DPSx`: no unit.
   - LRZ: all units inferred from value ranges and a heat balance.
   - Kasetsart THD.
8. **Limits vs typical ranges.** Use `minVal`/`maxVal` meta only for physical limits, such as PF 0–1 or RH 0–100. Typical operating ranges belong in the generator, or in your own meta such as `<typicalMin, typicalMax>` if you want them in the specs. p99 values sometimes include glitch spikes, so prefer p1–p99 of a clean source or p5–p95.

## Prompt to paste into Woolly
> I'm attaching a draft Xeto library (`com.example.dchall`) for a data center hall in which every rack-PDU outlet is a point. With it come a crosswalk of 166 real source points, a table of their typical value ranges, and `DECISIONS.md`, which lists the 21 Haystack 5 / Xeto modelling decisions the draft rests on. The draft was written against the Project Haystack `ph` libs 5.0.0 (alpha) outside SkySpark and has never been compiled.
>
> **First, review the decisions. Change nothing yet.**
> 1. For each decision D1–D21 in `DECISIONS.md`, answer **agree**, **change** (to what, and why) or **can't tell** (what is missing). Base each answer on the libs installed in this SkySpark and cite the spec or doc you relied on. For decisions marked *owner-decided*, report technical problems only.
> 2. Spot-check the `xeto_spec` / `xeto_markers` columns of the crosswalk as D21 asks, and list any rows you would map differently.
> 3. Stop and give me the review as a table: decision, verdict, reason, proposed change. I'll confirm which changes to apply.
>
> **Then, once I've confirmed:**
> 4. Keep the lib name `com.example.dchall`. Keep the custom tags and choices as named in `globals.xeto`; they are approved. We model in Xeto 5 specs; rack air sensors use the lib's `rackFace` / `rackHeight` choices. Apply only the changes I confirmed from the review.
> 5. Compile the lib against the libs installed here and fix every error. Keep the spec names and point slot names unless a name is invalid. Report each change you make and why.
> 6. Where a standard spec in our installed libs fits better than the draft's choice or a `<notHaystack>` point and was not already settled in the review, propose the swap; don't apply it silently.
> 7. Instantiate `examples.xeto` and validate the instances. Then create one `DcRack` with two `RackPdu` (feeds A and B), 24 `RackPduOutlet` each, one dual-PSU `ServerComputer` on outlet 1 of both, and one `DxCrac` with all its points, and validate those.
> 8. For each point spec, add only physical limits (`minVal`/`maxVal`) where the attached ranges and physics make them unambiguous. List the limits you set.

Attach the five files in the table above (the draft lib folder, the crosswalk, the equipment model, `point-ranges.csv` and `DECISIONS.md`), plus this README's "Decisions" section.
