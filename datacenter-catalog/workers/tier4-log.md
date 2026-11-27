# tier4 log (worker channel "tier4") — 2026-11-27

Budget tracking: see end.

## Sub-channel A: LibreNMS fixtures (tests/snmpsim, tests/data)
- R1: api.github.com tree listing -> 403 (session proxy: "GitHub access to this repository is not enabled"); add_repo said anonymous git read available -> `git clone --filter=blob:none --no-checkout --depth 1` (776 KB) + `git ls-tree` = tree listing (17819 files; 2118 snmprec, 1527 json).
- R1: regex classification by vendor; R2: curated per-device-type classification by OS stem (see tier4.json record librenms-test-fixtures for counts: 74 rack PDU, 77 UPS, 3 ATS, 21 DC power, 18 cooling, 53 env monitors).
- R3: searched stems for netio, legrand, carel, emerson, airedale, uniflair: no NETIO/Legrand/Airedale/Emerson-cooling fixtures; Carel present as pcoweb* (4), Uniflair as apc_uniflair-sp. Nothing new -> stopped.
- Opened: raritan-pdu_px3 (.json+.snmprec), apc_inrow-rc, stulz_wib8000, liebert (MPH2), sentry4_switched, vertiv-pdu_imd5, eatonpdu_epdu (last 3 are OS-only json).

## Sub-channel B: NUT DDL
- R1: git clone networkupstools/nut-ddl (3.7 MB): 730 .dev dumps / 122 vendor dirs; device.type: ups 447, pdu 4, ats 2. R2: grep for pdu/outlet: 101 dumps have outlet.N vars (mostly UPS outlet groups). Stopped.

## Sub-channel C: MIBs
- R1: LibreNMS mibs/ listing (grep vendors) -> fetched 12 MIBs, parsed OBJECT-TYPE/UNITS.
- R2: mibs.observium.org checks: PDU2, Sentry4, PowerNet, LIEBERT-GP-ENVIRONMENTAL, EATON-EPDU, GEIST-V4, VERTIV-V5, RITTAL-CMC-III = 200; Stulz = 404 (only in LibreNMS). oidref.com 200. circitor.fr 301 (not followed). Stopped (no new MIB hosts needed).

## Sub-channel D: Modbus / BACnet maps
- R1 queries: "NETIO Modbus TCP register map PDU pdf"; "Liebert CRAC Modbus register map ..."; "Stulz CyberAir Modbus register list pdf BMS".
  New: NETIO M2M Modbus/TCP v14 (opened); Liebert IntelliSlot Modbus/BACnet guide on ccontrols.com (opened); Vertiv Alber BDS Modbus (opened).
- R2 queries: "Carel pCO supervisory variables list Modbus BACnet CRAC"; "Schneider Uniflair InRow ACRC Modbus register map pdf"; "STULZ C7000 Modbus BACnet variable list"; "BACnet object list CRAH / in-row / RDHx"; "Motivair ChilledDoor / CDU BACnet Modbus points list".
  New: FieldServer Stulz driver manual (opened); Vertiv CoolLoop chiller points list (opened, 9.3 MB).
  Not retrievable: Schneider "Modbus_Register_Map_InRow_ACR" and "Modbus_Register_Map_990-91589" on www.se.com -> 403 Akamai "Access Denied" (site-side); mirror arccontrol.ccontrols.com/support/dp/SchneiderACRC301.pdf -> 502 (proxy CONNECT unreachable), ccontrols.com same path -> 406. Caltech Liebert CRAC guide -> 404. Carel: only BTL listing PDF (cert, no object list) — not cataloged. Motivair: brochures only state BACnet/Modbus, no point list (not cataloged). Trane Symbio points lists exist (non-DC HVAC) — not cataloged (out of DC scope; noted as lead).
  R3 (stop): no further vendor maps found beyond above; Stulz/Carel/Uniflair/Airedale/Motivair official maps are request-only or behind se.com. Stopped after 3 rounds.

## Sub-channel E: Redfish
- R1: redfish.dmtf.org/redfish/mockups/v1 (listing: Simple Rack-mounted Server ... 1897 PDU, 1904 Power Shelf, 1908 CDU). R2: git clone DMTF/Redfish-Publications (blobless): mockups public-pdu, public-cooling-unit, public-power-shelf, public-liquid-cooled-server; json-schema Outlet/Circuit/PowerDistribution/CoolingUnit/CoolingLoop/Pump/Filter/Reservoir/LeakDetector/ThermalEquipment/PowerEquipment. R3: CoolingUnit enum has no CRAC/CRAH (CDU, HeatExchanger, ImmersionUnit, RPU); nothing new. DMTF/Redfish-Mockup-Server is a server tool (github.com page 403); not cataloged separately.

## Sub-channel F: physics/simulation
- R1: ExaDigiT via code.ornl.gov API (group exadigit: 11 projects). RAPS dataloaders read. NEW TIER-2 FINDS inside repos: Frontier CEP 2024-04-07 (datacenterCoolingModel/python/data/04-07-24) and Summit 257-cabinet power + MTW loop 2020-01-19/20 (POWER9CSM/data/summit).
- R2: EnergyPlus testfiles (6 DC IDFs; 'DataCenterHighITE' does not exist in repo), Modelica Buildings DataCenters, Sinergym, HPE dc-rl/SustainDC, OpenDC, CloudSim.
- R3: searches "kaggle synthetic data center CRAC", "synthetic data center telemetry PDU zenodo/huggingface": only BAI-InfraSim (Probable) and Kaggle cold-source (Unconfirmed). Stopped.

### RAPS dataloader index (dataset -> URL in loader code; leads for other channels)
| loader | dataset | URL in code |
|---|---|---|
| marconi100.py | PM100 (Marconi100 job power) | https://zenodo.org/records/10127767 (API title confirmed: "PM100: A Job Power Consumption Dataset of a Large-Scale HPC System") |
| fugaku.py | F-DATA (Fugaku) | https://zenodo.org/records/11467483 (API title "F-DATA: A Fugaku Workload Dataset for Job-centric Predictive Modelling in HPC Systems") |
| adastraMI250.py | Adastra MI250 15 days (Cirou) | https://zenodo.org/records/14007065/files/AdastaJobsMI250_15days.parquet (1.23 MB) |
| lassen.py | LAST (LLNL Lassen job dataset) | https://github.com/LLNL/LAST/ |
| mit_supercloud/ | MIT SuperCloud Datacenter Challenge | s3 bucket mit-supercloud-dataset, prefix datacenter-challenge/202201/ (cpu/, gpu/) |
| frontier.py | Frontier telemetry | "not publicly available" |
| frontier_jobcentric.py | Frontier Job-Centric Telemetry Dataset | https://doi.org/10.13139/OLCF/3013979 -> doi.ccs.ornl.gov (Constellation) 200 |
| frontier_swf.py | Frontier SWF | (no URL) |
| bluewaters.py | Blue Waters | https://bluewaters.ncsa.illinois.edu/data-sets.html, https://databank.illinois.edu/datasets/IDB-2921318, Globus origin 854c1a5c-... |
| aurora.py | ALCF Aurora DIM_JOB_COMPOSITE | https://reports.alcf.anl.gov/data/aurora.html |
| philly.py | Microsoft Philly traces | https://github.com/msr-fiddle/philly-traces |
| gcloudv2.py | Google cluster trace v2 | Google Drive link in gcloudv2.md |
| kestrel.py | NREL Kestrel jobs parquet | path only |
Note: zenodo.org/records/* and reports.alcf.anl.gov returned 403 only when I sent a browser User-Agent; without UA they return 200 (site-side bot filtering, not proxy).

## Sub-channel G: labeled HVAC fault datasets
- R1: doi.org/10.25984/1881324 -> OEDI 5763 -> faultdetection.lbl.gov (7 sets); range-listed FCU, chiller-plant, RTU zips; extracted heads.
- R2: ASHRAE RP-1043: official copy sold by ASHRAE (per search snippet); figshare re-upload 28435232 (CC0 claimed) listed + 11000.xlsx extracted. RP-1312: only via OEDI 910 (Probable); no standalone RP-1312 download found.
- R2: Building Data Genome 2: Zenodo 3887306 range-listed; metadata shows 2 data-centre buildings (Wolf_science_Alfreda, Cockatoo_science_Rex) -> catalogued tier 3.
- R3: Mortar (mortardata.org): TLS "certificate has expired" -> REJECT (Closed, appears unmaintained). Brick schema site (brickschema.org) up but is a schema, not data. Nothing new -> stopped.

## Rejects
- mortardata.org (Mortar dataset): certificate expired, site not usable (Closed).
- Schneider se.com register maps (InRow ACRC, 990-91589): 403 Access Denied (Akamai); arccontrol.ccontrols.com mirror 502 unreachable. Not cataloged (cannot verify).
- Carel BTL listing PDF: certification doc, no object list.
- Motivair CDU/ChilledDoor: brochures only; point list on request (contact via motivaircorp.com product specialist).
- Trane Symbio BACnet/Modbus points lists: non-DC HVAC; out of scope.
- EnergyPlus 'DataCenterHighITE' example: not present in current repo.
- LibreNMS NETIO / Legrand / Airedale / Emerson-cooling fixtures: none exist.

## Blocked hosts
- api.github.com and github.com web pages: 403 "GitHub access ... not enabled / no linked account" (not a network block). Worked around with git clone --filter=blob:none + raw.githubusercontent.com.
- data.jsdelivr.com package listing for librenms: 403 (package too large / refused) — not needed.
- arccontrol.ccontrols.com: proxy CONNECT 502 (unreachable).
- www.se.com: 403 site-side (Akamai).
- mortardata.org: expired TLS certificate.

## Leads for other channels
- Frontier job-centric telemetry (doi 10.13139/OLCF/3013979), PM100, F-DATA, Adastra, LAST, MIT SuperCloud, Blue Waters, Aurora (see table) — workload/power channels.
- DC-HVAC-DT23 (IEEE DataPort, real industrial DC HVAC testbed, 1-min->15-min, rack inlet temp) — appears covered by another worker (scratch has dt23.html).
- ExaDigiT config/*.yaml system descriptions (frontier, summit, perlmutter, lumi, setonix, selene ...) for topology priors.

## Unfinished
- Did not open per-variable details of Modelica DataCenters models.
- OEDI 910 zip not fetched (JS-rendered links).
- Kaggle cold-source dataset not inspected (login).

## Budget
Approx. downloaded: git blobless trees ~6 MB, LibreNMS fixtures+MIBs ~8 MB, observium MIB pages ~8 MB, NUT DDL 3.7 MB, vendor PDFs ~13 MB, ExaDigiT CSV/xlsx ~5 MB, FDD/RP-1043/BDG2 range reads ~4 MB, misc ~3 MB => ~50 MB of 120 MB.
