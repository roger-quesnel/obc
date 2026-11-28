# Public real data center telemetry: catalog

Built 2026-11-27. Each record has a status and says what was checked (see `verification`). Tier 1 includes only sources with rack-PDU or CRAC/CRAH-level series.
Seven channel workers did the searching. The lead re-verified every Confirmed source below that is marked "re-checked" by opening samples directly.
Full records are in `catalog.json`. This file has the shortlist, gaps, coverage matrix, summary tables and per-source details.
Rejects and per-channel query logs are in `search-log.md`.

## 1. Shortlist: acquire first

| # | Source | Why | Smallest subset ≥2 weeks incl. weekend | Size | Status |
|---|---|---|---|---|---|
| 1 | **ORFEO HPC infrastructure measures** (AREA Science Park, Trieste, IT) | Only open, CC-BY source with **per-outlet** power for a whole hall and the **outlet→device** name (195 outlets, 15 PDUs, A/B feeds). Also has a building 3-phase meter, IPMI power and sensors, and a Slurm job table to explain the load. | All 27 daily `pdu_power_*.parquet` files (2026-03-02 00:00 to 03-29 00:00, continuous) in Zenodo record 19456383, plus `energy_meter` (record 19453592). | 33.4 MB (+ meter, small) | Confirmed, re-checked |
| 2 | **NTU Singapore TDC2.0** (DR-NTU Dataverse doi:10.21979/N9/BLBQ2T) | **Per-outlet kW, V, A, PF, kWh** (sockets 1–24 on PDU A and B, plus a PDU total), every 30 s for 7 months. Also rack front/back temp+RH at 3 heights, and DX CRAC fan/compressor/refrigerant temps and pressures, supply-air temp and airflow. The closest match to the outlet-point model. **CC BY-NC.** | Only the whole zip is served (no Range): `curl -L -o TDC2.zip https://researchdata.ntu.edu.sg/api/access/datafile/114645`, then unzip `TDC2.0 Dataset/R0501-P*/2022-09/*` and `SensorGW-*/2022-09/*`. | 1.52 GB download (over this task's 1 GB cap, so not fully pulled here) | Confirmed, re-checked |
| 3 | **CINECA Marconi100 ExaData, facility plugins** (Zenodo 7588815 family) | Real **CRAC** series: 6 Vertiv units at 10 s, with return/supply air temp, setpoints, RH, fan %, compressor %, free-cooling valve. Also the rear-door heat-exchanger **water loop** (supply/return temp, flow, valve, pumps, alarms) and **per-breaker** kW/A/V/PF with facility totals and PUE. Cooling data runs mid-2021 to 2022-09, so it spans seasons. | One month of one plugin, by HTTP Range on the monthly tar (offsets in `samples/cineca-m100-exadata/manifest_22-01_facility_members.txt`). For example `curl -r 11084573184-11086072153 https://zenodo.org/api/records/7589942/files/22-01.tar/content -o Return_Air_Temperature.parquet`. Winter: 22-01 vertiv 34.3 MB + schneider 55.2 MB + logics 48.7 MB. Summer: the same from 21-06 (record 7589131), ≈132 MB. | ≈138 MB per month for all three plugins | Confirmed, re-checked |
| 4 | **OpenStreetMap ops Grafana: APC rPDU2** (Amsterdam, Dublin) | Live **phase, bank and device** current/V/kW/kVA/PF/kWh plus PDU temp/RH. Anonymous Viewer is enabled on purpose in OSM's public chef config. About 1 year of history. Small fleet (4 PDUs). | `curl -G https://prometheus.openstreetmap.org/api/datasources/proxy/uid/oCW3xcdMz/api/v1/query_range --data-urlencode 'query={job="snmp",module="apcups",__name__=~"rPDU2(PhaseStatus(Current|Voltage|Power|ApparentPower|PowerFactor)|BankStatusCurrent|DeviceStatus(Power|ApparentPower|PowerFactor|Energy)|SensorTempHumidityStatus(TempC|RelativeHumidity))"}' --data-urlencode start=<t0> --data-urlencode end=<t0+14d> --data-urlencode step=300` | 1.5 MB gz (sample already in `samples/osm-pdus/`, 2026-11-11..25) | Confirmed, re-checked |
| 5 | **LRZ HPC-ODA: CooLMUC-3 infrastructure** (Zenodo 3701440 / 4671477) | Per-rack **liquid cooling unit** (primary/secondary inlet/return temp, pressures, flow, valve, setpoint, removed heat) next to **15 per-rack power channels** `powerA01..C05` from the DCDB PDU plugin, at 10 s. CC-BY. | `infrastructure_management/sensors/rack0..2/*.csv`, members pulled by Range from the 1.56 GB zip. 18 days, 2019-12-14..31, two weekends. | ≈4.6 MB per rack (compressed) | Confirmed, re-checked |
| 6 | **Kasetsart Univ. DC energy** (Energy Informatics 2024, doi 10.1186/s42162-024-00327-1) | Three-phase meters on **2 CRACs and 2 rack load centres** every 30–46 s for about 8 weeks (2018-05-16..07-10). A 1-minute validated copy on Hugging Face has **CRAC1–6 and ULC1–12**. The full year in the GitHub repo is only a SharePoint link, which now refuses access. | `curl -L -o power_test.csv.gz https://raw.githubusercontent.com/cchantra/energydata/master/power_test.csv.gz` | 21.8 MB | Confirmed |
| 7 | **ORNL Frontier HPC & facility data** (Figshare 24391240) | A **full year (2023) at 10 min**: supply/return temp and flow for 3 cooling subloops, waste heat, compute vs accessory power, PUE. Gives the seasonal and weather response of a warm-water plant. CC BY 4.0. | Whole file: `curl -L -o frontier2023.xlsx https://ndownloader.figshare.com/files/47812750` | 20.2 MB | Confirmed, re-checked |
| 8 | **NTU Singapore TDC1.0** (doi:10.21979/N9/R1KU6R) | Free-cooled tropical testbed. Rack-feed kW, air-con, fan and damper power, return-air control temp and **setpoint**, cold-aisle temps at 3 heights, outdoor temp/RH, every 5 s. Includes **13 setpoint step tests (25→37 °C)**, good for cooling-response lags. CC BY-NC. | Uncontrolled "Fixed ventilation" set: datafile ids 81002, 80735, 80911, 80878, 80836 via `https://researchdata.ntu.edu.sg/api/access/datafile/<id>` (span not verified; file sizes suggest weeks). | ≈110 MB | Confirmed |
| 9 | **AAU Danish server room** (Zenodo 21262042) | Rack temperatures (≈40 probes) and 3 power channels every 1–10 s, with the room **air handler's** supply/extract fan speeds, supply temp, duct pressures and damper, plus a **rack layout file**. Includes load steps (idle to 100 %). CC-BY. | `AAU_supplementary_*.csv` (0.4 MB) plus one per-load file or the 706 MB combined file. 16 days, 2024-09-16..10-02. | 40–706 MB | Confirmed |
| 10 | **Google PowerData2019** (`gs://powerdata_2019`) | 57 production **power domains** (each ~300–2,800 machines, includes floor cooling) at 5 min for all of May 2019, with a machine→domain mapping. A real hyperscale daily/weekly load-shape prior. CC-BY. Here "PDU" means a Google power domain, not a rack PDU. | `curl -O https://storage.googleapis.com/powerdata_2019/cella_pdu6.csv.gz` (one domain, 31 days). The whole set is 3.25 MB. | 45 KB to 3.25 MB | Confirmed |
| (11) | **Wikimedia SNMP PDU metrics in Thanos** | Biggest real rack-PDU fleet found: about 104 Server Technology Sentry4/PRO4X PDUs at 7 sites, about 13 months. Has cord/phase/line/**branch** current, V, W, VA, PF, kWh, **outlet on/off state**, temp/RH probes; the rack is encoded in the instance name. | **Hold:** Wikimedia withdrew the PDU dashboards (404/403), so the data is no longer clearly published for public use, although the Grafana datasource still answers anonymously. Ask Wikimedia SRE (Phabricator) first. A 2-week single-rack sample from one query is in `samples/wikimedia-pdus/`. | ≈4 MB per rack per 2 weeks | Confirmed (access caveat) |

Also worth a look: INL C3 Datacenter hourly facility energy, 2020-07..2026-01, 1.8 MB, CC-BY (tier 3, a multi-year load envelope). The Summit cabinet power plus water-loop logger in ExaDigiT POWER9CSM is only 1 day.
Two tier-1 sources need a paid IEEE DataPort subscription: DC-HVAC-S12 (DX CRAC test stand, 1 min, labelled refrigerant-leak and fouling faults, 17.7 MB) and DC-HVAC-DT23.

## 2. Gaps (no real public time series found)

| Equipment / points | Nearest substitute | What was searched |
|---|---|---|
| **Per-outlet current, V, PF on a production fleet** (outlet kW alone is covered) | NTU TDC2.0 has all five per outlet, but only for a few racks in a testbed. ORFEO has W only. LibreNMS snmprec walks (Raritan PX3: 24 outlets × A/V/W/kWh/PF/state) are a single snapshot. | All repositories with the rPDU/outlet vocabulary; Grid'5000 (outlet W exists but needs an account); Wikimedia/OSM (Sentry4 and rPDU2 here expose no outlet current); OSC 74-PDU trace (Closed: "not publicly available"). |
| **Perimeter chilled-water CRAH**: valve %, CHW ΔT and flow per unit, fan VFD | M100 rear-door loop valve and flow (Schneider PLC); LRZ rack cooling units' valve and flow; Frontier subloop flows and temps. Point lists only: Stulz WIB8000 walk (valve %, water temps, flow), Liebert IntelliSlot Modbus/BACnet guide. | Repositories; EU HPC; IEEE DataPort; vendor sites; ASHRAE RP. |
| **CRAC/CRAH alarm, mode and maintenance logs with fault labels from a production site** | M100 schneider alarm points; ALCF Mira RAS event log (coolant monitor, fan, power-supply events with rack location). Labelled CRAC faults exist only in the IEEE DC-HVAC-S12 test stand (subscription). Non-DC labelled faults: LBNL FDD, ASHRAE RP-1043 and CSIRO's office-AHU set (real BMS at 30 s, 391 injected faults incl. stuck CHW valve) (tier 4). | Literature data statements; Kaggle and Tianchi (synthetic only; the "Cold Source Control" set is gone); IEEE DataPort. |
| **UPS time series** (load %, battery, input/output kW) | Only KHNP Korea monthly UPS1–4 kWh; LibreNMS (77 UPS walks) and NUT DDL (730 dumps) as snapshots. | Repositories, open operators (Wikimedia/OSM expose no UPS), vendor demos (not connected, per rules). |
| **Floor PDU, RPP, busway, branch-circuit monitoring, switchgear, generators** | M100 `logics_pub` per-breaker kW/A/V/PF across 61 panel/device pairs is the closest. Wikimedia Sentry4 branch current is at rack-PDU level. Nothing for generators or switchgear. | Same channels plus EPMS/BMS/DCIM vocabulary; no DCIM or EPMS export found anywhere. |
| **Chiller, tower and pump plant at ≥2 weeks with staging** | Frontier Figshare (loops, 10 min, a year); M100 `Tot_chiller`/`Tot_qpompe` kW; ExaDigiT Frontier CEP has full staging but for 1 day only; the IEEE CH3 chiller plant needs a subscription. | US labs, OSTI, OEDI, IEEE DataPort. |
| **Topology linking outlet → device → rack → cooling zone** | ORFEO (outlet → device name, rack in PDU name); Grid'5000 reference repository (outlet → node → phase; public); AAU layout file; Wikimedia rack in the PDU name (Netbox not public). No source maps cooling units to zones. | All channels. |
| **Site weather alongside** | NTU TDC1 outdoor temp/RH; BDG2; RISE green-data (30 min); ExaDigiT CEP wet-bulb. NLR ESIF PUE also has weather, but data.nlr.gov was offline. | n/a; join from public weather archives by site location. |

Rumours that stay Unconfirmed after search: D.A.V.I.D.E., ENEA CRESCO6, ARCHER2 cabinet power, NERSC OMNI, NCAR NWSC, Binghamton ES2, GaTech CEETHERM, IBM MMT, the ATE 2026 Dublin site, MIT SuperCloud v2 environmental ("coming soon"), Meta, KISTI. Contacts and what was tried are in each record.

## 3. Coverage matrix (real series only; granularity @ interval)

| Source | Rack PDU outlet | PDU branch/phase/inlet | Rack env (inlet/exhaust) | CRAC/CRAH/in-row/RDHx | CHW/water loop | Chiller/tower/pumps | Panel/breaker/UPS | Node/IT power | Facility/PUE | Span |
|---|---|---|---|---|---|---|---|---|---|---|
| ORFEO | outlet W @30 s | — | IPMI sensors | — | — | — | building 3-ph meter | IPMI @≈1 s | — | 28 d |
| NTU TDC2.0 | outlet kW/V/A/PF/kWh @30 s | PDU total @30 s | front/back ×3 @30 s | DX CRAC @30 s | — | — | CF/CM/CP/EF meters | — | — | 7 mo |
| NTU TDC1.0 | — | rack feed @5 s | cold aisle ×3 @5 s | air-con + damper + RA setpoint @5 s | — | — | — | — | PUE file | 2018–19 tests |
| CINECA M100 | — | — | — | 6 Vertiv CRAC @10 s; RDHx loop @20 s | RDHx supply/return/flow @20 s | Tot_chiller/pumps kW @≈61 s | 61 breakers @≈61 s | IPMI per node | Tot, Pue @≈61 s | 2021-06..2022-09 (facility) |
| LRZ HPC-ODA | — | 15 rack power channels @10 s | — | rack cooling unit @10 s | primary/secondary @10 s | — | — | — | — | 18 d |
| Kasetsart | — | rack load centre 3-ph @30–46 s | — | 2 CRAC 3-ph power @30–46 s (6 in HF copy) | — | — | — | — | — | ≈8 wk |
| Wikimedia (hold) | outlet state | cord/phase/line/branch @≈5 min | PDU probes | — | — | — | — | IPMI ≈2,100 hosts | — | ≈13 mo rolling |
| OSM ops | — | phase/bank/device @≈5 min | PDU probe | — | — | — | — | — | — | ≈1 yr rolling |
| AAU server room | — | 3 power channels @1–10 s | ≈40 probes | AHU fans/supply T/damper | — | — | — | — | — | 16 d |
| Kuzay DiB 2022 / ECO-Qube Radius | — | — | NetBotz exhaust @10 s | APC InRow @10 s | — | — | — | — | — | ≈2 h runs |
| Frontier Figshare | — | — | — | — | 3 subloops @10 min | — | — | compute kW | PUE @10 min | 1 yr |
| ExaDigiT Frontier CEP | — | — | — | — | HTW/CTW @30 s–10 min | staging, fans, pumps | — | — | — | 1 d |
| ExaDigiT POWER9CSM (Summit) | — | cabinet kW @1 min (257) | — | — | loop logger | — | — | — | cooling kW | 1 d |
| Google PowerData2019 | — | — | — | — | — | — | power domain util @5 min | — | — | 31 d |
| HazardNet Marconi A2 | — | — | node inlet/outlet @10 min | — | — | — | — | node power | — | 2019 |
| SURF Lisa / CINES Adastra / Melbourne UCC'23 | — | — | node inlet (UCC) | — | — | — | — | node @15 s / job @20 s / host @10 min | — | months |
| Summit (Globus) / NLR Eagle (offline) / Blue Waters (Globus) | — | cabinet kW (BW) | inlet (BW) | XDP air temp, fan (BW) | — | — | — | node @1 s–1 min | — | months–years (Probable) |
| INL C3 / LAST (Perlmutter, Cori, Hawk, LUMI) / BDG2 | — | — | — | — | — | — | — | — | facility kWh @1 h / system kW @30 s–15 min | years |


## 4. Catalog summary (129 records; full fields in catalog.json)

| Tier | Confirmed | Probable | Unconfirmed | Closed |
|---|---|---|---|---|
| 1 | 11 | 5 | 7 | 0 |
| 2 | 16 | 18 | 5 | 0 |
| 3 | 15 | 15 | 3 | 0 |
| 4 | 20 | 11 | 2 | 1 |

### Tier 1 (23)

| Name | Operator / facility | Country | Type | Access | Span / interval | Finest | Status |
|---|---|---|---|---|---|---|---|
| A Danish high-resolution dataset for a server room: airflow, air temperature and power measurements | Aalborg University server room | Denmark | research testbed | download | 2024-09-16 to 2024-10-02 (supplementary files) / power/temperature 1-10 s (rows repeat at same second); air speed 10 s; supplementary 2-15 min | rack | Confirmed |
| An Air Free-Cooled Tropical Data Center (TDC1.0) Dataset - NTU Singapore | NTU Singapore air free-cooled DC testbed (3 server rooms, 12 racks, 60 kW rating) | Singapore | research testbed | download | 2018-2019 (e.g. test 25: 2018-11-02 13:00 to 2018-11-03 19:00) / 5 s (rack/aircon/temp), 60 s outdoor | rack | Confirmed |
| An Air-Cooled Tropical Data Center (TDC2.0) Dataset - NTU Singapore | NTU Singapore (Rui Tan group) air-cooled DC testbed, 521 servers running real workloads; sensing by Ascenix Pte Ltd | Singapore | research testbed | download | 2022-09 to 2023-03 (folder months; README fig) / 30 s (SNMP polled at :00/:30) | outlet | Confirmed |
| HPC infrastructure measures dataset (ORFEO datacenter) | ORFEO research datacenter, AREA Science Park / University of Trieste | Italy | HPC | download | 2026-03-02 to 2026-03-29 (28 days) / pdu_power 30 s per outlet (measured in sample; README says 1 Hz for compute metrics); energy_meter 30 s | outlet | Confirmed |
| HPC-ODA Dataset Collection - Infrastructure Management segment (CooLMUC-3) | Leibniz Supercomputing Centre (LRZ), CooLMUC-3, Garching | Germany | HPC | download | 2019-12-14 00:00:10 .. 2019-12-31 22:59:50 (rack0, observed; ~18 days incl. weekends) / 10 s (observed) | PDU | Confirmed |
| Kasetsart University data center energy dataset (Energy Informatics 2024 data note, cchantra/energydata) | Kasetsart University data center (Office of Computer Services), Bangkok | Thailand | enterprise | download | 2018-05-16 14:41 to 2018-07-10 10:21 (about 8 weeks; full file read 2026-11-28). Paper says about 1 year collected; the rest is not public. / 30-31 s or 45-46 s per meter (measured 2026-11-28; earlier ~15 s estimate was wrong) | branch | Confirmed |
| M100 ExaData (Marconi100 holistic ExaMon dataset) | CINECA / University of Bologna (ExaMon), Marconi100, CINECA data center room F, Casalecchio di Reno (Bologna) | Italy | HPC | download | 2020-03 to 2022-09 (31 months). Facility plugins: logics/schneider effectively empty in 2020 (20-12: logics files ~1.6 KB, one row each; schneider dir empty); vertiv, schneider, logics populated by 2021-06 and 2022-01 (checked); 22-09 has vertiv+schneider (walk stopped before logics) / vertiv 10 s per device (observed); schneider 20 s per panel (observed); logics ~61 s (observed); ipmi 20 s per node (doc); weather 10 min (doc) | node | Confirmed |
| Numerical and experimental dataset for an air-cooled data center (Data in Brief 2022, Kuzay et al.) | Small enterprise data center, Turkey (Design and Simulation Tech. / Eskisehir; APC InRow + NetBotz instrumented) | Turkey | enterprise | download | 2022-06-03, ~2 h per design (12:40-14:40 retrofitted, 15:00-17:00 previous) / 10 s bursts (irregular) | rack | Confirmed |
| Numerical and experimental dataset for an air-cooled data center (ECO-Qube, Radius DC retrofit) | Radius Solution Center data room, Istanbul (Design and Simulation Tech. / ECO-Qube H2020 956059) | Turkey | enterprise | download | 2022-06-03 15:00-17:00 (baseline, door opened) and a retrofitted run (2 h each) / 10 s (observed) | rack | Confirmed |
| OpenStreetMap Foundation operations: APC rack PDU metrics (rPDU2 MIB via snmp_exporter) in public Grafana | OpenStreetMap Foundation; Amsterdam and Dublin hosting sites | NL, IE | colo | API | rolling ~1 year (present 2025-11-24; absent 2025-02-19); live / scrape interval not stated; 5-min step used | branch | Confirmed |
| Wikimedia Foundation rack PDU metrics (Server Technology Sentry4 + PRO4X via snmp_exporter) in public Grafana/Thanos | Wikimedia Foundation; colo cages eqiad (Equinix Ashburn), codfw (CyrusOne Carrollton), esams (Amsterdam), ulsfo (San Francisco), eqsin (Singapore), drmrs (Marseille), magru (Sao Paulo) | US, NL, SG, FR, BR | colo | API | rolling ~13 months (data present 2025-10-20, absent 2025-08-24; checked 2026-11-27); live / scrape interval not stated in dashboard (Grafana timeInterval 30s); range queries at any step; 5-min step used for sample | branch | Confirmed |
| Blue Waters System Monitoring Data Set: System Environment Data Collections (SEDC cabinet/chassis) | NCSA, Blue Waters (Cray XE6/XK7, 288 cabinets), National Petascale Computing Facility, Urbana IL | USA | HPC | download | not stated on page (Blue Waters operated 2012-2021) / not stated | rack | Probable |
| DC-HVAC-DT23: Data Center Cooling Telemetry and Probabilistic Surrogate Rollout Dataset | DATARK LLC / DATCHECK LLC experimental HVAC set-up of an industrial data center, Yekaterinburg | Russia | research testbed | download | six sessions Apr 2025 - Jan 2026 (doc claim); 9,570 samples / 1 min acquired, released as 15-min averages (doc claim) | rack | Probable |
| DC-HVAC-S12: Data Center HVAC Anomaly Detection Dataset | DATARK LLC experimental HVAC test stand of an industrial data center | Russia (per related DT23 record) | research testbed | download | May 2025 - Jan 2026 (README) / 1 min | rack | Probable |
| Grid'5000 Kwollect metrics: pdu_outlet_power_watt and wattmetre_power_watt (+ public reference-repository PDU/outlet mapping) | Grid'5000 (Inria/CNRS/RENATER), 12 sites incl. Lyon, Nancy, Lille, Nantes, Rennes, Grenoble, Toulouse | France (and Luxembourg, Belgium/Louvain) | research testbed | API | rolling history (retention not stated on page) / wattmetre: 1 s averages by default, 20 ms on demand; PDU outlet: per PDU polling (not stated) | outlet | Probable |
| LANL Trinity Open Science Environmental Sensors Data (SEDC) | LANL, Trinity (Cray XC40) | USA | HPC | download | 2016-02-09 to 2016-02-18 / not stated | rack | Probable |
| 5-year sub-metered cooling data of an anonymised commercial data centre in Dublin (Applied Thermal Engineering 2026, 'A virtual model of data centre cooling') | Anonymised commercial-scale data centre, Dublin; authors TU Dublin and Trinity College Dublin | Ireland | colo | request | 5 years (abstract) / 'high-resolution' (abstract), unknown | facility | Unconfirmed |
| Binghamton University ES2 research data center lab experiments (CRAH, rear-door HX, containment) | Binghamton University ES2 (NSF IUCRC Energy-Smart Electronic Systems) data center lab | USA | lab | request | — / — | rack | Unconfirmed |
| CLUMEQ_power: R analyses of IBM rack PDU, server and MGE UPS power | CLUMEQ (Calcul Québec) HPC centre; racks ST-1R01..1R05, GSS racks | Canada | HPC | request | repo last commit 2016-04-12 / hourly (per report titles) | rack | Unconfirmed |
| ENEA CRESCO6 data center environmental / cooling / node sensor data | ENEA Portici research centre, CRESCO6 (434 nodes) | Italy | HPC | request | — / — | node | Unconfirmed |
| Georgia Tech CEETHERM Data Center Laboratory measurements (e.g. chiller failure event) | Georgia Tech CEETHERM Data Center Laboratory | USA | lab | request | — / — | room | Unconfirmed |
| IBM Measurement and Management Technology (MMT) distributed DC sensing (DOE Recovery Act final report) | IBM Research (T.J. Watson) and DOE demonstration sites | USA | enterprise | request | — / — | room | Unconfirmed |
| NERSC OMNI facility + systems telemetry (Cori/Perlmutter, Wang Hall cooling towers) | NERSC / LBNL Shyh Wang Hall | USA | HPC | request | — / — | facility | Unconfirmed |

### Tier 2 (39)

| Name | Operator / facility | Country | Type | Access | Span / interval | Finest | Status |
|---|---|---|---|---|---|---|---|
| Adastra jobs with power telemetry (MI250 / GENOA) | GENCI/CINES, Adastra (HPE Cray EX), Montpellier | France | HPC | download | 2026-01-26 .. 2026-05-26 (eligible/end_time stats, 90-day file) / 20 s resampled (per description; raw from Cray pm_counters) | node | Confirmed |
| Data-driven analysis of a cloud data center: workload, energy and temperature (UCC 2023 dataset) | Production research cloud data center (University of Melbourne, hosts qh2-rcc*; paper authors TU Wien/Monash/Melbourne) | Australia | enterprise | download | dataset1 2018-10-09 to 2019-05-30; dataset2 2019-02-01 to 2019-06-20 (seen in head/tail range reads); paper: up to nine months, >26,000 cores, ~1300 VMs / 10 min | node | Confirmed |
| Field validation of KPI-informed energy efficiency improvements in two small data centers (AAU + PSNC) | Aalborg University pilot server room (Denmark) and Poznan Supercomputing and Networking Center (Poland) | Denmark; Poland | lab | download | AAU: 16 test runs of 24 h (time 0-1438 min); PSNC: one 48 h series (0-2870 min); calendar dates not given / AAU 2 min; PSNC 10 min | room | Confirmed |
| Frontier HPC & Facility Data (waste heat) | ORNL OLCF, Frontier supercomputer data center (Building 5600) | USA | HPC | download | 2023-01-01 00:00 to 2023-12-31 23:50 / 10 min | facility | Confirmed |
| Frontier central energy plant (CEP) 24 h facility data, 2024-04-07 (shipped with ExaDigiT datacenterCoolingModel) | ORNL OLCF Frontier (exascale, HPE Cray EX) | US | HPC | download | 2024-04-07, 24 h (time 0-86400 s) / mixed per file: 30 s (PT-04A/B/C, DPT-07), 1 min (CTWS AVG, HTWS AVG, OA Wetbulb Temp), 2 min (HTWR AVG, CT Fan SPD, CTW Flow, HTW Flow), 10 min (CTWR AVG, DPT-01A/B, DPT-04B, PTR-07, PTS-07, HTWP SPD, CTWP SPD), event-based counts (CT Cells, CTWPs, EHXs, HTWPs staged) | facility | Confirmed |
| Google PowerData2019 power traces (57 power domains) | Google (10 Borg cells; 8 from ClusterData2019 + 2 medium-voltage power plane (MVPP) domains) | US/global (anonymized locations) | hyperscale | download | 2019-05-01 00:00 PT to 2019-05-31 (one month) / 5 min averages (8,928 rows per domain = 31 days) | PDU | Confirmed |
| Grid'5000 wattmetre export inside 'Dynamic Software Product Line for Improving Energy Efficiency of Cloud Applications' (Zenodo) | Grid'5000 Lyon (taurus nodes) | France | research testbed | download | 2026-03 runs, seconds each (sample run 11 s) / 1 s | node | Confirmed |
| HPC-ODA v1.1 - DEEP-EST temperature segment (JSC) | Jülich Supercomputing Centre (JSC), DEEP-EST modular system (CM and ESB modules), via LRZ DCDB | Germany | HPC | download | CM rcu01: 2020-11-03 07:39 .. 2020-11-04 03:38 (observed, ~20 h); controlled experiments with secondary inlet setpoints 35-45 °C / 10 s | node | Confirmed |
| HazardNet dataset: Marconi A2 node inlet/outlet air temperature and power | CINECA / UniBo (ExaMon), Marconi A2 (KNL partition) | Italy | HPC | download | 2019-01-14 18:10 .. 2019-12-31 (per description; first rows seen 2019-01-14 18:10) / 10 min (observed) | node | Confirmed |
| High-resolution AI data center training workloads on single and multiple GPU nodes (Scientific Data 2026) | H100 and B200 8-GPU nodes (host data center not identified in what I read) + RTX 3060 workstations | not stated (seen) | other | download | sessions of minutes-hours, 2025 (e.g. 2025-09-17) / sub-second (~0.1 s, irregular) | node | Confirmed |
| OpenDC-M3SA reproducibility capsule (TU Delft/VU AtLarge): 'fp-reality' measured cluster power + SURF/Marconi/Solvinity traces | AtLarge Research (VU Amsterdam / TU Delft); reality trace from a cluster with host ids r10n1..r27n31 (SURFsara-style naming; inputs/surfsara) | Netherlands | research testbed | download | 168 h (7 days) in fp-reality; calendar date not given (timestamp is ms offset) / 30 s | facility | Confirmed |
| Operational data from the Luleå demosite in WEDISTRICT (fuel-cell powered immersion micro data center) | RISE Research Institutes of Sweden, ICE datacenter site, Luleå | Sweden | research testbed | download | 2023-01-11 .. 2023-06-16 (observed) / 1 h (observed) | node | Confirmed |
| RISE ICE Lulea server wind-tunnel: air vs two-phase direct-to-chip (ZutaCore) hybrid cooling of 9 OCP servers (HEATWISE) | RISE Research Institutes of Sweden, ICE data center lab, Lulea (server wind tunnel) | Sweden | lab | download | 2024-09-20 to 2024-09-23 (hybrid), 2024-10-31 to 2024-11-05 (air) / 5 min | node | Confirmed |
| SURF Machine Metric Dataset [2019-12-29, 2020-08-07] (Lisa, Prometheus, 327 metrics) | SURF (SURFsara), Lisa cluster, Amsterdam | Netherlands | HPC | download | 2019-12-29 .. 2020-08-07 / 15 s (observed in GPU temp file) | node | Confirmed |
| Summit per-cabinet power + MTW cooling loop data, 2020-01-19/20 (shipped with ExaDigiT POWER9CSM) | ORNL OLCF Summit (IBM POWER9/V100, 257 cabinets) | US | HPC | download | 2020-01-19 15:08:30 to 2020-01-20 15:08:00 (24 h) / cabinet power 60 s (1439-1440 rows); GDS logger 30 s sampling, exported as 1-min MIN/MAX | rack | Confirmed |
| Wikimedia Foundation per-server IPMI power, inlet/exhaust temperature and fan metrics (public Grafana/Thanos) | Wikimedia Foundation; eqiad, codfw, esams, ulsfo, eqsin, drmrs, magru | US, NL, SG, FR, BR | colo | API | rolling ~13 months (2,115 hosts present at 2025-10-20) / not stated; arbitrary query step | node | Confirmed |
| ALCF Public Data: Mira RAS_EVENT (incl. Coolant_Monitor, Fan, Temp_Sensor, power supply categories) | Argonne ALCF, Mira (IBM Blue Gene/Q, 48 racks) | USA | HPC | download | 2013-04-09 to 2020-12-31 / event-based | rack | Probable |
| ALCF Public Data: POLARIS_GPU_NODE | Argonne ALCF, Polaris (HPE Apollo 6500, 560 nodes x 4 A100) | USA | HPC | download | 2023-09-20 to 2026-11-16 / not stated (sample timestamps sub-second precision) | node | Probable |
| Beneath the SURFace: Lisa trace archive (encrypted Parquet) | SURF, Lisa (and Cartesius description) | Netherlands | HPC | download | ~7.5 months 2020 (per description) / 15 s (per description) | node | Probable |
| Blue Waters System Monitoring Data Set: Cray system sampler (LDMS) node metrics, MSR, syslogs, Torque | NCSA Blue Waters | USA | HPC | download | not stated / not stated | node | Probable |
| Chameleon Cloud power monitoring (IPMI/DCMI node power and temperature, RAPL tools) | Chameleon Cloud (UChicago / TACC / NCAR and other sites) | USA | research testbed | API | n/a / user-defined | node | Probable |
| Dataset of Generative AI Workload Power Profiles (Kestrel) | NLR ESIF, Kestrel GPU nodes | USA | HPC | download | not stated / 5/10 Hz (0.2/0.1 s) | node | Probable |
| Examon data from Marconi HPC system (snapshot, Jan & May 2020) | CINECA / UniBo, Marconi | Italy | HPC | download | January and May 2020 (per description) / 5-min avg/var (source 5-10 s) per description | node | Probable |
| Frontier Job-Centric Telemetry Dataset | ORNL OLCF, Frontier (HPE Cray EX) | USA | HPC | download | selected days in 2024-2025 (152,400 jobs) / not stated | node | Probable |
| Generic and ML Workloads in an HPC Datacenter (SURF Lisa 2022) | SURF, Lisa (338 nodes) | Netherlands | HPC | download | Slurm 2021-12..2022-11; Prometheus 2022-06..2022-11 (per description) / 30 s (per description) | node | Probable |
| Interval Control Dataset (CH3_interval_control_dataset) | data-center water-side mechanical cooling plant (site not named) | not stated | enterprise | download | 2025 / ~20 min (doc) | facility | Probable |
| Long Term Per-Component Power and Thermal Measurements of the OLCF Summit System | ORNL OLCF, Summit (IBM AC922, 4,626 nodes, 256 racks) | USA | HPC | download | 5 month-long segments: 2020-01, 2020-08, 2021-02, 2021-08, 2022-01 / 10 s and 1 min means (derived from 1 Hz BMC telemetry) | node | Probable |
| M100 dataset: time-aggregated data for anomaly detection | CINECA / UniBo, Marconi100 | Italy | HPC | download | per record: same period as M100 (2020-03..2022-09) (not inspected) / 15-min aggregates (avg, std, min, max) of IPMI metrics per record description | node | Probable |
| NLR HPC Eagle GPU Node Metrics (6 nodes, Ganglia + iLO) | NLR ESIF, Eagle GPU nodes r103u17, r103u21, r104u29, r104u33, r105u09, r105u15 | USA | HPC | download | not stated / not stated | node | Probable |
| NLR HPC Eagle Node Power Data (iLO, 1 min, all nodes) | NLR (formerly NREL) ESIF, Eagle (HPE, ~2,000 nodes, 2019-2024) | USA | HPC | download | 2019-04 to 2024-08 / 1 min instantaneous snapshots | node | Probable |
| NLR HPC Facility Power Usage Effectiveness (PUE) Data (ESIF data center) | NLR (formerly NREL), Energy Systems Integration Facility (ESIF) HPC data center, Golden CO | USA | HPC | download | not stated on OpenEI page / not stated | facility | Probable |
| OLCF Summit Supercomputer GPU Snapshots During Double-Bit Errors and Normal Operations | ORNL OLCF, Summit | USA | HPC | download | not stated / 1 Hz BMC source (per OSTI abstract) | node | Probable |
| Peregrine HPC Energy Research | NREL ESIF, Peregrine | USA | HPC | download | jobs before 2015-10; April 2015 full month / not stated | node | Probable |
| RISE Green Data (Xarepo/RISE-green-data) | RISE Luleå data center (Kubernetes cluster) | Sweden | research testbed | download | 2020-03-18 to 2020-06-02 / weather 30 min; node interval not stated | node | Probable |
| BodenTypeDC operational dataset (H2020 768875) | Boden Type Data Center prototype (RISE/EcoDataCenter/Vertiv/...), Boden | Sweden | research testbed | request | — / — | node | Unconfirmed |
| D.A.V.I.D.E. (CINECA/E4) power monitoring data | CINECA / E4, D.A.V.I.D.E. (retired Jan 2020) | Italy | HPC | request | — / — | node | Unconfirmed |
| KISTI Nurion/Neuron per-job power usage generation (per-node power files) | KISTI National Supercomputing Center (Nurion 8,432 nodes; Neuron 76 servers / 152 GPUs), Daejeon | South Korea | HPC | request | unknown (2020 paper) / unknown | node | Unconfirmed |
| MIT AI Systems Dataset: Environmental, Compute, and Workload Traces (DCC Version 2) | MIT Lincoln Laboratory Supercomputing Center (TX-GAIA) | USA | HPC | request | — / — | rack | Unconfirmed |
| Meta hyperscale power planning artifacts (PowerSight, OSDI'26 'Hardware Lifecycle-Aware Power Planning') | Meta production data centers (millions of servers, compute/storage/AI racks) | US/global | hyperscale | request | unknown / unknown | rack | Unconfirmed |

### Tier 3 (33)

| Name | Operator / facility | Country | Type | Access | Span / interval | Finest | Status |
|---|---|---|---|---|---|---|---|
| Alibaba Cluster Trace Program (v2017, v2018, GPU v2020/2023/2025/2026, microservices, AMTrace v2022, GenAI/MaaS 2026) | Alibaba Group / Alibaba Cloud production clusters | China | hyperscale | download | v2018 8 days; GPU v2020 2 months; GPU v2026 six months (relative days) / v2018 machine usage ~10 s-1 min per docs (not verified); GPU v2026 hourly | node | Confirmed |
| Building Data Genome 2 (BDG2) — hourly meter data for 1636 non-residential buildings incl. 2 tagged data centres | BUDS Lab (NUS) et al.; ASHRAE GEPIII sites | international (19 sites, mostly US/EU) | other | download | 2016-01-01 to 2017-12-31 / hourly | facility | Confirmed |
| C3 Datacenter Hourly Power Usage | Idaho National Laboratory (NSUF), C3 Datacenter / IF-692 High Performance Computing Center, Idaho Falls | US | HPC | download | 2020-07-18 09:00 to 2026-01-31 23:00 / 1 h | facility | Confirmed |
| F-DATA: Fugaku workload dataset (job-level energy and node power) | RIKEN Center for Computational Science, Supercomputer Fugaku (Kobe) | Japan | HPC | download | 2021-03 to 2024-04 (~24 million jobs) / per job (no time series): start/end timestamps, JST (+09) | node | Confirmed |
| Google data centers quarterly and TTM PUE by campus (2008-2026) | Google, fleet and ~30 named campuses (e.g. Berkeley County SC, Bristow VA, Central Ohio, The Dalles OR) | US, EU, Asia (multi) | hyperscale | dashboard | 2008 to 2026 Q2 (year tabs 2008..2026) / quarterly + trailing-twelve-month | facility | Confirmed |
| HPC System Usage Data (ARCHER2 Slurm summary) | EPCC, ARCHER2 | United Kingdom | HPC | download | from 2020-09 (first rows, unix 1600935888) over multiple years (per description) / per job | node | Confirmed |
| Incheon Metropolitan City Hall data center (IDC building) monthly electricity 2020-2021 | Incheon Metropolitan City (총무과), city data center building | South Korea | enterprise | download | 2020-01 to 2021-07 / monthly | facility | Confirmed |
| KHNP (Korea Hydro & Nuclear Power) Gyeongju HQ data center electricity use 2020, by UPS / CRAH / chiller | Korea Hydro & Nuclear Power Co., Ltd., Gyeongju headquarters data center (ICT융합처 ICT계획부) | South Korea | enterprise | download | 2020-01 to 2020-12 / monthly totals (plus derived daily and hourly averages) | room | Confirmed |
| LBNL 'Agency X' Data Center Energy Efficiency Assessment (Final Report, 2015) - anonymized federal data center | Anonymized US federal agency data center (assessed by LBNL) | US | enterprise | download | site visits June 2015, October 2015 (and February 2015 observation) / spot / one-time portable metering and built-in UPS meters; environmental monitoring mentioned | room | Confirmed |
| LLNL LAST Lassen Supercomputer Job Dataset (IBM CSM) | LLNL, Lassen (IBM AC922, ~795 nodes) | USA | HPC | download | 2018-08-22 to 2020-11-18 (OSTI title) / per job allocation per node | node | Confirmed |
| LLNL LAST Power-Provisioning-Dataset (incl. HLRS Hawk, CSC LUMI, CINECA Marconi-100 system power) | HLRS Hawk (Stuttgart), CSC LUMI (Kajaani), CINECA Marconi-100 (+ US systems) | Germany; Finland; Italy | HPC | download | Hawk 2023-02-28..2023-12-31; LUMI 2023-11-07..2024-03-14; Marconi-100 2021-03-19..2022-09-28 (paper table) / Hawk 15 min; LUMI 10 min; Marconi-100 60 s | facility | Confirmed |
| MIT Supercloud Dataset (Datacenter Challenge v1, 202201) | MIT Lincoln Laboratory Supercomputing Center, TX-GAIA / Supercloud (Holyoke MGHPCC) | USA | HPC | download | ~2021 (sample GPU file epoch 1632719875 = 2021-09-27; node-data from 1614556501 = 2021-02-28) / GPU 100 ms (nvidia-smi); CPU 10 s (Slurm profiler); node 5 min | node | Confirmed |
| NREL Eagle supercomputer jobs (11M jobs) | NREL ESIF, Eagle | USA | HPC | download | 2018-11 to 2023-02 / per job | node | Confirmed |
| NREL RSF Measured Data 2011 (incl. Total Data Center kW) | NREL Research Support Facility (office building with on-site data center), Golden CO | USA | enterprise | download | 2011-01-01 00:00 to 2011-12-31 23:00 / 1 h | room | Confirmed |
| PM100: job power consumption dataset (Marconi100) | CINECA / UniBo, Marconi100 | Italy | HPC | download | 2020-05..2020-10 (end_time stats 2020-05-06..2020-10-13) / per-job power arrays at 20 s (per digital-twin literature; array spacing not verified) | node | Confirmed |
| A full-year data regarding a smart building (GECAD, Polytechnic of Porto) | Polytechnic of Porto research building (Zone#2 includes a server room) | Portugal | other | download | one year (dates not inspected) / 5 min | room | Probable |
| ALCF Public Data: DIM_JOB_COMPOSITE / DIM_MACHINE_STATUS / TASK_HISTORY / THETA_HARDWARE_ERROR (Mira, Theta, ThetaGPU, Polaris, Aurora, Cooley, Intrepid) | Argonne ALCF | USA | HPC | download | 2008-2026 depending on machine / per job/task/outage/error | node | Probable |
| ALCF Public Data: Theta GEOPM power-cap experiment traces | Argonne ALCF, Theta (Cray XC40) | USA | HPC | download | 2019-02-05 (single day experiments) / GEOPM trace interval (not stated) | node | Probable |
| ATLAS: Analysis of Traces from Los Alamos Supercomputers (CMU PDL) | LANL clusters (Mustang, Trinity) + others, hosted by CMU PDL | USA | HPC | download | — / per job | node | Probable |
| Azure Public Dataset (VM traces 2017/2019, Functions, LLM inference 2023/2024, Pod traces, GreenSKU carbon model) | Microsoft Azure | US/global | hyperscale | download | LLM 2024: 2024-05-10..19 / per invocation (LLM); 5 min CPU readings (VM traces, per README not verified) | node | Probable |
| DC Health - Node performance data from a real datacenter of the Instituto Metropole Digital/UFRN | Instituto Metropole Digital, UFRN | Brazil | enterprise | download | 2021-2022 (about a year, doc) / — | node | Probable |
| Data Server Energy Consumption Dataset (ESPOL CTI) | ESPOL Information Technology Center (one HP Z440 workstation) | Ecuador | enterprise | download | 245 days May-Dec (year per paper 2022 era) / 1 s (1-min means in allDataMean) | node | Probable |
| FRESCO multi-institutional HPC job dataset (Purdue Anvil/Conte, TACC Stampede, UIUC) | Purdue RCAC, TACC, UIUC | USA | HPC | download | 75 months (per search summary, not verified) / job-level time series (XDMoD) | node | Probable |
| HPC-JEEP: Energy usage on ARCHER2 and DiRAC COSMA (+ energy-based charging dataset) | EPCC, ARCHER2, Advanced Computing Facility, Edinburgh | United Kingdom | HPC | download | not determined (2022) / per job (Slurm ConsumedEnergy) | node | Probable |
| MIT Supercloud HPCA'22 GPU trace sample (dcgm, nvidia_smi) | MIT LLSC TX-GAIA | USA | HPC | download | not stated / nvidia_smi 100 ms | node | Probable |
| NLR HPC Eagle Jobs Data and Additional Energy Metrics | NLR ESIF, Eagle | USA | HPC | download | 2018-11 to 2024-06 / per job | node | Probable |
| NLR HPC Kestrel Jobs Data | NLR ESIF, Kestrel (HPE Cray EX) | USA | HPC | download | 2023-08 to 2025-12 / per job | node | Probable |
| NREL HPC Eagle Jobs Data (3 months with derived power) | NREL ESIF, Eagle | USA | HPC | download | 2019-12, 2020-04, 2020-08 / per job | node | Probable |
| Off-Grid Cloud Data Center Renewable Forecasting Dataset (EQCAM) | 'National University Hospital Energy Innovation Center (NUHEIC), Oslo' (as stated) | Norway | other | download | 2022-02-03..2025-07-03 (per description) / 10 min (per description) | facility | Probable |
| Opcore (ex-Scaleway Datacenter) live PUE/WUE dashboards for PAR2 (DC2), PAR3 (DC3), PAR5 (DC5) | Opcore SAS (formerly Scaleway Datacenter / online.net); Paris-area DC2, DC3, DC5 | FR | colo | dashboard | page shows 'Historical Telemetry' with period buttons and 'Annualized TTM' banner; span unknown / page claims real-time readings ('Last reading' badge); interval unknown | facility | Probable |
| ARCHER2 compute cabinet power (Graphite/Grafana) | EPCC, ARCHER2 | United Kingdom | HPC | request | — / — | rack | Unconfirmed |
| Meta (Facebook) Prineville / Forest City near-real-time PUE & WUE dashboards (2013-) | Meta Platforms; Prineville OR, Forest City NC | US | hyperscale | dashboard | 2013 launch per press (search snippets only) / near-real-time per 2013 press (not verified) | facility | Unconfirmed |
| NCAR-Wyoming Supercomputing Center facility energy/cooling monitoring | NCAR NWSC, Cheyenne WY | USA | HPC | request | — / 15 min (per OpenSky SIParCS record summary in search results; not opened) | facility | Unconfirmed |

### Tier 4 (33)

| Name | Operator / facility | Country | Type | Access | Span / interval | Finest | Status |
|---|---|---|---|---|---|---|---|
| ASHRAE RP-1043 centrifugal chiller fault data (third-party figshare re-upload 'Chiller operation data set') | ASHRAE RP-1043 (Comstock & Braun, 90-ton centrifugal chiller lab tests); re-uploaded to figshare | US | lab | download | lab test runs (minutes-hours each) / ~10 s (per RP-1043 literature; not verified) | other | Confirmed |
| CSIRO AHU fault-detection dataset (Newcastle office building, AHU9 and AHU10) | CSIRO Energy, 4-storey operational office building, Newcastle | Australia | other | download | AHU9 index 2013-05-01 09:00 to 2015-05-22 17:00; fault experiments April-November 2013 / 30 s | room | Confirmed |
| CloudSim power package: SPECpower-based server power models + PlanetLab VM CPU utilization traces | CLOUDS Lab, University of Melbourne (Cloudslab/cloudsim) | AU | other | download | PlanetLab days 2011-03-03 .. 2011-04-20 (10 days) / 5 min (CloudSim convention; files not opened) | node | Confirmed |
| Cold air bypass within contained aisle data centres - experimental bypass measurements (Univ. Leeds) | University of Leeds lab + Digiplex commercial DC (co-funder) | UK | lab | download | one-off experiments, 2015-2016 / n/a (spot air-speed readings) | rack | Confirmed |
| DMTF Redfish mockups: public-pdu (rack PDU + floor PDU + transfer switch), public-cooling-unit (CDU), public-power-shelf, public-liquid-cooled-server; Redfish schemas PowerDistribution/Outlet/Circuit/CoolingUnit | DMTF Redfish Forum (Redfish-Publications repo, Oct 2026 bundle) | international | other | download | static mock values / n/a (Sensor SensingInterval 'PT5S' declared) | outlet | Confirmed |
| EnergyPlus data center example/test IDFs (ElectricEquipment:ITE:AirCooled / LiquidCooled, CRAC, economizer) | NREL/DOE EnergyPlus (github NREL/EnergyPlus, develop @3659eb79, 2026-11-23) | US | other | download | simulation (annual/design days per RunPeriod) / zone timestep; Output:Variable reported Hourly in examples | room | Confirmed |
| ExaDigiT digital twin (RAPS power/scheduling simulator, AutoCSM, datacenterCoolingModel, POWER9CSM FMUs) incl. RAPS dataloader index | Oak Ridge National Laboratory (OLCF) - ExaDigiT group on code.ornl.gov | US | HPC | download | simulation / RAPS default 1-15 s ticks (input_04-07-24.csv uses 15 s) | node | Confirmed |
| FieldServer FS-8700-125 Stulz driver manual (Stulz monitoring protocol point list) | Sierra Monitor / MSA FieldServer (hosted by Chipkin) | US | other | download | n/a / n/a | other | Confirmed |
| LBNL Fault Detection and Diagnostics Data Sets (RTU, SD-AHU, DD-AHU, FPU/VAV, FCU, chiller plant, boiler plant; labeled faults) | LBNL with PNNL, NREL, ORNL, Drexel (DOE BTO) | US | other | download | simulated sets 1 year (2018); RTU field 2021-08 (1-183 days); ORNL RTU Fall 2020-Winter 2022 seasonal tests / 1 min (FCU, chiller plant, field RTU seen) | other | Confirmed |
| LibreNMS test fixtures: tests/snmpsim/*.snmprec + tests/data/*.json (real SNMP walks of PDUs, UPS, cooling units, env monitors) | LibreNMS project (contributed walks from many users' devices, anonymized) | international | other | download | single snapshot per device (no time series) / n/a (one walk) | outlet | Confirmed |
| Liebert IntelliSlot Modbus 485, Modbus IP and BACnet IP Reference Guide (Precision Cooling + UPS + PDU point maps) | Emerson Network Power / Vertiv (SL-28170_REV9_10-12), mirrored by Contemporary Controls | US | other | download | n/a / n/a | other | Confirmed |
| Modelica Buildings Library: Buildings.Applications.DataCenters (ChillerCooled, DXCooled, LiquidCooled) + Buildings.Examples.ChillerPlant.DataCenter | LBNL (github lbl-srg/modelica-buildings master @bdc6ba43, 2026-11-27) | US | other | download | simulation / continuous/variable step | room | Confirmed |
| NETIO Modbus/TCP M2M API protocol (PDU / PowerPDU / PowerCable register map) | NETIO products a.s. (vendor doc) | CZ | other | download | n/a / n/a | outlet | Confirmed |
| Network UPS Tools Devices Dumps Library (NUT DDL) | Network UPS Tools project (user-contributed upsc dumps) | international | other | download | single snapshot per dump / n/a | outlet | Confirmed |
| OpenDC datacenter simulator (atlarge-research/opendc) incl. power models and bundled test traces | AtLarge Research, TU Delft / VU Amsterdam | NL | other | download | demo carbon traces 2021-2024 (AT, AU, BE, NL), 2022 (BE, DE, FR, NL); surf_week workload demo / per trace | node | Confirmed |
| Sinergym EnergyPlus gym: datacenter environments (Eplus-datacenter_cw/_dx, 1ZoneDataCenterCRAC) | University of Granada SAIL group (ugr-sail/sinergym) | ES | other | download | simulated TMY year / timesteps_per_hour: 6 (10 min) | room | Confirmed |
| SustainDC / DCRL-Green (HewlettPackard/dc-rl) multi-agent RL data center environment + bundled inputs | Hewlett Packard Enterprise (Hewlett Packard Labs) | US | other | download | simulated year; inputs: carbon intensity 2022 hourly; workload 8904 hourly rows / 15 min env step (per paper); inputs hourly | rack | Confirmed |
| Vendor SNMP MIBs for rack PDUs and cooling units (as hosted in LibreNMS mibs/ and mibs.observium.org) | vendors (Raritan, ServerTech, APC/Schneider, Eaton, Vertiv/Geist/Liebert, Stulz, Rittal, Carel) via LibreNMS/Observium | international | other | download | n/a / n/a | outlet | Confirmed |
| Vertiv Alber BDS / MPM-100 battery monitor Modbus protocol | Vertiv (Alber) vendor doc | US | other | download | n/a / n/a | other | Confirmed |
| Vertiv CoolLoop Chiller Screw Communication Points List (Modbus/BACnet/SNMP) | Vertiv (vendor doc 80340 rev A 10-25) | international | other | download | n/a / n/a | other | Confirmed |
| BAI-InfraSim v1.1 synthetic AI-infrastructure telemetry (IEEE DataPort) | independent author (V. Sherkar), IEEE DataPort | — | other | download | 120 simulated minutes per run x 8 scenarios x 3 seeds / 1 min | other | Probable |
| Chatsworth Products eConnect PDU live demo (Georgetown TX RD&T facility) and Power IQ for eConnect DCIM demo | Chatsworth Products (CPI), Research, Development and Training Facility, Georgetown, Texas | US | lab | live endpoint | live; Power IQ retains history (not inspected) / unknown | outlet | Probable |
| Data Sets for Evaluation of Building Fault Detection and Diagnostics Algorithms (AHU/RTU, incl. ASHRAE RP-1312 contributions) | LBNL, PNNL, NREL, ORNL, ASHRAE RP-1312 (Drexel) | US | other | download | not inspected / not inspected | other | Probable |
| HW group HWg-cloud.com / SensDesk portal demo account (Poseidon/Damocles/STE environmental sensors) | HW group s.r.o., Prague (vendor portal demo) | CZ | lab | live endpoint | live + portal history (unknown) / unknown | rack | Probable |
| KEPCO data center electricity supply status by region (2023-12-31) | Korea Electric Power Corporation (AI혁신단) | South Korea | other | download | snapshot 2023-12-31 / n/a | facility | Probable |
| Kaggle 'Chiller Energy Data' (commercial building chiller plant, Singapore) | unnamed commercial building, Singapore (uploader 'Chiller_Energy') | Singapore | other | download | 2019-08-18 to 2020-06-01 / not stated (13,561 samples over ~9.5 months suggests ~30 min) | facility | Probable |
| Kaggle 'Hyperscale Data Center Dataset' and 'Green AI Data Center Telemetry Dataset' (deeplumiere) | none (synthetic) | n/a | other | download | n/a / n/a | rack | Probable |
| NETIO public online-demo smart PDUs/sockets (PowerPDU 8QS/4C/4PS, PowerBOX, PowerCable, PowerDIN, NETIO 4/4All) | NETIO Products a.s. (vendor demo devices on public IPs) | CZ | lab | live endpoint | live only / on request | outlet | Probable |
| Raritan (Legrand) PX4 iPDU Test Drive (live installation, form-gated) | Raritan / Legrand (vendor demo unit) | US | lab | request | live only / — | outlet | Probable |
| Server Technology (Legrand) online demo rack PDUs: PRO2 Switched, Switched POPS/PIPS, -48VDC, PRO4X Smart/Switched/POPS | Server Technology Inc., Reno NV (vendor demo units) | US | lab | live endpoint | live only / on request | outlet | Probable |
| Sunbird DCIM dcTrack and Power IQ full-featured test drives (form-gated) | Sunbird Software (vendor sandbox) | US | other | request | — / — | outlet | Probable |
| STULZ CyberHub ECO.DC monitoring software demo (cooling units) | STULZ GmbH (vendor) | DE | other | request | — / — | row | Unconfirmed |
| Vertiv Geist rack PDU / Watchdog web demos | Vertiv (Geist) vendor demo units | US | lab | live endpoint | live / — | outlet | Unconfirmed |

## 5. Source details (one record per source, native point names and units as published)

#### A Danish high-resolution dataset for a server room: airflow, air temperature and power measurements (`aau-server-room-danish`)

- **tier**: 1
- **status**: Confirmed
- **verification**: Opened Zenodo record; downloaded layout xlsx, two supplementary CSVs, range-read first 200 kB of temperature/power and 50 kB of air speed, 2026-11-27
- **operator_facility**: Aalborg University server room
- **country**: Denmark
- **facility_type**: research testbed
- **cooling_architecture**: mechanically ventilated room (AHU supply/extract with room damper)
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/21262042
- **doi**: 10.5281/zenodo.21262042 (several earlier versions e.g. 10.5281/zenodo.17395952)
- **access_friction**: none
- **license_terms**: CC-BY-4.0
- **format**: CSV + XLSX layout
- **total_size**: ~1.5 GB total (AAU_temperature_and_power_use.csv 706 MB)
- **time_span**: 2024-09-16 to 2024-10-02 (supplementary files)
- **sampling_interval**: power/temperature 1-10 s (rows repeat at same second); air speed 10 s; supplementary 2-15 min
- **processing**: raw
- **equipment_classes**: power measurement channel, 3; temperature sensor, ~52; air velocity sensor, 16; AHU, 1
- **finest_granularity**: rack
- **topology**: AAU-layout-file.xlsx: rack, U position, equipment type, model, PSU rating, CPU/GPU, power measurement port
- **events_alarms_faults**: load-step scenarios (idle/25/50/75/100%)
- **linked_workload_weather**: outdoor temperature; load scenario files
- **quality_problems**: duplicate timestamps; sensor units not in headers; short (~16 days); same AAU group as the AAU/PSNC KPI dataset covered by literature-testbeds, but a separate Zenodo deposit (server-room airflow/temperature/power)
- **sample**: /home/user/samples/aau-server-room-danish/: layout xlsx (75 rows), AAU_supplementary_ventilation.csv (4,576 rows 2024-09-16 16:45 to 2024-10-02 14:05), surroundings CSV, *.head.csv byte-range heads
- **smallest_useful_subset**: AAU_supplementary_*.csv (0.4 MB) + AAU_temperature_and_power_use.csv (706 MB; or per-load files 40-133 MB) for full ~16 days incl. 2 weekends
- **synthetic_model_value**: Server-room thermal response to known load steps with AHU fan/supply-temp and rack-level temperatures; useful for cooling-unit/rack-inlet coupling.
- **channel**: repositories

| Class | Native name | Unit | Notes |
|---|---|---|---|
| power channel | Power Ch 1 (W)..Power Ch 3 (W) | W | measurement ports mapped to servers in layout file |
| rack/air temperature | Temperature mod 1 ch 1 ... mod 8 ch 4 | C (unit not in header) | — |
| air velocity | velocity 1..16 | m/s assumed (not stated in header) | — |
| AHU | AHU_fan_speed_supply / AHU_fan_speed_extraction | % (not stated) | — |
| AHU | AHU_temperature_supply | C | — |
| AHU | AHU_pressure_supply_duct / AHU_pressure_extraction_duct | Pa (not stated) | — |
| room | Room_damper_opening | % (not stated) | — |
| weather/adjacent | Outdoor_temperature, Room_adjacent_*_temperature | C | — |

#### An Air Free-Cooled Tropical Data Center (TDC1.0) Dataset - NTU Singapore (`ntu-tdc1-free-cooled-tropical-dc`)

- **tier**: 1
- **status**: Confirmed
- **verification**: Dataverse API file list, README.pdf read, downloaded 5 files of controlled test 25, 2026-11-27
- **operator_facility**: NTU Singapore air free-cooled DC testbed (3 server rooms, 12 racks, 60 kW rating)
- **country**: Singapore
- **facility_type**: research testbed
- **cooling_architecture**: Air free-cooling (fans, dampers, heater for RH control, cooling coils), supply temp setpoint tests 25-37 C
- **access_mode**: download
- **urls**: https://researchdata.ntu.edu.sg/api/datasets/:persistentId/?persistentId=doi:10.21979/N9/R1KU6R; https://researchdata.ntu.edu.sg/api/access/datafile/80820; https://researchdata.ntu.edu.sg/api/access/datafile/80974; https://researchdata.ntu.edu.sg/api/access/datafile/80920; https://researchdata.ntu.edu.sg/api/access/datafile/80855; https://researchdata.ntu.edu.sg/api/access/datafile/80777; https://researchdata.ntu.edu.sg/api/access/datafile/80736
- **doi**: 10.21979/N9/R1KU6R (paper 10.1109/TSUSC.2021.3132927)
- **access_friction**: none; per-file download (328 files)
- **license_terms**: CC BY-NC 4.0
- **format**: Dataverse .tab (TSV with header)
- **total_size**: 1.26 GB total; controlled-test files ~0.1-1.5 MB, uncontrolled (Fixed/Adaptive ventilation) 2-36 MB each
- **time_span**: 2018-2019 (e.g. test 25: 2018-11-02 13:00 to 2018-11-03 19:00)
- **sampling_interval**: 5 s (rack/aircon/temp), 60 s outdoor
- **processing**: raw
- **equipment_classes**: rack power feeds, 8 (R1-1..R4-2, 4 racks x 2 feeds); air-con/coil power, 3 phases + total; rack inlet/outlet T/RH probes, 3 heights x front/back x 2 racks
- **finest_granularity**: rack
- **topology**: README describes 2 racks instrumented at 3 heights front/back; paper has layout
- **events_alarms_faults**: 13 controlled supply-temperature setpoint tests (25-37 C) + fixed vs adaptive ventilation runs
- **linked_workload_weather**: outdoor T/RH/dewpoint included
- **quality_problems**: Units not in headers; controlled tests ~30 h each
- **sample**: /home/user/samples/ntu-tdc1/T25_*.tab (21,601 rows at 5 s, 2018-11-02 13:00 to 2018-11-03 19:00)
- **smallest_useful_subset**: Uncontrolled tests/Fixed ventilation: Energy_Rack.tab (36 MB, file id 81002), Energy_AirCon.tab (24 MB, 80735), Temp_Control.tab (16 MB, 80911), Temp_Cold_Rack_1.tab (33 MB, 80878), Outside_Temp_RH.tab (1.8 MB, 80836) via https://researchdata.ntu.edu.sg/api/access/datafile/<id> (~110 MB; span not verified but size implies weeks)
- **synthetic_model_value**: Real 5-s rack-feed power and cooling/fan/damper power with setpoint step tests in a tropical free-cooled room: excellent for setpoint-response dynamics and outdoor-weather coupling.
- **channel**: literature-testbeds

| Class | Native name | Unit | Notes |
|---|---|---|---|
| rack | R1-1, R1-2, ... R4-2 (Energy_Rack) | kW (not stated; 0.09-1.5) | rack feed power |
| cooling | AC-P1, AC-P2, AC-P3, AC-Total, Light, DDC, General, Damper, FirePanel (Energy_AirCon) | kW (not stated) | — |
| cooling control | RA-TEMP-Control, RA-TEMP-SP (Temp_Control) | C | controlled temp and setpoint |
| rack | Cold-R1-High-TEMP, Cold-R1-Mid-TEMP, Cold-R1-Low-TEMP ... | C | also Hot-*, RH_*, DP_Rack_* (differential pressure), AirFlow_Control |
| weather | OA-TEMP, OA-RH, OA-Dewpoint | C, %, C | — |
| other | Energy_Fan, Energy_Heater, Energy_PUE, Chemical (corrosive gases), PM2.5 | — | not opened |

#### An Air-Cooled Tropical Data Center (TDC2.0) Dataset - NTU Singapore (`ntu-tdc2-aircooled-tropical-dc`)

- **tier**: 1
- **status**: Confirmed
- **verification**: Dataverse API metadata, README.pdf, streamed first 339 MB of zip and parsed local headers; extracted data_csv_file_structures.pdf and R0501-PA files for Sept 2022, 2026-11-27 \| Lead re-checked sample 2026-11-27: headerless TSV, 2,880 rows/day at :00/:30 s; columns per vendor PDF = Date Time, Power kW, Voltage V, Current A, Power Factor, Energy kWh (PF stored as fraction e.g. 0.40). Full zip 1.52 GB exceeds this task's 1 GB cap, so it was not fully downloaded.
- **operator_facility**: NTU Singapore (Rui Tan group) air-cooled DC testbed, 521 servers running real workloads; sensing by Ascenix Pte Ltd
- **country**: Singapore
- **facility_type**: research testbed
- **cooling_architecture**: Direct-expansion CRAC units (CM/CP/EF = compressor/condenser/evaporator fan meters per vendor doc), refrigerant line temps/pressures, supply-air velocity sensors
- **access_mode**: download
- **urls**: https://researchdata.ntu.edu.sg/api/search?q=data%20center&type=dataset&per_page=20; https://researchdata.ntu.edu.sg/api/datasets/:persistentId/?persistentId=doi:10.21979/N9/BLBQ2T; https://researchdata.ntu.edu.sg/api/access/datafile/114660; https://researchdata.ntu.edu.sg/api/access/datafile/114645; https://api.semanticscholar.org/graph/v1/paper/DOI:10.1145/3632775.3661973
- **doi**: 10.21979/N9/BLBQ2T (paper: e-Energy 2024, 10.1145/3632775.3661973)
- **access_friction**: None (no login). Single 1.52 GB zip; server ignores HTTP Range, so the whole zip must be streamed (I streamed the first ~339 MB and parsed local headers)
- **license_terms**: CC BY-NC 4.0 (non-commercial)
- **format**: zip of tab-separated CSV, one file per device per day; folder <rack>-<PDU A/B>/<YYYY-MM>/PMxx-YYYY-MM-DD.csv
- **total_size**: 1.52 GB zip (~30,500+ entries seen in first 22%)
- **time_span**: 2022-09 to 2023-03 (folder months; README fig)
- **sampling_interval**: 30 s (SNMP polled at :00/:30)
- **processing**: raw
- **equipment_classes**: rack PDU (Rack Clever PDU, A/B feeds), >=8 seen (R0501-R0504 PA/PB); README fig also lists R0601-PA/PB; PDU outlet, 24 per PDU (PM01-PM24) + PDU aggregate PM-<rack>-<feed>; rack temp/RH probes, 6 per rack (THFT/THFM/THFB front, THBT/THBM/THBB back); DX CRAC (via SensorGW-1..5), unknown
- **finest_granularity**: outlet
- **topology**: testbed-schematic-diagram.pdf and test-plan.xlsx referenced by README (inside zip; not yet extracted); rack/PDU/outlet given by folder+file names
- **events_alarms_faults**: test plan with supply air temp/RH/airflow setpoint changes per period (test-plan.xlsx)
- **linked_workload_weather**: outdoor temp/RH (OATH); servers run real-world application workloads (no workload trace seen)
- **quality_problems**: No header rows; mixed timestamps (:01/:31 jitter); some outlets near-zero load (0.007 kW); PB feeds have fewer files per month (missing days?)
- **sample**: /home/user/samples/ntu-tdc2/R0501-PA/2022-09/ (PM01 daily files 2022-09-01..30, PM01-PM24 + PM-R0501-PA + THF*/THB* for 2022-09-01; 2880 rows/day, 30 s); /home/user/samples/ntu-tdc2/data_csv_file_structures.pdf
- **smallest_useful_subset**: Must download whole zip (1.52 GB, no range support): curl -L -o TDC2.zip https://researchdata.ntu.edu.sg/api/access/datafile/114645 ; then unzip 'TDC2.0 Dataset/R0501-P*/2022-09/*' 'TDC2.0 Dataset/SensorGW-*/2022-09/*' (~2 PDUs x 25 files x 30 days, roughly 100 MB uncompressed). Alternatively stream and stop after first ~340 MB which already contains R0501-R0503 Sept-Feb.
- **synthetic_model_value**: Best find: public per-outlet rack PDU power/V/A/PF/kWh at 30 s for months, A/B feeds, with rack front/back T/RH and DX CRAC refrigerant/electrical points from the same room; maps almost 1:1 onto Haystack outlet points.
- **channel**: literature-testbeds

| Class | Native name | Unit | Notes |
|---|---|---|---|
| PDU outlet | PMxx: Power | kW | columns Date Time \| Power \| Voltage \| Current \| Power Factor \| Energy (no header row in files) |
| PDU outlet | Voltage | V | — |
| PDU outlet | Current | A | — |
| PDU outlet | Power Factor | - | — |
| PDU outlet | Energy | kWh | cumulative |
| PDU | PM-R05xx-PA/PB aggregate: Power, Voltage, Current, PF, Energy | kW, V, A, -, kWh | — |
| rack sensor | THFT/THFM/THFB/THBT/THBM/THBB: Temp, Humidity | C, % | — |
| CRAC | SAT1 (supply air temp), SATH1/2, RATH1/2 (supply/return T+RH), OATH1/2 (outdoor) | C, % | SensorGW-1/2 per vendor structure doc |
| CRAC | SAAV1, SAAV2 velocity | m/s | — |
| CRAC refrigerant | T-DL-1, T-EL-1, T-LL-1, T-SL-1 (discharge/evap/liquid/suction line temps); PS-DL-1.. pressures | C, PSI | SensorGW-3/4 |
| CRAC electrical | CM, CP, EF (three-phase): Power, L1, L2, L3, Energy; CF, DEHUM01 (single phase): Power, VoltValue, AmpValue, PF, Energy | W, V, A, %, kWh | SensorGW-5 |

#### HPC infrastructure measures dataset (ORFEO datacenter) (`orfeo-hpc-infra-measures`)

- **tier**: 1
- **status**: Confirmed
- **verification**: Opened Zenodo API records and README/index; downloaded one pdu_power day and one energy_meter day and read with pandas, 2026-11-27 \| Lead re-checked 2026-11-27: record 19468082 (CC-BY-4.0) index lists pdu_power in 10.5281/zenodo.19456383 (27 files, 33,361,478 B); sample day has 195 outlets x 2,880 rows, median interval 30.0 s; columns timestamp, pdu, port, outlet_num, connected_device, value_W.
- **operator_facility**: ORFEO research datacenter, AREA Science Park / University of Trieste
- **country**: Italy
- **facility_type**: HPC
- **cooling_architecture**: not stated in records
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/19468082; https://zenodo.org/api/records/19456383; https://zenodo.org/api/records/19453592; https://zenodo.org/api/records/19454147; https://zenodo.org/api/records/19453924; https://zenodo.org/api/records/19462268
- **doi**: 10.5281/zenodo.19468082 (index); pdu_power 10.5281/zenodo.19456383; energy_meter 10.5281/zenodo.19453592
- **access_friction**: none; open Zenodo, split across 21 records (13 tables), daily Parquet partitions
- **license_terms**: CC-BY-4.0 (Zenodo metadata)
- **format**: Parquet, one file per day per table
- **total_size**: pdu_power ~1.2 MB/day (~34 MB for 28 days); energy_meter ~37 KB/day; ipmi_sensor ~340 MB/day; cpu/turbostat split over multiple records (large)
- **time_span**: 2026-03-02 to 2026-03-29 (28 days)
- **sampling_interval**: pdu_power 30 s per outlet (measured in sample; README says 1 Hz for compute metrics); energy_meter 30 s
- **processing**: raw
- **equipment_classes**: rack PDU, 15; PDU outlet, 195; facility/line energy meter, 1; compute/storage/GPU nodes, unknown (genoa*, epyc*, DGX*, ceph*, inband*/outband*)
- **finest_granularity**: outlet
- **topology**: PDU names encode A/B feed and rack: e.g. '1-PDU-DX-Array1-Rack01', '2-PDU-SX-Array1-Rack01' (DX/SX = right/left feeds), 2 arrays x 4 racks; outlet->connected_device mapping given per row
- **events_alarms_faults**: none found
- **linked_workload_weather**: Slurm job table and LLM API usage table (same period); no weather
- **quality_problems**: PDU timestamps jitter (18-41 s gaps around 30 s); many outlets read 3-4 W (idle/empty); integer W resolution \| pdu_power record 10.5281/zenodo.19456383 holds 27 daily files covering 2026-03-02 00:00 to 2026-03-29 00:00 continuously (no day missing; the 28 days counts the end date; corrected 2026-11-28). Outlet power only (value_W, integer W), no current/voltage/PF.
- **sample**: /home/user/samples/orfeo-hpc-infra-measures/: pdu_power_2026-03-07_2026-03-08.parquet (561,600 rows; cols timestamp[UTC], pdu, port, outlet_num, connected_device, value_W int W; 15 PDUs, 195 outlets; 30 s; 2026-03-07 00:00:03 to 23:59:33); energy_meter_2026-03-07_2026-03-08.parquet (46,080 rows; timestamp, unit, value, description; 16 quantities at 30 s); README.md; dataset_index.json
- **smallest_useful_subset**: All 27-28 pdu_power daily files from record 19456383 (~34 MB) cover 4 full weeks incl. 4 weekends; add energy_meter (~1 MB) and slurm_job_table. e.g. for f in $(curl -s https://zenodo.org/api/records/19456383 \| jq -r '.files[].key'); do curl -LO https://zenodo.org/api/records/19456383/files/$f/content; done
- **synthetic_model_value**: Rare public per-outlet rack-PDU power series with device mapping and dual-feed (A/B) PDUs per rack, plus building-line 3-phase meter and job log; maps directly to Haystack outlet points.
- **channel**: repositories

| Class | Native name | Unit | Notes |
|---|---|---|---|
| rack PDU outlet | value_W | W | per outlet; keys pdu, port, outlet_num, connected_device |
| energy meter | P. attiva  Basovizza Linea Orfeo 2 | W | active power, Italian descriptions |
| energy meter | P. reattiva  Basovizza Linea Orfeo 2 | VAr | — |
| energy meter | Corrente L1/L2/L3 Basovizza Linea Orfeo 2 | A | per-phase current |
| energy meter | Tensione L1-N / L1-L2 ... Basovizza Linea Orfeo 2 | V | phase and line voltages |
| energy meter | Totalizzatore Attiva Basovizza Linea Orfeo 2 | Wh | cumulative |
| node PSU | ipmi_power: host, psu_id, type, unit, value | W / A | psu_id 0 = whole node (doc) |
| node sensors | ipmi_sensor: host, name, unit, value | various | not sampled (340 MB/day) |

#### HPC-ODA Dataset Collection - Infrastructure Management segment (CooLMUC-3) (`lrz-hpc-oda-coolmuc3-infra`)

- **tier**: 1
- **status**: Confirmed
- **verification**: 2026-11-27: listed zip central directory via range; extracted all 31 rack0 sensor CSVs + readme PDF (~11 MB transfer); read readme sections 2.4, 2.6.
- **operator_facility**: Leibniz Supercomputing Centre (LRZ), CooLMUC-3, Garching
- **country**: Germany
- **facility_type**: HPC
- **cooling_architecture**: Warm-water direct liquid cooling (100% liquid, per readme) with per-rack cooling units (RCU), primary/secondary loops
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/3701440; https://zenodo.org/api/records/3701440/versions?size=25; https://zenodo.org/api/records/4671477/files/HPC-ODA_Dataset_Collection.zip/content
- **doi**: 10.5281/zenodo.3701440 (v1.0); 10.5281/zenodo.4671477 (v1.1, adds DEEP-EST segment)
- **access_friction**: single 1.56 GB zip; members individually extractable via HTTP range on the zip central directory
- **license_terms**: CC-BY-4.0
- **format**: CSV per sensor: Time (ns epoch), Value
- **total_size**: infrastructure_management segment: 3 racks x 31 sensors, ~3.7-4.3 MB per CSV uncompressed (~0.3-0.6 MB compressed)
- **time_span**: 2019-12-14 00:00:10 .. 2019-12-31 22:59:50 (rack0, observed; ~18 days incl. weekends)
- **sampling_interval**: 10 s (observed)
- **processing**: raw
- **equipment_classes**: rack cooling unit (warm-water CDU-like, SNMP), 3 (rack0-2); rack PDU (DCDB PDU plugin), 3 racks; 15 power channels powerA01..C05 + 3 pb-power phases per rack; chassis power, 2 per rack (cs1, cs2)
- **finest_granularity**: PDU
- **topology**: 3 racks; per-rack sub-directories; no outlet-to-node mapping
- **events_alarms_faults**: none
- **linked_workload_weather**: no
- **quality_problems**: Units/scaling not documented in readme (temperatures x1e5 in CooLMUC-3 vs x1e3 in DEEP-EST); short span (18 days, winter only)
- **sample**: /home/user/samples/lrz-hpc-oda/coolmuc3_rack0_infra_2019-12-14_15_wide.csv (2 days, 31 sensor columns, 10 s); HPC-ODA_Readme.pdf; readme.txt
- **smallest_useful_subset**: infrastructure_management/sensors/rack0/*.csv (31 files, ~4.6 MB compressed) gives the whole 18-day span incl. 2 weekends: `python3 rzip.py <zip url> get outdir <member names>` (range-based central-directory extraction).
- **synthetic_model_value**: Rare public rack-level warm-water cooling-unit points (pri/sec temps, flow, valve, setpoint, heat removed) co-sampled with rack PDU channel power at 10 s.
- **channel**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| rack cooling unit | rack0.cool-flow | not stated (values 0-180) | — |
| rack cooling unit | rack0.cool-power | not stated (0-1390, likely W heat removed) | response 'removed heat' derived from it |
| rack cooling unit | rack0.cool-priInletTemp / cool-priReturnTemp | not stated (x1e5 °C: 4050000 = 40.5 °C) | primary loop |
| rack cooling unit | rack0.cool-secInletTemp / cool-secReturnTemp | not stated (x1e5 °C) | secondary loop |
| rack cooling unit | rack0.cool-secInletPres / cool-secReturnPres | not stated (170 / 120) | — |
| rack cooling unit | rack0.cool-setTemp | not stated (4500000 = 45 °C) | — |
| rack cooling unit | rack0.cool-valve | not stated (1000-10000, likely 0.01 %) | — |
| rack cooling unit | rack0.rcu-power | not stated (49-146, W) | — |
| rack PDU | rack0.powerA01..A05, powerB01..B05, powerC01..C05 | not stated (285-992, W) | PDU plugin; naming suggests phase A/B/C x 5 outlets/chassis - not documented |
| rack PDU | rack0.pb-powerA / pb-powerB / pb-powerC | not stated (~270-337) | per-phase |
| chassis | rack0.cs1-power / cs2-power | not stated (2668-8339, W) | — |

#### Kasetsart University data center energy dataset (Energy Informatics 2024 data note, cchantra/energydata) (`kasetsart-dc-energy`)

- **tier**: 1
- **status**: Confirmed
- **verification**: Opened paper (data availability -> github), fetched first 300 kB of power_test.csv.gz via range request, parsed header and 5,491 rows, 2026-11-27 \| GitHub check 2026-11-27: blobless clone lists power_test.csv.gz (21.8 MB), examples/CRAC3, CRAC4, ULC5, ULC6 *.out.csv.gz (~150-180 KB each, 1-min resampled; CRAC3 = 45,388 rows 2018-05-16..06-17, columns Var1 timestamp, Var50 value), examples/powertest_*.out.csv in LFS (31 MB each), notebooks; raw/ and csv/ hold only README.txt pointing to SharePoint.
- **operator_facility**: Kasetsart University data center (Office of Computer Services), Bangkok
- **country**: Thailand
- **facility_type**: enterprise
- **cooling_architecture**: Room CRAC units (CRAC1..n on ADB panel), fixed setpoint, ceiling temp sensors not used for control; tropical climate
- **access_mode**: download
- **urls**: https://api.openalex.org/works/doi:10.1186/s42162-024-00327-1; https://energyinformatics.springeropen.com/articles/10.1186/s42162-024-00327-1; https://raw.githubusercontent.com/cchantra/energydata/master/README.md; https://raw.githubusercontent.com/cchantra/energydata/master/power_test.csv.gz
- **doi**: 10.1186/s42162-024-00327-1
- **access_friction**: None for the 3-month power_test.csv.gz. The full ~1-year data in the repo's raw/ and csv/ folders is only a SharePoint link (o365ku-my.sharepoint.com, in Git LFS README.txt files), and both links return 'Sorry, you cannot access this document' (checked 2026-11-27). Ask the author (Chantana Chantrapornchai, Kasetsart Univ.).
- **license_terms**: Paper CC BY 4.0; repo license not stated (README has none)
- **format**: gzip CSV (long format: Timestamp, dev_name, ~57 Circutor CVM-C10 registers)
- **total_size**: power_test.csv.gz 21.8 MB (3-month sample); full 1-year raw in repo folders, size unknown
- **time_span**: 2018-05-16 14:41 to 2018-07-10 10:21 (about 8 weeks; full file read 2026-11-28). Paper says about 1 year collected; the rest is not public.
- **sampling_interval**: 30-31 s or 45-46 s per meter (measured 2026-11-28; earlier ~15 s estimate was wrong)
- **processing**: raw
- **equipment_classes**: CRAC electrical feed (meter on ADB panel), 2 in sample (ADB1_CRAC3, ADB1_CRAC4); rack load center / UPS distribution board feeds (ULC under UDB1/UDB2), 2 in sample (UDB1_ULC_5, UDB2_ULC_6); 25 meters installed total
- **finest_granularity**: branch
- **topology**: Paper Fig 2: UPS1/UPS2 -> IUDB/OUDB -> UDB1 (ULC1,3,5,7,9,11) & UDB2 (ULC2,4,...,12) rack load centers; ADB feeds all CRACs; NDB feeds NLC1-4 network
- **events_alarms_faults**: none labelled; power outages / logger disconnections create gaps (paper)
- **linked_workload_weather**: paper mentions server workload logging in InfluxDB but not shown published; no weather
- **quality_problems**: Negative/non-increasing counter values, gaps from network/power outages (paper); PF sign negative \| Alternative access (lead check): validated 1-min Parquet copy on Hugging Face David-Fit/Data_Centre_Electrical_Telemetry (also Zenodo 22143264) with CRAC1-6 and ULC1-12 meters; license unspecified there.
- **sample**: /home/user/samples/kasetsart-dc-energy/power_test_head.csv: 58 columns as listed; 4 devices (UDB1_ULC_5, UDB2_ULC_6, ADB1_CRAC3, ADB1_CRAC4); ~15 s; 2018-05-16 14:41 to 2018-05-17 02:10
- **smallest_useful_subset**: Whole power_test.csv.gz (21.8 MB) = ~3 months for 2 CRAC + 2 rack load-center meters: curl -L -o power_test.csv.gz https://raw.githubusercontent.com/cchantra/energydata/master/power_test.csv.gz
- **synthetic_model_value**: Real 15-s three-phase electrical telemetry for CRAC units next to rack-row load centers in a tropical enterprise DC: good for CRAC compressor cycling vs IT load coupling and power-quality point templates.
- **channel**: literature-testbeds

| Class | Native name | Unit | Notes |
|---|---|---|---|
| 3-phase power meter | Active_Threephase_Power | kW (per paper) | also L1/L2/L3_Active_Power, Apparent_threephase_power, Inductive/Capacitive powers |
| 3-phase power meter | Consumed_active_energy_kW / Consumed_active_energy_W | kWh + Wh remainder counter | paper target column 'Consumed active energy kW' (cumulative) |
| 3-phase power meter | L1_Current, L2_Current, L3_Current, Neutral_Current_N | A | — |
| 3-phase power meter | L1_Phase_voltage.., L1L2_Voltage.. | V | ~231 V LN / 400 V LL |
| 3-phase power meter | Threephase_Power_Factor, L1_Power_Factor, Cos_L1.. | -, Cos in x100 | — |
| 3-phase power meter | L1_voltage__THD, L1_current__THD, L1_Frequency, Maximum_demand_* | %, Hz, A/kW/kVA | — |

#### M100 ExaData (Marconi100 holistic ExaMon dataset) (`cineca-m100-exadata`)

- **tier**: 1
- **status**: Confirmed
- **verification**: 2026-11-27: opened Zenodo API for all 12 monthly records; walked tar headers via HTTP Range for 20-04, 20-12 (complete), 21-06 and 22-01 (complete), 22-09 (partial, to schneider); range-extracted and read Parquet for 4 vertiv, 7 schneider, 8 logics metrics; read gitlab plugin docs and Scientific Data paper text. \| Lead re-checked 2026-11-27: 22-01 vertiv Return_Air_Temperature parquet = columns timestamp (UTC ms), value float32, device cdz1-cdz6; 1,577,526 rows 2022-01-01..01-31 (~10 s per CRAC); HTTP range at manifest offset returns PAR1 magic.
- **operator_facility**: CINECA / University of Bologna (ExaMon), Marconi100, CINECA data center room F, Casalecchio di Reno (Bologna)
- **country**: Italy
- **facility_type**: HPC
- **cooling_architecture**: Hybrid: air (6 Vertiv CRAC units 'cdz1..cdz6' with free-cooling coil) + liquid rear-door heat exchanger (RDHx) loop controlled by redundant Schneider PLC/HMI panels Q101/Q102; chillers on site (Tot_chiller)
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/7588815; https://zenodo.org/api/records/7589131; https://zenodo.org/api/records/7589320; https://zenodo.org/api/records/7589942/files/22-01.tar/content; https://zenodo.org/api/records/7589131/files/21-06.tar/content; https://zenodo.org/api/records/7588815/files/20-12.tar/content; https://gitlab.com/api/v4/projects/ecs-lab%2Fexadata/repository/tree?recursive=true&per_page=100; https://gitlab.com/ecs-lab/exadata/-/raw/main/documentation/plugins/vertiv.md; https://gitlab.com/ecs-lab/exadata/-/raw/main/documentation/plugins/schneider.md; https://gitlab.com/ecs-lab/exadata/-/raw/main/documentation/plugins/logics.md; https://gitlab.com/ecs-lab/exadata/-/raw/main/documentation/plugins/ipmi.md; https://gitlab.com/ecs-lab/exadata/-/raw/main/documentation/plugins/weather.md; https://gitlab.com/ecs-lab/exadata/-/raw/main/documentation/racks_spatial_distribution.md; https://gitlab.com/ecs-lab/exadata/-/raw/main/data_extraction/M100_metrics.csv; https://www.nature.com/articles/s41597-023-02174-3; https://api.openalex.org/works/doi:10.1038/s41597-023-02174-3
- **doi**: 10.5281/zenodo.7588815 (+ 7589131, 7589320, 7589630, 7589942, 7590061, 7590308, 7590547, 7590555, 7590565, 7590574, 7590583); paper 10.1038/s41597-023-02174-3
- **access_friction**: None (anonymous Zenodo download), but each month is a single uncompressed .tar of 0.2-16 GB; facility plugins sit near the END of each tar. HTTP Range requests on the tar work (tar headers are 512-byte, members are plain Parquet), so single metric files can be extracted remotely without downloading the month.
- **license_terms**: CC-BY-4.0 on all Zenodo records; companion code repo gitlab.com/ecs-lab/exadata LICENCE file says CC BY-SA 2.0 Generic
- **format**: Hive-partitioned Parquet (year_month=YY-MM/plugin=<p>/metric=<m>/a_0.parquet) inside one tar per month; columns timestamp (timestamp[ms, UTC]), value, plus plugin tag columns (vertiv: device; schneider: panel; logics: panel, device; ipmi: node)
- **total_size**: 49.9 TB uncompressed per paper; ~470 GB of tars on Zenodo across 12 records (e.g. 22-01.tar 15,846,123,520 B)
- **time_span**: 2020-03 to 2022-09 (31 months). Facility plugins: logics/schneider effectively empty in 2020 (20-12: logics files ~1.6 KB, one row each; schneider dir empty); vertiv, schneider, logics populated by 2021-06 and 2022-01 (checked); 22-09 has vertiv+schneider (walk stopped before logics)
- **sampling_interval**: vertiv 10 s per device (observed); schneider 20 s per panel (observed); logics ~61 s (observed); ipmi 20 s per node (doc); weather 10 min (doc)
- **processing**: raw (re-timed/cleaned, anonymized node/job info per paper)
- **equipment_classes**: CRAC (Vertiv, 'CDZ'), 6 (cdz1-cdz6); RDHx liquid cooling loop PLC/HMI panels (Schneider), 2 (Q101, Q102) redundant twins; pumps p101-p104; 3-way valves TY141/TY142; electrical panel multimeters (Logics, Modbus), 61 panel/device pairs in Potenza_attiva 22-01 (panels qe-cdz-1, qe-cdz-2, smartlink_180, smartlink_181) + 'generals' totals; compute node BMC (IPMI), 980 nodes in 49 racks; weather (OpenWeatherMap), 1 site
- **finest_granularity**: node
- **topology**: Rack X/Y grid positions for 49 racks and node->rack mapping (racks_spatial_distribution.md, racks_position.jpg); node vertical position by node ID. No published mapping of CRAC cdz1..6 or breakers to racks; Logics panel/device names are breaker IDs (e.g. qf_9_3).
- **events_alarms_faults**: Nagios plugin (node health/alerts, used as anomaly labels); Schneider PLC alarm bits; Logics Bad_values/Comlost/Status flags
- **linked_workload_weather**: Slurm + job_table (job-level, PM100 derived), ganglia OS metrics, weather_pub (temp, humidity, etc., 10 min)
- **quality_problems**: Facility plugins absent/empty in early months (2020); Italian metric names, scaled integers (x10, x50, x100) in schneider; vertiv 22-01 ~72 gaps >1 min per CRAC, max gap ~10 h; logics device coverage varies (some breakers <100 rows/month); pue_sala_n outliers; metric sets change between months (e.g. Temp_ritorno present in 21-06 but not in 22-01).
- **sample**: /home/user/samples/cineca-m100-exadata/: 22-01_vertiv_Return_Air_Temperature.parquet (full month, cols timestamp[ms,UTC], value float, device; 6 devices, 10 s, 2022-01-01..2022-01-31, 1,577,526 rows); 22-01_vertiv_{Supply_Air_Temperature,Fan_Speed,Compressor_Utilization}_first7days.parquet; 21-06_schneider_*.parquet (timestamp, value int32, panel Q101/Q102; 20 s; 2021-06-01..06-30); 22-01_logics_Tot*.parquet, _Pue (timestamp, value float, panel, device; ~61 s); 22-01_logics_Potenza_attiva_first3days.parquet; manifest_22-01_facility_members.txt / manifest_21-06_... list every facility member with byte size and tar data offset.
- **smallest_useful_subset**: One month of one facility plugin: 22-01 vertiv_pub = 25 files, 34,328,742 B total (6 CRACs, 10 s, full January incl. weekends). Fetch e.g. `curl -r 11084573184-11086072153 https://zenodo.org/api/records/7589942/files/22-01.tar/content -o Return_Air_Temperature.parquet` (offsets/sizes for every member in manifest_22-01_facility_members.txt; offset = data start, end = offset+size-1). 22-01 schneider_pub = 164 files 55,204,783 B; 22-01 logics_pub = 37 files 48,675,299 B. For summer: 21-06 (record 7589131) vertiv 34,370,764 B, schneider 52,775,407 B, logics 45,044,279 B.
- **synthetic_model_value**: Best public European source of CRAC-level points (supply/return air, setpoints, fan %, compressor %, free-cooling valve) aligned with liquid-loop PLC points, per-breaker kW/A/V/PF and facility PUE components at 10-60 s; directly maps to Haystack ahu/crac, chilledWater loop, elec-meter points.
- **channel**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| CRAC | Return_Air_Temperature | °C | vertiv; device cdz1..6; 22-01 mean ~24 °C |
| CRAC | Supply_Air_Temperature | °C | vertiv; 22-01 range 8.7-24.1 |
| CRAC | Supply_Air_Temperature_Set_Point | °C | — |
| CRAC | Actual_Return_Air_Temperature_Set_Point | °C | — |
| CRAC | Return_Humidity | %RH | — |
| CRAC | Humidity_Set_Point | %RH | — |
| CRAC | Actual_Return_Humidity_Set_Point | %RH | — |
| CRAC | Adjusted_Humidity | % | — |
| CRAC | Fan_Speed | % | 22-01 observed 60-100 |
| CRAC | Compressor_Utilization | % | 22-01 observed 0-50 |
| CRAC | Dehumidifier_Utilization | % | — |
| CRAC | Humidifier_Utilization | % | — |
| CRAC | Reheat_Utilization | % | — |
| CRAC | Filter_Pressure_Drop | Pa | — |
| CRAC | Underflow_Static_Pressure | Pa | — |
| CRAC | Free_Cooling_Status | _ | — |
| CRAC | Free_Cooling_Valve_Open_Position | % | — |
| CRAC | Free_Cooling_Fluid_Temperature | °C | — |
| CRAC | Hot_Water___Hot_Gas_Valve_Open_Position | % | — |
| CRAC | Ext_Air_Sensor_A_Temperature / _B_ / _C_ | °C | external air sensors per unit |
| CRAC | Ext_Air_Sensor_A_Humidity / _B_ / _C_ | %RH | — |
| RDHx loop | PLC_PLC_Q101.Temp_mandata / T_mandata_hmi | °C (x10) | supply water temp; 21-06 ~180 => 18.0 °C; Temp_mandata absent in 22-01 listing, T_mandata_hmi present |
| RDHx loop | PLC_PLC_Q101.Temp_ritorno / T_ritorno_hmi | °C (x10) | return water; 21-06 ~240-245 => 24 °C |
| RDHx loop | PLC_PLC_Q101.Set_temperatura | °C (x10) | setpoint 180 |
| RDHx loop | PLC_PLC_Q101.Delta_temp | °C (x10) | constant 60 in 21-06 (likely a configured delta) |
| RDHx loop | PLC_PLC_Q101.Portata_attiva / Portata_1_hmi | m3/h (x10) | flow; 21-06 ~990 => 99 m3/h |
| RDHx loop | PLC_PLC_Q101.Portata_1 / Portata_2 | m3/h (x50) | — |
| RDHx loop | PLC_PLC_Q101.Pos_valvola1 / Pos_valvola_2 | % (x100) | 21-06 ~7228 => 72% |
| RDHx loop | PLC_PLC_Q101.Posizione_ty141 / ty142 | % | — |
| RDHx loop | PLC_PLC_Q101.Rif_inverter | % (x100) | pump inverter reference |
| RDHx loop | PLC_PLC_Q101.Out_pid_pompe / Out_pid_val | — | — |
| RDHx loop | PLC_PLC_Q101.In_marcia_p101..p104 / Stato_p10x / P10x_fault | int | pump run/status/fault |
| RDHx loop alarms | PLC_PLC_Q101.Alm_max_t_mandata, Alm_max_t_ritorno, Alm_min_portata, Alm_max_portata, Alm_inverter_p10x, Alm_nostart_p10x, Alm_TY141 | int | — |
| RDHx loop | PLC_PLC_Q101.Ore_lavoro_p10x / V_ore_tot_p10x | hours | pump run-hour counters |
| electrical panel / breaker | Potenza_attiva | kW | per panel/device; e.g. qe-cdz-1 i1..i16 (CRAC feeders), qe-cdz-2 qf_8_3.., smartlink_180/181 qf_x_y |
| electrical panel / breaker | Corrente, Corrente_L1, Corrente_L2, Corrente_L3 | A | — |
| electrical panel / breaker | Tensione, Volt1, Volt2, Volt3 | V | — |
| electrical panel / breaker | Fattore_di_potenza | COS | — |
| electrical panel / breaker | Frequenza | Hz | — |
| electrical panel / breaker | Energia | kWh | — |
| electrical panel | Potenza, Mw, Mwh, Mvar, Mvarh | kW/MW/MWh/MVAR/MVARh | Mw..Mvarh nearly empty in 22-01 (~1.7 KB files) |
| facility totals | Tot | kW | 22-01 mean 981 kW; panel 'generals', device 'pue' |
| facility totals | Tot_ict | kW | IT, mean 801 kW |
| facility totals | Tot_cdz | kW | CRACs, mean 21 kW |
| facility totals | Tot_chiller | kW | mean 133 kW |
| facility totals | Tot_qpompe | kW | liquid-cooling pumps, mean 22.8 kW |
| facility totals | Tot_servizi | kW | auxiliary |
| facility totals | Pue / pue (devices 'pue', 'pue_sala_n') | _ | pue_sala_n has spikes to 565 (bad values) |
| facility totals | pt, pit | W | total / IT power |
| facility totals | Dcie | _ | — |
| node | total_power | W | ipmi; plus psX_input_power W, psX_input_voltag V, psX_output_curre A, ambient °C (node inlet), pcie °C, fanX_Y RPM, pX_power W, gpuX_core_temp °C |
| weather | temp, humidity, dew_point, pressure, wind_speed, clouds, ... | °C, %, hPa, m/s | OpenWeatherMap current values, 10 min |

#### Numerical and experimental dataset for an air-cooled data center (Data in Brief 2022, Kuzay et al.) (`kuzay-aircooled-dc-dib2022`)

- **tier**: 1
- **status**: Confirmed
- **verification**: Zenodo record; downloaded data.tar.xz (2.8 MB), parsed 4 txt logs, 2026-11-27
- **operator_facility**: Small enterprise data center, Turkey (Design and Simulation Tech. / Eskisehir; APC InRow + NetBotz instrumented)
- **country**: Turkey
- **facility_type**: enterprise
- **cooling_architecture**: APC InRow RD (DX) in-row cooler, cold/hot aisle, retrofit with containment door
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/6793216; https://zenodo.org/api/records/19735846/files/data.tar.xz/content
- **doi**: 10.5281/zenodo.6793216 (papers 10.1016/j.csite.2022.102228; Data in Brief 2022)
- **access_friction**: none
- **license_terms**: CC BY 4.0
- **format**: text: one Python-dict-like line per timestamp (SNMP names), plus CSV profiles, OpenFOAM cases
- **total_size**: data.tar.xz 2.8 MB (experimental); OpenFOAM archives ~310 MB
- **time_span**: 2022-06-03, ~2 h per design (12:40-14:40 retrofitted, 15:00-17:00 previous)
- **sampling_interval**: 10 s bursts (irregular)
- **processing**: raw
- **equipment_classes**: in-row cooler (APC InRow RD), 1 group; rack exhaust temperature probes (NetBotz), ~12 per rack (20U-42U)
- **finest_granularity**: rack
- **topology**: STL geometry of room (baseline and retrofitted) in archive
- **events_alarms_faults**: door opened vs closed (containment) scenarios
- **linked_workload_weather**: none
- **quality_problems**: Very short; timestamp jumps (12:40:20 -> 14:40:00) suggest irregular logging; dead channel 0.0
- **sample**: /home/user/samples/kuzay-aircooled-dc/x/data/ (inrow_cooler_sensor_*.txt ~717 records, netbotz_*.txt ~721 records, exhaust_temp.csv)
- **smallest_useful_subset**: data.tar.xz (2.8 MB) only; no 2-week span exists
- **synthetic_model_value**: Gives real APC InRow PowerNet point names/units and rack-height exhaust profiles paired with CFD geometry; template for in-row cooler point sets, not for long-horizon dynamics.
- **channel**: literature-testbeds

| Class | Native name | Unit | Notes |
|---|---|---|---|
| in-row cooler | airIRG2RDT2StatusSupplyAirTempMetric[C] | C | PowerNet-MIB names |
| in-row cooler | airIRG2RDT2StatusReturnAirTempMetric[C] | C | — |
| in-row cooler | airIRG2RDT2StatusSuctionTempMetric[C] | C | — |
| in-row cooler | airIRG2RDT2StatusEvaporatorFanSpeed[%] | % | — |
| in-row cooler | airIRG2RDT2StatusCoolDemand[KWh], airIRG2GroupStatusCoolOutput[KWh] | kW labelled KWh | — |
| in-row cooler | airIRG2GroupStatusAirFlowMetric[L/s], airIRG2GroupStatusMinRackInletTempMetric[C] | L/s, C | — |
| rack sensor | Temperature (Cabin 3 - Back - 34U) ... | C | NetBotz; 'Temperature (1)' = 0.0 dead channel |

#### Numerical and experimental dataset for an air-cooled data center (ECO-Qube, Radius DC retrofit) (`ecoqube-radius-istanbul-retrofit`)

- **tier**: 1
- **status**: Confirmed
- **verification**: 2026-11-27: downloaded data.tar.xz, extracted txt/csv, read records.
- **operator_facility**: Radius Solution Center data room, Istanbul (Design and Simulation Tech. / ECO-Qube H2020 956059)
- **country**: Turkey
- **facility_type**: enterprise
- **cooling_architecture**: APC InRow RD in-row cooler + NetBotz rack temperature probes; retrofit with containment
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/19735846; https://cordis.europa.eu/project/id/956059/results
- **doi**: 10.5281/zenodo.19735846 (data paper 10.1016/j.dib.2022.108587)
- **access_friction**: —
- **license_terms**: CC-BY-4.0
- **format**: text files with one Python-dict literal per line; OpenFOAM cases; STL geometry
- **total_size**: data.tar.xz 2,829,648 B (+ OpenFOAM tarballs ~310 MB)
- **time_span**: 2022-06-03 15:00-17:00 (baseline, door opened) and a retrofitted run (2 h each)
- **sampling_interval**: 10 s (observed)
- **processing**: raw
- **equipment_classes**: in-row cooler (APC InRow RD, SNMP), 1; NetBotz rack temperature probes, ~12 positions in Cabin 3 back (20U-42U)
- **finest_granularity**: rack
- **topology**: probe U-positions; STL geometry of room (baseline/retrofit)
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: only 2-h windows; dummy 0.0 probes
- **sample**: /home/user/samples/radius-istanbul-retrofit/data/{previousDesign,retrofittedDesign}/*.txt
- **smallest_useful_subset**: data.tar.xz 2.8 MB (no 2-week span exists)
- **synthetic_model_value**: Real APC InRow SNMP point names/values + per-U rack exhaust temps; template for in-row cooler point naming.
- **channel**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| in-row cooler | airIRG2RDT2StatusSupplyAirTempMetric[C] | °C | APC PowerNet MIB names |
| in-row cooler | airIRG2RDT2StatusReturnAirTempMetric[C] | °C | — |
| in-row cooler | airIRG2RDT2StatusSuctionTempMetric[C] | °C | — |
| in-row cooler | airIRG2RDT2StatusEvaporatorFanSpeed[%] | % | — |
| in-row cooler | airIRG2RDT2StatusCoolDemand[KWh] | kW (labelled KWh) | — |
| in-row cooler | airIRG2GroupStatusCoolOutput[KWh] | kW (labelled KWh) | — |
| in-row cooler | airIRG2GroupStatusAirFlowMetric[L/s] / AirFlowUS[Cubicfeet/m] | L/s, CFM | — |
| in-row cooler | airIRG2GroupStatusMinRackInletTempMetric[C] | °C | — |
| rack exhaust probe | Temperature (Cabin 3 - Back - 34U) ... | °C | NetBotz; 'Temperature (1)' = 0.0 placeholders |

#### OpenStreetMap Foundation operations: APC rack PDU metrics (rPDU2 MIB via snmp_exporter) in public Grafana (`osm-grafana-apc-pdus`)

- **tier**: 1
- **status**: Confirmed
- **verification**: 2026-11-27: opened Grafana home (200), listed 52 dashboards, read Site Monitoring and Sensors dashboard JSON, listed metric names via proxy, inspected labels, checked retention, read chef roles/tabaluga.rb snmp targets and grafana.ini.erb anonymous settings, pulled 2-week range sample.
- **operator_facility**: OpenStreetMap Foundation; Amsterdam and Dublin hosting sites
- **country**: NL, IE
- **facility_type**: colo
- **cooling_architecture**: not stated
- **access_mode**: API
- **urls**: https://prometheus.openstreetmap.org/; https://prometheus.openstreetmap.org/api/search?limit=5000; https://prometheus.openstreetmap.org/api/datasources; https://prometheus.openstreetmap.org/api/dashboards/uid/BF2AdDUGz; https://prometheus.openstreetmap.org/api/dashboards/uid/lkrWmXtGz; https://prometheus.openstreetmap.org/api/datasources/proxy/uid/oCW3xcdMz/api/v1/query_range; https://github.com/openstreetmap/chef; https://raw.githubusercontent.com/openstreetmap/chef/master/roles/tabaluga.rb
- **doi**: —
- **access_friction**: None: Grafana anonymous Viewer role deliberately enabled ([auth.anonymous] enabled=true, org_role=Viewer in cookbooks/prometheus/templates/default/grafana.ini.erb); datasource proxy answers read-only Prometheus API queries. Raw Prometheus API path /api/v1 at host root is 404 (only via Grafana proxy).
- **license_terms**: not stated
- **format**: Prometheus HTTP API JSON
- **total_size**: 4 SNMP targets (pdu1, pdu2 per site), each with 2 device indexes (daisy-chained/paired units); 104 value series in sample
- **time_span**: rolling ~1 year (present 2025-11-24; absent 2025-02-19); live
- **sampling_interval**: scrape interval not stated; 5-min step used
- **processing**: raw (APC native scaling)
- **equipment_classes**: rack PDU (APC metered/switched, rPDU2 MIB), 4 targets (8 device indexes)
- **finest_granularity**: branch
- **topology**: label site (amsterdam/dublin), instance pdu1/pdu2; host_location metric maps 29 servers to site; per-host IPMI power (ipmi_dcmi_power_consumption_watts) and node_hwmon power also present
- **events_alarms_faults**: LoadState enums; Alertmanager rules in chef cookbooks/prometheus/templates/default/alert_rules.yml.erb (not read)
- **linked_workload_weather**: node_exporter and service metrics (tile rendering, API DB) for the same hosts
- **quality_problems**: Very small fleet (2 racks per site); no per-outlet metering metrics; paired device indexes appear mirrored between pdu1/pdu2 (same Energy values swapped) - check duplication.
- **sample**: /home/user/samples/osm-pdus/osm_ams_dub_pdus_2wk_5min.csv.gz (1.5 MB): columns timestamp_utc,site,instance,metric,index,value; 104 series x 4033 steps, 5-min, 2026-11-11T00:00Z..2026-11-25T00:00Z; metrics rPDU2 Phase Current/Voltage/Power/ApparentPower/PowerFactor, BankStatusCurrent, DeviceStatus Power/ApparentPower/PowerFactor/Energy, TempC, RelativeHumidity.
- **smallest_useful_subset**: curl -G https://prometheus.openstreetmap.org/api/datasources/proxy/uid/oCW3xcdMz/api/v1/query_range --data-urlencode 'query={job="snmp",module="apcups",__name__=~"rPDU2(PhaseStatus(Current\|Voltage\|Power\|ApparentPower\|PowerFactor)\|BankStatusCurrent\|DeviceStatus(Power\|ApparentPower\|PowerFactor\|Energy)\|SensorTempHumidityStatus(TempC\|RelativeHumidity))"}' start/end 14 d, step=300 (~7.8 MB JSON, 1.5 MB gz CSV)
- **synthetic_model_value**: Second independent real rack-PDU source (APC rPDU2 naming, single-phase banks) with in-rack temperature/RH probes; good for cross-vendor point naming and small-fleet validation.
- **channel**: operators-vendors

| Class | Native name | Unit | Notes |
|---|---|---|---|
| phase current | rPDU2PhaseStatusCurrent | tenths A (dashboard divides by 10) | rPDU2PhaseStatusIndex |
| phase voltage | rPDU2PhaseStatusVoltage | V (e.g. 234) | — |
| phase power / apparent power / PF | rPDU2PhaseStatusPower, rPDU2PhaseStatusApparentPower, rPDU2PhaseStatusPowerFactor | hundredths kW / hundredths kVA (dashboard x10 -> VA) / hundredths | — |
| bank (breaker) current | rPDU2BankStatusCurrent | tenths A | rPDU2BankStatusIndex 1-4 |
| device power / energy | rPDU2DeviceStatusPower, rPDU2DeviceStatusApparentPower, rPDU2DeviceStatusPowerFactor, rPDU2DeviceStatusEnergy | hundredths kW / hundredths kVA / hundredths / tenths kWh | Energy cumulative |
| PDU temp/RH probe | rPDU2SensorTempHumidityStatusTempC, rPDU2SensorTempHumidityStatusRelativeHumidity | tenths deg C (362 = 36.2) / %RH | 2 probes per target |
| load state / alarms | rPDU2PhaseStatusLoadState, rPDU2BankStatusLoadState, rPDU2DeviceStatusLoadState, rPDU2DeviceStatusPowerSupplyAlarm | enum | — |

#### Wikimedia Foundation rack PDU metrics (Server Technology Sentry4 + PRO4X via snmp_exporter) in public Grafana/Thanos (`wikimedia-thanos-pdus`)

- **tier**: 1
- **status**: Confirmed
- **verification**: 2026-11-27: /api/search (1174 dashboards, no PDU dashboard; cq0ZowkZz and 000000397 return 404 'Dashboard not found'); listed metric names via datasource proxy; counted series by site; inspected labels; ran one query_range for one rack PDU; read puppet generator.yml + pdu_config_netbox.pp (blobless git clone of github.com/wikimedia/operations-puppet, HEAD 195398a0). Phabricator T214183 (opened) documents history: LibreNMS->Graphite (2019) then Prometheus snmp_exporter (T148541) and dashboard f64mmDzMz 'global overview, top power-hungry racks, drilldown per site' (now 403).
- **operator_facility**: Wikimedia Foundation; colo cages eqiad (Equinix Ashburn), codfw (CyrusOne Carrollton), esams (Amsterdam), ulsfo (San Francisco), eqsin (Singapore), drmrs (Marseille), magru (Sao Paulo)
- **country**: US, NL, SG, FR, BR
- **facility_type**: colo
- **cooling_architecture**: not stated (colocation provider rooms)
- **access_mode**: API
- **urls**: https://grafana.wikimedia.org/d/cq0ZowkZz/pdus; https://grafana.wikimedia.org/api/dashboards/uid/cq0ZowkZz; https://grafana.wikimedia.org/api/datasources/uid/000000026; https://grafana.wikimedia.org/api/datasources/proxy/uid/000000026/api/v1/label/__name__/values; https://grafana.wikimedia.org/api/datasources/proxy/uid/000000026/api/v1/query; https://grafana.wikimedia.org/api/datasources/proxy/uid/000000026/api/v1/query_range; https://github.com/wikimedia/operations-puppet; https://phabricator.wikimedia.org/T214183; https://grafana.wikimedia.org/api/dashboards/uid/f64mmDzMz; https://raw.githubusercontent.com/wikimedia/operations-puppet/production/modules/prometheus/templates/snmp_exporter/generator.yml
- **doi**: —
- **access_friction**: Technically none: anonymous Grafana viewer; datasource proxy to Thanos (uid 000000026) answers read-only Prometheus API queries without auth. BUT the PDU dashboards are no longer public: cq0ZowkZz 'pdus' and 000000397 'site-power-usage' return 404, and the successor 'power-usage' dashboard f64mmDzMz (named in Phabricator T214183, 2020) returns 403 'Permissions needed: dashboards:read'. So the operator appears to have restricted the power dashboards while the shared datasource remains reachable; intent to publish PDU data is now unclear. Recommend contacting Wikimedia SRE/Observability (Phabricator) before any bulk extraction; only one small query was run here.
- **license_terms**: not stated for metrics (Grafana instance public by design; puppet config Apache-2.0 per SPDX header)
- **format**: Prometheus HTTP API JSON (instant/range vectors)
- **total_size**: ~104 PDU instances (ps1/ps2-<rack>-<site>), ~1,450 series per Sentry4 instance (incl. config/metadata); outlet-state series 9,216
- **time_span**: rolling ~13 months (data present 2025-10-20, absent 2025-08-24; checked 2026-11-27); live
- **sampling_interval**: scrape interval not stated in dashboard (Grafana timeInterval 30s); range queries at any step; 5-min step used for sample
- **processing**: raw (native SNMP integer scaling preserved)
- **equipment_classes**: rack PDU (Server Technology Sentry4, 3-phase, 2 towers/units per rack instance), ~96 instances / 208 input cords (eqiad 108 cords, codfw 84, edge sites 4 each); rack PDU (Server Technology PRO4X, Raritan-style PDU2 MIB, magru), 4
- **finest_granularity**: branch
- **topology**: instance name encodes rack and site: ps1-<rack>-<site>.mgmt.<site>.wmnet (e.g. ps1-c6-eqiad = rack C6); labels site, row; st4UnitIndex = tower (A/B), st4InputCordIndex, st4PhaseIndex, st4BranchIndex, st4OutletIndex. Netbox (rack->host mapping) is not public. Target generation from netbox-hiera in modules/prometheus/manifests/pdu_config_netbox.pp. Recording rule instance_row:pdu_st4InputCordActivePower:sum gives per-rack-PDU total W with row label (e.g. ulsfo row '103.02.22').
- **events_alarms_faults**: status/state enums per cord/phase/branch/OCP/outlet; PRO4X 'trip' sensor; no maintenance log
- **linked_workload_weather**: Same Thanos holds per-host IPMI power/inlet/exhaust temps and node_exporter workload metrics for the same sites (see wikimedia-thanos-ipmi), but host-to-rack mapping not public
- **quality_problems**: Native integer scaling (hundredths A, tenths V, tenths C); absent probes report -410/-1; dashboards themselves removed; ~13-month retention only; no per-outlet metering on Sentry4 units; Thanos may serve downsampled data for older ranges. \| LEAD NOTE: not clearly published for public use any more (dashboards withdrawn). Do not bulk-extract without Wikimedia SRE permission; only one 2-week single-rack query was run.
- **sample**: /home/user/samples/wikimedia-pdus/ps1-c6-eqiad_2wk_5min.csv.gz (857 KB): columns timestamp_utc,metric,labels,value; 52 series x 4032 steps (5 min) 2026-11-11T00:00Z..2026-11-25T00:00Z; metrics InputCordActive/ApparentPower (W ~3800-3900 per tower), InputCordPowerFactor (98), InputCordEnergy, Phase Current/Voltage/ActivePower/PowerFactor, LineCurrent, BranchCurrent (~6-7 A), Temp (-410, no probe at this rack), Humid (-1).
- **smallest_useful_subset**: curl -G https://grafana.wikimedia.org/api/datasources/proxy/uid/000000026/api/v1/query_range --data-urlencode 'query={instance="ps1-c6-eqiad.mgmt.eqiad.wmnet",__name__=~"pdu_st4(InputCordActivePower\|InputCordApparentPower\|InputCordPowerFactor\|InputCordEnergy\|PhaseCurrent\|PhaseVoltage\|PhaseActivePower\|PhasePowerFactor\|BranchCurrent\|LineCurrent\|TempSensorValue\|HumidSensorValue)"}' --data-urlencode start=<t0> --data-urlencode end=<t0+14d> --data-urlencode step=300  (~4 MB JSON per rack per 2 weeks). For temp probes pick a codfw rack (e.g. ps1-b5-codfw shows 39.9 C). Season: up to ~13 months back.
- **synthetic_model_value**: Best public real rack-PDU source found: ~100 3-phase PDUs with cord/phase/line/branch current, voltage, kW, kVA, PF, kWh and some temp/RH probes across 7 sites, live plus ~1 year history, directly mappable to a Haystack PDU->phase->branch hierarchy (outlet level only as on/off state).
- **channel**: operators-vendors

| Class | Native name | Unit | Notes |
|---|---|---|---|
| input cord active power | pdu_st4InputCordActivePower | W | labels st4UnitIndex, st4InputCordIndex; e.g. 3884 |
| input cord apparent power | pdu_st4InputCordApparentPower | VA | — |
| input cord power factor | pdu_st4InputCordPowerFactor | hundredths (98 = 0.98) | — |
| input cord energy | pdu_st4InputCordEnergy | tenth kWh per Sentry4 MIB (e.g. 1535603) | cumulative counter |
| phase current | pdu_st4PhaseCurrent | hundredths A (673 = 6.73 A) | st4PhaseIndex 1-3 |
| phase voltage | pdu_st4PhaseVoltage | tenths V (2049 = 204.9 V) | 208 V 3-phase in US sites, ~236 V eqsin |
| phase active power / PF / energy / crest factor | pdu_st4PhaseActivePower, pdu_st4PhasePowerFactor, pdu_st4PhaseEnergy, pdu_st4PhaseApparentPower, pdu_st4PhaseCurrentCrestFactor, pdu_st4PhaseReactance, pdu_st4PhaseVoltageDeviation | W / hundredths / tenth kWh / VA / tenths | — |
| line current | pdu_st4LineCurrent | hundredths A | st4LineIndex 1-3 |
| branch (breaker) current | pdu_st4BranchCurrent | hundredths A | st4BranchIndex; also pdu_st4BranchCurrentUtilized, pdu_st4BranchCurrentCapacity, pdu_st4BranchState/Status |
| outlet state | pdu_st4OutletState | enum (Sentry4 st4OutletState) | per outlet (st4OutletIndex); no per-outlet current/power on these Sentry4 units (st4OutletMonitorTable walked but no outlet current metric present) |
| PDU temp probe | pdu_st4TempSensorValue | tenths deg C (399 = 39.9); -410 = no probe | st4TempSensorIndex 1-2 per unit; many racks report -410 |
| PDU humidity probe | pdu_st4HumidSensorValue | %RH; -1 = no probe | — |
| status/thresholds | pdu_st4InputCordStatus, pdu_st4PhaseVoltageStatus, pdu_st4OcpStatus, pdu_st4InputCordOutOfBalance, pdu_st4InputCordPowerUtilized, ... | enum / tenths % | alarm-state proxies |
| PRO4X inlet sensors | pdu_measurementsInletSensorValue{sensorType=rmsCurrent\|rmsVoltage\|activePower\|apparentPower\|reactivePower\|powerFactor\|displacementPowerFactor\|activeEnergy\|apparentEnergy\|frequency\|crestFactor\|currentThd\|voltageThd\|peakCurrent\|phaseAngle} | raw integer, scale via pdu_inletSensorDecimalDigits / pdu_inletSensorUnits | magru only |
| PRO4X OCP (breaker) sensors | pdu_measurementsOverCurrentProtectorSensorValue{sensorType=rmsCurrent\|peakCurrent\|trip} | raw | 12 per type |
| PRO4X outlet sensors | pdu_measurementsOutletSensorValue{sensorType=onOff} | state | only onOff exposed (192 outlets); no per-outlet current |

#### Blue Waters System Monitoring Data Set: System Environment Data Collections (SEDC cabinet/chassis) (`ncsa-bluewaters-sedc-cabinet`)

- **tier**: 1
- **status**: Probable
- **verification**: Opened bluewaters.ncsa.illinois.edu/data-sets and read SEDC field lists and parameter definitions 2026-11-27; files not inspected (Globus login)
- **operator_facility**: NCSA, Blue Waters (Cray XE6/XK7, 288 cabinets), National Petascale Computing Facility, Urbana IL
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Cray XE/XK cabinets with vertical blower (7.5 HP fan) and Liebert XDP refrigerant/coolant units circulating coolant through cabinets (per page)
- **access_mode**: download
- **urls**: https://bluewaters.ncsa.illinois.edu/data-sets
- **doi**: —
- **access_friction**: Globus only: collection 'Blue Waters System Monitoring Data Set' (app.globus.org origin_id 854c1a5c-fa9f-4df4-a71c-407a33e44da0). Requires Globus login (institutional or new Globus account). No HTTPS file links on page.
- **license_terms**: not stated (data 'publicly available for viewing and downloading', anonymized)
- **format**: CSV (4 file types: L1_ENV_DATA, L1_XT5_STATUS, L1_XT5_TEMPS, L1_XT5_VOLTS)
- **total_size**: not stated
- **time_span**: not stated on page (Blue Waters operated 2012-2021)
- **sampling_interval**: not stated
- **processing**: raw (anonymized)
- **equipment_classes**: cabinet (rack) L1 controller, ~288; cabinet rectifier/power supply (VALERE), 7 per cabinet; cabinet blower fan, 1 per cabinet; XDP cooling unit, unknown
- **finest_granularity**: rack
- **topology**: service_id = cabinet/chassis id (Cray cname); 288 cabinets in grid
- **events_alarms_faults**: XDP alarm, cabinet health, power status, door status; syslogs in separate data type
- **linked_workload_weather**: Torque resource manager logs, LDMS node metrics, Darshan in same collection
- **quality_problems**: page notes full parameter definitions not available
- **sample**: —
- **smallest_useful_subset**: L1_ENV_DATA files for one month in summer (via Globus); size unknown
- **synthetic_model_value**: Rare public cabinet-level power + inlet temperature + cooling-unit air temp + fan speed + rectifier V/I + alarms for 288 racks: directly maps to rack PDU and in-row cooling points.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| cabinet power | CAB_KILOWATTS / L1_P_XT5_CABKILOWATTS | kW | total DC power of cabinet excl. cooling fan |
| rack inlet temp | INLET_TEMP / L1_T_XT5_INLETTEMP | C | incoming air at bottom of cabinet; cabinet shuts down at 32 C |
| cooling unit air temp | XDP_AIRTEMP / L1_T_XT5_XDPAIRTEMP, L1_T_XT5_XDPSTARTTEMP | C | measured above each cabinet |
| fan speed | FANSPEED / L1_S_XT5_FANSPEED, L1_S_XT5_FANMODE, L1_S_XT5_VFD_REG | (max 75) | 7.5 HP blower |
| controller temp | PCB_TEMP / L1_T_XT5_PCBTEMP | C | — |
| rectifier voltage/current | L1_V_XT5_VALERE_SH{0-2}_SL{0-2}, L1_I_XT5_VALERE_SH{0-2}_SL{0-2} | not stated (V, A) | per power supply slot |
| rectifier FET temps | L1_T_XT5_VALERE_FET_SH*_SL* | C | — |
| rail voltages | L1_V_XT5_PCB5VA, PCB5VB, PCB3V, PCB2V | V | — |
| status/alarms | L1_H_XT5_PWRSTATUS, L1_H_XT5_CABHEALTH, L1_S_XT5_DOORSTAT, L1_H_XT5_CAGE{0-2}VRMSTAT, L1_H_XT5_VALERE_SH*_SL*, L1_S_XT5_VALERE_SHAREFAULTS, L1_H_XT5_XDPALARM | — | health, door, VRM, XDP alarm |

#### DC-HVAC-DT23: Data Center Cooling Telemetry and Probabilistic Surrogate Rollout Dataset (`ieee-dc-hvac-dt23`)

- **tier**: 1
- **status**: Probable
- **verification**: Opened DOI landing page and DataCite metadata (variable list from description); files not accessible without subscription, 2026-11-27
- **operator_facility**: DATARK LLC / DATCHECK LLC experimental HVAC set-up of an industrial data center, Yekaterinburg
- **country**: Russia
- **facility_type**: research testbed
- **cooling_architecture**: in-row DX precision air conditioner (R410A) with hot/cold-aisle containment, ~5 kW heat-gun load
- **access_mode**: download
- **urls**: https://doi.org/10.21227/nrzp-ew63; https://ieee-dataport.org/documents/dc-hvac-dt23-data-center-cooling-telemetry-and-probabilistic-surrogate-rollout-dataset; https://api.datacite.org/dois/10.21227/nrzp-ew63
- **doi**: 10.21227/nrzp-ew63
- **access_friction**: IEEE DataPort 'Subscription Required' (Standard Dataset): files need paid DataPort subscription / IEEE Society membership; documentation link on cached page had expired signed URL (403)
- **license_terms**: CC-BY-4.0 (as stated on page)
- **format**: CSV in zip (trainig_dataset.zip 1.22 MB; generated_2024.zip 56.83 MB = surrogate output)
- **total_size**: 58 MB
- **time_span**: six sessions Apr 2025 - Jan 2026 (doc claim); 9,570 samples
- **sampling_interval**: 1 min acquired, released as 15-min averages (doc claim)
- **processing**: aggregated
- **equipment_classes**: in-row DX air conditioner, 1
- **finest_granularity**: rack
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: outdoor ambient temperature, IT load
- **quality_problems**: only fault-free steady-state retained; Part 2 is model-generated (tier 4)
- **sample**: —
- **smallest_useful_subset**: trainig_dataset.zip (1.22 MB) after subscription
- **synthetic_model_value**: Rare DX CRAC refrigeration-side and air-side points with winter extremes; good for compressor/fan behaviour if access is obtained.
- **channel**: repositories

| Class | Native name | Unit | Notes |
|---|---|---|---|
| CRAC | AC_Unit_Outlet_Air_Temp | not stated | — |
| CRAC | C_Unit_Inlet_Air_Temp | — | — |
| CRAC | Evaporator_Fan_Speed_Avg | — | — |
| CRAC | Compressor_Active_Power | — | — |
| CRAC | Outdoor_Unit_Active_Power | — | — |
| CRAC | HGBP_Valve_Position | — | — |
| CRAC | Suction_Pressure / Discharge_Pressure | — | — |
| CRAC | Evaporator_Superheat_Temp | — | — |
| rack | Rack_Inlet_Air_Temp / Hot_Aisle_Temp | — | — |
| derived | AC_Cooling_Capacity, Cooling_Power, PUE, EER | — | — |

#### DC-HVAC-S12: Data Center HVAC Anomaly Detection Dataset (`ieee-dc-hvac-s12`)

- **tier**: 1
- **status**: Probable
- **verification**: Opened DataPort page and downloaded the public readme.md (column table), 2026-11-27
- **operator_facility**: DATARK LLC experimental HVAC test stand of an industrial data center
- **country**: Russia (per related DT23 record)
- **facility_type**: research testbed
- **cooling_architecture**: closed DX refrigeration cycle R410A
- **access_mode**: download
- **urls**: https://ieee-dataport.org/documents/dc-hvac-s12-data-center-hvac-anomaly-detection-dataset; https://api.datacite.org/dois/10.21227/wn93-2472
- **doi**: 10.21227/wn93-2472
- **access_friction**: Subscription Required (IEEE DataPort Standard Dataset); README downloadable without login
- **license_terms**: CC-BY-4.0 (page)
- **format**: CSV in data_v2.zip
- **total_size**: 17.68 MB
- **time_span**: May 2025 - Jan 2026 (README)
- **sampling_interval**: 1 min
- **processing**: raw
- **equipment_classes**: DX air conditioner, 1
- **finest_granularity**: rack
- **topology**: —
- **events_alarms_faults**: induced refrigerant leakage (2 files) and heat-exchanger fouling (2 files) with is_anomaly labels
- **linked_workload_weather**: —
- **quality_problems**: units not given in README
- **sample**: /home/user/samples/ieee-dc-hvac-s12/readme.md
- **smallest_useful_subset**: data_v2.zip (17.7 MB) after subscription
- **synthetic_model_value**: Labeled real CRAC faults (leak, fouling) with refrigeration points; valuable for fault-injection realism.
- **channel**: repositories

| Class | Native name | Unit | Notes |
|---|---|---|---|
| CRAC | S1_air_temp_inlet | — | — |
| CRAC | S2_evap_fan_speed | — | — |
| CRAC | S3_air_temp_outlet | — | — |
| CRAC | S4_suction_pressure | — | — |
| CRAC | S6_compressor_temp | — | — |
| CRAC | S7_discharge_pressure | — | — |
| CRAC | S12_hgbp_valve_position | — | — |
| derived | PUE, IT_load_kW | kW | — |
| label | is_anomaly | 0/1 | — |

#### Grid'5000 Kwollect metrics: pdu_outlet_power_watt and wattmetre_power_watt (+ public reference-repository PDU/outlet mapping) (`grid5000-kwollect-pdu-wattmetre`)

- **tier**: 1
- **status**: Probable
- **verification**: Read Kwollect wiki page (metric names, PDU list); API 401 and dashboard redirect confirm auth wall; downloaded lyon pdus.yaml via unauthenticated GitLab API, 2026-11-27
- **operator_facility**: Grid'5000 (Inria/CNRS/RENATER), 12 sites incl. Lyon, Nancy, Lille, Nantes, Rennes, Grenoble, Toulouse
- **country**: France (and Luxembourg, Belgium/Louvain)
- **facility_type**: research testbed
- **cooling_architecture**: varies by site machine room; not described in metrics
- **access_mode**: API
- **urls**: https://www.grid5000.fr/w/Monitoring_Using_Kwollect; https://api.grid5000.fr/stable/sites/lyon/metrics?metrics=wattmetre_power_watt; https://api.grid5000.fr/stable/sites/lyon/metrics/dashboard; https://gitlab.inria.fr/grid5000/reference-repository; https://gitlab.inria.fr/api/v4/projects/grid5000%2Freference-repository/repository/tree?path=input/grid5000/sites/lyon&per_page=50
- **doi**: Kwollect paper 10.1109/INFOCOMWKSHPS51825.2021.9484540
- **access_friction**: Metrics API and Grafana dashboard need a Grid'5000 account (API returned 401, dashboard 302 to login); accounts are for academic users via registration. Reference-repository (topology) is readable without login via the GitLab API.
- **license_terms**: not stated for metrics; Grid'5000 usage policy applies (account holders)
- **format**: JSON from REST API (timestamp, device_id, metric_id, value, labels); YAML topology
- **total_size**: n/a (live API, request size limited)
- **time_span**: rolling history (retention not stated on page)
- **sampling_interval**: wattmetre: 1 s averages by default, 20 ms on demand; PDU outlet: per PDU polling (not stated)
- **processing**: raw
- **equipment_classes**: rack PDU (APC AP8886, EMAB20 etc.), dozens across sites (wiki lists e.g. lyon pdu3a/pdu3b, nancy gros-pdu1..8, nantes pdu-Z1-*, lille pdu-b1p1..); dedicated wattmetre (Omegawatt) per node port, several hundred nodes
- **finest_granularity**: outlet
- **topology**: reference-repository input/grid5000/sites/<site>/pdus.yaml maps PDU port -> node uid, wattmetre module/channel, phase, bank, rack row comment (e.g. lyon pdu1a 'Rangee 9, 1ere armoire, PDU gauche', APC AP8886)
- **events_alarms_faults**: OAR job ids can filter metrics; no fault labels
- **linked_workload_weather**: job-level (OAR) association
- **quality_problems**: Request size limits; outlet coverage varies per site
- **sample**: /home/user/samples/grid5000-refrepo/lyon_pdus.yaml (10 devices: pdu1a/1b/2a/2b/3a/3b, wattmetre1, wattmetrev3-1/-2/-hydra; port->uid/phase mapping)
- **smallest_useful_subset**: With an account: GET https://api.grid5000.fr/stable/sites/lyon/metrics?metrics=pdu_outlet_power_watt&start_time=<t0>&end_time=<t0+1d> repeated per day for 14+ days (respect request limits)
- **synthetic_model_value**: Only source found with documented per-outlet PDU power plus outlet->node->phase topology in a public repository; ideal to template outlet/phase hierarchy if account access is obtained.
- **channel**: literature-testbeds

| Class | Native name | Unit | Notes |
|---|---|---|---|
| PDU outlet | pdu_outlet_power_watt | W | 'Power consumption reported by PDU, in watt' |
| PDU outlet | pdu_outlet_power_voltamp | VA | apparent power (lyon, toulouse) |
| node wattmeter | wattmetre_power_watt | W | labels._device_orig e.g. wattmetre1-port6 |
| node | prometheus node/GPU metrics, BMC temps (on demand) | — | — |

#### LANL Trinity Open Science Environmental Sensors Data (SEDC) (`lanl-trinity-open-science-sedc`)

- **tier**: 1
- **status**: Probable
- **verification**: Read LANL USRC data page entry 2026-11-27; file not reachable (FTP)
- **operator_facility**: LANL, Trinity (Cray XC40)
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Cray XC40 liquid/air (water flow sensors per description)
- **access_mode**: download
- **urls**: https://www.lanl.gov/engage/organizations/aldsct/hpc/usrc/data
- **doi**: —
- **access_friction**: FTP only: ftp://hpc-ftp.lanl.gov/data/operational/trinity_open_science_SEDC.tar.gz. FTP (port 21) not reachable through this session's 443-only proxy; https://hpc-ftp.lanl.gov resets TLS. Old usrc.lanl.gov pages 404.
- **license_terms**: Cite 'Los Alamos National Laboratory, Ultrascale Systems Research Center (USRC) Data Sources'; LA-UR-17-24849
- **format**: tar.gz (README inside)
- **total_size**: not stated
- **time_span**: 2016-02-09 to 2016-02-18
- **sampling_interval**: not stated
- **processing**: raw
- **equipment_classes**: cabinet/blade SEDC sensors, unknown
- **finest_granularity**: rack
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: only 9 days (< 2 weeks)
- **sample**: —
- **smallest_useful_subset**: whole tarball (9 days)
- **synthetic_model_value**: Cabinet environmental sensors incl. water flow and fan speed; short span limits seasonal use.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| SEDC sensors | not seen | — | description: voltage, temperature, fan speeds, water flow information |

#### 5-year sub-metered cooling data of an anonymised commercial data centre in Dublin (Applied Thermal Engineering 2026, 'A virtual model of data centre cooling') (`ate2026-dublin-commercial-dc-submetered`)

- **tier**: 1
- **status**: Unconfirmed
- **verification**: Crossref PII lookup -> DOI; OpenAlex abstract and locations; S2 metadata; Arrow repository landing page OK but PDF behind Cloudflare challenge, 2026-11-27
- **operator_facility**: Anonymised commercial-scale data centre, Dublin; authors TU Dublin and Trinity College Dublin
- **country**: Ireland
- **facility_type**: colo
- **cooling_architecture**: chilled water with free cooling (per abstract: chilled water flow rates, ambient conditions, IT load)
- **access_mode**: request
- **urls**: https://api.crossref.org/works?filter=alternative-id:S1359431126006484&rows=3; https://api.openalex.org/works/doi:10.1016/j.applthermaleng.2026.130340; https://api.semanticscholar.org/graph/v1/paper/DOI:10.1016/j.applthermaleng.2026.130340?fields=title,abstract,openAccessPdf,externalIds; https://arrow.tudublin.ie/engschmecro/30
- **doi**: 10.1016/j.applthermaleng.2026.130340
- **access_friction**: Data not deposited as far as I can see; full text (CC BY) not reachable here because arrow.tudublin.ie PDF and ScienceDirect return bot challenges, so the data availability statement was NOT read. Contact: corresponding authors at TU Dublin (Younis Osama Abdelsalam, Sajad Alimohammadi) / TCD (Tim Persoons).
- **license_terms**: paper CC BY; data terms unknown
- **format**: unknown (model is Excel-based)
- **total_size**: unknown
- **time_span**: 5 years (abstract)
- **sampling_interval**: 'high-resolution' (abstract), unknown
- **processing**: unknown
- **equipment_classes**: chilled-water / CRAC sub-meters, unknown
- **finest_granularity**: facility
- **topology**: —
- **events_alarms_faults**: sub-metering faults identified (abstract)
- **linked_workload_weather**: ambient conditions
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: Ask authors for 2+ weeks of CRAC/chilled water sub-meter data plus IT load
- **synthetic_model_value**: If obtainable, a rare multi-year commercial site cooling sub-meter record; worth a request.
- **channel**: literature-testbeds

| Class | Native name | Unit | Notes |
|---|---|---|---|
| cooling | chilled water flow rates; ambient conditions; IT electrical load (abstract wording) | — | abstract also cites sub-metering faults detected |

#### Binghamton University ES2 research data center lab experiments (CRAH, rear-door HX, containment) (`binghamton-es2-lab`)

- **tier**: 1
- **status**: Unconfirmed
- **verification**: OpenAlex searches 'ES2 data center Binghamton', 'Binghamton data center CRAH experiments', datasets by institution lineage I123946342, 2026-11-27
- **operator_facility**: Binghamton University ES2 (NSF IUCRC Energy-Smart Electronic Systems) data center lab
- **country**: USA
- **facility_type**: lab
- **cooling_architecture**: raised-floor CRAH, cold/hot aisle containment, rear door heat exchanger tests
- **access_mode**: request
- **urls**: https://api.openalex.org/works/doi:10.1109/itherm.2016.7517617
- **doi**: 10.1109/ITHERM.2016.7517617 (example paper)
- **access_friction**: No dataset deposit found: OpenAlex type:dataset with Binghamton lineage returned no DC data; papers are ASME/IEEE ITherm without data links. Would need contact with ES2 lab (Binghamton Mechanical Engineering).
- **license_terms**: not stated
- **format**: —
- **total_size**: —
- **time_span**: —
- **sampling_interval**: —
- **processing**: —
- **equipment_classes**: CRAH / RDHx test rig, unknown
- **finest_granularity**: rack
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Controlled CRAH/RDHx experiments would be valuable for cooling dynamics, but nothing public found.
- **channel**: literature-testbeds

| Class | Native name | Unit | Notes |
|---|---|---|---|
| RDHx | water supply/return temperature, flow (pump speed); 36-sensor air velocity/temperature grid (abstract) | — | — |

#### CLUMEQ_power: R analyses of IBM rack PDU, server and MGE UPS power (`clumeq-power-analysis`)

- **tier**: 1
- **status**: Unconfirmed
- **verification**: Blobless git clone, listed files, read README and the PDU Rmd (reads data/ibm-pdu-t1-total, not in repo), 2026-11-27
- **operator_facility**: CLUMEQ (Calcul Québec) HPC centre; racks ST-1R01..1R05, GSS racks
- **country**: Canada
- **facility_type**: HPC
- **cooling_architecture**: not stated
- **access_mode**: request
- **urls**: https://github.com/2uanta/CLUMEQ_power
- **doi**: —
- **access_friction**: Data files not in the repo (README: 'Some data files are not present on here'); only R Markdown code and rendered HTML reports. Contact the repo owner.
- **license_terms**: not stated
- **format**: Rmd + HTML reports; source data CSVs absent (e.g. data/ibm-pdu-t1-total)
- **total_size**: n/a
- **time_span**: repo last commit 2016-04-12
- **sampling_interval**: hourly (per report titles)
- **processing**: aggregated
- **equipment_classes**: rack PDU, at least 4 racks (ST-1R01, 1R02, 1R04, 1R05) + PDU tier 2; UPS, MGE UPS
- **finest_granularity**: rack
- **topology**: rack names in plots
- **events_alarms_faults**: none
- **linked_workload_weather**: none
- **quality_problems**: data not published
- **sample**: —
- **smallest_useful_subset**: n/a until the data is obtained from the author
- **synthetic_model_value**: If the author shares the CSVs: hourly rack PDU and UPS power from a production HPC centre circa 2015.
- **channel**: github

| Class | Native name | Unit | Notes |
|---|---|---|---|
| rack PDU | Rack PDU Power Consumption (per report title) | not stated | from 07-ibm-pdu-t1-power-consumption-per-hour.Rmd |

#### ENEA CRESCO6 data center environmental / cooling / node sensor data (`enea-cresco6-portici`)

- **tier**: 1
- **status**: Unconfirmed
- **verification**: 2026-11-27: opened ENEA IRIS records and a Leeds Beckett paper describing environmental (hot-aisle), cooling-machine (3 ACs) and node sensor datasets; no data deposit/link found; MDPI pages blocked by bot check.
- **operator_facility**: ENEA Portici research centre, CRESCO6 (434 nodes)
- **country**: Italy
- **facility_type**: HPC
- **cooling_architecture**: air-cooled room, hot aisle; 3 air conditioners (per Leeds Beckett paper)
- **access_mode**: request
- **urls**: https://iris.enea.it/handle/20.500.12079/81413; https://iris.enea.it/handle/20.500.12079/57201; https://eprints.leedsbeckett.ac.uk/id/eprint/8790/7/ExploratoryDataAnalysisForDataCenterEnergyManagementAM-KOR.pdf; https://api.openalex.org/works?search=CRESCO6%20data%20center
- **doi**: —
- **access_friction**: no public release found; contact ENEA authors (M. Chinnici, D. De Chiara) / Leeds Beckett (A.-L. Kor)
- **license_terms**: not stated
- **format**: —
- **total_size**: —
- **time_span**: —
- **sampling_interval**: —
- **processing**: raw
- **equipment_classes**: —
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Would give CRAC + hot-aisle points for an HPC room if obtainable.
- **channel**: europe-hpc

#### Georgia Tech CEETHERM Data Center Laboratory measurements (e.g. chiller failure event) (`gatech-ceetherm-lab`)

- **tier**: 1
- **status**: Unconfirmed
- **verification**: OpenAlex 'CEETHERM data center laboratory' (3 hits) and datasets by GT lineage I130701444 (none relevant), 2026-11-27
- **operator_facility**: Georgia Tech CEETHERM Data Center Laboratory
- **country**: USA
- **facility_type**: lab
- **cooling_architecture**: raised-floor CRAC/CRAH with chilled water (perimeter cooled)
- **access_mode**: request
- **urls**: https://api.openalex.org/works/doi:10.1115/imece2011-65573
- **doi**: 10.1115/IMECE2011-65573 (example); 10.1016/j.apenergy.2018.01.031
- **access_friction**: No deposit found; data only in ASME/Applied Energy papers; contact the CEETHERM lab (GT Mechanical Engineering)
- **license_terms**: not stated
- **format**: —
- **total_size**: —
- **time_span**: —
- **sampling_interval**: —
- **processing**: —
- **equipment_classes**: CRAC/CRAH, chiller, unknown
- **finest_granularity**: room
- **topology**: —
- **events_alarms_faults**: chiller failure -> shutdown -> restore sequence (paper)
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: A real chiller-failure transient would be a valuable fault label; not public.
- **channel**: literature-testbeds

#### IBM Measurement and Management Technology (MMT) distributed DC sensing (DOE Recovery Act final report) (`ibm-mmt-measurement-management`)

- **tier**: 1
- **status**: Unconfirmed
- **verification**: OpenAlex abstract of OSTI report; OpenAlex dataset search by institution I4210114115, 2026-11-27
- **operator_facility**: IBM Research (T.J. Watson) and DOE demonstration sites
- **country**: USA
- **facility_type**: enterprise
- **cooling_architecture**: raised-floor CRAC; dense distributed sensing
- **access_mode**: request
- **urls**: https://api.openalex.org/works/doi:10.2172/1044604
- **doi**: 10.2172/1044604
- **access_friction**: Final technical report only (OSTI); no data deposit found; OpenAlex datasets with IBM Watson lineage: none relevant
- **license_terms**: not stated
- **format**: —
- **total_size**: —
- **time_span**: —
- **sampling_interval**: —
- **processing**: —
- **equipment_classes**: CRAC, unknown
- **finest_granularity**: room
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Methodology reference for CRAC-level provisioning; no public series.
- **channel**: literature-testbeds

#### NERSC OMNI facility + systems telemetry (Cori/Perlmutter, Wang Hall cooling towers) (`nersc-omni`)

- **tier**: 1
- **status**: Unconfirmed
- **verification**: Web search for OMNI public dataset (results only NERSC/LBNL papers and slides); OSTI queries 'NERSC power dataset', 'Perlmutter telemetry dataset', 'Cori power data' returned no datasets, 2026-11-27
- **operator_facility**: NERSC / LBNL Shyh Wang Hall
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: chiller-less; wet cooling towers + liquid-cooled systems
- **access_mode**: request
- **urls**: —
- **doi**: —
- **access_friction**: No public release found. Only derived public data: system-level Perlmutter/Cori kW in LLNL LAST (see llnl-last-power-provisioning).
- **license_terms**: —
- **format**: —
- **total_size**: —
- **time_span**: —
- **sampling_interval**: —
- **processing**: —
- **equipment_classes**: —
- **finest_granularity**: facility
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Would be tier 1 if released; contact NERSC energy-efficiency team.
- **channel**: us-labs

#### Adastra jobs with power telemetry (MI250 / GENOA) (`cines-adastra-jobs-telemetry`)

- **tier**: 2
- **status**: Confirmed
- **verification**: 2026-11-27: read Parquet footer/schema + column stats via HTTP range (20 KB).
- **operator_facility**: GENCI/CINES, Adastra (HPE Cray EX), Montpellier
- **country**: France
- **facility_type**: HPC
- **cooling_architecture**: not stated (HPE Cray EX, direct liquid cooled)
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/21834931; https://zenodo.org/api/records/21834931/files/AdastaJobsMix_90days.parquet/content
- **doi**: 10.5281/zenodo.21834931 (also 15-day 10.5281/zenodo.14007065, 30-day 10.5281/zenodo.15536397)
- **access_friction**: none
- **license_terms**: CC-BY-4.0
- **format**: Parquet (one row per job; power arrays as list<double>)
- **total_size**: 1,745,886,467 B; 110,644 jobs (90-day); 15-day 1.2 MB; 30-day 3.3 MB
- **time_span**: 2026-01-26 .. 2026-05-26 (eligible/end_time stats, 90-day file)
- **sampling_interval**: 20 s resampled (per description; raw from Cray pm_counters)
- **processing**: resampled, wrong values re-calculated
- **equipment_classes**: compute node, node ids 0..897
- **finest_granularity**: node
- **topology**: node index only; no rack map
- **events_alarms_faults**: —
- **linked_workload_weather**: workload yes
- **quality_problems**: units not stated; per-job not per-node arrays (ambiguous whether summed)
- **sample**: —
- **smallest_useful_subset**: 30-day file (15536397) 3.3 MB, or 90-day 1.75 GB
- **synthetic_model_value**: Modern GPU-HPC job power profiles (MI250) to drive IT load in synthetic halls.
- **channel**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| job/node | node_power_consumption | not stated (W) | list<double> |
| job/node | cpu_power_consumption | not stated | — |
| job/node | mem_power_consumption | not stated | — |
| job | nodes, partition (genoa, mi250), start_time, end_time, num_gpus_alloc ... | — | — |

#### Data-driven analysis of a cloud data center: workload, energy and temperature (UCC 2023 dataset) (`ilager-ucc23-melbourne-cloud`)

- **tier**: 2
- **status**: Confirmed
- **verification**: Zenodo API record, 400 kB head range reads of both CSVs and 3 kB tail reads, 2026-11-27
- **operator_facility**: Production research cloud data center (University of Melbourne, hosts qh2-rcc*; paper authors TU Wien/Monash/Melbourne)
- **country**: Australia
- **facility_type**: enterprise
- **cooling_architecture**: not stated in dataset; per-host inlet temperature recorded
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/10069401; https://api.openalex.org/works/W4393928178; https://api.semanticscholar.org/graph/v1/paper/DOI:10.1145/3603166.3632137
- **doi**: 10.5281/zenodo.10069401 (paper 10.1145/3603166.3632137)
- **access_friction**: none (Zenodo open)
- **license_terms**: CC BY 4.0 (Zenodo); paper CC BY
- **format**: CSV
- **total_size**: dataset1_combined.csv 613 MB, dataset2_combined.csv 184 MB
- **time_span**: dataset1 2018-10-09 to 2019-05-30; dataset2 2019-02-01 to 2019-06-20 (seen in head/tail range reads); paper: up to nine months, >26,000 cores, ~1300 VMs
- **sampling_interval**: 10 min
- **processing**: aggregated (10-min means)
- **equipment_classes**: server (physical host), hundreds (paper: >26,000 cores)
- **finest_granularity**: node
- **topology**: host names only (qh2-rcc###); no rack map published
- **events_alarms_faults**: none
- **linked_workload_weather**: VM counts and core usage per host; no weather
- **quality_problems**: Many empty power/temperature cells in dataset2; host label has trailing space in dataset1
- **sample**: /home/user/samples/ilager-ucc23-clouddc/dataset1_combined_head.csv (18 cols, host qh2-rcc120, 10-min, 2018-10-09 11:20 to 2018-10-21 13:50; Power 88-147, Inlet 16.8-19.0 degC, fans 6.6k-8.4k); dataset2_combined_head.csv (13 cols, no inlet/fan)
- **smallest_useful_subset**: Rows for ~20 hosts over 2-3 weeks from dataset1_combined.csv; file is sorted by host, so a range read of the first ~50 MB (curl -r 0-50000000 https://zenodo.org/api/records/10069402/files/dataset1_combined.csv/content) yields several hosts' full 7-month series
- **synthetic_model_value**: Real per-server power + inlet temp + fan RPM + CPU temp aligned with VM load at 10-min, months long: strong for IT-side load-to-power-to-heat models that roll up to PDU outlets.
- **channel**: literature-testbeds

| Class | Native name | Unit | Notes |
|---|---|---|---|
| server | Power | W (not stated; values 88-196) | host power, likely BMC/IPMI |
| server | Inlet_Temperature | degC | dataset1 only |
| server | CPU1_Temperature, CPU2_Temperature | degC | — |
| server | Fan_speed1..Fan_speed4 | RPM | dataset1 only |
| server | CPU_Load, Ram, Ram_Used, CPU_cores, CPU_cores_used, No_Of_Running_vms, Network_RX, Network_TX | load avg, GB, count, bytes | — |

#### Field validation of KPI-informed energy efficiency improvements in two small data centers (AAU + PSNC) (`aau-psnc-small-dc-kpi`)

- **tier**: 2
- **status**: Confirmed
- **verification**: Zenodo record + downloaded and parsed both archives, 2026-11-27
- **operator_facility**: Aalborg University pilot server room (Denmark) and Poznan Supercomputing and Networking Center (Poland)
- **country**: Denmark; Poland
- **facility_type**: lab
- **cooling_architecture**: small air-cooled rooms; retrofit tests with blanking (filler) plates and separating wall
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/22797094; https://zenodo.org/api/records/22797095/files/AAU.tar.xz/content; https://zenodo.org/api/records/22797095/files/PSNC.tar.xz/content
- **doi**: 10.5281/zenodo.22797094
- **access_friction**: none
- **license_terms**: CC BY 4.0
- **format**: CSV in tar.xz
- **total_size**: 0.5 MB
- **time_span**: AAU: 16 test runs of 24 h (time 0-1438 min); PSNC: one 48 h series (0-2870 min); calendar dates not given
- **sampling_interval**: AAU 2 min; PSNC 10 min
- **processing**: aggregated (averages) + derived KPIs
- **equipment_classes**: rack inlet/outlet sensors (averaged), unknown; cooling unit supply/return, unknown
- **finest_granularity**: room
- **topology**: none in files
- **events_alarms_faults**: configuration labels (Baseline/Plate/Wall/PlateWall) and IT load steps 25-100%
- **linked_workload_weather**: IT load level per test
- **quality_problems**: No absolute timestamps or units; very short
- **sample**: /home/user/samples/aau-psnc-small-dc/x/ (16 AAU CSVs 720 rows x 14 cols; PSNC_Dataset.csv 288 rows x 11 cols)
- **smallest_useful_subset**: Entire 0.5 MB dataset (no 2-week span exists)
- **synthetic_model_value**: Controlled intervention experiments (containment/blanking at 4 load levels) useful to validate the direction/magnitude of inlet/return temperature responses; too short for seasonal training.
- **channel**: literature-testbeds
- **also_found_by**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| rack | Inlet Temp Avg, Outlet Avg Temp | degC (not stated) | — |
| cooling | Cooling Supply Average, Cooling Return Average | degC | — |
| power | P_IT, P_DC | kW (not stated; ~0.5-0.8 / ~2 kW) | AAU only |
| KPI | RCI_HI, RCI_LO, RTI, RHI, RI, PUE, CoP, LI | - | derived |

#### Frontier HPC & Facility Data (waste heat) (`ornl-frontier-hpc-facility-figshare`)

- **tier**: 2
- **status**: Confirmed
- **verification**: Figshare API metadata + downloaded full xlsx, read Readme sheet dictionary and profiled all 49,869 rows, 2026-11-27
- **operator_facility**: ORNL OLCF, Frontier supercomputer data center (Building 5600)
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Direct warm-water liquid cooling, three cooling subloops (coolant supply/return temps ~20/31 degC)
- **access_mode**: download
- **urls**: https://api.figshare.com/v2/articles/24391240; https://ndownloader.figshare.com/files/47812750
- **doi**: 10.6084/m9.figshare.24391240.v4
- **access_friction**: none; direct HTTPS download
- **license_terms**: CC BY 4.0
- **format**: XLSX (sheets Readme, Frontier2023)
- **total_size**: 20.2 MB (one xlsx)
- **time_span**: 2023-01-01 00:00 to 2023-12-31 23:50
- **sampling_interval**: 10 min
- **processing**: aggregated (derived waste heat, PUE)
- **equipment_classes**: cooling subloop (secondary liquid loop), 3; facility power meter (compute + accessory), unknown
- **finest_granularity**: facility
- **topology**: 3 cooling subloops serving Frontier; no rack mapping
- **events_alarms_faults**: none
- **linked_workload_weather**: none
- **quality_problems**: timestamps jitter by ms; 11 gaps of 20 min; 122 NaN cells; some zero flows and 7 degC temps (likely outages/maintenance); units row inside data (row 2)
- **sample**: /home/user/samples/ornl-frontier-figshare/frontier2023_jul01-14.csv : 18 columns as listed, 10-min, 2023-07-01..07-14
- **smallest_useful_subset**: Whole file is the subset (20 MB, full year incl. all seasons): curl -L https://ndownloader.figshare.com/files/47812750
- **synthetic_model_value**: Full year of 10-min liquid-cooling loop temps/flows paired with IT power and PUE for an exascale HPC hall; good for coupling IT load to secondary cooling loop behavior and seasonal PUE.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| coolant return temp | SubLoop1-Coolant Return Temp (also SubLoop2, SubLoop3) | deg C | — |
| coolant flow | SubLoop1-Coolant FLow (x3) | gpm | — |
| coolant return temp | Overall-average Coolant Return Temp | deg C | — |
| coolant supply temp | Overall Coolant Supply Temp | deg C | — |
| coolant flow | Overall Coolant FLow | gpm | — |
| waste heat | SubLoop1_WasteHeat (x3), Overall_WasteHeat | MW | derived |
| IT power | Frontier Compute Power | MW | — |
| facility accessory power | Frontier Facility accessory Power | MW | — |
| total power | Frontier Total Power | MW | — |
| PUE | Power Usage Effectiveness | - | mean 1.055, range 1.023-1.535 |

#### Frontier central energy plant (CEP) 24 h facility data, 2024-04-07 (shipped with ExaDigiT datacenterCoolingModel) (`exadigit-frontier-cep-20240407`)

- **tier**: 2
- **status**: Confirmed
- **verification**: Paged repo tree via GitLab API, downloaded all 8 facility CSVs + input files, read headers/rows, 2026-11-27
- **operator_facility**: ORNL OLCF Frontier (exascale, HPE Cray EX)
- **country**: US
- **facility_type**: HPC
- **cooling_architecture**: warm-water DLC: HTW (high-temp water) loop via CDUs, EHX (economizer heat exchangers) to CTW cooling-tower loop, CT cells, HTWP/CTWP pumps
- **access_mode**: download
- **urls**: https://code.ornl.gov/api/v4/projects/15129/repository/files/README.md/raw?ref=main; https://code.ornl.gov/api/v4/projects/15129/repository/tree?recursive=true (paged); https://code.ornl.gov/api/v4/projects/15129/repository/files/python%2Fdata%2F04-07-24%2Ffacility_data_1%20Min.csv/raw?ref=main
- **doi**: —
- **access_friction**: none
- **license_terms**: repo dual Apache-2.0/MIT (data files inside repo, no separate data license stated)
- **format**: CSV (time in seconds from midnight)
- **total_size**: 8 CSVs, 150 KB total (+ input_04-07-24.csv 1.8 MB derived)
- **time_span**: 2024-04-07, 24 h (time 0-86400 s)
- **sampling_interval**: mixed per file: 30 s (PT-04A/B/C, DPT-07), 1 min (CTWS AVG, HTWS AVG, OA Wetbulb Temp), 2 min (HTWR AVG, CT Fan SPD, CTW Flow, HTW Flow), 10 min (CTWR AVG, DPT-01A/B, DPT-04B, PTR-07, PTS-07, HTWP SPD, CTWP SPD), event-based counts (CT Cells, CTWPs, EHXs, HTWPs staged)
- **processing**: raw\|aggregated (AVG tags); README: system load in input file calculated from CEP heat load
- **equipment_classes**: cooling tower cells, up to ~11 staged (CT Cells); CTW pumps, 3 running (CTWPs); HTW pumps, 1 (HTWPs); economizer heat exchangers, 4 (EHXs); CDU heat load (derived), 25
- **finest_granularity**: facility
- **topology**: input_specification_frontier_test.json describes CEP/CDU layout
- **events_alarms_faults**: none
- **linked_workload_weather**: OA wet-bulb included
- **quality_problems**: single day; units not labeled in CSV headers; per-CDU load is derived & identical across CDUs
- **sample**: /home/user/samples/exadigit-frontier-cep-20240407/ (8 facility CSVs + 2 input CSVs, 3.7 MB); columns as listed; 2024-04-07 00:00-24:00; 30 s to 10 min
- **smallest_useful_subset**: Only 1 day exists (no 2-week span). Whole set: python/data/04-07-24/*.csv (150 KB).
- **synthetic_model_value**: Real exascale warm-water plant day (temps, flows, pressures, pump/CT staging, wet-bulb) at 30 s-10 min to calibrate CHW/CTW plant dynamics of a synthetic model.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| HTW loop | HTWS AVG, HTWR AVG, HTW Flow, HTWP SPD | degF (54-97), gpm (~4300), % (inferred; units not labeled) | HTWR 97.24 at t=0 |
| CTW loop | CTWS AVG, CTWR AVG, CTW Flow (~9618), CTWP SPD, CT Fan SPD (99.2) | degF, gpm, % (inferred) | — |
| pressures | PT-04A, PT-04B, PT-04C, DPT-07, DPT-01A, DPT-01B, DPT-04B, PTR-07, PTS-07 | psi (inferred, not labeled) | — |
| weather | OA Wetbulb Temp | degF (40.7 at t=0; input file in C) | — |
| staging | CT Cells, CTWPs, EHXs, HTWPs | count | change-of-value |
| derived load | input_04-07-24.csv power[1]..power[25] | W (~1.05 MW each), 15 s | derived from CEP heat load, split evenly across CDUs |

#### Google PowerData2019 power traces (57 power domains) (`google-powerdata-2019`)

- **tier**: 2
- **status**: Confirmed
- **verification**: Read README, PowerData2019.md and power_trace_documentation.pdf (v. 2024-02-15); listed GCS bucket via JSON API; downloaded cella_pdu6 and mapping and parsed with pandas, 2026-11-27
- **operator_facility**: Google (10 Borg cells; 8 from ClusterData2019 + 2 medium-voltage power plane (MVPP) domains)
- **country**: US/global (anonymized locations)
- **facility_type**: hyperscale
- **cooling_architecture**: not stated (measured power includes data center floor cooling equipment)
- **access_mode**: download
- **urls**: https://raw.githubusercontent.com/google/cluster-data/master/README.md; https://raw.githubusercontent.com/google/cluster-data/master/PowerData2019.md; https://raw.githubusercontent.com/google/cluster-data/master/power_trace_documentation.pdf; https://storage.googleapis.com/storage/v1/b/powerdata_2019/o?fields=items(name,size); https://storage.googleapis.com/powerdata_2019/cella_pdu6.csv.gz; https://storage.googleapis.com/powerdata_2019/machine_to_pdu_mapping.csv.gz
- **doi**: —
- **access_friction**: none: public GCS bucket over HTTPS (also BigQuery google.com:google-cluster-data:powerdata_2019, which bills the querying project)
- **license_terms**: CC-BY 4.0 (data and documentation); cite Sakalkar et al. ASPLOS'20
- **format**: gzip CSV, one file per power domain + machine_to_pdu_mapping.csv.gz
- **total_size**: 58 objects, 3.25 MB compressed total (~45-55 KB per domain; mapping 532 KB)
- **time_span**: 2019-05-01 00:00 PT to 2019-05-31 (one month)
- **sampling_interval**: 5 min averages (8,928 rows per domain = 31 days)
- **processing**: normalized\|anonymized\|aggregated
- **equipment_classes**: power domain ('PDU' = Google power domain, ~300-2,800 machines each, not a rack PDU), 57
- **finest_granularity**: PDU
- **topology**: cell -> power domain -> machine (machine_to_pdu_mapping.csv.gz); joins to ClusterData2019 Borg machine/task usage
- **events_alarms_faults**: quality flags only
- **linked_workload_weather**: workload: Google ClusterData2019 (Borg) same cells/month; no weather
- **quality_problems**: rows not time-sorted; time is microseconds since 600 s before trace start (time 600000000 = 2019-05-01 00:00 PT); utilization only (no kW, capacity hidden); production power is modeled
- **sample**: /home/user/samples/google-powerdata-2019/cella_pdu6.csv.gz (columns time,cell,pdu,measured_power_util,production_power_util,bad_measurement_data,bad_production_power_data; 8,928 rows, 5-min, time 6.0e8..2.6787e12 us = full May 2019; measured_power_util 0.612-0.771 mean 0.715; 0 bad flags) + machine_to_pdu_mapping.csv.gz (96,616 rows: machine_id,pdu,cell)
- **smallest_useful_subset**: Any one domain file covers 31 days incl. 4 weekends: curl -O https://storage.googleapis.com/powerdata_2019/cella_pdu6.csv.gz (45 KB); all 57 domains = 3.25 MB
- **synthetic_model_value**: Real hyperscale power-domain load shapes (diurnal/weekly, 5-min) usable as the aggregate envelope that per-outlet synthetic PDU series must sum to; joinable to per-machine Borg CPU usage to disaggregate to racks.
- **channel**: apac-cloud

| Class | Native name | Unit | Notes |
|---|---|---|---|
| power domain | measured_power_util | fraction of capacity [0,1] | total power / capacity, 5-min average; includes non-IT floor cooling equipment power |
| power domain | production_power_util | fraction [0,1] | estimated (interpolated from CPU utilization and idle/busy machine power), not measured |
| power domain | bad_measurement_data | boolean | meter/pipeline quality flag (doc wording on true/false is ambiguous) |
| power domain | bad_production_power_data | boolean | quality flag |
| mapping | machine_id,pdu,cell | — | 96,616 machines mapped to 55 radial-design domains in cells a-h |

#### Grid'5000 wattmetre export inside 'Dynamic Software Product Line for Improving Energy Efficiency of Cloud Applications' (Zenodo) (`g5k-dspl-wattmetre-export`)

- **tier**: 2
- **status**: Confirmed
- **verification**: Zenodo record; downloaded TeaStore.zip and parsed 1 of 360 energy JSONs, 2026-11-27
- **operator_facility**: Grid'5000 Lyon (taurus nodes)
- **country**: France
- **facility_type**: research testbed
- **cooling_architecture**: not stated
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/19231920; https://zenodo.org/api/records/19231920/files/TeaStore.zip/content
- **doi**: 10.5281/zenodo.19231920
- **access_friction**: none
- **license_terms**: CC BY 4.0
- **format**: zip of Kwollect JSON (energy_<N>.json) + summary CSVs
- **total_size**: TeaStore.zip 2.9 MB + SPLOT_Repository.zip 5.3 MB
- **time_span**: 2026-03 runs, seconds each (sample run 11 s)
- **sampling_interval**: 1 s
- **processing**: raw (API dump)
- **equipment_classes**: node wattmetre port, few (taurus-7 seen)
- **finest_granularity**: node
- **topology**: device_id + wattmetre port label
- **events_alarms_faults**: none
- **linked_workload_weather**: per-run workload configuration
- **quality_problems**: Very short runs; experiment-specific
- **sample**: /home/user/samples/g5k-dspl-wattmetre/energy_sample.json (11 rows, taurus-7, 2026-03-20T11:41:06+01:00..11:41:16, 92-108 W)
- **smallest_useful_subset**: not suitable for 2-week span; use as Kwollect format sample
- **synthetic_model_value**: Shows the exact public Kwollect record format and real node wattmeter values; format reference only.
- **channel**: literature-testbeds

| Class | Native name | Unit | Notes |
|---|---|---|---|
| node | wattmetre_power_watt | W | fields timestamp, device_id, metric_id, value, labels._device_orig |

#### HPC-ODA v1.1 - DEEP-EST temperature segment (JSC) (`jsc-deep-est-hpc-oda`)

- **tier**: 2
- **status**: Confirmed
- **verification**: 2026-11-27: extracted deepest.cn.rcu01 10 CSVs + readme via range; read readme 2.6.
- **operator_facility**: Jülich Supercomputing Centre (JSC), DEEP-EST modular system (CM and ESB modules), via LRZ DCDB
- **country**: Germany
- **facility_type**: HPC
- **cooling_architecture**: Warm-water direct liquid cooling, one rack cooling unit per module rack (rcu01 CM, rcu02 ESB); DAM module air-cooled (not included)
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/4671477/files/HPC-ODA_Dataset_Collection.zip/content
- **doi**: 10.5281/zenodo.4671477
- **access_friction**: inside the 1.56 GB zip; range-extractable
- **license_terms**: CC-BY-4.0
- **format**: CSV Time(ns),Value per sensor
- **total_size**: deepest_temperature_cn ~1329 members, esb 636, gpu 545 (small CSVs 0.1-0.5 MB)
- **time_span**: CM rcu01: 2020-11-03 07:39 .. 2020-11-04 03:38 (observed, ~20 h); controlled experiments with secondary inlet setpoints 35-45 °C
- **sampling_interval**: 10 s
- **processing**: raw
- **equipment_classes**: rack cooling unit, 2; compute node sockets, 16 CM nodes x2, 16 ESB nodes (+GPU)
- **finest_granularity**: node
- **topology**: 1 rack per module
- **events_alarms_faults**: setpoint step experiments (labels in control_experiments/)
- **linked_workload_weather**: application labels (Coral-2 MPI apps)
- **quality_problems**: very short (hours/day); designed experiment not normal operations; esb_73C/78C secReturnTemp files 73 B (empty)
- **sample**: /home/user/samples/lrz-hpc-oda/deepest_cn_rcu01_wide.csv (10 sensors, 10 s, 2020-11-03/04)
- **smallest_useful_subset**: No >=2-week span exists; whole segment is ~1 day.
- **synthetic_model_value**: Step-response data of a warm-water rack CDU to setpoint changes; useful for cooling-loop dynamics, not for long-term patterns.
- **channel**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| rack cooling unit | deepest.cn.rcu01.cool-flow / cool-power / cool-priInletTemp / cool-priReturnTemp / cool-secInletTemp / cool-secReturnTemp / cool-secInletPres / cool-secReturnPres / cool-setTemp / cool-valve | not stated (temps x1000 °C, e.g. 39127 = 39.1 °C; valve 15-100 %) | — |
| node socket | CPU temperature, energy, perf counters per socket | not stated | DCDB sysfs/perfevent/procfs |

#### HazardNet dataset: Marconi A2 node inlet/outlet air temperature and power (`cineca-marconi-a2-hazardnet`)

- **tier**: 2
- **status**: Confirmed
- **verification**: 2026-11-27: range-downloaded first 2 MB of each gz, decompressed partial stream, parsed 224-351 rows.
- **operator_facility**: CINECA / UniBo (ExaMon), Marconi A2 (KNL partition)
- **country**: Italy
- **facility_type**: HPC
- **cooling_architecture**: air-cooled room (per HazardNet thermal hazard study)
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/10050368
- **doi**: 10.5281/zenodo.10050368
- **access_friction**: none
- **license_terms**: CC-BY-4.0
- **format**: gzip CSV, wide: column 'index' (timestamp) + one column per node (e.g. r065c01s01 = rack r065, chassis c01, slot s01)
- **total_size**: 1,020,892,729 B (Power 492 MB, Inlet 227 MB, Outlet 302 MB gz)
- **time_span**: 2019-01-14 18:10 .. 2019-12-31 (per description; first rows seen 2019-01-14 18:10)
- **sampling_interval**: 10 min (observed)
- **processing**: aggregated (10-min means)
- **equipment_classes**: compute node, 3312 in 46 racks (r065..r110)
- **finest_granularity**: node
- **topology**: node name encodes rack/chassis/slot; rack physical layout not in record (see HazardNet GitHub)
- **events_alarms_faults**: none in data
- **linked_workload_weather**: no
- **quality_problems**: units not stated; zeros present in power
- **sample**: /home/user/samples/cineca-marconi-a2-hazardnet/*.head.csv (first ~50 rows, 3313 cols, 10-min, from 2019-01-14 18:10)
- **smallest_useful_subset**: Need whole gz (no random access): Inlet 226,811,864 B for inlet temps of all 3312 nodes for 2019
- **synthetic_model_value**: Rack-resolved inlet/outlet air temperature + power for 46 racks for a full year: good for rack thermal fields and hot-spot modelling.
- **channel**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| node | Marconi_A2_Inlet_Air_Temp columns rXXXcYYsZZ | not stated (values 15.9-48 => °C) | — |
| node | Marconi_A2_Outlet_Air_Temp columns | not stated (°C) | — |
| node | Marconi_A2_Power_Consumption columns | not stated (values 0-507 => W) | — |

#### High-resolution AI data center training workloads on single and multiple GPU nodes (Scientific Data 2026) (`sdata26-ai-gpu-node-training-workloads`)

- **tier**: 2
- **status**: Confirmed
- **verification**: Read paper data availability, figshare API, zip central directory via 256 kB tail range, decompressed first ~53 kB of one B200 CSV, 2026-11-27
- **operator_facility**: H100 and B200 8-GPU nodes (host data center not identified in what I read) + RTX 3060 workstations
- **country**: not stated (seen)
- **facility_type**: other
- **cooling_architecture**: not included (paper: ambient and cooling configuration not included)
- **access_mode**: download
- **urls**: https://www.nature.com/articles/s41597-026-07496-6; https://api.figshare.com/v2/articles/31654879; https://ndownloader.figshare.com/files/62953543
- **doi**: 10.6084/m9.figshare.31654879 (paper 10.1038/s41597-026-07496-6)
- **access_friction**: none; one 210 MB zip, Range supported (206)
- **license_terms**: CC BY 4.0
- **format**: zip of CSV per training session
- **total_size**: 210 MB zip (151 entries; ~18-20 MB per node CSV)
- **time_span**: sessions of minutes-hours, 2025 (e.g. 2025-09-17)
- **sampling_interval**: sub-second (~0.1 s, irregular)
- **processing**: raw
- **equipment_classes**: GPU server node (8x B200 / 8x H100), 32 sessions; consumer GPU PC (RTX 3060), 40 sessions
- **finest_granularity**: node
- **topology**: none
- **events_alarms_faults**: session labels (model, batch size, parallelism)
- **linked_workload_weather**: workload labelled per file
- **quality_problems**: GPU-reported power only (no wall/PDU meter seen); CPU power blank in sample
- **sample**: /home/user/samples/ai-gpu-node-workloads/B200_imagegen_head.csv (2,049 rows, ~60 cols, 2025-09-17 14:18:31 onward, ~0.1 s)
- **smallest_useful_subset**: Range-extract a few node CSVs (offsets from central directory) ~20 MB each; no 2-week span exists
- **synthetic_model_value**: Sub-second AI training GPU power transients for 8-GPU nodes, useful to shape outlet-level load fluctuation for AI racks (with PSU efficiency assumptions).
- **channel**: literature-testbeds

| Class | Native name | Unit | Notes |
|---|---|---|---|
| node | gpuN_power_W, gpuN_Power_TDP, gpuN_temp_C, gpuN_utilization_percent, gpuN_mem_used_MB | W, %, C, %, MB | N=0..7 |
| node | cpu_utilization_percent, cpu_freq_MHz, cpu_power_W, cpu_temp_C | %, MHz, W, C | cpu_power_W empty on B200 sample |

#### OpenDC-M3SA reproducibility capsule (TU Delft/VU AtLarge): 'fp-reality' measured cluster power + SURF/Marconi/Solvinity traces (`opendc-m3sa-capsule-fp-reality`)

- **tier**: 2
- **status**: Confirmed
- **verification**: Listed zip central directory via 512 kB range, extracted fp-reality/host.parquet and read schema, 2026-11-27
- **operator_facility**: AtLarge Research (VU Amsterdam / TU Delft); reality trace from a cluster with host ids r10n1..r27n31 (SURFsara-style naming; inputs/surfsara)
- **country**: Netherlands
- **facility_type**: research testbed
- **cooling_architecture**: not stated
- **access_mode**: download
- **urls**: https://zenodo.org/api/records?q=opendc&size=25&sort=mostrecent; https://zenodo.org/api/records/19072789; https://zenodo.org/api/records/19072789/files/opendc-m3sa-reproducibility-capsule.zip/content; https://zenodo.org/api/records/1343622
- **doi**: 10.5281/zenodo.19072789
- **access_friction**: none; zip supports Range so members can be extracted individually
- **license_terms**: CC BY 4.0
- **format**: Parquet (OpenDC trace format: tasks/fragments, host output) inside zip
- **total_size**: 153 MB zip; fp-reality/host.parquet 1.26 MB
- **time_span**: 168 h (7 days) in fp-reality; calendar date not given (timestamp is ms offset)
- **sampling_interval**: 30 s
- **processing**: aggregated (all hosts summed into one 'host' string)
- **equipment_classes**: cluster aggregate (1,857 node ids concatenated), 1 series
- **finest_granularity**: facility
- **topology**: host ids rXXnYY imply rack/node naming
- **events_alarms_faults**: failure scenarios json (marconi/solvinity)
- **linked_workload_weather**: carbon_2022.parquet (grid carbon intensity) + workload traces
- **quality_problems**: Origin of 'reality' power not documented in metadata (README not read); aggregated
- **sample**: /home/user/samples/opendc-m3sa/fp-reality_host.parquet (20,159 rows x 4: host, power_draw, energy_usage, timestamp; 30 s; 7 days)
- **smallest_useful_subset**: Range-extract experiments/experiment1/footprinter/raw-output/fp-reality/seed=0/host.parquet (329 kB compressed at zip offset 50082602) plus inputs/surfsara/*.parquet (1.6 MB)
- **synthetic_model_value**: A week of real 30-s aggregate cluster power aligned with the job trace that produced it; useful to validate workload-to-power aggregation, but it is aggregated above rack level. SURF channel likely has the raw source.
- **channel**: literature-testbeds

| Class | Native name | Unit | Notes |
|---|---|---|---|
| cluster | power_draw | W (14.5k-28.3k) | measured 'reality' used to validate simulation |
| cluster | energy_usage | J (not stated) | — |
| workload | tasks.parquet / fragments.parquet (surfsara, marconi-22, solvinity-13) | — | CPU usage fragments |

#### Operational data from the Luleå demosite in WEDISTRICT (fuel-cell powered immersion micro data center) (`rise-lulea-wedistrict`)

- **tier**: 2
- **status**: Confirmed
- **verification**: 2026-11-27: downloaded ServerData_v2, MeterData_v2, ThermalData_v2 xlsx and read all sheets.
- **operator_facility**: RISE Research Institutes of Sweden, ICE datacenter site, Luleå
- **country**: Sweden
- **facility_type**: research testbed
- **cooling_architecture**: Immersion liquid cooling tank with dry cooler; heat recovery to district heating substation; SOFC on-site power
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/14163174
- **doi**: 10.5281/zenodo.14163174
- **access_friction**: —
- **license_terms**: CC-BY-4.0
- **format**: xlsx (multiple sheets)
- **total_size**: 20.4 MB (6 files)
- **time_span**: 2023-01-11 .. 2023-06-16 (observed)
- **sampling_interval**: 1 h (observed)
- **processing**: aggregated (hourly), derived kWh columns
- **equipment_classes**: server, ~10 sheets (c01srv01, c14srv03, ...); energy meter, 5 (DC FULL, DC IT, FC in, FC out, FC in&out); dry cooler loop, 1; immersion tank, 1 (Coolant sheet)
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: notes (e.g. TIM change)
- **linked_workload_weather**: WeatherData_v2.xlsx (not opened); Workload column in Coolant sheet
- **quality_problems**: hourly only; spreadsheet with free-form columns, notes and blank columns
- **sample**: /home/user/samples/rise-lulea-wedistrict/*.xlsx (3 files, 7.2 MB)
- **smallest_useful_subset**: MeterData_v2.xlsx (1.5 MB) + ThermalData_v2.xlsx (1.7 MB): 5 months hourly
- **synthetic_model_value**: Liquid-cooled micro-DC energy/thermal balance with heat reuse; hourly.
- **channel**: europe-hpc
- **also_found_by**: repositories

| Class | Native name | Unit | Notes |
|---|---|---|---|
| server | Power (W), CPU 1 Power (W), CPU 2 Power (W), CPU 1 Temp (degC), CPU 2 Temp (degC) | W, °C | — |
| immersion tank | Tank temp, Setpoint (degC), C1 - T temp, C2 - T temp | °C | sheet Coolant |
| meter | Meter 1 (DC FULL) Value (Wh), Consumption (kWh) | Wh, kWh | — |
| meter | Meter 2 (DC IT) Value (Wh) | Wh | — |
| dry cooler | Value (Avg LPM) [Flow meter], Value (m3/h) [Pump], Value Inlet T degC, Value Outlet T degC, Thermal (kWh) | L/min, m3/h, °C, kWh | sheet DryCooler Flow&Temp |
| heat recovery | HeatToDHSubstation: Value lpm, Value Return degC, Value Supply degC, Value (kWh) [measured] | — | — |
| facility | PUE (Analysis sheet) | _ | 1.16 over period |

#### RISE ICE Lulea server wind-tunnel: air vs two-phase direct-to-chip (ZutaCore) hybrid cooling of 9 OCP servers (HEATWISE) (`rise-heatwise-ocp-windtunnel`)

- **tier**: 2
- **status**: Confirmed
- **verification**: Zenodo record, downloaded zip, read CASES.csv and DATA_DICTIONARY.csv, parsed both main CSVs, 2026-11-27
- **operator_facility**: RISE Research Institutes of Sweden, ICE data center lab, Lulea (server wind tunnel)
- **country**: Sweden
- **facility_type**: lab
- **cooling_architecture**: wind-tunnel air cooling with liquid-to-air cooler; retrofitted two-phase direct-to-chip (ZutaCore HyperCool) with heat rejection unit
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/23237929; https://zenodo.org/api/records/23237930/files/HEATWISE_OCP_zenodo_package.zip/content
- **doi**: 10.5281/zenodo.23237929 (paper 10.1016/j.csite.2026.107650)
- **access_friction**: none
- **license_terms**: CC BY 4.0
- **format**: CSV + DATA_DICTIONARY.csv + CASES.csv + README.md
- **total_size**: 1.4 MB zip (5.5 MB unzipped)
- **time_span**: 2024-09-20 to 2024-09-23 (hybrid), 2024-10-31 to 2024-11-05 (air)
- **sampling_interval**: 5 min
- **processing**: aggregated (5-min), cleaned by included script
- **equipment_classes**: server (OCP, 2x Xeon E5-2678 v3), 9; wind tunnel / cooler, 1; two-phase DTC + heat rejection unit, 1
- **finest_granularity**: node
- **topology**: 9 servers in one tunnel; probe-to-server mapping not documented
- **events_alarms_faults**: 8 test cases (inlet 25-45 C, dP 2-10 kPa) with IT load stepped 100% -> idle
- **linked_workload_weather**: stress-ng utilisation
- **quality_problems**: Time zone not stated; server 1 utilisation missing in hybrid file
- **sample**: /home/user/samples/rise-heatwise-ocp/x/zenodo_package/ (ocp_air_cooling_5min.csv 1333x219, 2024-10-31 10:00 to 2024-11-05 01:00; ocp_hybrid_cooling_5min.csv 739x227)
- **smallest_useful_subset**: whole package (1.4 MB); no 2-week span
- **synthetic_model_value**: Well-documented controlled inlet-temperature/pressure sweeps for server power, fan and CPU temperature response, useful to parameterize IT-side thermal and power response (incl. liquid-cooled variant).
- **channel**: literature-testbeds
- **also_found_by**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| servers | total_server_power_W (source: 'Total power (energy meter)') | W | metered aggregate of 9 servers |
| server | cpu_power_W__srvN_cpuM, cpu_temp_C__srvN_cpuM, DIMM/PCH temps, cpu_utilisation_pct__srvN | W, degC, % | IPMI |
| air side | server_inlet_air_temp_tunnel_C, inlet_temp_setpoint_C, tunnel_temp_after_cooler_C, onewire_temp_after_servers__probe1..8 | degC | also airflow, differential pressure, humidity |
| two-phase loop | refrigerant and heat-rejection-unit columns (ocp_hybrid_cooling_5min.csv) | see dictionary | 227 columns total |

#### SURF Machine Metric Dataset [2019-12-29, 2020-08-07] (Lisa, Prometheus, 327 metrics) (`surf-lisa-machine-metrics-2020`)

- **tier**: 2
- **status**: Confirmed
- **verification**: 2026-11-27: streamed first 16 MB of the tar.gz, listed members, read one daily Parquet (4079 rows x 128 cols, 15 s, 2019-12-30).
- **operator_facility**: SURF (SURFsara), Lisa cluster, Amsterdam
- **country**: Netherlands
- **facility_type**: HPC
- **cooling_architecture**: not stated
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/4459519; https://raw.githubusercontent.com/sara-nl/SURFace/master/README.md; https://raw.githubusercontent.com/sara-nl/SURFace/master/power_consumption_analysis.ipynb; https://raw.githubusercontent.com/sara-nl/SURFace/master/rack_temp_noenc.py
- **doi**: 10.5281/zenodo.4459519
- **access_friction**: single 42.6 GB tar.gz (no random access; stream from start - members are ordered by metric, so later metrics require reading far into the gzip)
- **license_terms**: CC-BY-4.0
- **format**: tar.gz of Parquet: processed-surf-dataset/<metric>/<start>_<end>.parquet (one per day); index = unix seconds, columns = MultiIndex (node 'r30n1', device e.g. '0:GeForce GTX 1080 Ti')
- **total_size**: 42,612,300,037 B
- **time_span**: 2019-12-29 .. 2020-08-07
- **sampling_interval**: 15 s (observed in GPU temp file)
- **processing**: raw; invalid values set to NaN
- **equipment_classes**: compute node, ~340 nodes, rack-prefixed names rNNnM
- **finest_granularity**: node
- **topology**: node names encode rack (r30n1 = rack 30 node 1); names changed vs. 3878143
- **events_alarms_faults**: none
- **linked_workload_weather**: job data in companion SURF archive
- **quality_problems**: huge single gzip; one-day files have gaps (e.g. missing 1578610800 day)
- **sample**: /home/user/samples/surf-lisa-2020/nvidia_gpu_temperature_celsius_1577660400_1577746785.parquet
- **smallest_useful_subset**: Not separable without streaming: first metric directory (nvidia_gpu_temperature_celsius, ~0.2-0.4 MB/day) is at the start of the stream; `curl -s <url> \| tar -xz --wildcards 'processed-surf-dataset/nvidia_gpu_temperature_celsius/*'` and stop after the directory ends (~30-60 MB transfer for 2+ months). surfsara_power_usage location in stream unknown.
- **synthetic_model_value**: Rack-named node power, ambient (inlet) temperature and GPU telemetry at 15 s for 7 months - good for rack roll-up of IT load and inlet temps.
- **channel**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| GPU | nvidia_gpu_temperature_celsius | °C | observed |
| node | surfsara_power_usage | not stated (W) | referenced in SURFace notebook |
| node | surfsara_ambient_temp | not stated (°C) | referenced in rack_temp_noenc.py |
| node | node_exporter metrics (327 total) | various | per description |

#### Summit per-cabinet power + MTW cooling loop data, 2020-01-19/20 (shipped with ExaDigiT POWER9CSM) (`exadigit-power9csm-summit-20200120`)

- **tier**: 2
- **status**: Confirmed
- **verification**: Listed repo data tree via GitLab API, downloaded cabinet0 (Anon) and cab_100 (raw) CSVs, GDS[WATER] xlsx, Summit_Thermo_Data head, read anon_data.py, 2026-11-27
- **operator_facility**: ORNL OLCF Summit (IBM POWER9/V100, 257 cabinets)
- **country**: US
- **facility_type**: HPC
- **cooling_architecture**: medium-temperature water (MTW) direct liquid cooling + rear-door/air; CEP MTW loop
- **access_mode**: download
- **urls**: https://code.ornl.gov/api/v4/projects/18493/repository/files/README.md/raw?ref=main; https://code.ornl.gov/api/v4/projects/18493/repository/tree?path=data&recursive=true; https://code.ornl.gov/api/v4/projects/18493/repository/files/data%2Fsummit%2Fcabinet_data_20200120%2Fcab_100_timeseries.csv/raw?ref=main; https://code.ornl.gov/api/v4/projects/18493/repository/files/data%2Fsummit%2FSummit_Thermo_Data_2020-1-20.csv/raw?ref=main; https://code.ornl.gov/api/v4/projects/18493/repository/files/data%2Fsummit%2Fanon_data.py/raw?ref=main
- **doi**: —
- **access_friction**: none
- **license_terms**: repo dual Apache-2.0/MIT; no separate data license
- **format**: CSV (per cabinet: time,total_cab_power) + Yokogawa SMARTDAC+ GM10 xlsx exports (GDS[AIR], GDS[WATER]) + Summit_Thermo_Data csv/xlsx
- **total_size**: cabinet_data_20200120: 257 CSVs x ~30 KB (~7.7 MB) + overall_power_trend png; raw xlsx 4 x ~167 KB; Anon_Data 257 CSVs (~24 KB each)
- **time_span**: 2020-01-19 15:08:30 to 2020-01-20 15:08:00 (24 h)
- **sampling_interval**: cabinet power 60 s (1439-1440 rows); GDS logger 30 s sampling, exported as 1-min MIN/MAX
- **processing**: raw (cabinet_data_20200120, raw/*.xlsx) \| anonymized/synthetic (Anon_Data = random-walk perturbation via anon_data.py)
- **equipment_classes**: compute cabinet (rack), 257; MTW cooling loop / CEP, 1
- **finest_granularity**: rack
- **topology**: cabinet index only (no floor map in data)
- **events_alarms_faults**: none
- **linked_workload_weather**: Air Temp column; no jobs (example_timeseries_scaled_w_jobs.csv is scaled example)
- **quality_problems**: single day; Anon_Data folder is synthetic random-walk (do not treat as real); cabinet ids anonymized; units for cabinet power not labeled
- **sample**: /home/user/samples/exadigit-power9csm-summit/ (cab_100_timeseries.csv 1440 rows 60 s; cabinet0.csv anon; GDS_WATER_200119.xlsx 1440 1-min rows, 7 channels)
- **smallest_useful_subset**: Only 24 h exists. Whole set: data/summit/cabinet_data_20200120/*.csv + data/summit/raw/*.xlsx (~8.5 MB) via GitLab API or git clone https://code.ornl.gov/exadigit/POWER9CSM.git
- **synthetic_model_value**: Real per-rack (257 cabinets) 1-min power for one day paired with the liquid-cooling loop response — good for rack-level load diversity and loop thermal lag.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| rack/cabinet power | total_cab_power | W (inferred; cab_100 mean 13730, max 43906) | cab_<n>_timeseries.csv, time in s |
| MTW loop (GDS[WATER]) | CHC182 'MTW System Temp Setpoint' (MTW Temp SP, DegF); CHC176 'MTW Avg Supply Temperature' (TE-50,51,52, DegF); CHC075 'MT Return Temperature' (TE-60, Deg.F); CHC086 'MT Loop Flowrate' (FE-50, GPM); CHC141 'CEP MTW Tons' (Tons); CHC180 'CEP MTW Cooling KW' (kW); CHC246 'MTW Supply Pressure' (PT-61, PSIG) | as listed | each with MIN/MAX per minute |
| summary | Time (sec), Air Temp (F), Water Supply Temp (F), Water Return Temp (F), Water Flowrate (gpm) | F, gpm | Summit_Thermo_Data_2020-1-20.csv |

#### Wikimedia Foundation per-server IPMI power, inlet/exhaust temperature and fan metrics (public Grafana/Thanos) (`wikimedia-thanos-ipmi`)

- **tier**: 2
- **status**: Confirmed
- **verification**: 2026-11-27: read dashboard JSON (IPMI Sensor State, Power Consumption in Cache Text/Upload, cdanis thermal health); ran count/topk instant queries for metric labels and sensor names; checked retention at 2025-10-20.
- **operator_facility**: Wikimedia Foundation; eqiad, codfw, esams, ulsfo, eqsin, drmrs, magru
- **country**: US, NL, SG, FR, BR
- **facility_type**: colo
- **cooling_architecture**: not stated
- **access_mode**: API
- **urls**: https://grafana.wikimedia.org/d/ZA1I-IB4z/ipmi-sensor-state; https://grafana.wikimedia.org/api/dashboards/uid/ZA1I-IB4z; https://grafana.wikimedia.org/api/dashboards/uid/rb853X_4z; https://grafana.wikimedia.org/api/dashboards/uid/000000597; https://grafana.wikimedia.org/api/datasources/proxy/uid/000000026/api/v1/query
- **doi**: —
- **access_friction**: None (anonymous Grafana datasource proxy to Thanos, read-only).
- **license_terms**: not stated
- **format**: Prometheus HTTP API JSON
- **total_size**: 2,116 hosts with ipmi_dcmi_power_consumption_watts; 12,639 ipmi_temperature_celsius series (1,744 'Inlet Temp', 1,697 'Exhaust Temp')
- **time_span**: rolling ~13 months (2,115 hosts present at 2025-10-20)
- **sampling_interval**: not stated; arbitrary query step
- **processing**: raw
- **equipment_classes**: servers (Dell/Supermicro BMC via ipmi_exporter), 2116
- **finest_granularity**: node
- **topology**: site and cluster labels only; no rack label on host series; rack mapping lives in private Netbox
- **events_alarms_faults**: ipmi_sensor_state
- **linked_workload_weather**: node_exporter CPU/network workload in same Thanos
- **quality_problems**: No host->rack/PDU mapping publicly available, so roll-up to the PDU series requires inference
- **sample**: —
- **smallest_useful_subset**: query_range ipmi_dcmi_power_consumption_watts{site="eqiad",cluster="cache_text"} and ipmi_temperature_celsius{site="eqiad",cluster="cache_text",name=~"Inlet Temp\|Exhaust Temp"} over 14 d, step 300 (a few MB)
- **synthetic_model_value**: Real server-level power and inlet/exhaust air temps at the same sites as the PDU series; useful for IT-load-to-PDU and thermal coupling, though rack attribution must be inferred.
- **channel**: operators-vendors

| Class | Native name | Unit | Notes |
|---|---|---|---|
| server power | ipmi_dcmi_power_consumption_watts | W | labels cluster, instance (host:9290), site |
| server inlet/exhaust/CPU temps | ipmi_temperature_celsius{name='Inlet Temp'\|'Exhaust Temp'\|'Temp'\|...} | deg C | Inlet Temp ~ rack inlet air proxy |
| fan speed | ipmi_fan_speed_rpm | rpm | — |
| sensor state | ipmi_sensor_state | 0/1/2 | alarm-like |
| CPU package temp | node_hwmon_temp_celsius | deg C | node_exporter |

#### ALCF Public Data: Mira RAS_EVENT (incl. Coolant_Monitor, Fan, Temp_Sensor, power supply categories) (`alcf-mira-ras-events`)

- **tier**: 2
- **status**: Probable
- **verification**: Read RAS_EVENT data dictionary and Mira file list 2026-11-27; not downloaded (form)
- **operator_facility**: Argonne ALCF, Mira (IBM Blue Gene/Q, 48 racks)
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: BG/Q water-cooled racks (coolant monitors)
- **access_mode**: download
- **urls**: https://reports.alcf.anl.gov/data/mira.html; https://reports.alcf.anl.gov/data/datadictionary/datadictionary_ras_event.html
- **doi**: —
- **access_friction**: same contact-info form (name, email) before download
- **license_terms**: ALCF citation statement required
- **format**: CSV (gzip)
- **total_size**: not inspected
- **time_span**: 2013-04-09 to 2020-12-31
- **sampling_interval**: event-based
- **processing**: raw event log
- **equipment_classes**: rack/midplane components, 48 racks
- **finest_granularity**: rack
- **topology**: LOCATION gives rack-midplane-board
- **events_alarms_faults**: RAS events FATAL/WARN/INFO with rack location
- **linked_workload_weather**: JOBID; Mira DIM_JOB_COMPOSITE and TASK_HISTORY job data
- **quality_problems**: events only, no continuous series
- **sample**: —
- **smallest_useful_subset**: one year file of RAS_EVENT filtered to CATEGORY in (Coolant_Monitor, AC_TO_DC_PWR, Fan, Temp_Sensor)
- **synthetic_model_value**: Real multi-year rack-located alarm/event log incl. coolant and power-supply faults for alarm-sequence synthesis.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| event | RECID, MSG_ID, CATEGORY, COMPONENT, SEVERITY, EVENT_TIME, JOBID, BLOCK, LOCATION, SERIALNUMBER, CPU, COUNT, ... | — | CATEGORY values include Coolant_Monitor, AC_TO_DC_PWR (bulk power supply), DC_TO_DC_PWR, Fan, Fan_Assembly, Temp_Sensor; LOCATION like R28-M1-S |

#### ALCF Public Data: POLARIS_GPU_NODE (`alcf-polaris-gpu-node`)

- **tier**: 2
- **status**: Probable
- **verification**: Opened catalog, Polaris page, data dictionary and file page 2026-11-27; download gated by contact-info form so no sample
- **operator_facility**: Argonne ALCF, Polaris (HPE Apollo 6500, 560 nodes x 4 A100)
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: not stated (air-cooled Apollo nodes per general knowledge; unverified)
- **access_mode**: download
- **urls**: https://reports.alcf.anl.gov/data/; https://reports.alcf.anl.gov/data/polaris.html; https://reports.alcf.anl.gov/data/datadictionary/datadictionary_gpu_node.html; https://reports.alcf.anl.gov/data/ANL-ALCF-GPU-NODE-POLARIS_20230920_20231231.html; https://reports.alcf.anl.gov/data/data/login.html
- **doi**: —
- **access_friction**: Download button goes to reports.alcf.anl.gov/data/data/<file>.csv.gz which 302-redirects to login.html: a form asking First Name, Last Name, Email (required) and Comments before download. Not filled.
- **license_terms**: Must cite: 'This data was generated from resources of the Argonne Leadership Computing Facility, which is a DOE Office of Science User Facility supported under Contract DE-AC02-06CH11357.' No other terms stated.
- **format**: CSV (gzip)
- **total_size**: 2023 file 24.4 GB uncompressed / 4.6 GB compressed; 2024 93.4 GB; 2025 78.7 GB; 2026 58.8 GB (uncompressed)
- **time_span**: 2023-09-20 to 2026-11-16
- **sampling_interval**: not stated (sample timestamps sub-second precision)
- **processing**: raw
- **equipment_classes**: GPU node, unknown (~560)
- **finest_granularity**: node
- **topology**: xname host encodes cabinet/chassis/slot -> rack roll-up
- **events_alarms_faults**: DIM_MACHINE_STATUS outages dataset (separate)
- **linked_workload_weather**: DIM_JOB_COMPOSITE job dataset for Polaris (separate)
- **quality_problems**: GPU power only (no node AC power)
- **sample**: —
- **smallest_useful_subset**: ANL-ALCF-GPU-NODE-POLARIS_20230920_20231231.csv.gz (4.6 GB compressed) after form; contains >2 weeks for all nodes
- **synthetic_model_value**: Multi-year per-GPU power/temperature for a whole system with cabinet-coded hostnames; good for GPU-rack load profiles.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| host | HOST | — | e.g. x3207c0s31b0n0 (HPE xname: cabinet x3207, chassis, slot, board, node) |
| timestamp | TIMESTAMP | — | — |
| GPU power | GPU_POWER_USAGE_0..3, GPU_POWER_USAGE_AVG | Watts | — |
| GPU temp | GPU_TEMPERATURE_0..3, GPU_TEMPERATURE_AVG | degrees Celsius | — |
| GPU util | GPU_UTILIZATION_0..3/_AVG, GPU_MEM_UTILIZATION_0..3/_AVG | % | — |
| GPU memory | GPU_MEMORY_ALLOCATION_KB_0..3/_AVG | KB | — |

#### Beneath the SURFace: Lisa trace archive (encrypted Parquet) (`surf-lisa-surface-2020`)

- **tier**: 2
- **status**: Probable
- **verification**: 2026-11-27: opened Zenodo API record; superseded in practice by 4459519 (327 metrics).
- **operator_facility**: SURF, Lisa (and Cartesius description)
- **country**: Netherlands
- **facility_type**: HPC
- **cooling_architecture**: —
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/3878143
- **doi**: 10.5281/zenodo.3878143
- **access_friction**: single 22 GB tar 'encryptedParq.tar' (identifiers encrypted per name)
- **license_terms**: CC-BY-4.0
- **format**: tar of Parquet
- **total_size**: 22,225,080,320 B
- **time_span**: ~7.5 months 2020 (per description)
- **sampling_interval**: 15 s (per description)
- **processing**: anonymized (encrypted identifiers)
- **equipment_classes**: compute node, Lisa nodes
- **finest_granularity**: node
- **topology**: 'information about datacenter topology and organization' per description
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: not determined
- **synthetic_model_value**: Earlier version of 4459519; use 4459519 instead.
- **channel**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| GPU | NVML power, temperature, fan speed | — | per description |
| node | IPMI power and temperature | — | per description |
| job | Slurm logs | — | — |

#### Blue Waters System Monitoring Data Set: Cray system sampler (LDMS) node metrics, MSR, syslogs, Torque (`ncsa-bluewaters-ldms-node`)

- **tier**: 2
- **status**: Probable
- **verification**: Read field definitions on data-sets page 2026-11-27
- **operator_facility**: NCSA Blue Waters
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: as above
- **access_mode**: download
- **urls**: https://bluewaters.ncsa.illinois.edu/data-sets
- **doi**: —
- **access_friction**: Globus only (same collection)
- **license_terms**: not stated
- **format**: CSV with HEADER.<date range> files
- **total_size**: not stated
- **time_span**: not stated
- **sampling_interval**: not stated
- **processing**: raw counters, anonymized
- **equipment_classes**: compute/service node, ~27,000
- **finest_granularity**: node
- **topology**: CompId node id (maps to cabinet via Cray naming)
- **events_alarms_faults**: syslogs, GPU DBE counters
- **linked_workload_weather**: Torque logs
- **quality_problems**: header changes over time
- **sample**: —
- **smallest_useful_subset**: one day of sampler CSVs via Globus
- **synthetic_model_value**: Node-level counters and GPU power to pair with cabinet SEDC power.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| GPU power | Tesla_K20X.gpu_power_usage | milliwatts | XK nodes |
| GPU power limit | Tesla_K20X.gpu_power_limit | milliwatts | — |
| GPU temp | Tesla_K20X.gpu_temp | Celsius | — |
| GPU state | Tesla_K20X.gpu_pstate | — | — |
| node load/mem/net | loadavg_*, current_freemem, RDMA_*, SMSG_*, ipogif0_* | — | — |
| ids | #Time, Time_usec, CompId | epoch GMT | — |

#### Chameleon Cloud power monitoring (IPMI/DCMI node power and temperature, RAPL tools) (`chameleon-power-monitoring`)

- **tier**: 2
- **status**: Probable
- **verification**: Read power monitoring docs page; scanned 500 Trovi artifacts for power/energy: only tooling (MINCER, Zeus), no shared PDU/infrastructure power data, 2026-11-27
- **operator_facility**: Chameleon Cloud (UChicago / TACC / NCAR and other sites)
- **country**: USA
- **facility_type**: research testbed
- **cooling_architecture**: not stated
- **access_mode**: API
- **urls**: https://chameleoncloud.readthedocs.io/en/latest/technical/power_monitoring/index.html; https://trovi.chameleoncloud.org/artifacts/?limit=500
- **doi**: —
- **access_friction**: Requires a Chameleon project/allocation (PI eligibility, federated login); data is collected on the user's own reserved bare-metal nodes; no public infrastructure-wide export found
- **license_terms**: not stated
- **format**: ipmitool dcmi power reading output / Prometheus-Grafana
- **total_size**: n/a
- **time_span**: n/a
- **sampling_interval**: user-defined
- **processing**: raw
- **equipment_classes**: server node (BMC), per reservation
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: Docs note software-based estimation models may include overhead
- **sample**: —
- **smallest_useful_subset**: Not public; would require own allocation and measurement campaign
- **synthetic_model_value**: Low for this catalog: no shared facility telemetry; only usable as a self-measurement platform.
- **channel**: literature-testbeds

| Class | Native name | Unit | Notes |
|---|---|---|---|
| node | ipmitool dcmi power reading | W | docs say 'Automatic power and temperature data collection via IPMI/DCMI' |

#### Dataset of Generative AI Workload Power Profiles (Kestrel) (`nlr-genai-workload-power-profiles`)

- **tier**: 2
- **status**: Probable
- **verification**: Opened OpenEI submission 8651 JSON-LD 2026-11-27; cites arXiv:2604.07345
- **operator_facility**: NLR ESIF, Kestrel GPU nodes
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Warm-water liquid cooling
- **access_mode**: download
- **urls**: https://data.openei.org/submissions/8651
- **doi**: —
- **access_friction**: File on data.nlr.gov/system/files/312/1775845072-dataset.zip (503)
- **license_terms**: CC BY 4.0
- **format**: zip
- **total_size**: not stated
- **time_span**: not stated
- **sampling_interval**: 5/10 Hz (0.2/0.1 s)
- **processing**: raw/instantaneous plus aggregated; also modelled whole-facility profiles (synthetic)
- **equipment_classes**: GPU node, unknown
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: workload metadata (training/inference, LLM/image)
- **quality_problems**: facility-level profiles are model-generated (tier 4 part)
- **sample**: —
- **smallest_useful_subset**: whole zip
- **synthetic_model_value**: Sub-second AI training/inference power transients for synthesizing rack-level GPU load swings.
- **channel**: us-labs

#### Examon data from Marconi HPC system (snapshot, Jan & May 2020) (`cineca-marconi-examon-snapshot`)

- **tier**: 2
- **status**: Probable
- **verification**: 2026-11-27: opened Zenodo API record; archive not downloaded (budget).
- **operator_facility**: CINECA / UniBo, Marconi
- **country**: Italy
- **facility_type**: HPC
- **cooling_architecture**: —
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/4537850; https://zenodo.org/api/records/4275738
- **doi**: 10.5281/zenodo.4537850
- **access_friction**: —
- **license_terms**: CC-BY-4.0 (4275738 metadata-only record has no license/files)
- **format**: 7z of CSVs
- **total_size**: 43,262,912 B
- **time_span**: January and May 2020 (per description)
- **sampling_interval**: 5-min avg/var (source 5-10 s) per description
- **processing**: aggregated
- **equipment_classes**: compute node, subset of Marconi nodes
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: Nagios failure label per row
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: whole 43 MB 7z
- **synthetic_model_value**: Small labelled node-level set with room temperature; minor value given M100.
- **channel**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| node | avg:<metric> / var:<metric> (core load, room temperature, fan speed, memory r/w) | not stated | per description |
| node | Label | — | Nagios failure label |
| node | Jobs | count | jobs finished in last 30 min |

#### Frontier Job-Centric Telemetry Dataset (`ornl-frontier-job-centric-telemetry`)

- **tier**: 2
- **status**: Probable
- **verification**: Opened OSTI record and Constellation landing page (size, count, format, Globus link) 2026-11-27; no schema seen
- **operator_facility**: ORNL OLCF, Frontier (HPE Cray EX)
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Direct warm-water liquid cooling
- **access_mode**: download
- **urls**: https://www.osti.gov/api/v1/records/3013979; https://doi.ccs.ornl.gov/dataset/2cfa2292-3f9d-549c-b2d2-c9aff1557218
- **doi**: 10.13139/OLCF/3013979
- **access_friction**: Globus only (path /gen101/world-shared/doi-data/OLCF/202609/10.13139_OLCF_3013979/); Globus login required; 1.18 M files
- **license_terms**: not stated on landing page
- **format**: Parquet
- **total_size**: ~470.41 GB, 1,182,147 files
- **time_span**: selected days in 2024-2025 (152,400 jobs)
- **sampling_interval**: not stated
- **processing**: sanitized/anonymized job metadata; per-job telemetry
- **equipment_classes**: compute node, unknown (Frontier ~9,408)
- **finest_granularity**: node
- **topology**: not inspected
- **events_alarms_faults**: job states (per abstract)
- **linked_workload_weather**: jobs linked to node telemetry
- **quality_problems**: selected days only; job-windowed (not continuous)
- **sample**: —
- **smallest_useful_subset**: unknown; job-windowed selected days, unlikely to give 2 continuous weeks
- **synthetic_model_value**: Job-to-node power/thermal linkage for an exascale liquid-cooled system; useful to model workload-driven rack load transients.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| node/processor power and temperature | not published on landing page | — | abstract: 'power utilization and temperature behavior of its allocated nodes and their processors'; some network performance series |

#### Generic and ML Workloads in an HPC Datacenter (SURF Lisa 2022) (`surf-lisa-generic-ml-2022`)

- **tier**: 2
- **status**: Probable
- **verification**: 2026-11-27: opened Zenodo record, listed prom zip central directory (Spark part files), downloaded and read node_hardware_info.parquet (343x19).
- **operator_facility**: SURF, Lisa (338 nodes)
- **country**: Netherlands
- **facility_type**: HPC
- **cooling_architecture**: —
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/13685426; https://zenodo.org/api/records/13685426/files/node_hardware_info.parquet/content
- **doi**: 10.5281/zenodo.13685426 (concept 11028933)
- **access_friction**: prom_table_cleaned.zip 10.2 GB (Spark-partitioned Parquet inside deflated zip; not range-readable per part)
- **license_terms**: CC-BY-4.0
- **format**: Parquet (zip)
- **total_size**: 17.16 GB total (slurm 19.7 MB, prom 10.2 GB, joined 6.9 GB, hw info 8.8 KB)
- **time_span**: Slurm 2021-12..2022-11; Prometheus 2022-06..2022-11 (per description)
- **sampling_interval**: 30 s (per description)
- **processing**: cleaned; timestamps Europe/Amsterdam local; v3 fixed 2 h lag (timestamp_seconds partially invalid)
- **equipment_classes**: compute node, 343 rows in node_hardware_info (r10n1...)
- **finest_granularity**: node
- **topology**: node names encode rack (r10n1)
- **events_alarms_faults**: —
- **linked_workload_weather**: Slurm jobs joined
- **quality_problems**: timestamp_seconds partially invalid (per description)
- **sample**: /home/user/samples/surf-lisa-2022/node_hardware_info.parquet
- **smallest_useful_subset**: slurm_table_cleaned.zip 19.7 MB (jobs only); power requires prom zip 10.2 GB
- **synthetic_model_value**: Recent rack-named node power/temperature + jobs at 30 s for 5 months.
- **channel**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| node | Prometheus attributes (>90) incl. CPU/GPU power and temperatures | not stated | per description |
| node | node_hardware_info: cpu_tdp_per_socket, gpu_tdp_per_card, cpu_t_case_max, gpu_temp_max ... | W, °C | observed |

#### Interval Control Dataset (CH3_interval_control_dataset) (`ieee-ch3-interval-control`)

- **tier**: 2
- **status**: Probable
- **verification**: Opened DataPort page and DataCite description; files paywalled, 2026-11-27
- **operator_facility**: data-center water-side mechanical cooling plant (site not named)
- **country**: not stated
- **facility_type**: enterprise
- **cooling_architecture**: chiller plant with CHW/CW pumps and cooling towers
- **access_mode**: download
- **urls**: https://ieee-dataport.org/documents/ch3intervalcontroldataset-0; https://api.datacite.org/dois/10.21227/3dtf-rt63
- **doi**: 10.21227/3dtf-rt63
- **access_friction**: Subscription Required (IEEE DataPort)
- **license_terms**: CC-BY-4.0 (page)
- **format**: CSV
- **total_size**: 11.35 MB
- **time_span**: 2025
- **sampling_interval**: ~20 min (doc)
- **processing**: aggregated (cleaned; plant power partly reconstructed)
- **equipment_classes**: chiller, 1+ (CH3); pumps/cooling towers, unknown
- **finest_granularity**: facility
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: pump/tower power not metered (affinity-law reconstruction)
- **sample**: —
- **smallest_useful_subset**: whole CSV (11 MB) after subscription
- **synthetic_model_value**: Year of real chiller-plant operation; good for CHW chain upstream of CRAHs.
- **channel**: repositories

| Class | Native name | Unit | Notes |
|---|---|---|---|
| chiller | part-load ratio, measured chiller power, COP | — | — |
| CHW/CW | chilled- and condenser-water temperatures and flows | — | — |
| VFD | pump and cooling-tower VFD frequencies | Hz | — |
| weather | wet-bulb temperature | — | — |

#### Long Term Per-Component Power and Thermal Measurements of the OLCF Summit System (`ornl-summit-power-thermal`)

- **tier**: 2
- **status**: Probable
- **verification**: Opened OSTI API record, Constellation landing page (size, file count, Globus link) and GitHub README with full variable dictionary, 2026-11-27. Files not downloaded (Globus login required).
- **operator_facility**: ORNL OLCF, Summit (IBM AC922, 4,626 nodes, 256 racks)
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Medium-temperature direct liquid cooling (cold plates) + rear-door heat exchangers on a secondary loop
- **access_mode**: download
- **urls**: https://www.osti.gov/api/v1/records?doi=10.13139/OLCF/1861393; https://doi.ccs.ornl.gov/dataset/086578e9-8a9f-56b1-a657-0ed8b7393deb; https://raw.githubusercontent.com/at-aaims/summit_power_and_thermal_data/main/README.md; https://doi.ccs.ornl.gov/ui/doi/380
- **doi**: 10.13139/OLCF/1861393
- **access_friction**: Globus only (button 'Download Dataset on Globus' -> app.globus.org origin_id 57618e0a-2c99-45ff-9694-24141b92fa17 path /gen101/world-shared/doi-data/OLCF/202204/10.13139_OLCF_1861393/). Requires Globus login (institutional/Google/ORCID identity) and a Globus endpoint to receive; no direct HTTPS file links found on Constellation page or GitHub README ('TBD: describe how to download'). Globus transfer API returns AuthenticationFailed without credentials.
- **license_terms**: CC BY 4.0 (README)
- **format**: Parquet (snappy), per-day files; tarred samples
- **total_size**: ~643.3 GB, 294 files (Constellation); powtemp_10sec_mean 492 GB, powtemp_1min_mean 120 GB; samples 1.1-4.6 GB each
- **time_span**: 5 month-long segments: 2020-01, 2020-08, 2021-02, 2021-08, 2022-01
- **sampling_interval**: 10 s and 1 min means (derived from 1 Hz BMC telemetry)
- **processing**: aggregated (10 s/1 min means); rows from non-'Powered On' hosts removed
- **equipment_classes**: compute node BMC (power supplies), 4626; CPU, 9252; GPU, 27756
- **finest_granularity**: node
- **topology**: hostname encodes cabinet position: <column a-h><row 0-24>n<node_in_rack 1-18 bottom to top>, so node power rolls up to rack/row. No facility/cooling (MTW, cooling tower, RDHX) points in this dataset per README variable list.
- **events_alarms_faults**: none in this dataset (see separate Summit GPU DBE dataset)
- **linked_workload_weather**: none in this dataset
- **quality_problems**: selected low-loss periods only; NaN for missing; no facility points
- **sample**: —
- **smallest_useful_subset**: a_fullperiod_10sec_100hosts.tar (4.2 GB; 100 hosts across all 5 months, each month ~30 days incl. weekends) via Globus; or one month directory of powtemp_1min_mean (~24 GB) for full-system rack roll-up
- **synthetic_model_value**: Per-node AC input power for all 4,626 nodes with cabinet/row coordinates lets you synthesize realistic per-rack (and per-PDU, by summing supplies) load at 10 s; good for outlet-level load shapes and spatial correlation.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| node AC input power | ps0_input_power, ps1_input_power | W | per power supply, AC input |
| CPU power | p0_power, p1_power | W | DC |
| GPU power | p0_gpu0_power..p1_gpu2_power | W | 6 GPUs/node |
| GPU temp | gpu0_core_temp..gpu5_core_temp, gpu0_mem_temp..gpu5_mem_temp | Celsius | — |
| CPU core temp | p0_core[0-23 excl 13]_temp, p1_core..._temp; p0_temp_[mean,min,max] | Celsius | — |
| state | node_state / state | — | always 'Powered on' |

#### M100 dataset: time-aggregated data for anomaly detection (`cineca-m100-time-aggregated`)

- **tier**: 2
- **status**: Probable
- **verification**: 2026-11-27: opened Zenodo API record (file list, description); no file opened.
- **operator_facility**: CINECA / UniBo, Marconi100
- **country**: Italy
- **facility_type**: HPC
- **cooling_architecture**: as M100 (air CRAC + RDHx)
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/7541722
- **doi**: 10.5281/zenodo.7541722
- **access_friction**: 50 tar files, one per rack (0.27-0.59 GB each)
- **license_terms**: CC-BY-4.0
- **format**: Parquet, one file per node inside per-rack tars
- **total_size**: 24.8 GB (50 tars)
- **time_span**: per record: same period as M100 (2020-03..2022-09) (not inspected)
- **sampling_interval**: 15-min aggregates (avg, std, min, max) of IPMI metrics per record description
- **processing**: aggregated
- **equipment_classes**: compute node BMC, ~980
- **finest_granularity**: node
- **topology**: rack per tar file; rack X/Y from gitlab racks_spatial_distribution.md
- **events_alarms_faults**: Nagios anomaly labels per 15-min row (per description)
- **linked_workload_weather**: no (see M100 main)
- **quality_problems**: not inspected
- **sample**: —
- **smallest_useful_subset**: One rack tar, e.g. 0.tar 269,844,480 B (smallest besides other.tar 81,920 B)
- **synthetic_model_value**: Rack-grouped node power/inlet-temp aggregates with fault labels; useful for rack-level roll-ups and anomaly injection.
- **channel**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| node | IPMI metrics aggregated (avg/std/min/max), e.g. total_power, ambient | W, °C | per description; plus Nagios anomaly label column |

#### NLR HPC Eagle GPU Node Metrics (6 nodes, Ganglia + iLO) (`nlr-eagle-gpu-node-metrics`)

- **tier**: 2
- **status**: Probable
- **verification**: Opened OpenEI submission 8617 JSON-LD (metric dictionary, file list) 2026-11-27
- **operator_facility**: NLR ESIF, Eagle GPU nodes r103u17, r103u21, r104u29, r104u33, r105u09, r105u15
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Warm-water liquid cooled ESIF; nodes report inlet ambient temp
- **access_mode**: download
- **urls**: https://data.openei.org/submissions/8617
- **doi**: —
- **access_friction**: Files only on data.nrel.gov/system/files/301/ (unreachable); data.nlr.gov 503
- **license_terms**: CC BY 4.0
- **format**: zipped CSV (per node and combined) + README + sample JPG
- **total_size**: not stated
- **time_span**: not stated
- **sampling_interval**: not stated
- **processing**: raw
- **equipment_classes**: GPU compute node, 6
- **finest_granularity**: node
- **topology**: rack/unit names
- **events_alarms_faults**: gpu ECC double-bit error counts
- **linked_workload_weather**: —
- **quality_problems**: description notes time regions with missing data; files unretrievable now
- **sample**: —
- **smallest_useful_subset**: one per-node zip, e.g. esif.hpc.eagle.ganglia.gpu.sixnodes_r103u17.csv.zip + matching ilo-power zip
- **synthetic_model_value**: Includes per-node inlet ambient temperature alongside power, giving a real rack-inlet-temp vs load relationship.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| device | dv | — | rack/unit |
| metric name | mt | — | Ganglia only |
| value | vl | W for iLO | — |
| inlet temp | ipmi_inlet_ambient_temp | Celsius | rack-inlet proxy |
| CPU temp | ipmi_cpu1_temp, ipmi_cpu2_temp | Celsius | — |
| VR temp | ipmi_vr_p1_temp, ipmi_vr_p2_temp | Celsius | — |
| GPU | gpu0_power_usage_report, gpu0_temp, gpu0_fan (RPM), gpu0_mem_util, ... | Watts/Celsius/RPM/% | also cpu_*, mem_* metrics |

#### NLR HPC Eagle Node Power Data (iLO, 1 min, all nodes) (`nlr-eagle-node-power`)

- **tier**: 2
- **status**: Probable
- **verification**: Opened OpenEI submission 8615 JSON-LD with field list and 6 yearly file URLs, 2026-11-27; data.nlr.gov 503
- **operator_facility**: NLR (formerly NREL) ESIF, Eagle (HPE, ~2,000 nodes, 2019-2024)
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Warm-water direct liquid cooling (HPE SGI 8600) in ESIF
- **access_mode**: download
- **urls**: https://data.openei.org/submissions/8615
- **doi**: —
- **access_friction**: Files only on data.nrel.gov/system/files/288/ (unreachable); data.nlr.gov 503 maintenance; no OpenEI/OEDI copy found
- **license_terms**: CC BY 4.0
- **format**: Zipped Hive-partitioned Parquet, one zip per year 2019-2024 (MD5 sums published)
- **total_size**: not stated
- **time_span**: 2019-04 to 2024-08
- **sampling_interval**: 1 min instantaneous snapshots
- **processing**: raw (instantaneous)
- **equipment_classes**: compute node iLO, ~2000
- **finest_granularity**: node
- **topology**: rack and U position in device name -> direct rack roll-up
- **events_alarms_faults**: none
- **linked_workload_weather**: join to Eagle jobs datasets (8642 uses this iLO data for node_energy_total_watt_hours)
- **quality_problems**: files currently unretrievable
- **sample**: —
- **smallest_useful_subset**: one year zip, then 14-28 day partitions from Hive (e.g. year=2022/month=7); size unknown
- **synthetic_model_value**: Five years of 1-min per-node power with rack/U names: the closest public proxy to per-outlet rack PDU load profiles (one node ~ one outlet pair).
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| timestamp | ts | — | — |
| device | dv | — | rack+unit, e.g. r103u17 == rack 103 unit 17 |
| node power | vl | W | instantaneous at sampling time |
| partition | day, month, year | — | hive partitions |

#### NLR HPC Facility Power Usage Effectiveness (PUE) Data (ESIF data center) (`nlr-esif-pue`)

- **tier**: 2
- **status**: Probable
- **verification**: Opened OpenEI submission 8616 (JSON-LD distribution list, field dictionary in description), OSTI record 3015212, DOI resolution to data.nlr.gov (503), 2026-11-27. File contents not inspected.
- **operator_facility**: NLR (formerly NREL), Energy Systems Integration Facility (ESIF) HPC data center, Golden CO
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Warm-water liquid cooling with energy recovery water (ERW) loop, cooling towers (tower water loop), fan walls; heat reuse to ESIF building
- **access_mode**: download
- **urls**: https://data.openei.org/submissions/8616; https://www.osti.gov/api/v1/records/3015212; https://doi.org/10.7799/3015212
- **doi**: 10.7799/3015212
- **access_friction**: File host data.nrel.gov unreachable (502/conn fail) and renamed host data.nlr.gov returns 503 maintenance page (DOI resolves to https://data.nlr.gov/submissions/300). OpenEI submission 8616 only links to data.nrel.gov/system/files/300/ (no copy under data.openei.org/files/8616/, 404). No OEDI S3 copy found (oedi-data-lake top-level listing has no HPC prefix). Wayback (web.archive.org) connections fail through proxy.
- **license_terms**: CC BY 4.0
- **format**: Parquet and zipped CSV (README.md)
- **total_size**: not stated
- **time_span**: not stated on OpenEI page
- **sampling_interval**: not stated
- **processing**: aggregated (component sums, PUE/ERE derived)
- **equipment_classes**: facility power meters (cooling, HVAC, pumps, IT, plug/lights), unknown; outdoor weather station, 1
- **finest_granularity**: facility
- **topology**: component-level facility breakdown (cooling/HVAC/pumps/IT/lights)
- **events_alarms_faults**: none stated
- **linked_workload_weather**: outside weather station series included
- **quality_problems**: files currently unretrievable
- **sample**: —
- **smallest_useful_subset**: esif.influx.buildingData.PUE.combined.parquet + esif.influx.buildingData.outside.combined_2.parquet (whole files; sizes unknown) once data.nlr.gov/system/files/300/ is back
- **synthetic_model_value**: Real breakdown of cooling, pump, HVAC and IT power with outdoor weather for a warm-water HPC data center; good for PUE/cooling-energy vs weather relationships.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| timestamp | ts | — | — |
| cooling power | cooling_kw | kW | fans and pipe trace heaters of outdoor cooling equipment + tower filter pump |
| ERE | energy_reuse | - | Energy Reuse Effectiveness |
| HVAC power | hvac_kw | kW | fan walls, fan coils for electrical rooms, make-up air unit |
| IT power | it_power_kw | kW | IT equipment on data center floor |
| lighting/plug | plug_and_light_kw | kW | incl. generator crank-case heater |
| PUE | pue | - | — |
| pump power | pump_kw | kW | ERW loop and tower water loop pumps, fan wall boost pumps; excludes constant 2.67 kW tower filter pump |
| outside air RH | outside_air_humidity | %RH | — |
| outside air temp | outside_air_temp | degF | — |
| partition | day | — | day of month |

#### OLCF Summit Supercomputer GPU Snapshots During Double-Bit Errors and Normal Operations (`ornl-summit-gpu-dbe-snapshots`)

- **tier**: 2
- **status**: Probable
- **verification**: Opened OSTI record and Constellation page (size, file count, Globus link) 2026-11-27; no schema seen
- **operator_facility**: ORNL OLCF, Summit
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Medium-temperature direct liquid cooling + RDHX
- **access_mode**: download
- **urls**: https://www.osti.gov/api/v1/records/1970187; https://doi.ccs.ornl.gov/dataset/56c244d2-d273-5222-8f4b-f2324282fab8
- **doi**: 10.13139/OLCF/1970187
- **access_friction**: Globus only (origin path /gen101/world-shared/doi-data/OLCF/202304/10.13139_OLCF_1970187/); Globus login required
- **license_terms**: not stated on landing page (not checked further)
- **format**: not stated on landing page
- **total_size**: ~60.5 GB, 5 files
- **time_span**: not stated
- **sampling_interval**: 1 Hz BMC source (per OSTI abstract)
- **processing**: raw snapshots (per abstract)
- **equipment_classes**: GPU, 27648 (abstract)
- **finest_granularity**: node
- **topology**: not inspected
- **events_alarms_faults**: Nvidia XID double-bit error records, reboot logs (per abstract)
- **linked_workload_weather**: node-level scheduler records (per abstract)
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: unknown without schema
- **synthetic_model_value**: Labeled GPU fault events aligned to 1 Hz power/thermal telemetry; useful for fault-injection labels in synthetic IT-side telemetry.
- **channel**: us-labs

#### Peregrine HPC Energy Research (`nrel-peregrine-energy`)

- **tier**: 2
- **status**: Probable
- **verification**: Opened OpenEI submission 8284 JSON-LD 2026-11-27
- **operator_facility**: NREL ESIF, Peregrine
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Warm-water liquid cooling
- **access_mode**: download
- **urls**: https://data.openei.org/submissions/8284
- **doi**: —
- **access_friction**: Files on data.nlr.gov/system/files/235/ (503); original data.nrel.gov/submissions/235 unreachable
- **license_terms**: CC BY 4.0
- **format**: JSON bz2
- **total_size**: not stated
- **time_span**: jobs before 2015-10; April 2015 full month
- **sampling_interval**: not stated
- **processing**: anonymized
- **equipment_classes**: —
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: job-linked power and performance metrics
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: 1712695887-april2015.anon.json.bz2 (one full month)
- **synthetic_model_value**: Job-level power traces from an older warm-water HPC system.
- **channel**: us-labs

#### RISE Green Data (Xarepo/RISE-green-data) (`rise-green-data-github`)

- **tier**: 2
- **status**: Probable
- **verification**: Fetched README via raw.githubusercontent.com; RISE ICE partnering page returned 403; web search says partners get a 'static open research database' via ftp/Kafka (members only), 2026-11-27
- **operator_facility**: RISE Luleå data center (Kubernetes cluster)
- **country**: Sweden
- **facility_type**: research testbed
- **cooling_architecture**: —
- **access_mode**: download
- **urls**: https://raw.githubusercontent.com/Xarepo/RISE-green-data/HEAD/README.md
- **doi**: —
- **access_friction**: GitHub API and github.com HTML blocked in this session (no file listing); only README fetched
- **license_terms**: not stated in README
- **format**: per README: node, container, weather folders
- **total_size**: —
- **time_span**: 2020-03-18 to 2020-06-02
- **sampling_interval**: weather 30 min; node interval not stated
- **processing**: anonymized
- **equipment_classes**: —
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: /home/user/samples/rise-green-data/README.md
- **smallest_useful_subset**: entire repo (size unknown) via git clone outside this session
- **synthetic_model_value**: Node energy + workload + weather for ~11 weeks; IT-side only. Larger RISE ICE measurement DB (since 2016) appears partner-only.
- **channel**: repositories

| Class | Native name | Unit | Notes |
|---|---|---|---|
| node | node_power | Wh | — |
| node | node_total_cpu_seconds | s | — |
| weather | temperature/humidity/pressure/wind_speed | C/%/hPa/km/h | — |

#### BodenTypeDC operational dataset (H2020 768875) (`boden-type-dc`)

- **tier**: 2
- **status**: Unconfirmed
- **verification**: 2026-11-27: CORDIS final report states the project 'collected a rich and openly available dataset of the full operational envelope'; Zenodo searches 'Boden Type data center', 'BodenTypeDC' found nothing.
- **operator_facility**: Boden Type Data Center prototype (RISE/EcoDataCenter/Vertiv/...), Boden
- **country**: Sweden
- **facility_type**: research testbed
- **cooling_architecture**: direct fresh-air cooling, no centralized UPS
- **access_mode**: request
- **urls**: https://cordis.europa.eu/project/id/768875/reporting
- **doi**: —
- **access_friction**: location of dataset unknown; contact RISE (Luleå)
- **license_terms**: not stated
- **format**: —
- **total_size**: —
- **time_span**: —
- **sampling_interval**: —
- **processing**: raw
- **equipment_classes**: —
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Would be valuable (fresh-air DC full envelope) if located.
- **channel**: europe-hpc

#### D.A.V.I.D.E. (CINECA/E4) power monitoring data (`cineca-davide`)

- **tier**: 2
- **status**: Unconfirmed
- **verification**: 2026-11-27: Zenodo search 'DAVIDE'/'D.A.V.I.D.E.' (noise only), web search; no dataset found. opened CINECA hardware page: 'taken out of production on January 2020'; arXiv 1811.05269 notes raw ExaMon data not stored.
- **operator_facility**: CINECA / E4, D.A.V.I.D.E. (retired Jan 2020)
- **country**: Italy
- **facility_type**: HPC
- **cooling_architecture**: —
- **access_mode**: request
- **urls**: https://www.hpc.cineca.it/hardware/davide
- **doi**: —
- **access_friction**: —
- **license_terms**: not stated
- **format**: —
- **total_size**: —
- **time_span**: —
- **sampling_interval**: —
- **processing**: raw
- **equipment_classes**: —
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: none unless found
- **channel**: europe-hpc

#### KISTI Nurion/Neuron per-job power usage generation (per-node power files) (`kisti-nurion-neuron-job-power`)

- **tier**: 2
- **status**: Unconfirmed
- **verification**: Opened KISTI 2020 KIPS conference paper (Korean) describing collection of per-node power and per-job power generation; searched Zenodo/web (Nurion, KISTI, 누리온) for a data release, none found, 2026-11-27
- **operator_facility**: KISTI National Supercomputing Center (Nurion 8,432 nodes; Neuron 76 servers / 152 GPUs), Daejeon
- **country**: South Korea
- **facility_type**: HPC
- **cooling_architecture**: not stated
- **access_mode**: request
- **urls**: https://koreascience.kr/article/CFKO202025036159300.pdf
- **doi**: —
- **access_friction**: no public dataset; contact author mwkwon81@kisti.re.kr (listed in paper)
- **license_terms**: not stated
- **format**: unknown (paper describes per-server power files joined with job start/end)
- **total_size**: unknown
- **time_span**: unknown (2020 paper)
- **sampling_interval**: unknown
- **processing**: unknown
- **equipment_classes**: compute node / GPU server, Neuron 76 servers
- **finest_granularity**: node
- **topology**: unknown
- **events_alarms_faults**: unknown
- **linked_workload_weather**: job scheduler records (per paper)
- **quality_problems**: not released
- **sample**: —
- **smallest_useful_subset**: n/a
- **synthetic_model_value**: Potential node-level GPU-server power series from a Korean HPC center if obtainable on request.
- **channel**: apac-cloud

#### MIT AI Systems Dataset: Environmental, Compute, and Workload Traces (DCC Version 2) (`mit-supercloud-dcc-v2-environmental`)

- **tier**: 2
- **status**: Unconfirmed
- **verification**: Opened dcc.mit.edu and /data/ 2026-11-27: v2 section says coming soon, DUA not available; HPEC 2026 paper listed
- **operator_facility**: MIT Lincoln Laboratory Supercomputing Center (TX-GAIA)
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: unknown
- **access_mode**: request
- **urls**: https://dcc.mit.edu/; https://dcc.mit.edu/data/
- **doi**: —
- **access_friction**: Not released as of 2026-11-27: page says 'Coming soon (October 2026)'; will require a DocuSign data use agreement ('Signing is not yet available'). Contact mit-dcc@mit.edu
- **license_terms**: DUA (not yet published)
- **format**: —
- **total_size**: —
- **time_span**: —
- **sampling_interval**: —
- **processing**: —
- **equipment_classes**: —
- **finest_granularity**: rack
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: If released, would add environmental (rack temp/power) traces for a real AI cluster; recheck dcc.mit.edu.
- **channel**: us-labs

#### Meta hyperscale power planning artifacts (PowerSight, OSDI'26 'Hardware Lifecycle-Aware Power Planning') (`meta-powersight-osdi26`)

- **tier**: 2
- **status**: Unconfirmed
- **verification**: Opened the OSDI'26 PDF and found the future-release statement; no artifact link found by web search, 2026-11-27
- **operator_facility**: Meta production data centers (millions of servers, compute/storage/AI racks)
- **country**: US/global
- **facility_type**: hyperscale
- **cooling_architecture**: not stated
- **access_mode**: request
- **urls**: https://www.usenix.org/system/files/osdi26-li-ruihao.pdf
- **doi**: —
- **access_friction**: not released; paper says 'We also plan to publicly release artifacts ... in the future'
- **license_terms**: not stated
- **format**: unknown
- **total_size**: unknown
- **time_span**: unknown
- **sampling_interval**: unknown
- **processing**: unknown
- **equipment_classes**: rack (compute/storage/AI), unknown
- **finest_granularity**: rack
- **topology**: unknown
- **events_alarms_faults**: unknown
- **linked_workload_weather**: unknown
- **quality_problems**: no data available
- **sample**: —
- **smallest_useful_subset**: n/a
- **synthetic_model_value**: Would give rack-level power distributions across hardware generations if released; watch the paper's artifact page.
- **channel**: apac-cloud

#### Alibaba Cluster Trace Program (v2017, v2018, GPU v2020/2023/2025/2026, microservices, AMTrace v2022, GenAI/MaaS 2026) (`alibaba-clusterdata`)

- **tier**: 3
- **status**: Confirmed
- **verification**: Read top-level README, listed full repo tree via blobless git clone, read pai_sensor_table/pai_machine_metric headers, GPU v2026 schema.md and data_download.md, grepped all schemas for power/temp/energy, 2026-11-27
- **operator_facility**: Alibaba Group / Alibaba Cloud production clusters
- **country**: China
- **facility_type**: hyperscale
- **cooling_architecture**: not stated
- **access_mode**: download
- **urls**: https://raw.githubusercontent.com/alibaba/clusterdata/master/README.md; https://github.com/alibaba/clusterdata.git; https://tianchi.aliyun.com/dataset/?keyword=%E6%95%B0%E6%8D%AE%E4%B8%AD%E5%BF%83
- **doi**: —
- **access_friction**: v2017/v2018: short survey before download link; GPU v2026 public OSS (tre-clusterdata.oss-cn-hangzhou.aliyuncs.com), pod table 352 GB
- **license_terms**: README: 'You may use trace however you want as long as it is for research or study purpose'; cluster-trace-gpu-v2020 has its own LICENSE file (not read)
- **format**: CSV/tar.gz/Parquet depending on release
- **total_size**: varies; GPU v2026: 352 GB pod_hourly + 3.1 GB server_hourly + 204 MB network + 1.2 GB job summary
- **time_span**: v2018 8 days; GPU v2020 2 months; GPU v2026 six months (relative days)
- **sampling_interval**: v2018 machine usage ~10 s-1 min per docs (not verified); GPU v2026 hourly
- **processing**: anonymized\|aggregated
- **equipment_classes**: server (workload only), v2018 ~4,000; GPU v2026 up to 37,707 GPU servers
- **finest_granularity**: node
- **topology**: GPU v2026: server -> asw_id (access switch / rack domain) -> cluster_id
- **events_alarms_faults**: pod/job states (Failed etc.)
- **linked_workload_weather**: workload only
- **quality_problems**: No power, energy, temperature or cooling fields in any release schema checked (grep of v2018 schema, v2020 headers, v2022 README, v2026 GPU/MaaS/GenAI schemas); timestamps relative
- **sample**: —
- **smallest_useful_subset**: cluster-trace-gpu-v2026 asi_opensource_server_hourly.zip (3.1 GB) gives server->ASW(rack-domain) topology; for utilization a single day partition of pod_hourly after unzip (zip itself is 352 GB, not range-friendly)
- **synthetic_model_value**: Workload-only: realistic GPU/CPU utilization dynamics and rack-domain (ASW) grouping to modulate per-outlet PDU load; no measured power.
- **channel**: apac-cloud

| Class | Native name | Unit | Notes |
|---|---|---|---|
| server | machine_cpu_usr, machine_cpu_kernel, machine_gpu, machine_load_1, machine_net_receive (pai_machine_metric) | — | GPU v2020 header file |
| pod | avg_gpu_sm_util, used_gpu_hours, avg_cpu_request_util, avg_memory_util | — | GPU v2026 asi_opensource_pod_hourly |
| topology | asw_id | — | anonymized access-switch/rack-domain id per server (GPU v2026 server_hourly) |

#### Building Data Genome 2 (BDG2) — hourly meter data for 1636 non-residential buildings incl. 2 tagged data centres (`building-data-genome-2`)

- **tier**: 3
- **status**: Confirmed
- **verification**: Zenodo API metadata, listed zip via range, extracted metadata.csv (1636x32) and chilledwater head (556 cols, hourly 2016), searched metadata for data centres, 2026-11-27
- **operator_facility**: BUDS Lab (NUS) et al.; ASHRAE GEPIII sites
- **country**: international (19 sites, mostly US/EU)
- **facility_type**: other
- **cooling_architecture**: n/a (campus buildings; chilled-water meters)
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/3887306; https://zenodo.org/api/records/3887306/files/buds-lab/building-data-genome-project-2-v1.0.zip/content; https://raw.githubusercontent.com/buds-lab/building-data-genome-project-2/master/data/meters/cleaned/chilledwater_cleaned.csv
- **doi**: 10.5281/zenodo.3887306
- **access_friction**: GitHub raw files are Git LFS pointers (use Zenodo zip, 595 MB, range-extractable)
- **license_terms**: CC-BY-4.0 (Zenodo record)
- **format**: CSV wide (timestamp + one column per building) per meter type; metadata.csv; weather.csv
- **total_size**: 595 MB zip; electricity_cleaned.csv 177 MB, chilledwater_cleaned.csv 77 MB, weather.csv 19 MB
- **time_span**: 2016-01-01 to 2017-12-31
- **sampling_interval**: hourly
- **processing**: raw\|cleaned (cleaned versions)
- **equipment_classes**: building meters, 3053 meters / 1636 buildings; chilledwater_cleaned 555 buildings; data center buildings, 2 (metadata sub_primaryspaceusage: Wolf_science_Alfreda 'Data Centre' electricity; Cockatoo_science_Rex 'Data Center' electricity + chilledwater)
- **finest_granularity**: facility
- **topology**: none
- **events_alarms_faults**: none
- **linked_workload_weather**: weather.csv per site
- **quality_problems**: not DC-specific except 2 buildings; site names anonymized
- **sample**: /home/user/samples/bdg2/ (metadata.csv 272 KB; chw_head.csv 25 hourly rows)
- **smallest_useful_subset**: From the Zenodo zip extract data/meters/cleaned/electricity_cleaned.csv and chilledwater_cleaned.csv, keep columns Wolf_science_Alfreda, Cockatoo_science_Rex (2 years hourly incl. all seasons); ~250 MB uncompressed to read, result <1 MB.
- **synthetic_model_value**: Two real hourly data-centre building load series (one with chilled water) over two years plus weather — facility-level seasonal/weekly priors.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| meters | electricity, chilledwater, steam, hotwater, gas, water, irrigation, solar (columns = building_id e.g. Panther_office_Clementine) | kWh-equivalent per hour (per BDG2 paper; not re-verified) | — |
| metadata | building_id, site_id, primaryspaceusage, sub_primaryspaceusage, sqm, lat, lng, timezone, yearbuilt, eui, ... | — | 32 columns |

#### C3 Datacenter Hourly Power Usage (`inl-c3-datacenter-hourly`)

- **tier**: 3
- **status**: Confirmed
- **verification**: Opened OSTI record and NRDS landing page, downloaded the xlsx, parsed 48,569 rows (header + hourly values), 2026-11-27
- **operator_facility**: Idaho National Laboratory (NSUF), C3 Datacenter / IF-692 High Performance Computing Center, Idaho Falls
- **country**: US
- **facility_type**: HPC
- **cooling_architecture**: not stated
- **access_mode**: download
- **urls**: https://www.osti.gov/servlets/purl/3018497; https://nrds.inl.gov/dataset/c3_datacenter_hourly_power_usage; https://nrds.inl.gov/dataset/859817f3-7b9b-4d8f-bffe-aabe59b6eade/resource/71f8692c-5290-47ea-b0b0-37595d662d00/download/c3_datacenter_hourly_power_usage_july2020-jan2026.xlsx; https://www.osti.gov/api/v1/records/3018497
- **doi**: 10.48806/3018497
- **access_friction**: none (direct download)
- **license_terms**: Creative Commons Attribution (version not stated on NRDS page); NRDS no-warranty disclaimer
- **format**: xlsx (strict OOXML; pandas/openpyxl fails, parse XML directly), one sheet + chart
- **total_size**: 1.8 MB
- **time_span**: 2020-07-18 09:00 to 2026-01-31 23:00
- **sampling_interval**: 1 h
- **processing**: aggregated (hourly)
- **equipment_classes**: facility/building meter, 1
- **finest_granularity**: facility
- **topology**: none
- **events_alarms_faults**: none
- **linked_workload_weather**: none
- **quality_problems**: unit not stated; timestamps carry float rounding jitter; non-standard strict xlsx
- **sample**: /home/user/samples/inl-c3-datacenter/c3.xlsx (full file): columns Timestamp, 'IF-692 ... DC HPC Energy'; hourly; 2020-07-18 to 2026-01-31
- **smallest_useful_subset**: The whole file (1.8 MB): curl -L -o c3.xlsx https://nrds.inl.gov/dataset/859817f3-7b9b-4d8f-bffe-aabe59b6eade/resource/71f8692c-5290-47ea-b0b0-37595d662d00/download/c3_datacenter_hourly_power_usage_july2020-jan2026.xlsx
- **synthetic_model_value**: 5.5 years of hourly facility load gives multi-year growth, seasonal and weekly shape for a whole HPC hall; useful as a top-level constraint that outlet-level synthetic loads must sum to.
- **channel**: lead-followup

| Class | Native name | Unit | Notes |
|---|---|---|---|
| facility meter | IF-692 IF-692 High Performance Computing Center DC HPC Energy | not stated (values 1,389-2,360 range seen; likely kWh per hour ≈ kW) | column header; timestamp column 'Timestamp' ISO strings with float jitter (e.g. 09:59:59.9999998) |

#### F-DATA: Fugaku workload dataset (job-level energy and node power) (`riken-fugaku-fdata`)

- **tier**: 3
- **status**: Confirmed
- **verification**: Opened Zenodo record API (files, license, description), feature_list.csv, F-DATA GitHub README; read 21_04.parquet footer + 11 power/time columns via HTTP range requests (~7 MB) with pyarrow, 2026-11-27
- **operator_facility**: RIKEN Center for Computational Science, Supercomputer Fugaku (Kobe)
- **country**: Japan
- **facility_type**: HPC
- **cooling_architecture**: not stated in dataset (Fugaku A64FX racks are direct liquid cooled per public system descriptions; not verified here)
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/11467483; https://zenodo.org/api/records/11467483/files/feature_list.csv/content; https://zenodo.org/api/records/11467483/files/21_04.parquet/content; https://raw.githubusercontent.com/francescoantici/F-DATA/main/README.md
- **doi**: 10.5281/zenodo.11467483 (paper 10.1038/s41597-025-05633-1)
- **access_friction**: none (Zenodo open); files are large (150 MB-1.33 GB per month)
- **license_terms**: CC-BY 4.0 (Zenodo record)
- **format**: Parquet, one file per submission month (YY_MM.parquet), 38 files + feature_list.csv
- **total_size**: ~25 GB total (38 parquet files, 150 MB to 1.33 GB each)
- **time_span**: 2021-03 to 2024-04 (~24 million jobs)
- **sampling_interval**: per job (no time series): start/end timestamps, JST (+09)
- **processing**: aggregated\|anonymized
- **equipment_classes**: compute node (job-aggregated), ~158,976 nodes system-wide (not in dataset); nnuma up to 69,120 in 2021-04
- **finest_granularity**: node
- **topology**: none (no node IDs/rack mapping)
- **events_alarms_faults**: exit code / exit state (completed/failed)
- **linked_workload_weather**: is the workload trace; no weather
- **quality_problems**: Power/energy units undocumented in feature_list.csv; job-level only (no per-node time series, no rack/facility power); many duplicate jid rows in a month file (70,375 unique of 116,977 rows in 21_04)
- **sample**: /home/user/samples/riken-fugaku-fdata/feature_list.csv; /home/user/samples/riken-fugaku-fdata/21_04_power_cols_head2000.csv (cols jid,sdt,edt,nnuma,duration,econ,avgpcon,minpcon,maxpcon,freq_alloc,exit state; 21_04 file = 116,977 rows, sdt 2021-04-01..2021-04-30 +09; avgpcon median 454, max 7.18e6)
- **smallest_useful_subset**: 21_04.parquet (150.5 MB, one month of submissions); for <10 MB read only power/time columns with range requests (column chunks ~0.6-1.2 MB each), e.g. pyarrow ParquetFile over HTTP range reader, columns sdt,edt,nnuma,econ,avgpcon,minpcon,maxpcon
- **synthetic_model_value**: Job-level power envelopes for a large APAC HPC system to derive realistic IT load step changes (job start/stop, node counts, avg/min/max power) that drive rack-level PDU load; no facility/cooling points.
- **channel**: apac-cloud

| Class | Native name | Unit | Notes |
|---|---|---|---|
| job | econ | not stated (Energy consumption) | per job |
| job | avgpcon | not stated; values consistent with W summed over allocated nodes (~106 W/node for 384-node job) | Average node power consumption |
| job | minpcon / maxpcon | not stated (W) | min/max power |
| job | freq_req / freq_alloc | MHz (2000/2200 seen) | node frequency |
| job | nnuma, duration, sdt, edt, ec, exit state, perf1-perf6, flops, mbwidth, opint, pclass | various | 45 columns total incl. Sentence-BERT embedding of sensitive fields |

#### Google data centers quarterly and TTM PUE by campus (2008-2026) (`google-quarterly-pue`)

- **tier**: 3
- **status**: Confirmed
- **verification**: 2026-11-27: fetched page, read 2026 Q1/Q2 fleet and campus quarterly/TTM PUE values in text.
- **operator_facility**: Google, fleet and ~30 named campuses (e.g. Berkeley County SC, Bristow VA, Central Ohio, The Dalles OR)
- **country**: US, EU, Asia (multi)
- **facility_type**: hyperscale
- **cooling_architecture**: not stated per campus
- **access_mode**: dashboard
- **urls**: https://datacenters.google/efficiency/
- **doi**: —
- **access_friction**: None; HTML page with year/quarter tabs (no CSV link found)
- **license_terms**: not stated (Google site terms)
- **format**: HTML tables
- **total_size**: small (one page, ~650 KB HTML)
- **time_span**: 2008 to 2026 Q2 (year tabs 2008..2026)
- **sampling_interval**: quarterly + trailing-twelve-month
- **processing**: aggregated
- **equipment_classes**: facility (campus), ~30 campuses + fleet
- **finest_granularity**: facility
- **topology**: campus list only
- **events_alarms_faults**: none
- **linked_workload_weather**: none
- **quality_problems**: Quarterly only; methodology note: continuous measurement, includes all overhead
- **sample**: —
- **smallest_useful_subset**: Scrape the 2008-2026 tables from https://datacenters.google/efficiency/ (one page)
- **synthetic_model_value**: Long seasonal PUE envelope per climate/campus for sanity-checking facility-level synthetic overhead; no sub-hourly dynamics.
- **channel**: operators-vendors

| Class | Native name | Unit | Notes |
|---|---|---|---|
| PUE | Quarterly PUE | ratio | e.g. 2026 Q1 fleet 1.08 |
| PUE | Trailing twelve-month (TTM) PUE | ratio | fleet 1.09; campus TTM only with >=12 months data |

#### HPC System Usage Data (ARCHER2 Slurm summary) (`epcc-archer2-usage-summary`)

- **tier**: 3
- **status**: Confirmed
- **verification**: 2026-11-27: opened record; range-read first 1.5 KB of CSV.
- **operator_facility**: EPCC, ARCHER2
- **country**: United Kingdom
- **facility_type**: HPC
- **cooling_architecture**: —
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/14284189; https://zenodo.org/api/records/14284189/files/Archer2SummaryData.csv/content
- **doi**: 10.5281/zenodo.14284189
- **access_friction**: —
- **license_terms**: CC-BY-4.0
- **format**: CSV
- **total_size**: 127,119,627 B
- **time_span**: from 2020-09 (first rows, unix 1600935888) over multiple years (per description)
- **sampling_interval**: per job
- **processing**: anonymized subset
- **equipment_classes**: —
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: workload only
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: whole CSV 127 MB
- **synthetic_model_value**: Job arrival/size/duration distributions only (no power).
- **channel**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| job | Archer2SlurmRecordID, AllocCPUS, AllocNodes, Elapsed, Start, End | count, s, unix s | observed header; no energy column |

#### Incheon Metropolitan City Hall data center (IDC building) monthly electricity 2020-2021 (`incheon-city-idc-electricity`)

- **tier**: 3
- **status**: Confirmed
- **verification**: Opened data.go.kr page and downloaded/read the CSV, 2026-11-27
- **operator_facility**: Incheon Metropolitan City (총무과), city data center building
- **country**: South Korea
- **facility_type**: enterprise
- **cooling_architecture**: not stated
- **access_mode**: download
- **urls**: https://www.data.go.kr/data/15086512/fileData.do; https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId=FILE_000000002459484&fileDetailSn=1
- **doi**: —
- **access_friction**: none
- **license_terms**: data.go.kr: free, 이용허락범위 제한 없음
- **format**: CSV (cp949), 19 rows
- **total_size**: ~1 KB
- **time_span**: 2020-01 to 2021-07
- **sampling_interval**: monthly
- **processing**: aggregated
- **equipment_classes**: building meter, 1
- **finest_granularity**: facility
- **topology**: none
- **events_alarms_faults**: none
- **linked_workload_weather**: none
- **quality_problems**: single monthly building total; no IT/cooling split
- **sample**: /home/user/samples/khnp-datacenter-electricity/incheon_city_idc_utf8.csv (19 rows, 2020-01..2021-07, 315,730-439,360 kWh/month)
- **smallest_useful_subset**: Entire file
- **synthetic_model_value**: Only a monthly facility-energy sanity check for a ~500-600 kW municipal DC.
- **channel**: apac-cloud

| Class | Native name | Unit | Notes |
|---|---|---|---|
| facility | 사용량 (에너지_단위 = 전기(kWh)) | kWh | columns 연번,건물명,에너지_단위,연도,월,사용량 |

#### KHNP (Korea Hydro & Nuclear Power) Gyeongju HQ data center electricity use 2020, by UPS / CRAH / chiller (`khnp-hq-datacenter-electricity-2020`)

- **tier**: 3
- **status**: Confirmed
- **verification**: Opened data.go.kr dataset page (description + column definitions), resolved file id via read-only selectFileDataDownload.do, downloaded CSV and read all 12 rows, 2026-11-27
- **operator_facility**: Korea Hydro & Nuclear Power Co., Ltd., Gyeongju headquarters data center (ICT융합처 ICT계획부)
- **country**: South Korea
- **facility_type**: enterprise
- **cooling_architecture**: water-cooled precision air conditioners (수냉식 항온항습기, units 1-8) + turbo chiller (터보냉동기); separate CRAC for UPS/battery room
- **access_mode**: download
- **urls**: https://www.data.go.kr/data/15090349/fileData.do; https://www.data.go.kr/tcs/dss/selectFileDataDownload.do?publicDataPk=15090349&publicDataDetailPk=uddi:54b064d2-13a5-43f7-a0f9-cdae434268b3&publicDataTyCode=PR0051; https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId=FILE_000000003197369&fileDetailSn=1
- **doi**: —
- **access_friction**: none (file download without login; data.go.kr may show a captcha after many downloads)
- **license_terms**: data.go.kr: free, 이용허락범위 제한 없음 (no usage restriction)
- **format**: CSV (cp949), 12 rows x 13 columns
- **total_size**: ~1 KB
- **time_span**: 2020-01 to 2020-12
- **sampling_interval**: monthly totals (plus derived daily and hourly averages)
- **processing**: aggregated
- **equipment_classes**: UPS, 4; CRAH/precision AC (water-cooled), metered in 3 groups, 8; UPS/battery room CRAC, 1 group; chiller (turbo), 1 meter
- **finest_granularity**: room
- **topology**: implicit: 4 UPS feeds, 8 CRAH in 3 meter groups, 1 chiller
- **events_alarms_faults**: none
- **linked_workload_weather**: none (Gyeongju climate could be joined from KMA)
- **quality_problems**: Monthly only, one year; units not in header; column-definition says all VARCHAR
- **sample**: /home/user/samples/khnp-datacenter-electricity/khnp_hq_dc_2020_utf8.csv (columns 연월, UPS1-4, 3 CRAH groups, UPS-room CRAC, 터보냉동기, 월별 합계, 일 사용량, 시간당 사용량; 2020-01..2020-12; monthly total 193,261-260,327 kWh; UPS sum ~141-156 MWh/mo -> monthly total/UPS-sum ratio 1.60-1.79 (PUE proxy, if UPS meters = IT load))
- **smallest_useful_subset**: Entire file (12 rows); no sub-monthly data
- **synthetic_model_value**: Real equipment-class energy split (UPS vs CRAH vs chiller) for a Korean enterprise DC with seasonal variation, useful to calibrate monthly totals and cooling/IT ratio of a synthetic hall.
- **channel**: apac-cloud

| Class | Native name | Unit | Notes |
|---|---|---|---|
| UPS | UPS1 데이터센터용 전원 .. UPS4 데이터센터용 전원 | kWh/month (unit not stated; values 20,740-47,471) | IT load via UPS output/input meter |
| CRAH | 수냉식 항온항습기(1-2호기), (3-5호기), (6-8호기) | kWh/month | — |
| CRAC | UPS실 및 배터리실 항온항습기 | kWh/month | — |
| chiller | 터보냉동기 | kWh/month | 29,976-48,712 |
| facility | 월별 합계, 일 사용량, 시간당 사용량 | kWh | monthly sum, daily avg, hourly avg |

#### LBNL 'Agency X' Data Center Energy Efficiency Assessment (Final Report, 2015) - anonymized federal data center (`lbnl-example-dc-ee-assessment`)

- **tier**: 3
- **status**: Confirmed
- **verification**: 2026-11-27: downloaded and read PDF text (pdftotext); other two LBNL guides HTTP 206 range-checked only (guides, not data).
- **operator_facility**: Anonymized US federal agency data center (assessed by LBNL)
- **country**: US
- **facility_type**: enterprise
- **cooling_architecture**: raised floor, chilled-water CRAH (34x20-ton, 2x5-ton, 1x12-ton in DC spaces; 4x30-ton, 4x5-ton, 1x15-ton up-flow CRAHs in UPS rooms) fed from central CHW plant
- **access_mode**: download
- **urls**: https://datacenters.lbl.gov/sites/default/files/Example_DC_EE_Assessment.pdf; https://datacenters.lbl.gov/sites/default/files/self_benchmarking_guide-2.pdf; https://datacenters.lbl.gov/sites/default/files/DataCenterMeteringandResourceGuide_02072017.pdf
- **doi**: —
- **access_friction**: None (PDF)
- **license_terms**: US Government-sponsored report disclaimer; reuse terms not stated
- **format**: PDF report with tables
- **total_size**: 1.2 MB
- **time_span**: site visits June 2015, October 2015 (and February 2015 observation)
- **sampling_interval**: spot / one-time portable metering and built-in UPS meters; environmental monitoring mentioned
- **processing**: aggregated, anonymized
- **equipment_classes**: CRAH, 45; UPS (MGE EPS 7000 500 kVA/450 kW), 8; floor PDU with transformer, 24
- **finest_granularity**: room
- **topology**: 13 kV utility -> transformers -> 480 V switchgear -> double-conversion UPS (A/B) -> 24 PDUs -> 208 V IT; double-fed
- **events_alarms_faults**: operational findings (CRAH humidity fighting, meter A-3 reads high)
- **linked_workload_weather**: —
- **quality_problems**: Snapshot values only; no time series
- **sample**: —
- **smallest_useful_subset**: Whole PDF (1.2 MB)
- **synthetic_model_value**: Realistic equipment counts, capacities and electrical topology for a mid-size chilled-water raised-floor hall to parameterize the synthetic model.
- **channel**: operators-vendors

| Class | Native name | Unit | Notes |
|---|---|---|---|
| UPS output/input/losses/efficiency/load factor | Table 5 'UPS Input, UPS Output, Losses, Efficiency, Load Factor' | kW, % | spot values |
| CRAH supply/return observations | text/figures | — | CRAHs 'fighting' on humidity; reheat disabled between visits |

#### LLNL LAST Lassen Supercomputer Job Dataset (IBM CSM) (`llnl-last-lassen-jobs`)

- **tier**: 3
- **status**: Confirmed
- **verification**: Read README headers and range-fetched first 200 rows of node history 2026-11-27
- **operator_facility**: LLNL, Lassen (IBM AC922, ~795 nodes)
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: not stated (AC922 water-cooled per general knowledge)
- **access_mode**: download
- **urls**: https://raw.githubusercontent.com/LLNL/LAST/main/README.md; https://media.githubusercontent.com/media/LLNL/LAST/main/Lassen-Supercomputer-Job-Dataset/final_csm_allocation_node_history.csv; https://www.osti.gov/api/v1/records/2446528
- **doi**: 10.11579/2446528
- **access_friction**: none (Git LFS)
- **license_terms**: CC BY 4.0, LLNL-MI-861648
- **format**: CSV
- **total_size**: final_csm_allocation_node_history.csv 715 MB (+ allocation and step history)
- **time_span**: 2018-08-22 to 2020-11-18 (OSTI title)
- **sampling_interval**: per job allocation per node
- **processing**: anonymized (hashed users)
- **equipment_classes**: compute node, unknown
- **finest_granularity**: node
- **topology**: node_name lassenN (no rack map in dataset)
- **events_alarms_faults**: exit_status
- **linked_workload_weather**: job trace
- **quality_problems**: early rows show energy 0
- **sample**: /home/user/samples/llnl-lassen-jobs/node_history_head200.csv
- **smallest_useful_subset**: node_history (715 MB) + allocation_history for job times
- **synthetic_model_value**: Per-job per-node energy for workload-to-energy mapping; no time series.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| node energy | energy | not stated (IBM CSM: joules) | — |
| GPU energy | gpu_energy | not stated | — |
| power cap | power_cap, power_shifting_ratio, power_cap_hit | W / % | sample values 3050, 100 |
| other | allocation_id, node_name, shared, gpfs_read, gpfs_write, ib_tx, ib_rx, gpu_usage, cpu_usage, memory_usage_max | — | — |

#### LLNL LAST Power-Provisioning-Dataset (incl. HLRS Hawk, CSC LUMI, CINECA Marconi-100 system power) (`llnl-last-power-provisioning`)

- **tier**: 3
- **status**: Confirmed
- **verification**: 2026-11-27: read paper PDF table 1; cloned repo (blob-less), read README; downloaded Hawk and LUMI CSVs.
- **operator_facility**: HLRS Hawk (Stuttgart), CSC LUMI (Kajaani), CINECA Marconi-100 (+ US systems)
- **country**: Germany; Finland; Italy
- **facility_type**: HPC
- **cooling_architecture**: —
- **access_mode**: download
- **urls**: https://hpcrl.github.io/ICS2025-webpage/program/Proceedings_ICS25/ics25-80.pdf; https://github.com/LLNL/last (git clone, Power-Provisioning-Dataset/README.md); https://media.githubusercontent.com/media/LLNL/LAST/main/Power-Provisioning-Dataset/Hawk_power_15_min.csv; https://media.githubusercontent.com/media/LLNL/LAST/main/Power-Provisioning-Dataset/Lumi_power_10_min.csv
- **doi**: paper 10.1145/3721145.3734532
- **access_friction**: Git LFS files (fetch via media.githubusercontent.com)
- **license_terms**: CC-BY-4.0 (README)
- **format**: CSV timestamp_secs, measured_kW
- **total_size**: Hawk 465,312 B; LUMI 354,668 B; Marconi100 13,411,599 B
- **time_span**: Hawk 2023-02-28..2023-12-31; LUMI 2023-11-07..2024-03-14; Marconi-100 2021-03-19..2022-09-28 (paper table)
- **sampling_interval**: Hawk 15 min; LUMI 10 min; Marconi-100 60 s
- **processing**: raw system-level
- **equipment_classes**: system power (UPS/sub-distribution level), 1 per system
- **finest_granularity**: facility
- **topology**: Hawk: three rack-sets on flywheel UPS (paper Table 5)
- **events_alarms_faults**: —
- **linked_workload_weather**: HPL/HPCG benchmark runs with power capping (hlrs_hpl_hpcg_data, lumi_hpcg_data)
- **quality_problems**: Hawk ~1500 leading zero rows (README)
- **sample**: /home/user/samples/llnl-last-power-provisioning/Hawk_power_15_min.csv, Lumi_power_10_min.csv
- **smallest_useful_subset**: Hawk_power_15_min.csv (465 KB, 10 months)
- **synthetic_model_value**: Only public whole-system power series for LUMI and Hawk; anchors facility-level totals.
- **channel**: europe-hpc
- **also_found_by**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| system | measured_kW | kW | Hawk mean 2662, 1502 leading zeros; LUMI mean 3814, 2127-5808 |

#### MIT Supercloud Dataset (Datacenter Challenge v1, 202201) (`mit-supercloud-dcc-v1`)

- **tier**: 3
- **status**: Confirmed
- **verification**: Read dcc.mit.edu pages, S3 README/LICENSE, listed gpu/ prefix, downloaded one 0.57 MB GPU CSV and head of node-data.csv 2026-11-27
- **operator_facility**: MIT Lincoln Laboratory Supercomputing Center, TX-GAIA / Supercloud (Holyoke MGHPCC)
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: not stated in dataset
- **access_mode**: download
- **urls**: https://dcc.mit.edu/; https://dcc.mit.edu/data/; https://mit-supercloud-dataset.s3.amazonaws.com/datacenter-challenge/202201/README.md; https://mit-supercloud-dataset.s3.amazonaws.com/datacenter-challenge/202201/LICENSE; https://mit-supercloud-dataset.s3.amazonaws.com/datacenter-challenge/202201/gpu/0000/10047800340911-r4858666-n830961.csv
- **doi**: 10.1109/HPEC49654.2021.9622850 (paper)
- **access_friction**: none; public S3 (--no-sign-request / HTTPS)
- **license_terms**: CC BY-NC-ND 4.0 (non-commercial, no derivatives)
- **format**: CSV
- **total_size**: ~2 TB (node-data.csv 2.27 GB, slurm-log.csv 103 MB, per-job cpu/gpu CSVs)
- **time_span**: ~2021 (sample GPU file epoch 1632719875 = 2021-09-27; node-data from 1614556501 = 2021-02-28)
- **sampling_interval**: GPU 100 ms (nvidia-smi); CPU 10 s (Slurm profiler); node 5 min
- **processing**: anonymized (job ids, hostnames, users)
- **equipment_classes**: GPU (V100), unknown; compute node, unknown
- **finest_granularity**: node
- **topology**: hostnames anonymized (r<id>-n<id>); no rack mapping
- **events_alarms_faults**: labelled DNN workloads; job exit codes
- **linked_workload_weather**: Slurm logs
- **quality_problems**: job-windowed per-job files, not continuous per node; no facility/rack data
- **sample**: /home/user/samples/mit-supercloud/gpu_sample.csv (nvidia-smi columns, 100 ms); node-data_head.csv
- **smallest_useful_subset**: node-data.csv (2.27 GB) gives continuous 5-min node load for months; GPU per-job files are job-windowed
- **synthetic_model_value**: High-rate GPU power transients for AI jobs; license NC-ND limits derivative use.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| GPU power | power_draw_W | W | also power_limit_W |
| GPU temp | temperature_gpu, temperature_memory | C | — |
| GPU util | utilization_gpu_pct, utilization_memory_pct, memory_used_MiB, clocks_current_sm_MHz ... | — | — |
| node | Node, Time, UserPIDCount, FSlatency, LoadAvg, MemoryFreeInactiveKB, LustreRPCTotals | — | node-data.csv, 5 min |

#### NREL Eagle supercomputer jobs (11M jobs) (`nrel-eagle-jobs-11m`)

- **tier**: 3
- **status**: Confirmed
- **verification**: Downloaded READ_ME.txt dictionary and HEAD of parquet file 2026-11-27
- **operator_facility**: NREL ESIF, Eagle
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Warm-water liquid cooling
- **access_mode**: download
- **urls**: https://data.openei.org/submissions/5860; https://data.openei.org/files/5860/READ_ME.txt; https://data.openei.org/files/5860/eagle_data.parquet
- **doi**: —
- **access_friction**: none; direct HTTPS on data.openei.org
- **license_terms**: CC BY 4.0
- **format**: Parquet (and csv.bz2)
- **total_size**: eagle_data.parquet 253,083,944 bytes (HEAD)
- **time_span**: 2018-11 to 2023-02
- **sampling_interval**: per job
- **processing**: anonymized
- **equipment_classes**: job records, 11M+
- **finest_granularity**: node
- **topology**: no node lists
- **events_alarms_faults**: job state
- **linked_workload_weather**: workload only
- **quality_problems**: —
- **sample**: /home/user/samples/nrel-eagle-jobs/READ_ME.txt (dictionary only)
- **smallest_useful_subset**: whole parquet (253 MB) - read row groups by date
- **synthetic_model_value**: Long workload arrival trace to drive synthetic IT load.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| job fields | job_id, user, account, partition, qos, wallclock_req, nodes_req, processors_req, gpus_req, mem_req, submit_time, start_time, end_time, run_time, state, name, work_dir, submit_line | seconds / MB | no power fields |

#### NREL RSF Measured Data 2011 (incl. Total Data Center kW) (`nrel-rsf-measured-2011`)

- **tier**: 3
- **status**: Confirmed
- **verification**: Downloaded full CSV, read header and rows 2026-11-27
- **operator_facility**: NREL Research Support Facility (office building with on-site data center), Golden CO
- **country**: USA
- **facility_type**: enterprise
- **cooling_architecture**: RSF data center (hot-aisle containment, outside-air economizer per NREL docs; not verified here)
- **access_mode**: download
- **urls**: https://data.openei.org/submissions/358; https://data.openei.org/files/358/rsfmeasureddata2011.csv; https://data.openei.org/submissions/8146
- **doi**: —
- **access_friction**: none
- **license_terms**: CC BY 4.0
- **format**: CSV
- **total_size**: 470,556 bytes
- **time_span**: 2011-01-01 00:00 to 2011-12-31 23:00
- **sampling_interval**: 1 h
- **processing**: aggregated (hourly)
- **equipment_classes**: building sub-meter, 9 series
- **finest_granularity**: room
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: companion RSF Weather Data 2011 (submission 359)
- **quality_problems**: first row blanks
- **sample**: /home/user/samples/nrel-rsf-2011/rsfmeasureddata2011.csv: Day of Week, Date and Time, Total Cooling (kW) ... Total Data Center (kW) ...; hourly 2011
- **smallest_useful_subset**: whole file (0.47 MB)
- **synthetic_model_value**: A year of hourly enterprise data center sub-meter load; coarse baseline shape only.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| data center power | Total Data Center (kW) | kW | ~92-102 kW |
| cooling | Total Cooling (kW) | kW | building-wide |
| heating | Total Heating (kW) | kW | — |
| mechanical | Total Mechanical (kW) | kW | — |
| other | Total Lighting (kW), Total Plug Loads (kW), Total Building (kW), PV (kW), Building Net (kW) | kW | — |

#### PM100: job power consumption dataset (Marconi100) (`cineca-pm100`)

- **tier**: 3
- **status**: Confirmed
- **verification**: 2026-11-27: read Parquet footer/schema of job_table.parquet via HTTP range (footer 18,585 B).
- **operator_facility**: CINECA / UniBo, Marconi100
- **country**: Italy
- **facility_type**: HPC
- **cooling_architecture**: as M100
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/10127767
- **doi**: 10.5281/zenodo.10127767
- **access_friction**: none
- **license_terms**: CC-BY-4.0
- **format**: single Parquet job_table.parquet
- **total_size**: 287,154,521 B; 231,238 rows
- **time_span**: 2020-05..2020-10 (end_time stats 2020-05-06..2020-10-13)
- **sampling_interval**: per-job power arrays at 20 s (per digital-twin literature; array spacing not verified)
- **processing**: filtered (exclusive-node jobs), anonymized
- **equipment_classes**: compute node, 980
- **finest_granularity**: node
- **topology**: node ids -> rack via M100 racks_spatial_distribution
- **events_alarms_faults**: job_state
- **linked_workload_weather**: workload yes
- **quality_problems**: eligible_time min = 1970-01-01 (sentinel)
- **sample**: —
- **smallest_useful_subset**: whole file 287 MB (single file)
- **synthetic_model_value**: Job-to-node power series to drive realistic IT load profiles feeding rack PDU synthesis.
- **channel**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| job/node | node_power_consumption | W (list<int32>) | per job |
| job/node | cpu_power_consumption | W (list<int32>) | — |
| job/node | mem_power_consumption | W (list<int32>) | — |
| job | nodes, start_time, end_time, num_gpus_alloc, partition, job_state ... | — | Slurm fields |

#### A full-year data regarding a smart building (GECAD, Polytechnic of Porto) (`porto-smart-building-server-room-hvac`)

- **tier**: 3
- **status**: Probable
- **verification**: Opened Zenodo record metadata only, 2026-11-27
- **operator_facility**: Polytechnic of Porto research building (Zone#2 includes a server room)
- **country**: Portugal
- **facility_type**: other
- **cooling_architecture**: server room HVAC unit metered as HVAC#2 (removed from monitoring near year end)
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/6778782
- **doi**: 10.5281/zenodo.6778782
- **access_friction**: —
- **license_terms**: CC-BY-4.0
- **format**: XLSX
- **total_size**: 40.6 MB
- **time_span**: one year (dates not inspected)
- **sampling_interval**: 5 min
- **processing**: raw
- **equipment_classes**: —
- **finest_granularity**: room
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: doc: zero values indicate failures; HVAC#2 removed near end of year
- **sample**: —
- **smallest_useful_subset**: dataset.xlsx (40.6 MB), single file
- **synthetic_model_value**: Year of 5-min HVAC power for a small server room with PV/weather context; coarse.
- **channel**: repositories

| Class | Native name | Unit | Notes |
|---|---|---|---|
| server-room HVAC | HVAC#2 consumption (doc) | not stated | contents not inspected |

#### ALCF Public Data: DIM_JOB_COMPOSITE / DIM_MACHINE_STATUS / TASK_HISTORY / THETA_HARDWARE_ERROR (Mira, Theta, ThetaGPU, Polaris, Aurora, Cooley, Intrepid) (`alcf-job-and-status-datasets`)

- **tier**: 3
- **status**: Probable
- **verification**: Read data dictionaries and file listings 2026-11-27; downloads gated by form
- **operator_facility**: Argonne ALCF
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: various
- **access_mode**: download
- **urls**: https://reports.alcf.anl.gov/data/; https://reports.alcf.anl.gov/data/datadictionary/datadictionary_task_history.html; https://reports.alcf.anl.gov/data/datadictionary/datadictionary_dim_machine_status.html; https://reports.alcf.anl.gov/data/datadictionary/datadictionary_theta_hardware_error.html; https://reports.alcf.anl.gov/data/theta.html
- **doi**: —
- **access_friction**: contact-info form before download
- **license_terms**: ALCF citation statement required
- **format**: CSV (gzip)
- **total_size**: Mira TASK_HISTORY files 2.6-213 MB per year
- **time_span**: 2008-2026 depending on machine
- **sampling_interval**: per job/task/outage/error
- **processing**: anonymized (GENID hashes)
- **equipment_classes**: —
- **finest_granularity**: node
- **topology**: LOCATION / COMPONENT_NAME
- **events_alarms_faults**: outages, hardware errors
- **linked_workload_weather**: workload
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Workload + outage + hardware-error context; no facility telemetry.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| task | TASK_HISTORY: ID, CONTROLSYSTEM_TASKID, TASK_USER_GENID, LOCATION, EXECUTABLE_GENID, TIME_START, TIME_END, COBALT_JOBID, EXITSTATUS, MACHINE_NAME, ERRTEXT, SHAPEA-E, CORNER, ... | — | Mira 'TH' files = TASK_HISTORY (job task records), NOT thermal/coolant monitoring |
| outage | DIM_MACHINE_STATUS: IS_ALL_MACHINE_DOWN(_UNSCHEDULED/_SCHEDULED), NUMBER_NODES_DOWN, START_TIMESTAMP, END_TIMESTAMP | — | — |
| hw error | THETA_HARDWARE_ERROR: ERROR_CODE, ERROR_CATEGORY_STRING, ERROR_MESSAGE, COMPONENT_NAME, COMPONENT_TYPE_STRING, EVENT_TIMESTAMP, COBALT_JOBID ... | — | — |

#### ALCF Public Data: Theta GEOPM power-cap experiment traces (`alcf-theta-geopm`)

- **tier**: 3
- **status**: Probable
- **verification**: Read GEOPM data dictionary page 2026-11-27
- **operator_facility**: Argonne ALCF, Theta (Cray XC40)
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Cray XC40 (liquid/air hybrid; not stated)
- **access_mode**: download
- **urls**: https://reports.alcf.anl.gov/data/GEOPM.html; https://reports.alcf.anl.gov/data/datadictionary/datadictionary_geopm.html
- **doi**: —
- **access_friction**: contact-info form
- **license_terms**: ALCF citation statement required
- **format**: GEOPM trace/report files
- **total_size**: 20 files 2.1-5.3 GB each
- **time_span**: 2019-02-05 (single day experiments)
- **sampling_interval**: GEOPM trace interval (not stated)
- **processing**: raw experiment traces
- **equipment_classes**: node package/DRAM, unknown
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: dgemm benchmark under power caps 125-215 W
- **quality_problems**: controlled benchmark, not operational
- **sample**: —
- **smallest_useful_subset**: one file
- **synthetic_model_value**: Power-capping response curves; marginal.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| energy | package-energy, dram-energy | joules | plus runtime, frequency |

#### ATLAS: Analysis of Traces from Los Alamos Supercomputers (CMU PDL) (`lanl-atlas-traces`)

- **tier**: 3
- **status**: Probable
- **verification**: Opened LANL USRC page and CMU PDL ATLAS overview 2026-11-27 (describes job scheduler workload traces)
- **operator_facility**: LANL clusters (Mustang, Trinity) + others, hosted by CMU PDL
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: n/a
- **access_mode**: download
- **urls**: https://www.lanl.gov/engage/organizations/aldsct/hpc/usrc/data; https://www.pdl.cmu.edu/ATLAS/
- **doi**: —
- **access_friction**: not checked beyond overview
- **license_terms**: not stated on overview
- **format**: —
- **total_size**: —
- **time_span**: —
- **sampling_interval**: per job
- **processing**: anonymized
- **equipment_classes**: —
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: workload traces
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Workload arrival traces only.
- **channel**: us-labs

#### Azure Public Dataset (VM traces 2017/2019, Functions, LLM inference 2023/2024, Pod traces, GreenSKU carbon model) (`azure-public-dataset`)

- **tier**: 3
- **status**: Probable
- **verification**: Read README and two dataset docs on raw.githubusercontent.com, 2026-11-27; no files downloaded
- **operator_facility**: Microsoft Azure
- **country**: US/global
- **facility_type**: hyperscale
- **cooling_architecture**: not stated
- **access_mode**: download
- **urls**: https://raw.githubusercontent.com/Azure/AzurePublicDataset/master/README.md; https://raw.githubusercontent.com/Azure/AzurePublicDataset/master/AzureLLMInferenceDataset2024.md; https://raw.githubusercontent.com/Azure/AzurePublicDataset/master/AzureGreenSKUFramework2023.md
- **doi**: —
- **access_friction**: none (GitHub releases / Azure blob)
- **license_terms**: CC-BY (per AzureLLMInferenceDataset2024.md)
- **format**: CSV
- **total_size**: varies
- **time_span**: LLM 2024: 2024-05-10..19
- **sampling_interval**: per invocation (LLM); 5 min CPU readings (VM traces, per README not verified)
- **processing**: anonymized
- **equipment_classes**: VM/invocation (workload only), unknown
- **finest_granularity**: node
- **topology**: none
- **events_alarms_faults**: none
- **linked_workload_weather**: workload only
- **quality_problems**: No power/thermal series anywhere in the repo README (grep for power/energy/thermal found only paper titles); GreenSKU is a carbon model with estimated component power, not telemetry
- **sample**: —
- **smallest_useful_subset**: AzureLLMInferenceTrace_conv_1week.csv (GitHub release dataset-llm-2024) for 1 week of inference arrival pattern
- **synthetic_model_value**: Arrival/token traces to drive GPU-load transients (prefill/decode) that a synthetic rack-power model can convert to PDU load; no measured power.
- **channel**: apac-cloud

| Class | Native name | Unit | Notes |
|---|---|---|---|
| LLM request | TIMESTAMP, ContextTokens, GeneratedTokens | — | AzureLLMInferenceTrace_* |

#### DC Health - Node performance data from a real datacenter of the Instituto Metropole Digital/UFRN (`ieee-dc-health-ufrn`)

- **tier**: 3
- **status**: Probable
- **verification**: Opened DataPort page and DataCite description, 2026-11-27
- **operator_facility**: Instituto Metropole Digital, UFRN
- **country**: Brazil
- **facility_type**: enterprise
- **cooling_architecture**: —
- **access_mode**: download
- **urls**: https://ieee-dataport.org/documents/dc-health-node-performance-data-real-datacenter-instituto-metropole-digitalufrn; https://api.datacite.org/dois/10.21227/e870-4e87
- **doi**: 10.21227/e870-4e87
- **access_friction**: IEEE DataPort Subscription Required
- **license_terms**: CC-BY-4.0 (page)
- **format**: zip ('Groups 1 and 2.zip')
- **total_size**: 50.61 MB
- **time_span**: 2021-2022 (about a year, doc)
- **sampling_interval**: —
- **processing**: raw
- **equipment_classes**: —
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: unlabeled
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: zip after subscription
- **synthetic_model_value**: Workload-only node utilization for compute clusters; usable as load driver for synthetic IT power.
- **channel**: repositories

| Class | Native name | Unit | Notes |
|---|---|---|---|
| node/VM | CPU and memory utilization (doc) | — | no power/thermal stated |

#### Data Server Energy Consumption Dataset (ESPOL CTI) (`ieee-data-server-energy-espol`)

- **tier**: 3
- **status**: Probable
- **verification**: Opened DataPort page (column list in instructions); not logged in, 2026-11-27
- **operator_facility**: ESPOL Information Technology Center (one HP Z440 workstation)
- **country**: Ecuador
- **facility_type**: enterprise
- **cooling_architecture**: —
- **access_mode**: download
- **urls**: https://doi.org/10.21227/x6jw-m015; https://ieee-dataport.org/open-access/data-server-energy-consumption-dataset
- **doi**: 10.21227/x6jw-m015
- **access_friction**: Open Access but files require a free IEEE account login
- **license_terms**: CC-BY-4.0
- **format**: CSV, MAT
- **total_size**: 1.11 GB + 532 MB + allDataMean.csv 27 MB
- **time_span**: 245 days May-Dec (year per paper 2022 era)
- **sampling_interval**: 1 s (1-min means in allDataMean)
- **processing**: raw + aggregated
- **equipment_classes**: server, 1
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: allDataMean.csv (27 MB) after free login
- **synthetic_model_value**: Long single-server plug-level V/A/W/PF series, similar to one PDU outlet; limited scale.
- **channel**: repositories

| Class | Native name | Unit | Notes |
|---|---|---|---|
| server outlet meter | Voltage / Current / Power / Frecuency / Active Energy / Power factor | V, A, W, Hz, kWh, - | ESP32 meter |
| server | CPU/GPU/RAM consumption & temperature | %, C | — |

#### FRESCO multi-institutional HPC job dataset (Purdue Anvil/Conte, TACC Stampede, UIUC) (`fresco-purdue-tacc`)

- **tier**: 3
- **status**: Probable
- **verification**: Opened frescodata.xyz home 2026-11-27
- **operator_facility**: Purdue RCAC, TACC, UIUC
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: n/a
- **access_mode**: download
- **urls**: https://www.frescodata.xyz/
- **doi**: —
- **access_friction**: Bulk download page; some partitions withheld until 2026-12-12 for IEEE Global Student Challenge
- **license_terms**: not stated on home page
- **format**: —
- **total_size**: —
- **time_span**: 75 months (per search summary, not verified)
- **sampling_interval**: job-level time series (XDMoD)
- **processing**: anonymized
- **equipment_classes**: —
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: job failures
- **linked_workload_weather**: workload
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Job resource-use and failure data; no power/cooling.
- **channel**: us-labs

#### HPC-JEEP: Energy usage on ARCHER2 and DiRAC COSMA (+ energy-based charging dataset) (`epcc-archer2-hpc-jeep`)

- **tier**: 3
- **status**: Probable
- **verification**: 2026-11-27: opened records; streamed first 4 MB of WP1 tar.gz: README.md, ARCHER2/ProjectAreas.csv, raw_data/, analysed_data/, scua/ tool.
- **operator_facility**: EPCC, ARCHER2, Advanced Computing Facility, Edinburgh
- **country**: United Kingdom
- **facility_type**: HPC
- **cooling_architecture**: —
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/7128646; https://zenodo.org/api/records/7701495; https://zenodo.org/api/records/7788498
- **doi**: 10.5281/zenodo.7128646; 10.5281/zenodo.7701495
- **access_friction**: —
- **license_terms**: CC-BY-4.0
- **format**: tar.gz with CSV (Slurm accounting extracts) + SCUA analysis tool
- **total_size**: 185,294,175 B (WP1); 42,872,413 B (WP2)
- **time_span**: not determined (2022)
- **sampling_interval**: per job (Slurm ConsumedEnergy)
- **processing**: aggregated
- **equipment_classes**: —
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: WP1 tar.gz 185 MB
- **synthetic_model_value**: Job-level energy only; no cabinet/cooling series.
- **channel**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| job | Slurm accounting energy per job step | J/kWh | per README; raw_data/analysed_data dirs |

#### MIT Supercloud HPCA'22 GPU trace sample (dcgm, nvidia_smi) (`mit-supercloud-hpca22`)

- **tier**: 3
- **status**: Probable
- **verification**: Read README and S3 key sizes 2026-11-27
- **operator_facility**: MIT LLSC TX-GAIA
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: not stated
- **access_mode**: download
- **urls**: https://mit-supercloud-dataset.s3.amazonaws.com/2022-hpca/README.md
- **doi**: —
- **access_friction**: none (public S3)
- **license_terms**: README terms: use only for the analysis outlined in the HPCA'22 paper; no extrapolation beyond it (restrictive)
- **format**: CSV
- **total_size**: nvidia_smi.csv 44.2 GB; dcgm.csv 14.5 MB; scheduler_data.csv 73 MB
- **time_span**: not stated
- **sampling_interval**: nvidia_smi 100 ms
- **processing**: anonymized
- **equipment_classes**: GPU, unknown
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: scheduler_data
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: dcgm.csv (14.5 MB)
- **synthetic_model_value**: Use terms restrict synthetic model training; low value.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| GPU power/usage | dcgm.csv per-GPU power consumption and resource usage (column names not inspected) | — | — |

#### NLR HPC Eagle Jobs Data and Additional Energy Metrics (`nlr-eagle-jobs-energy`)

- **tier**: 3
- **status**: Probable
- **verification**: Opened OpenEI submission 8642 JSON-LD 2026-11-27
- **operator_facility**: NLR ESIF, Eagle
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Warm-water liquid cooling
- **access_mode**: download
- **urls**: https://data.openei.org/submissions/8642
- **doi**: —
- **access_friction**: Files on data.nlr.gov/system/files/295/ (503 maintenance)
- **license_terms**: CC BY 4.0
- **format**: zipped Hive Parquet + datacard.md
- **total_size**: ~13.8 M rows, 62 variables
- **time_span**: 2018-11 to 2024-06
- **sampling_interval**: per job
- **processing**: anonymized (hashed user/account/name), derived columns
- **equipment_classes**: job records, 13.8M
- **finest_granularity**: node
- **topology**: node lists per job
- **events_alarms_faults**: job states incl. NODE_FAIL
- **linked_workload_weather**: workload
- **quality_problems**: non-_tz timestamps off by 1 h across DST
- **sample**: —
- **smallest_useful_subset**: esif.hpc.eagle.job-anon.zip partitions for one month
- **synthetic_model_value**: Job trace aligned with node power dataset for workload-driven load synthesis.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| node energy | node_energy_total_watt_hours | Wh | from iLO |
| GPU energy | gpu0_energy_total_watt_hours, gpu1_energy_total_watt_hours | Wh | from Ganglia |
| CPU energy est | cpu_energy_tdp_estimated_max/used_watt_hours | Wh | TDP-based estimate |
| scheduling | job_id, partition, state_simple, submit_time_tz, start_time_tz, end_time_tz, queue_wait, nodes_req/used ... | — | — |

#### NLR HPC Kestrel Jobs Data (`nlr-kestrel-jobs`)

- **tier**: 3
- **status**: Probable
- **verification**: Opened OpenEI submission 8643 JSON-LD 2026-11-27
- **operator_facility**: NLR ESIF, Kestrel (HPE Cray EX)
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Warm-water liquid cooling
- **access_mode**: download
- **urls**: https://data.openei.org/submissions/8643
- **doi**: —
- **access_friction**: Files on data.nlr.gov/system/files/302/ (503 maintenance)
- **license_terms**: CC BY 4.0
- **format**: zipped Hive Parquet + datacard.md
- **total_size**: ~11 M rows, 50 variables
- **time_span**: 2023-08 to 2025-12
- **sampling_interval**: per job
- **processing**: anonymized
- **equipment_classes**: job records, 11M
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: job states
- **linked_workload_weather**: workload
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: one month partition
- **synthetic_model_value**: Recent job trace with per-job energy for workload modelling.
- **channel**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| energy | consumed_energy_raw_joules, consumed_energy_raw_watt_hours, cpu_energy_tdp_estimated_max/used_watt_hours | J / Wh | Slurm ConsumedEnergyRaw |

#### NREL HPC Eagle Jobs Data (3 months with derived power) (`nlr-eagle-jobs-2020`)

- **tier**: 3
- **status**: Probable
- **verification**: Opened OpenEI submission 8213 JSON-LD 2026-11-27
- **operator_facility**: NREL ESIF, Eagle
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: Warm-water liquid cooling
- **access_mode**: download
- **urls**: https://data.openei.org/submissions/8213
- **doi**: —
- **access_friction**: Files on data.nlr.gov/system/files/152/ (503)
- **license_terms**: CC BY 4.0
- **format**: JSON bz2, one month per file
- **total_size**: not stated
- **time_span**: 2019-12, 2020-04, 2020-08
- **sampling_interval**: per job
- **processing**: anonymized, derived power
- **equipment_classes**: —
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: workload
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: anon_jobs_2020-08.json.bz2
- **synthetic_model_value**: Small job trace with per-job power characterization.
- **channel**: us-labs

#### Off-Grid Cloud Data Center Renewable Forecasting Dataset (EQCAM) (`offgrid-cloud-dc-oslo-eqcam`)

- **tier**: 3
- **status**: Probable
- **verification**: 2026-11-27: opened Zenodo API record only.
- **operator_facility**: 'National University Hospital Energy Innovation Center (NUHEIC), Oslo' (as stated)
- **country**: Norway
- **facility_type**: other
- **cooling_architecture**: —
- **access_mode**: download
- **urls**: https://zenodo.org/api/records/17711914
- **doi**: 10.5281/zenodo.17711914
- **access_friction**: —
- **license_terms**: not stated
- **format**: zip
- **total_size**: 60,406,196 B
- **time_span**: 2022-02-03..2025-07-03 (per description)
- **sampling_interval**: 10 min (per description)
- **processing**: raw
- **equipment_classes**: —
- **finest_granularity**: facility
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: Provenance unclear (creator is an organisation name not otherwise verified; many derived/forecast labels) - possibly synthetic; no license
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Treat with caution until provenance confirmed.
- **channel**: europe-hpc

| Class | Native name | Unit | Notes |
|---|---|---|---|
| DC | IT load, total system load, cooling power consumption, PUE, inlet/outlet temperature, fan speed | not stated | per description; plus derived forecasting labels |

#### Opcore (ex-Scaleway Datacenter) live PUE/WUE dashboards for PAR2 (DC2), PAR3 (DC3), PAR5 (DC5) (`opcore-scaleway-live-pue`)

- **tier**: 3
- **status**: Probable
- **verification**: 2026-11-27: Scaleway environmental page read (links + 2024 indicators); PAR2/3/5 dashboard HTML shells opened (200), config.json not retrievable; then banned (403).
- **operator_facility**: Opcore SAS (formerly Scaleway Datacenter / online.net); Paris-area DC2, DC3, DC5
- **country**: FR
- **facility_type**: colo
- **cooling_architecture**: DC2 chilled water; DC3 per Scaleway page (truncated); DC5 adiabatic/free cooling per Scaleway history (not re-verified)
- **access_mode**: dashboard
- **urls**: https://www.scaleway.com/en/environmental-leadership/; https://pue.dc5.opcore.eu/en/; https://pue.par5.opcore.com/en/; https://pue.par3.opcore.com/en/; https://pue.par2.opcore.com/en/
- **doi**: —
- **access_friction**: Old hosts pue.dc5.scaleway.com, pue.dc2.scaleway.com, pue.online.net are unreachable (proxy 502 connect_unreachable). Scaleway page links pue.dcN.opcore.eu which redirect to pue.parN.opcore.com. Page HTML loads data from ./config.json; all asset/config paths returned the HTML shell, then after ~12 requests the site returned 403 'You got banned permanently from this server.' to this session's egress IP. Data endpoint not inspected.
- **license_terms**: not stated
- **format**: HTML + Chart.js; JSON config (not retrieved)
- **total_size**: unknown
- **time_span**: page shows 'Historical Telemetry' with period buttons and 'Annualized TTM' banner; span unknown
- **sampling_interval**: page claims real-time readings ('Last reading' badge); interval unknown
- **processing**: aggregated
- **equipment_classes**: facility, 3 sites
- **finest_granularity**: facility
- **topology**: none
- **events_alarms_faults**: none
- **linked_workload_weather**: historically outdoor temperature/humidity alongside PUE (per search snippet of pue.online.net; not verified)
- **quality_problems**: Endpoint not inspected; anti-bot ban
- **sample**: —
- **smallest_useful_subset**: From a normal browser, capture the config.json and history request made by https://pue.par5.opcore.com/en/ (one-year view) — do not script repeated requests (site bans).
- **synthetic_model_value**: Possibly the only public live facility-PUE time series from a colo with history; useful for facility overhead vs weather if the history endpoint is retrievable.
- **channel**: operators-vendors

| Class | Native name | Unit | Notes |
|---|---|---|---|
| PUE | real-time metrics grid (names in config.json, not seen) | ratio | Scaleway 2024 annual: DC2 1.45, DC3 1.39, DC5 1.25 (PUE); historically page also showed outdoor temp/RH |

#### ARCHER2 compute cabinet power (Graphite/Grafana) (`epcc-archer2-cabinet-power`)

- **tier**: 3
- **status**: Unconfirmed
- **verification**: 2026-11-27: web search; opened CUG2023 slides pres112s2.pdf: 'Power draw of all compute cabinets (Mountain) is logged into a Graphite database and visualized using Grafana', mean 3220 kW; cabinet power is logged to Graphite and shown in Grafana; no public dataset found on Zenodo or archer2.ac.uk.
- **operator_facility**: EPCC, ARCHER2
- **country**: United Kingdom
- **facility_type**: HPC
- **cooling_architecture**: —
- **access_mode**: request
- **urls**: https://cug.org/proceedings/cug2023_proceedings/includes/files/pres112s2.pdf
- **doi**: —
- **access_friction**: internal only; contact EPCC (ARCHER2 service)
- **license_terms**: not stated
- **format**: —
- **total_size**: —
- **time_span**: —
- **sampling_interval**: —
- **processing**: raw
- **equipment_classes**: —
- **finest_granularity**: rack
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Would be tier 2 cabinet-level power if released.
- **channel**: europe-hpc

#### Meta (Facebook) Prineville / Forest City near-real-time PUE & WUE dashboards (2013-) (`meta-pue-wue-dashboards`)

- **tier**: 3
- **status**: Unconfirmed
- **verification**: 2026-11-27: opened Meta data center and sustainability pages (no PUE dashboard), OCP blog 403, GitHub repo 403 (session policy).
- **operator_facility**: Meta Platforms; Prineville OR, Forest City NC
- **country**: US
- **facility_type**: hyperscale
- **cooling_architecture**: direct evaporative / outside-air (per Meta historic OCP designs; not re-verified)
- **access_mode**: dashboard
- **urls**: https://datacenters.atmeta.com/; https://sustainability.atmeta.com/data-centers/; https://www.opencompute.org/blog/a-new-way-to-report-pue-and-wue; https://github.com/facebookarchive/pue-wue-dashboards
- **doi**: —
- **access_friction**: No dashboard link or PUE figures found on datacenters.atmeta.com or sustainability.atmeta.com (text search for PUE/WUE returned nothing); OCP blog returned 403 (site-side); github.com path returned 403 (account/session policy, not a network block; repo contents not checked via raw.githubusercontent.com because no file path is known).
- **license_terms**: not stated
- **format**: unknown
- **total_size**: unknown
- **time_span**: 2013 launch per press (search snippets only)
- **sampling_interval**: near-real-time per 2013 press (not verified)
- **processing**: aggregated
- **equipment_classes**: facility, 2
- **finest_granularity**: facility
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: historic dashboards reportedly showed outdoor temp/RH (press, not verified)
- **quality_problems**: Likely retired
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Low unless an archived copy of the dashboard back-end data exists.
- **channel**: operators-vendors

#### NCAR-Wyoming Supercomputing Center facility energy/cooling monitoring (`ncar-nwsc-facility`)

- **tier**: 3
- **status**: Unconfirmed
- **verification**: Web search + attempted opensky.ucar.edu/islandora/object/siparcs:140 (Cloudflare turnstile) 2026-11-27
- **operator_facility**: NCAR NWSC, Cheyenne WY
- **country**: USA
- **facility_type**: HPC
- **cooling_architecture**: evaporative / cooling towers with economization (design docs)
- **access_mode**: request
- **urls**: —
- **doi**: —
- **access_friction**: No public dataset found; opensky.ucar.edu record behind Cloudflare challenge
- **license_terms**: —
- **format**: —
- **total_size**: —
- **time_span**: —
- **sampling_interval**: 15 min (per OpenSky SIParCS record summary in search results; not opened)
- **processing**: —
- **equipment_classes**: —
- **finest_granularity**: facility
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Unknown.
- **channel**: us-labs

#### ASHRAE RP-1043 centrifugal chiller fault data (third-party figshare re-upload 'Chiller operation data set') (`ashrae-rp1043-chiller-faults-figshare`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Read figshare API metadata, listed zip via range requests, extracted 11000.xlsx and read columns, 2026-11-27
- **operator_facility**: ASHRAE RP-1043 (Comstock & Braun, 90-ton centrifugal chiller lab tests); re-uploaded to figshare
- **country**: US
- **facility_type**: lab
- **cooling_architecture**: water-cooled centrifugal chiller (lab)
- **access_mode**: download
- **urls**: https://api.figshare.com/v2/articles/28435232; https://ndownloader.figshare.com/files/52432007
- **doi**: 10.6084/m9.figshare.28435232.v1
- **access_friction**: none on figshare; official ASHRAE copy is sold by ASHRAE (per search result citing arXiv 2008.08713; not opened)
- **license_terms**: figshare record states CC0, but data originate from ASHRAE-funded project normally sold by ASHRAE — provenance/redistribution rights unclear
- **format**: zip (51 MB) of .xls per test + 11000.xlsx (labeled sample) + 'read me first.xls'
- **total_size**: 72 entries, ~3 MB per xls
- **time_span**: lab test runs (minutes-hours each)
- **sampling_interval**: ~10 s (per RP-1043 literature; not verified)
- **processing**: raw (lab)
- **equipment_classes**: chiller, 1; fault folders: Benchmark Tests (17 normal), Condenser fouling (5), Defective Pilot Valve, Excess oil (6), Multiple faults, Non-condensables (8), Reduced condenser water flow (5), Reduced evaporator water flow (6), Refrigerant leak (5), Refrigerant overcharge (4)
- **finest_granularity**: other
- **topology**: —
- **events_alarms_faults**: fault type and severity per file
- **linked_workload_weather**: —
- **quality_problems**: rights unclear; lab, not field
- **sample**: /home/user/samples/ashrae-rp1043-figshare/11000.xlsx (11000 rows x 17 cols)
- **smallest_useful_subset**: 11000.xlsx (0.95 MB) or one fault folder (~15 MB)
- **synthetic_model_value**: Classic labeled chiller refrigerant/flow/fouling faults for the plant layer.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| chiller | TEI, TEO, TCI, TCO, kW, TEA, TCA, TRE, TRC, TRC_sub, T_suc, Tsh_suc, TR_dis, Tsh_dis, TO_sump, PO_net, label (11000.xlsx subset; full xls have ~60+ channels) | degF, kW, psi | 11000 rows, label int fault class |

#### CSIRO AHU fault-detection dataset (Newcastle office building, AHU9 and AHU10) (`csiro-ahu-fault-dataset`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Blobless git clone (README, LICENSE, file list), downloaded fault-experiments.parquet and AHU9.parquet via media.githubusercontent.com and read the schema, 2026-11-27
- **operator_facility**: CSIRO Energy, 4-storey operational office building, Newcastle
- **country**: Australia
- **facility_type**: other
- **cooling_architecture**: chilled-water and hot-water AHUs (office HVAC, not a data center)
- **access_mode**: download
- **urls**: https://github.com/csiro-energy-systems/ahu-fault-detection-dataset; https://media.githubusercontent.com/media/csiro-energy-systems/ahu-fault-detection-dataset/master/data/AHU9.parquet; https://media.githubusercontent.com/media/csiro-energy-systems/ahu-fault-detection-dataset/master/data/fault-experiments.parquet
- **doi**: —
- **access_friction**: none; files are Git LFS objects, fetch via media.githubusercontent.com or `git lfs pull`
- **license_terms**: Data CC BY-SA 4.0 (share-alike applies to derivatives); code under the CSIRO Open Source Software Licence
- **format**: Parquet
- **total_size**: AHU9.parquet 9.8 MB; AHU10 similar; fault-experiments.parquet small
- **time_span**: AHU9 index 2013-05-01 09:00 to 2015-05-22 17:00; fault experiments April-November 2013
- **sampling_interval**: 30 s
- **processing**: raw BMS trends
- **equipment_classes**: air handling unit, 2
- **finest_granularity**: room
- **topology**: AHU schematics in docs/
- **events_alarms_faults**: 391 labelled fault experiments (AHU, Duration, Magnitude, Fault Type, Fault Name, Start/End Datetime): supply-duct leak, fan-belt slip, stuck/leaking HW and CHW valves, stuck OA/RA dampers, zone sensor offset and failure
- **linked_workload_weather**: outside-air temperature point
- **quality_problems**: units not stated; duplicate column names (.1, .2); faults injected by BMS proxy points, so masked control values
- **sample**: /home/user/samples/csiro-ahu-faults/: AHU9.parquet (457,653 rows x 17 cols, 30 s, 2013-05-01..2015-05-22), fault-experiments.parquet (391 rows)
- **smallest_useful_subset**: curl -LO https://media.githubusercontent.com/media/csiro-energy-systems/ahu-fault-detection-dataset/master/data/AHU9.parquet and .../fault-experiments.parquet (about 10 MB, 2 years incl. the 2013 fault campaign)
- **synthetic_model_value**: Real stuck chilled-water valve and damper faults with exact start/end times and magnitudes on a production BMS at 30 s. A template for planting valve and sensor faults on CRAH points, including how the faults look in supply temperature and fan speed.
- **channel**: github

| Class | Native name | Unit | Notes |
|---|---|---|---|
| AHU | AHU9ahuZoneTemp | not stated (values suggest °C, %, %RH) | — |
| AHU | AHU9ahuAvgZoneTemp | not stated (values suggest °C, %, %RH) | — |
| AHU | AHU9ahuCcValve | not stated (values suggest °C, %, %RH) | — |
| AHU | AHU9ahuHcValve | not stated (values suggest °C, %, %RH) | — |
| AHU | AHU9ahuMaTemp | not stated (values suggest °C, %, %RH) | — |
| AHU | AHU9ahuOaDamper | not stated (values suggest °C, %, %RH) | — |
| AHU | AHU9ahuOaTemp | not stated (values suggest °C, %, %RH) | — |
| AHU | AHU9ahuRaDamper | not stated (values suggest °C, %, %RH) | — |
| AHU | AHU9ahuRaRH | not stated (values suggest °C, %, %RH) | — |
| AHU | AHU9ahuRaTemp | not stated (values suggest °C, %, %RH) | — |
| AHU | AHU9ahuSaTemp | not stated (values suggest °C, %, %RH) | — |
| AHU | AHU9ahuSaTempSP | not stated (values suggest °C, %, %RH) | — |
| AHU | AHU9ahuSaRH | not stated (values suggest °C, %, %RH) | — |
| AHU | AHU9ahuSaFanSpeed | not stated (values suggest °C, %, %RH) | — |
| AHU | AHU9ahuSaPressure | not stated (values suggest °C, %, %RH) | — |

#### CloudSim power package: SPECpower-based server power models + PlanetLab VM CPU utilization traces (`cloudsim-power-models-planetlab`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Cloned repo, listed power/models and planetlab workload dirs, read X5675 power table, 2026-11-27
- **operator_facility**: CLOUDS Lab, University of Melbourne (Cloudslab/cloudsim)
- **country**: AU
- **facility_type**: other
- **cooling_architecture**: n/a
- **access_mode**: download
- **urls**: https://github.com/Cloudslab/cloudsim (git clone --filter=blob:none, commit 703cf19e, 2026-01-10)
- **doi**: —
- **access_friction**: none
- **license_terms**: Apache-2.0 (documentation/src/main/resources/license.txt)
- **format**: Java classes; PlanetLab traces as text files (one VM per file, CPU % per 5 min)
- **total_size**: 10 PlanetLab days, 898-1516 VM files per day
- **time_span**: PlanetLab days 2011-03-03 .. 2011-04-20 (10 days)
- **sampling_interval**: 5 min (CloudSim convention; files not opened)
- **processing**: simulated (models) \| raw (PlanetLab CPU traces, real but workload-only)
- **equipment_classes**: server power model, PowerModelLinear/Sqrt/Square/Cubic + SpecPower models for HP ProLiant ML110 G3/G4/G5, IBM x3250 X3470/X3480, IBM x3550 X5670/X5675
- **finest_granularity**: node
- **topology**: —
- **events_alarms_faults**: none
- **linked_workload_weather**: PlanetLab VM CPU traces
- **quality_problems**: 2008-2011 hardware
- **sample**: —
- **smallest_useful_subset**: modules/cloudsim-examples/src/main/resources/workload/planetlab/<day>/ (one day ~1000 files)
- **synthetic_model_value**: Simple measured load->power curves for converting synthetic utilization to server/outlet power.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| server | PowerModelSpecPowerIbmX3550XeonX5675 power[] = {58.4, 98, 109, 118, 128, 140, 153, 170, 189, 205, 222} at 0-100% load in 10% steps | W | from SPECpower_ssj2008 results |

#### Cold air bypass within contained aisle data centres - experimental bypass measurements (Univ. Leeds) (`leeds-cold-air-bypass`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Opened Leeds repository page, readme.txt, parsed measured_bypass_data.xlsx sheets, 2026-11-27
- **operator_facility**: University of Leeds lab + Digiplex commercial DC (co-funder)
- **country**: UK
- **facility_type**: lab
- **cooling_architecture**: aisle containment (cold aisle), raised floor; bypass leakage tests
- **access_mode**: download
- **urls**: https://doi.org/10.5518/45; https://archive.researchdata.leeds.ac.uk/36/; https://archive.researchdata.leeds.ac.uk/36/1/readme.txt; https://archive.researchdata.leeds.ac.uk/36/2/measured_bypass_data.xlsx
- **doi**: 10.5518/45 (paper 10.1016/j.apenergy.2016.03.076)
- **access_friction**: none (embargo elapsed)
- **license_terms**: CC BY 4.0
- **format**: xlsx
- **total_size**: ~100 kB (3 xlsx)
- **time_span**: one-off experiments, 2015-2016
- **sampling_interval**: n/a (spot air-speed readings)
- **processing**: raw + calculations
- **equipment_classes**: containment leakage / server flow tests, single rack and test DC cube
- **finest_granularity**: rack
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: Not a time series
- **sample**: /home/user/samples/leeds-bypass/measured_bypass_data.xlsx (3 sheets: Bypass data 117x56, Test DC Leakage data 91x53, Repeat readings 97x56)
- **smallest_useful_subset**: all 3 xlsx (<100 kB)
- **synthetic_model_value**: Physical parameters (containment leakage, server fan curves) for calibrating airflow/bypass in a physics prior; not telemetry.
- **channel**: literature-testbeds

| Class | Native name | Unit | Notes |
|---|---|---|---|
| airflow | air speeds; flow rate required through rack (m3/s) = IT power/(dT x cp x rho) | m/s, m3/s | sheets: Bypass data, Test DC Leakage data, Repeat readings |
| server | server system curves (flow vs pressure) | m3/s, Pa | server_system_curves_data.xlsx (not opened) |

#### DMTF Redfish mockups: public-pdu (rack PDU + floor PDU + transfer switch), public-cooling-unit (CDU), public-power-shelf, public-liquid-cooled-server; Redfish schemas PowerDistribution/Outlet/Circuit/CoolingUnit (`dmtf-redfish-mockups-pdu-cdu`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Opened mockups listing page and mockup 1897/1908 pages (200); cloned Redfish-Publications, listed mockup trees, read Outlet A1, Branch A, RackPDU Metrics, CDU, CDU Pump 1, PrimaryFlow sensor and latest CoolingUnit/PowerDistribution/Circuit JSON schemas, 2026-11-27
- **operator_facility**: DMTF Redfish Forum (Redfish-Publications repo, Oct 2026 bundle)
- **country**: international
- **facility_type**: other
- **cooling_architecture**: liquid (CDU primary/secondary loop) mockup
- **access_mode**: download
- **urls**: https://redfish.dmtf.org/redfish/mockups/v1; https://redfish.dmtf.org/redfish/mockups/v1/1897; https://redfish.dmtf.org/redfish/mockups/v1/1908; https://redfish.dmtf.org/redfish/schema_index; https://github.com/DMTF/Redfish-Publications (git clone, commit fa6d23d9, 2026-10-13)
- **doi**: —
- **access_friction**: none; github.com web pages for DMTF/Redfish-Mockup-Server return 403 via session proxy (git clone works)
- **license_terms**: DMTF copyright policy ('Copyright 2014-2026 DMTF', see dmtf.org/about/policies/copyright); Redfish-Publications BSD-3-style per DMTF repos (not re-verified)
- **format**: JSON (Redfish resources, index.json per URI) + CSDL/JSON-schema
- **total_size**: public-pdu 201 files, public-cooling-unit 73, public-power-shelf 114, public-liquid-cooled-server 253; each resource ~0.5-5 KB
- **time_span**: static mock values
- **sampling_interval**: n/a (Sensor SensingInterval 'PT5S' declared)
- **processing**: raw (synthetic values)
- **equipment_classes**: rack PDU, 1 (3 branches A/B/C, 11 outlets A1-A5,B1-B3,C1-C3, 1 mains AC1, outlet group Rack5Storage); floor PDU, 1 (Row1); automatic transfer switch, 1; CDU, 1 (2 pumps, filter, reservoir, primary/secondary coolant connectors, leak detectors); power shelf / busway, 1 each
- **finest_granularity**: outlet
- **topology**: explicit links: Mains -> Branches -> Outlets -> OutletGroups; Facilities/Room237/PowerDomains/Row1 in power-shelf mockup; CDU -> Pumps/Filters/Reservoirs/CoolantConnectors
- **events_alarms_faults**: Status.Conditions with Environmental registry MessageIds (PumpFailed etc.), LogServices entries in CDU mockup
- **linked_workload_weather**: none
- **quality_problems**: synthetic example values; Contoso placeholder vendor
- **sample**: /home/user/samples/redfish-mockups/ (6 JSON resources, 11 KB)
- **smallest_useful_subset**: git clone --filter=blob:none --depth 1 https://github.com/DMTF/Redfish-Publications; git checkout HEAD -- mockups/public-pdu mockups/public-cooling-unit (<1 MB)
- **synthetic_model_value**: Gives a standard, vendor-neutral outlet/branch/mains/CDU object model with explicit topology links to map Haystack points to and to emit Redfish-shaped synthetic telemetry.
- **channel**: tier4
- **also_found_by**: operators-vendors

| Class | Native name | Unit | Notes |
|---|---|---|---|
| rack PDU outlet | Outlet.v1_5_0: Voltage.Reading, PolyPhaseVoltage.Line1ToNeutral, CurrentAmps.Reading, PolyPhaseCurrentAmps.Line1, PowerWatts.{Reading,ApparentVA,ReactiveVAR,PowerFactor}, FrequencyHz, EnergykWh, PowerState, PowerEnabled, RatedCurrentAmps, NominalVoltage, OutletType, Links.BranchCircuit | V, A, W/VA/VAR, Hz, kWh | sample A1: 117.5 V, 1.68 A, 197.4 W, PF 0.99, 60.1 Hz, 36166 kWh |
| rack PDU sensors | /Chassis/PDU/Sensors/{CurrentA1..C3, VoltageA1..C3, PowerA1..C3, EnergyA1..C3, FrequencyA1..A3, CurrentMains1-1..1-3, CurrentMainsNeutral, VoltageAL1L2, VoltageAL1N, PDUPower, CabTemp, Humidity, GroupPowerRack5Storage, GroupEnergyRack5Storage} | Sensor.ReadingUnits | — |
| branch circuit | Circuit schema: CurrentAmps, PolyPhaseCurrentAmps, Voltage, PolyPhaseVoltage, PowerWatts, PolyPhasePowerWatts, EnergykWh, PolyPhaseEnergykWh, FrequencyHz, BreakerState, PowerLoadPercent, UnbalancedCurrentPercent, UnbalancedVoltagePercent, RatedCurrentAmps, CircuitType, PhaseWiringType | A, V, W, kWh, Hz, % | — |
| CDU | /Chassis/CDU/Sensors/{PrimarySupplyTemp, PrimaryReturnTemp, PrimaryDeltaTemp, PrimaryFlow, PrimarySupplyPressure, PrimaryReturnPressure, PrimaryDeltaPressure, PrimaryHeatLoad, Secondary*(same), SystemTemperature, SystemRelativeHumidity}; Controls/Pump1Speed, Pump2Speed; LeakDetectors/Moisture, Overflow; CoolingUnit.v1_6_0 Status.Conditions (e.g. Environmental.1.2.PumpFailed) | PrimaryFlow ReadingType LiquidFlowLPM, ReadingUnits 'L/min' (42), temps Cel, pressure kPa | CoolingEquipmentType enum: CDU, HeatExchanger, ImmersionUnit, RPU (no CRAC/CRAH) |
| enum | PowerEquipmentType: RackPDU, FloorPDU, ManualTransferSwitch, AutomaticTransferSwitch, Switchgear, PowerShelf, Bus, BatteryShelf | — | PowerDistribution schema |

#### EnergyPlus data center example/test IDFs (ElectricEquipment:ITE:AirCooled / LiquidCooled, CRAC, economizer) (`energyplus-datacenter-testfiles`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Blobless clone, searched tree for DataCenter/ITE, fetched 3 IDFs and parsed object types and Output:Variable names; read design/FY2026/NFP_DataCenter_LBL.md (liquid-cooled ITE NFP, Sep 2026 draft), 2026-11-27
- **operator_facility**: NREL/DOE EnergyPlus (github NREL/EnergyPlus, develop @3659eb79, 2026-11-23)
- **country**: US
- **facility_type**: other
- **cooling_architecture**: CRAC DX (incl. pumped DX), CRAH/AHU with airside economizer + chiller, liquid-cooled ITE
- **access_mode**: download
- **urls**: https://github.com/NREL/EnergyPlus (git clone --filter=blob:none, testfiles/); https://raw.githubusercontent.com/NREL/EnergyPlus/develop/LICENSE.txt
- **doi**: —
- **access_friction**: none
- **license_terms**: EnergyPlus BSD-3-clause-style license (redistribution and use permitted with conditions; US Gov rights notice)
- **format**: IDF text (simulation inputs); outputs require running EnergyPlus
- **total_size**: 6 IDFs, 15-162 KB each
- **time_span**: simulation (annual/design days per RunPeriod)
- **sampling_interval**: zone timestep; Output:Variable reported Hourly in examples
- **processing**: simulated
- **equipment_classes**: files, 1ZoneDataCenterCRAC_wApproachTemp, 1ZoneDataCenterCRAC_wApproachTemp_ClassH1, 1ZoneDataCenterCRAC_wPumpedDXCoolingCoil, 1ZoneDataCenterITELiquidCooled, 2ZoneDataCenterHVAC_wEconomizer, 2ZoneDataCenterHVAC_wEconomizer_ClassA1A2; ITE objects, 3 ElectricEquipment:ITE:AirCooled + 1 ElectricEquipment:ITE:LiquidCooled in the 3 inspected files
- **finest_granularity**: room
- **topology**: zones/air loops/plant loops defined in IDF
- **events_alarms_faults**: none
- **linked_workload_weather**: EPW weather file per run; ITE CPU loading schedule
- **quality_problems**: No file named 'DataCenterHighITE' exists in current repo (searched whole tree); simulated only
- **sample**: —
- **smallest_useful_subset**: git show HEAD:testfiles/<name>.idf for the 6 files (<500 KB) + an EPW; run EnergyPlus to generate series
- **synthetic_model_value**: Calibratable room-level CRAC/ITE physics to generate synthetic CRAC power/supply-air/ITE-inlet series under weather and load schedules.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| ITE (air) | ITE CPU Electricity Rate, ITE Fan Electricity Rate, ITE Air Mass Flow Rate, ITE Standard Density Air Volume Flow Rate, ITE Air Inlet Dry-Bulb/Dewpoint Temperature (+ Above/Below Operating Range Time/Difference), ITE UPS Electricity Rate | W, kg/s, m3/s, C, hr | Output:Variable names |
| ITE (liquid) | ITE Liquid Cooled CPU Electricity Rate, ITE Liquid Cooled Fan Electricity Rate, ITE Liquid Cooled Heat Transfer to Liquid Loop Rate, ITE Liquid Cooled Air Heat Gain to Zone Rate, ITE Liquid Cooled Total Electricity Rate | W | — |
| CRAC | CRAC total system Power, CRAC Net Sensible Capacity, CRAC SCOP (EMS output vars), Cooling Coil Total/Sensible/Latent Cooling Rate, Cooling Coil Electricity Rate, Fan Electricity Rate | W, - | — |
| plant | Chiller Evaporator Inlet/Outlet Temperature, Chiller Condenser Inlet/Outlet Temperature, Chiller Evaporator Cooling Rate, Facility Total HVAC Electricity Demand Rate | C, W | — |

#### ExaDigiT digital twin (RAPS power/scheduling simulator, AutoCSM, datacenterCoolingModel, POWER9CSM FMUs) incl. RAPS dataloader index (`exadigit-raps-and-cooling-models`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Listed ExaDigiT GitLab group via API, read RAPS README + all 13 dataloader source files + mit_supercloud cli/download, READMEs of datacenterCoolingModel/POWER9CSM/AutoCSM, 2026-11-27
- **operator_facility**: Oak Ridge National Laboratory (OLCF) - ExaDigiT group on code.ornl.gov
- **country**: US
- **facility_type**: HPC
- **cooling_architecture**: warm-water direct liquid cooling, CDU -> HTW/CTW loops, cooling towers, EHX (Frontier); Summit/Marconi100/Lassen POWER9 models
- **access_mode**: download
- **urls**: https://code.ornl.gov/exadigit/raps; https://code.ornl.gov/api/v4/groups/exadigit/projects; https://code.ornl.gov/api/v4/projects/15124/repository/tree?path=raps/dataloaders; https://code.ornl.gov/api/v4/projects/15129/repository/files/README.md/raw?ref=main; https://code.ornl.gov/api/v4/projects/18493/repository/files/README.md/raw?ref=main; https://code.ornl.gov/api/v4/projects/15787/repository/files/README.md/raw?ref=main; https://www.osti.gov/doecode/biblio/127899
- **doi**: 10.11578/dc.20240627.4
- **access_friction**: none (public GitLab, API works; github.com/ExaDigiT web 403 via proxy); Modelica models need commercial Dymola to rebuild FMUs; pregenerated license-free FMUs provided (POWER9CSM fmus/lassen.fmu, marconi100.fmu, summit.fmu)
- **license_terms**: dual Apache-2.0 / MIT (LICENSE-APACHE, LICENSE-MIT in each repo)
- **format**: Python package (RAPS), Modelica libraries + FMUs, JSON input specs
- **total_size**: code repos; RAPS 11 projects in group
- **time_span**: simulation
- **sampling_interval**: RAPS default 1-15 s ticks (input_04-07-24.csv uses 15 s)
- **processing**: simulated
- **equipment_classes**: CDU (simulated), 25 CDUs for Frontier model (power[1..25] inputs); cooling towers / pumps / EHX (simulated), Frontier CEP; node/rectifier power model, per system config (config/*.yaml: frontier, summit, lassen, marconi100, fugaku, adastraMI250, aurora, bluewaters, gcloudv2, kestrel, perlmutter, selene, lumi, setonix, mit_supercloud, philly, ...)
- **finest_granularity**: node
- **topology**: system configs map nodes->racks->CDUs (frontier.yaml etc.); datacenterCoolingModel input_specification_frontier_test.json
- **events_alarms_faults**: none
- **linked_workload_weather**: job traces via dataloaders; weather via open-meteo (README)
- **quality_problems**: Frontier telemetry itself is not public (frontier.py: 'Frontier telemetry data is not publicly available')
- **sample**: —
- **smallest_useful_subset**: git clone https://code.ornl.gov/exadigit/raps.git ; POWER9CSM/fmus/*.fmu for runnable cooling models
- **synthetic_model_value**: Physics-based power->cooling (CDU/CEP) simulator with validated Frontier model; can generate synthetic CDU/plant series driven by job traces and weather. Dataloader index (in log) names the open job/power datasets: PM100 (zenodo 10127767), F-DATA (zenodo 11467483), Adastra MI250 (zenodo 14007065), LAST/Lassen (github LLNL/LAST), MIT SuperCloud (s3 mit-supercloud-dataset/datacenter-challenge/202201/), Frontier job-centric (doi 10.13139/OLCF/3013979), Blue Waters (databank.illinois.edu IDB-2921318), Aurora DIM_JOB_COMPOSITE (reports.alcf.anl.gov), Philly (msr-fiddle/philly-traces), Google cluster v2, NREL Kestrel (path only).
- **channel**: tier4
- **also_found_by**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| cooling model inputs | power[1]..power[25] (CDU heat load, W), OA Wetbulb Temp | W, C | input_synthetic_data.csv is synthetic; input_04-07-24.csv derived from real CEP heat load (see separate record exadigit-frontier-cep-20240407) |

#### FieldServer FS-8700-125 Stulz driver manual (Stulz monitoring protocol point list) (`stulz-fieldserver-driver-points`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Downloaded PDF, extracted text, read point table, 2026-11-27
- **operator_facility**: Sierra Monitor / MSA FieldServer (hosted by Chipkin)
- **country**: US
- **facility_type**: other
- **cooling_architecture**: Stulz CRAC (C6000 controller)
- **access_mode**: download
- **urls**: https://cdn.chipkin.com/assets/uploads/2021/Jul/FS-8700-125%20-%20Stulz%20-%20Manual_21-18-06-33.pdf
- **doi**: —
- **access_friction**: none
- **license_terms**: vendor copyright; not stated
- **format**: PDF
- **total_size**: 768 KB
- **time_span**: n/a
- **sampling_interval**: n/a
- **processing**: raw
- **equipment_classes**: CRAC, Stulz C6000 units
- **finest_granularity**: other
- **topology**: —
- **events_alarms_faults**: alarm bits in table
- **linked_workload_weather**: —
- **quality_problems**: Stulz proprietary protocol v1.7, C6000 only
- **sample**: —
- **smallest_useful_subset**: n/a
- **synthetic_model_value**: Compact Stulz CRAC point set (supply/return/outside air, setpoints, fan speed) complementing Stulz-WIB8000-MIB.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| CRAC | rat Return air temperature (Float, C); sat Supply air temperature; rah/sah return/supply air humidity %; oat/oah outside air temp/humidity; wt Water temperature; ssat Setpoint Supply Air Temperature (10..35 C); ssah; ssrt Setpoint Room Temperature; rfs1-3 Read Fan Speed %; m1fss..m6fss module fan speed setpoint %; tss/hss setpoint shift; bits: Compressor 1, Humidification 1, Dehumidification 1 ... | C, % | — |

#### LBNL Fault Detection and Diagnostics Data Sets (RTU, SD-AHU, DD-AHU, FPU/VAV, FCU, chiller plant, boiler plant; labeled faults) (`lbnl-fdd-datasets`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Resolved DOI -> OEDI 5763; parsed faultdetection.lbl.gov data + dataset pages; listed FCU, chiller-plant and RTU zips via HTTP range on central directory and extracted heads of FCU_FaultFree, ChillerPlant, Field RTU Site1_Unfaulted, 2026-11-27
- **operator_facility**: LBNL with PNNL, NREL, ORNL, Drexel (DOE BTO)
- **country**: US
- **facility_type**: other
- **cooling_architecture**: commercial building HVAC (non-DC): chiller plant with 3 chillers/3 cooling towers/primary-secondary CHW, AHUs, RTUs, FCUs
- **access_mode**: download
- **urls**: https://doi.org/10.25984/1881324; https://data.openei.org/submissions/5763; https://faultdetection.lbl.gov/data/; https://faultdetection.lbl.gov/dataset/rtu/; https://faultdetection.lbl.gov/dataset/simulated-chiller-plant/; https://faultdetection.lbl.gov/dataset/simulated-sd-ahu/; https://fdddata.lbl.gov/data/Simulated_LBNL_FDD_Data_Sets_FCU/LBNL_FDD_Data_Sets_FCU.zip; https://fdddata.lbl.gov/data/Simulated_LBNL_FDD_Data_Sets_Chiller_Plant/LBNL_FDD_Data_Sets_Chiller_Plant.zip; https://fdddata.lbl.gov/data/Simulated_LBNL_FDD_Data_Sets_RTU/LBNL_FDD_Data_Sets_RTU.zip
- **doi**: 10.25984/1881324
- **access_friction**: none; very large zips (FCU 531 MB, chiller plant 1.57 GB, RTU 306 MB) — use HTTP range to extract single members
- **license_terms**: Creative Commons Attribution 4.0 unless otherwise noted (OEDI page)
- **format**: zip of CSV (one CSV per fault/severity + fault-free), PDF documentation, Brick .ttl
- **total_size**: FCU 50 CSVs x ~84 MB; chiller plant 24 CSVs x ~430 MB; RTU 84 CSVs (field, ORNL lab, simulated)
- **time_span**: simulated sets 1 year (2018); RTU field 2021-08 (1-183 days); ORNL RTU Fall 2020-Winter 2022 seasonal tests
- **sampling_interval**: 1 min (FCU, chiller plant, field RTU seen)
- **processing**: simulated (EnergyPlus/Modelica, HVACSIM+) \| raw (lab and field RTU)
- **equipment_classes**: chiller plant, 3 chillers, 3 cooling towers, primary + secondary CHW pumps; 23 fault files (bypass leakage/stuck, chiller bias/fouling, cooling tower bias/fouling/PI, secondary CHW pressure bias) + fault-free; FCU, 17 faults, 49 CSVs; RTU, 5 RTUs, 10 faults (Field RTU Site1/Site2, ORNL_RTU, Simulated RTU); AHU/VAV/boiler, SD-AHU 5 faults, DD-AHU 15, FPU 10, boiler 5
- **finest_granularity**: other
- **topology**: Brick .ttl semantic models per set
- **events_alarms_faults**: ground-truth fault labels by file (fault type + severity) and fault-free baselines
- **linked_workload_weather**: OA_TEMP / OA_TEMP_WB columns
- **quality_problems**: mostly simulated; non-DC buildings
- **sample**: /home/user/samples/lbnl-fdd-fcu/FCU_FaultFree_head.csv (6129 rows 1-min, 30 cols), /home/user/samples/lbnl-fdd-chiller/ChillerPlant_head.csv (360 rows, 78 cols), /home/user/samples/lbnl-fdd-rtu/Field_Site1_Unfaulted_head.csv (708 rows, 26 cols)
- **smallest_useful_subset**: Chiller plant: ChillerPlant.csv (fault-free) + 1-2 fault files, each ~430 MB uncompressed (~150 MB compressed); range-extract with zip central directory; first 20160 rows = 2 weeks.
- **synthetic_model_value**: Labeled fault signatures (sensor bias, fouling, stuck valves/dampers, bypass leakage) on a chiller plant and air-side units to teach a synthetic model fault injection for CHW/CRAH-like points.
- **channel**: tier4
- **also_found_by**: us-labs

| Class | Native name | Unit | Notes |
|---|---|---|---|
| chiller plant | CHL_POW_1..3, CHL_SW_TEMP_n, CHL_RW_TEMP_n, CHL_CW_FLOW_n, CHL_CD_FLOW_n, CHL_SWCD_TEMP_n, CHL_RWCD_TEMP_n, CHL_COMP_SPD_CTRL_n, CHL_STA_n, CT_FAN_SPD_n, CT_POW_n, CT_FLOW_n, CT_SW_TEMP_n, CT_RW_TEMP_n, CT_SW_TEMPSPT, CWL_PRI_SW_TEMP, CWL_PRI_SW_TEMPSPT, CWL_PRI_CW_FLOW, CWL_PRI_PM_POW_n, CWL_SEC_DP, CWL_SEC_DPSPT, CWL_SEC_LOAD, CWL_SEC_PM_SPD_n, CWL_SEC_PM_STA_n, CWL_SEC_SW_TEMP, CWL_SEC_RW_TEMP, CDWL_SW_TEMP, CDWL_RW_TEMP, CDWL_PM_POW_n, OA_TEMP, OA_TEMP_WB, TWV_CTRL (78 cols) | per PDF (temps degF, flow gpm, power kW inferred) | ChillerPlant.csv fault-free, 2018-01-01 01:00 start, 1-min |
| FCU | FCU_CTRL, FAN_CTRL, RM_TEMP, RMCLGSPT, RMHTGSPT, FCU_MAT, FCU_DAT, FCU_RAT, FCU_CVLV, FCU_CVLV_DM, FCU_CLG_GPM, FCU_CLG_EWT, FCU_CLG_RWT, FCU_HVLV, FCU_HTG_GPM, FCU_DA_CFM, FCU_OA_CFM, FCU_DMPR, FCU_SPD, FCU_OAT, FCU_*_HUMD (30 cols) | degF, gpm, cfm, fraction | FCU_FaultFree.csv from 01/01/2018 00:00, 1-min |
| RTU (field, real) | RTU_COMP_WATT, RTU_SA_FAN_WATT, RTU_TOT_WATT, RTU_SA_TEMP, RTU_RA_TEMP, RTU_MA_TEMP, RTU_OA_TEMP, RTU_*_HUM, RTU_SA_FLOW, RTU_REFG_SUCT/DISC_PRES_1/2, RTU_REFG_SUCT/DISC/COND_TEMP_1/2, RTU_LA_COND_TEMP, ZA_TEMP, ZA_HUM (26 cols) | W, degC, %RH (values ~20-30 C) | Field RTU/Site1_Unfaulted.csv from 2021-08-10 00:00, 1-min |

#### LibreNMS test fixtures: tests/snmpsim/*.snmprec + tests/data/*.json (real SNMP walks of PDUs, UPS, cooling units, env monitors) (`librenms-test-fixtures`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Blobless clone, enumerated tree, classified 2120 test stems; opened raritan-pdu_px3.json/.snmprec, apc_inrow-rc.json, stulz_wib8000.json, liebert.json, sentry4_switched.json, vertiv-pdu_imd5.json, eatonpdu_epdu.json and parsed sensors, 2026-11-27
- **operator_facility**: LibreNMS project (contributed walks from many users' devices, anonymized)
- **country**: international
- **facility_type**: other
- **cooling_architecture**: n/a (device snapshots incl. APC InRow RC/DX, Stulz WIB8000 CRAC (9 units incl. free-cooling/CW valves), Rittal LCP, Carel pCOWeb chillers, Liebert, Uniflair, Dantherm, SpectraCool)
- **access_mode**: download
- **urls**: https://github.com/librenms/librenms (git clone --filter=blob:none, commit f015443727d7, 2026-11-27); https://raw.githubusercontent.com/librenms/librenms/master/tests/data/stulz_wib8000.json; https://raw.githubusercontent.com/librenms/librenms/master/LICENSE.txt
- **doi**: —
- **access_friction**: none (public git). github.com web UI and api.github.com return 403 via session proxy for unattached repos; git clone + raw.githubusercontent.com work.
- **license_terms**: GPL-3.0 (LibreNMS LICENSE.txt); fixtures are part of repo, redistribution under GPLv3
- **format**: .snmprec (snmpsim: OID\|type\|value per line) + LibreNMS JSON (discovery/poller module output incl. sensors[] with sensor_oid, divisor, multiplier, current value, limits)
- **total_size**: tests/snmpsim 2118 files, tests/data 1527 files (whole repo tree 17819 files); individual fixtures ~1 KB-1 MB
- **time_span**: single snapshot per device (no time series)
- **sampling_interval**: n/a (one walk)
- **processing**: raw\|anonymized
- **equipment_classes**: rack PDU, 74 fixture variants (snmprec 74 / json 70): raritan-pdu x5 (px2,px2-temp,px3,px4), sentry3 x4, sentry4 x4, apc rPDU/rPDU2 x11 (ap7900b, ap7998b, ap8853, ap8959eu3, apdu9959eu3, isx-pdu, masterswitch x2, metered-rack, switched-rack, apc-cpdu), eatonpdu x4 + mgepdu, vertiv-pdu x4 (gthd, imd5, mg02e4w1, mn03edr1) + geist-pdu, gude-epc x4 + gude-esb x4, panduit x4, schleifenbauer x3, enlogic x2, hpe-ipdu/mapdu x2/pdumm, cyberpower_pdu81005, ipoman, dell-rpdu, atenpdu, chatsworth, conteg, digipower, fs-net, ict-pdu x2, iboot, planet-pdu, poweralert_pdu x2, rittal-cmc-iii pdu-controller, rnx-updu, ts-bspdu, wti x2. No NETIO or Legrand fixtures found.; UPS, 77 variants (apc x17, eaton/mge x21, cyberpower x5, generex x8, delta x4, liebert apm/gxt5/mph2, huawei, socomec, riello-netagent, powerwalker, NUT/apcupsd via linux, ...); ATS/STS, 3; DC power/rectifier, 21 (eltek/enexus, eaton sc200/300, huawei smu, vertiv-dcs, delta orion); cooling unit (CRAC/in-row/LCP/chiller), 18 (apc-inrow, apc_inrow-dx, apc_inrow-rc, apc_airfm, apc_uniflair-sp, liebert x3 (web485, weblbds), stulz_wib8000, rittal-lcp x2, pcoweb x4 incl. rittal-lcp-3311 & rittalchiller, dantherm-os, spectracool, dell-rcs); environment monitor (temp/RH/leak/door), 53 (akcp x9, netbotz x5, avtech x6, geist-watchdog x2, hwg x6, rittal-cmc x5, raritan-emx, nti x4, sensatronics x2, ...)
- **finest_granularity**: outlet
- **topology**: per-device only (inlet->branch/OCP->outlet structure visible in OIDs; daisychain variants eatonpdu_daisychain)
- **events_alarms_faults**: current alarm/state sensors and threshold limits per sensor (sensor_limit/limit_warn); no event history
- **linked_workload_weather**: none
- **quality_problems**: one point in time; serials/IPs anonymized; some fixtures are OS-detection only (e.g. sentry4_switched.json, vertiv-pdu_imd5.json, eatonpdu_epdu.json contain only os module, no sensors) - use .snmprec for those; LibreNMS 'sensor_current' sometimes raw pre-divisor
- **sample**: /home/user/samples/librenms-test-fixtures/ (8 files, 1.3 MB): raritan-pdu_px3.json (184 sensors, 24 outlets), stulz_wib8000.json (221 sensors, 9 CRAC units), apc_inrow-rc.json (33 sensors), liebert.json (21), single snapshot
- **smallest_useful_subset**: Not a time series. Useful subset: git clone --filter=blob:none --no-checkout --depth 1 https://github.com/librenms/librenms then git show HEAD:tests/data/<stem>.json for the ~145 PDU + cooling stems listed (est. <15 MB).
- **synthetic_model_value**: Gives real per-outlet/inlet/branch value magnitudes, limits and point inventories (names, OIDs, scaling) for ~74 PDU and 18 cooling-unit models, ideal for templating Haystack points and sanity-checking synthetic value ranges; no dynamics.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| rack PDU | PDU2-MIB measurementsOutletSensorValue .1.3.6.1.4.1.13742.6.5.4.3.1.4.<pdu>.<outlet>.<sensorType> (sensorType 1 rmsCurrent,4 rmsVoltage,5 activePower,7 powerFactor,8 activeEnergy,14 onOff,23 frequency) | LibreNMS-normalized: A (div 1000), V, W, kWh (div 1000 of Wh), PF %, Hz (div 10) | raritan-pdu_px3.json: 184 sensors = 24 outlets + inlet I1 x (current, voltage, power, kWh, PF, freq, state) + 2 rack temp probes 'R03 Inlet Temperature' 23.1 C / 'R03 Outlet Temperature' 29.8 C + door/lock contacts; inlet 7.467 A / 1665 W / 74057.676 kWh; outlet 1 0.633 A / 143 W; limits included |
| rack PDU | PDU2-MIB measurementsInletSensorValue .1.3.6.1.4.1.13742.6.5.2.3.1.4.<pdu>.<inlet>.<type> | as above | inlet totals |
| rack PDU / external sensor | PDU2-MIB measurementsExternalSensorValue .1.3.6.1.4.1.13742.6.5.5.3.1.4.<pdu>.<sensor> | degree C (div 10) | rack inlet/outlet temp probes |
| in-row cooling (APC InRow RC) | PowerNet-MIB airIRRCUnitStatus* .1.3.6.1.4.1.318.1.1.27.1.4.1.2.1.3.1.<n>: Supply Air Temperature(.2), Return Air Temperature(.4), Dew Point(.8), Cool Demand(.9), Cool Output(.10), Airflow(.11), Fan Speed(.12), Rack Inlet Temperature 1-4; .27.1.6.1.2.1.3.1.4/.6/.8 Entering/Leaving/Coil Chilled Water Temperature; state: Operating Mode, Active Flow Control, Leak Detector 1-4, Output 1-4 State | temp 0.1 C raw (div 10), airflow CFM, fan %, cool output/demand 0.1 kW | apc_inrow-rc.json: 33 sensors |
| CRAC (Stulz WIB8000, 9 units) | Stulz-WIB8000-MIB .1.3.6.1.4.1.29462.10.2.1.1...: unitReturnAirTemperature 'return temp', unitSupplyAirTemperature 'supply temp', 'Setpoint Air Temperature', 'outside air temp', unitReturnAirHumidity/unitSupplyAirHumidity, 'Setpoint Humidity', 'Water In/Out Temperature Primary/Secondary', waterFlowVolumeB, 'condensation pressure', 'fan speed' %, 'Freecooling Valve Opening' %, 'GE/CW Valve 1/2 Opening' %, compr1Running, fan1Running, humidifier1Running, dehumidificationRunning, unitOnOff, generalError, busalarm | temp C (div 10), RH % (div 10), %, pressure (mult 10), flow (div 3 mult 50) | stulz_wib8000.json: 221 sensors, 9 units UNIT-CA1..9; snapshot outside air 3.7 C |
| floor PDU (Liebert MPH2) | LIEBERT-GP-PDU-MIB lgpPduRbLineEntryEc 'RMS Branch n' (.476.1.42.3.8.40.20.1.130), 'Utilization Percent Branch' (.160), lgpPduPsLineEntryEc 'Total Input Line', neutral current, lgpPduPsEntryPwrTotal; LIEBERT env sensors temp/humidity | A (div 100), V (div 10), W, % | liebert.json: 21 sensors |

#### Liebert IntelliSlot Modbus 485, Modbus IP and BACnet IP Reference Guide (Precision Cooling + UPS + PDU point maps) (`liebert-intellislot-modbus-bacnet-guide`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Downloaded PDF, extracted text, read TOC and Table 24 (DS/PeX input & holding), 2026-11-27
- **operator_facility**: Emerson Network Power / Vertiv (SL-28170_REV9_10-12), mirrored by Contemporary Controls
- **country**: US
- **facility_type**: other
- **cooling_architecture**: CRAC/CRAH (DS, PeX, CW, Challenger, Deluxe, DataMate, Mini-Mate), in-row CRV, XD pumped refrigerant (XDC, XDP, XDWP, XDF), HPC chiller
- **access_mode**: download
- **urls**: https://ccontrols.com/support/dp/Liebert.pdf
- **doi**: —
- **access_friction**: none
- **license_terms**: vendor copyright; not stated
- **format**: PDF, 16540 text lines (~300 pp)
- **total_size**: 1.6 MB
- **time_span**: n/a
- **sampling_interval**: n/a
- **processing**: raw
- **equipment_classes**: CRAC/CRAH, ~12 product families with Modbus tables (Status/Coil, Input/Holding, Glossary) and BACnet Binary/Analog/Multistate tables; UPS/PDU, additional tables (not inspected in detail)
- **finest_granularity**: other
- **topology**: —
- **events_alarms_faults**: alarm/status bit tables per unit family
- **linked_workload_weather**: —
- **quality_problems**: 2012 revision; newer Liebert units (PDX/CW with iCOM v4+, Unity cards) may differ
- **sample**: —
- **smallest_useful_subset**: n/a (spec)
- **synthetic_model_value**: Native CRAC point names, register scaling and alarm sets for Liebert units to template CRAC/CRAH points.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| CRAC (Liebert DS/PeX, iCOM v3) Modbus input/holding | Return Temperature 30110 (scale 10, deg C); Supply Temperature 30112; Actual Supply Temperature SP 30113; Return Humidity 30130 (%); Actual Humidity SP 30131; Sensor A/B/C Humidity 30132-30134; Fan Ramp 30103 (%); Temperature Setpoint 30023/40023; Humidity Setpoint 30027; VSD Setpoint 30019; Supply Temperature Limit 30020; Minimum CW Temperature 30022; Fan Run Hour 30141; Compressor 1/2 Run Hour 30142/30143; Digital Scroll Compressor 1/2 High Temperature 30119/30120; High/Low Temperature alarm thresholds 30050-30057 | deg C (x10), %, hours | also Status/Coil bit tables (alarms, compressor/fan/humidifier states) |

#### Modelica Buildings Library: Buildings.Applications.DataCenters (ChillerCooled, DXCooled, LiquidCooled) + Buildings.Examples.ChillerPlant.DataCenter (`modelica-buildings-datacenters`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Blobless clone, listed Buildings/Applications/DataCenters and Examples/ChillerPlant/DataCenter trees, 2026-11-27
- **operator_facility**: LBNL (github lbl-srg/modelica-buildings master @bdc6ba43, 2026-11-27)
- **country**: US
- **facility_type**: other
- **cooling_architecture**: chilled-water with waterside economizer (integrated/non-integrated primary/secondary), DX with airside economizer, liquid-cooled chiller+WSE
- **access_mode**: download
- **urls**: https://github.com/lbl-srg/modelica-buildings (git clone --filter=blob:none); https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/Buildings/legal.html
- **doi**: —
- **access_friction**: none; needs a Modelica tool (OpenModelica/Dymola)
- **license_terms**: Modelica Buildings Library license (BSD-3-style, per Buildings/legal.html)
- **format**: Modelica .mo
- **total_size**: package subset ~100 .mo files
- **time_span**: simulation
- **sampling_interval**: continuous/variable step
- **processing**: simulated
- **equipment_classes**: examples, ChillerCooled.Examples.{IntegratedPrimaryLoadSideEconomizer, IntegratedPrimarySecondaryEconomizer, NonIntegratedPrimarySecondaryEconomizer}; DXCooled.Examples.DXCooledAirsideEconomizer; LiquidCooled.Examples.{ChillerWSE, ChillerWSEDynamicPipes}; Examples.ChillerPlant.DataCenter.{ContinuousTimeControl, DiscreteTimeControl, Renewables}; controls, ChillerStage, ConstantSpeedPumpStage, CoolingMode, CoolingTowerSpeed, Reheat, TrimAndRespond, WSEControl, BatteryControl
- **finest_granularity**: room
- **topology**: plant/air-loop schematics in Resources/Images/Applications/DataCenters
- **events_alarms_faults**: none
- **linked_workload_weather**: TMY weather readers in examples
- **quality_problems**: simulated
- **sample**: —
- **smallest_useful_subset**: git checkout HEAD -- Buildings/Applications/DataCenters Buildings/Examples/ChillerPlant (~few MB)
- **synthetic_model_value**: Equation-based CHW/WSE/DX plant and control sequences to produce physically consistent synthetic plant + CRAH series.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| model variables | component variables (e.g. chiller/WSE/cooling tower/CRAH coil temperatures, flows, powers) | SI | not inspected at variable level |

#### NETIO Modbus/TCP M2M API protocol (PDU / PowerPDU / PowerCable register map) (`netio-modbus-tcp-map`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Downloaded PDF, extracted text, read measure/energy block register tables, 2026-11-27
- **operator_facility**: NETIO products a.s. (vendor doc)
- **country**: CZ
- **facility_type**: other
- **cooling_architecture**: n/a
- **access_mode**: download
- **urls**: https://www.netio-products.com/files/M2M-Modbus-TCP_NETIO-API-protocol_v2-11.pdf
- **doi**: —
- **access_friction**: none
- **license_terms**: not stated
- **format**: PDF (spec v14, 16.2.2026)
- **total_size**: 869 KB
- **time_span**: n/a
- **sampling_interval**: n/a
- **processing**: raw
- **equipment_classes**: rack PDU / smart socket, NETIO 4x / PowerPDU 4Kx/8Qx / PowerDIN 4PZ / PowerCable families
- **finest_granularity**: outlet
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: n/a (spec)
- **synthetic_model_value**: Register-level outlet metering spec (mA/W/Wh/TPF) for emitting Modbus-shaped outlet points.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| PDU measure block (input registers FC04) | reg 1 Power grid frequency [Hz*100]; reg 2 Voltage [V*10] RMS; reg 3 TPF (TruePowerFactor/1000); reg 4 All outputs current [mA]; reg 5 All outputs power [W] int16; reg 6 All outputs Phase shift [deg 1/10]; 85x/86x/87x temperature C/F, humidity % | as stated | 9999 = not measured, 9990 = sensor not connected |
| PDU energy block (per outlet) | 1xx Output current [mA] RMS; 2xx Output power [W]; 300+01+x*2 Output Energy counter [Wh] 4B; also TPF, Phase, Reverse Energy, Energy NR (non-resettable) counters; holding registers for output on/off control; 8xx digital inputs | mA, W, Wh, deg | xx = outlet number |

#### Network UPS Tools Devices Dumps Library (NUT DDL) (`nut-ddl`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Cloned repo, counted 730 .dev files, tallied device.type and drivers (usbhid-ups 227, blazer_usb 73, snmp-ups 51), opened Raritan PX2 dump, 2026-11-27
- **operator_facility**: Network UPS Tools project (user-contributed upsc dumps)
- **country**: international
- **facility_type**: other
- **cooling_architecture**: n/a
- **access_mode**: download
- **urls**: https://github.com/networkupstools/nut-ddl (git clone, last commit 2026-11-23); https://networkupstools.org/ddl/
- **doi**: —
- **access_friction**: none
- **license_terms**: not stated in repo README (NUT itself GPL-2.0+); dumps intended as dummy-ups simulation data
- **format**: .dev text files (upsc 'var: value' lines), named <Mfr>__<Model>__<driver>__<NUT version>__NN.dev
- **total_size**: 730 .dev dumps from 122 manufacturer dirs, 3.7 MB
- **time_span**: single snapshot per dump
- **sampling_interval**: n/a
- **processing**: raw\|anonymized
- **equipment_classes**: UPS, 447 dumps declare device.type ups (most of the 730; many older dumps lack device.type); rack PDU, 4 (Raritan PX2-1486; Eaton ePDU MA 1P, ePDU Managed Aphel, EPDU MI 38U-A); ATS, 2; other (HAT/scd), 8
- **finest_granularity**: outlet
- **topology**: none
- **events_alarms_faults**: ups.status / ups.alarm snapshot only
- **linked_workload_weather**: none
- **quality_problems**: snapshots; many dumps from small office UPS; very few PDUs
- **sample**: /home/user/samples/nut-ddl/ (Raritan PX2-1486 and Eaton ePDU MA 1P dumps)
- **smallest_useful_subset**: Not a time series; whole library 3.7 MB via git clone.
- **synthetic_model_value**: Canonical NUT variable naming and realistic UPS snapshot values for modeling the UPS layer; marginal for PDUs.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| rack PDU | input.voltage, input.power, input.realpower, input.powerfactor, input.load, outlet.count, outlet.N.desc/.id/.switchable (+ outlet.N.current/.realpower where supported) | V, VA, W, ratio, %, A | Raritan PX2-1486 dump: 24 outlets, input.voltage 231.00, input.realpower 3.00, PF 0.27 |
| UPS | battery.charge, battery.runtime, battery.voltage, input.voltage, input.frequency, output.voltage, ups.load, ups.status, ups.realpower | %, s, V, Hz, % | NUT standard variable names |

#### OpenDC datacenter simulator (atlarge-research/opendc) incl. power models and bundled test traces (`opendc-simulator`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Cloned repo tree, read PowerModels.java signatures, listed trace resources, 2026-11-27
- **operator_facility**: AtLarge Research, TU Delft / VU Amsterdam
- **country**: NL
- **facility_type**: other
- **cooling_architecture**: not modeled (compute/power/carbon only)
- **access_mode**: download
- **urls**: https://github.com/atlarge-research/opendc (git clone --filter=blob:none, commit 4df09a80, 2026-11-20)
- **doi**: —
- **access_friction**: none
- **license_terms**: MIT
- **format**: Kotlin/Java simulator; Parquet traces (workload, carbon, failure)
- **total_size**: 33 parquet test/demo traces in repo
- **time_span**: demo carbon traces 2021-2024 (AT, AU, BE, NL), 2022 (BE, DE, FR, NL); surf_week workload demo
- **sampling_interval**: per trace
- **processing**: simulated (inputs: public traces)
- **equipment_classes**: host power model, PowerModels: constant, sqrt, linear, square, cubic, mse, asymptotic (DVFS), interpolate (SPECpower-style), zeroIdle
- **finest_granularity**: node
- **topology**: cluster/host topology JSON
- **events_alarms_faults**: failure traces (user-reported outages) for failure injection
- **linked_workload_weather**: carbon intensity traces
- **quality_problems**: no cooling/rack power distribution
- **sample**: —
- **smallest_useful_subset**: git clone repo; demo traces under opendc-sdk/opendc-sdk-runner/src/test/resources/demo
- **synthetic_model_value**: Utilization->host power models and a workload simulator to generate node power series that can be rolled up to synthetic rack/PDU loads.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| host | power draw / energy usage per host and cluster (simulation output), carbon emission via CarbonFragment | W, J, gCO2 | PowerModels.java |
| traces | demo/workload_traces/surf_week, workloadTraces/bitbrains-small, small_gpu; failure_traces Facebook_user_reported, Instagram_user_reported | — | not opened |

#### Sinergym EnergyPlus gym: datacenter environments (Eplus-datacenter_cw/_dx, 1ZoneDataCenterCRAC) (`sinergym-datacenter-envs`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Cloned repo tree, read 2ZoneDataCenterHVAC_wEconomizer_CW.yaml and LICENSE, 2026-11-27
- **operator_facility**: University of Granada SAIL group (ugr-sail/sinergym)
- **country**: ES
- **facility_type**: other
- **cooling_architecture**: 2-zone DC HVAC with economizer (chilled-water CW and DX variants), 1-zone CRAC
- **access_mode**: download
- **urls**: https://github.com/ugr-sail/sinergym (git clone, commit 56744b4d, 2026-11-17)
- **doi**: —
- **access_friction**: needs EnergyPlus install / Docker image
- **license_terms**: MIT
- **format**: epJSON buildings + YAML env configs (Python gymnasium)
- **total_size**: 3 DC buildings + 3 YAML
- **time_span**: simulated TMY year
- **sampling_interval**: timesteps_per_hour: 6 (10 min)
- **processing**: simulated
- **equipment_classes**: DC zones, 2ZoneDataCenterHVAC_wEconomizer_CW, _DX; 1ZoneDataCenterCRAC_wApproachTemp
- **finest_granularity**: room
- **topology**: —
- **events_alarms_faults**: none
- **linked_workload_weather**: TMY3 EPW (Chicago, Davis-Monthan AZ, NY JFK, Port Angeles WA)
- **quality_problems**: simulated
- **sample**: —
- **smallest_useful_subset**: pip install sinergym + EnergyPlus; env Eplus-datacenter_cw-mixed-continuous-stochastic-v1
- **synthetic_model_value**: Turnkey EnergyPlus DC environments with weather stochasticity for generating room-level cooling/HVAC power series under control policies.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| observations | Site Outdoor Air Drybulb Temperature (outdoor_temperature), Site Outdoor Air Relative Humidity, Site Wind Speed, zone air temps/RH, Facility Total HVAC Electricity Demand Rate, ITE variables (per YAML) | C, %, W | weather keys chicago/hot/mixed/cool; stochastic weather variability (Ornstein-Uhlenbeck sigma/mu/tau) |

#### SustainDC / DCRL-Green (HewlettPackard/dc-rl) multi-agent RL data center environment + bundled inputs (`hpe-sustaindc-dc-rl`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Cloned repo, listed data/, read LICENSE, dc_config.json, dc_gym.py info keys, workload and carbon CSV heads, 2026-11-27
- **operator_facility**: Hewlett Packard Enterprise (Hewlett Packard Labs)
- **country**: US
- **facility_type**: other
- **cooling_architecture**: simulated raised-floor CRAC + chiller + cooling tower, 4 rows x 5 racks default (rack supply/return approach temps), auxiliary battery
- **access_mode**: download
- **urls**: https://github.com/hewlettpackard/dc-rl (git clone, commit a92b4755, 2025-08-25); https://arxiv.org/abs/2408.07841
- **doi**: —
- **access_friction**: none (Docker only for Sinergym-EnergyPlus variant)
- **license_terms**: MIT (repo LICENSE); bundled third-party inputs (EPW, Alibaba/Google traces, EIA grid mix) carry their own terms
- **format**: Python gym envs; CSV inputs; EPW weather
- **total_size**: data/: 17 carbon-intensity CSVs, 11 EPW, 3 workload CSVs
- **time_span**: simulated year; inputs: carbon intensity 2022 hourly; workload 8904 hourly rows
- **sampling_interval**: 15 min env step (per paper); inputs hourly
- **processing**: simulated (inputs: aggregated real public traces)
- **equipment_classes**: racks (simulated), 20 default (NUM_ROWS 4 x NUM_RACKS_PER_ROW 5, CPUS_PER_RACK 200); dc_config_dc1/2/3.json variants; CRAC/chiller/CT (simulated), 1 each
- **finest_granularity**: rack
- **topology**: rows x racks grid with approach temps
- **events_alarms_faults**: none
- **linked_workload_weather**: yes (bundled workload, weather EPW, grid carbon)
- **quality_problems**: simplified physics; synthetic
- **sample**: —
- **smallest_useful_subset**: git clone https://github.com/hewlettpackard/dc-rl (data/ few MB)
- **synthetic_model_value**: Ready rack-level CPU/fan power + rack outlet temp + CRAC/chiller power simulator with workload/weather/carbon drivers; a baseline generator for rack-row synthetic series.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| env info outputs | dc_ITE_total_power_kW, dc_CT_total_power_kW, dc_Compressor_total_power_kW, dc_HVAC_total_power_kW, dc_total_power_kW, dc_crac_setpoint, dc_crac_setpoint_delta, dc_cpu_workload_fraction, dc_int_temperature, dc_exterior_ambient_temp, dc_CW_pump_power_kW, dc_CT_pump_power_kW, dc_water_usage; rackwise_cpu_pwr, rackwise_itfan_pwr, rackwise_outlet_temp | kW, C | envs/dc_gym.py |
| config params | RACK_SUPPLY_APPROACH_TEMP_LIST, RACK_RETURN_APPROACH_TEMP_LIST, CRAC_SUPPLY_AIR_FLOW_RATE_pu, CRAC_FAN_REF_P, CHILLER_COP_BASE, CT_FAN_REF_P, CW_PUMP_EFFICIENCY, CPU_POWER_RATIO_LB/UB, IT_FAN_AIRFLOW_RATIO_LB/UB, INLET_TEMP_RANGE [16,28] | SI | utils/dc_config.json |
| inputs | Workload ',cpu_load' (Alibaba_CPU_Data_Hourly_1/2, GoogleClusteData_CPU_Data_Hourly_1); CarbonIntensity 'timestamp,WND,SUN,WAT,OIL,NG,COL,NUC,OTH,avg_CI' per BA (AZPS, BPAT, CISO, ERCO, MISO, NYIS, PJM, SOCO, ...) | fraction; MW by fuel, gCO2/kWh | — |

#### Vendor SNMP MIBs for rack PDUs and cooling units (as hosted in LibreNMS mibs/ and mibs.observium.org) (`dc-equipment-mibs-librenms-observium`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Fetched 12 MIBs from LibreNMS repo and parsed OBJECT-TYPE names/UNITS; HTTP 200 checked on observium pages listed (Stulz 404), 2026-11-27
- **operator_facility**: vendors (Raritan, ServerTech, APC/Schneider, Eaton, Vertiv/Geist/Liebert, Stulz, Rittal, Carel) via LibreNMS/Observium
- **country**: international
- **facility_type**: other
- **cooling_architecture**: n/a (definitions for CRAC/CRAH, in-row RC/RD/RP/SC, Uniflair, RDU, Stulz CRAC, Rittal LCP, Carel pCO chillers)
- **access_mode**: download
- **urls**: https://github.com/librenms/librenms (mibs/ via git clone); https://raw.githubusercontent.com/librenms/librenms/master/mibs/raritan/PDU2-MIB; https://mibs.observium.org/mib/PDU2-MIB/; https://mibs.observium.org/mib/Sentry4-MIB/; https://mibs.observium.org/mib/PowerNet-MIB/; https://mibs.observium.org/mib/LIEBERT-GP-ENVIRONMENTAL-MIB/; https://mibs.observium.org/mib/EATON-EPDU-MIB/; https://mibs.observium.org/mib/GEIST-V4-MIB/; https://mibs.observium.org/mib/VERTIV-V5-MIB/; https://mibs.observium.org/mib/RITTAL-CMC-III-MIB/; https://oidref.com/1.3.6.1.4.1.13742.6
- **doi**: —
- **access_friction**: none; Stulz-WIB8000-MIB not on mibs.observium.org (404) but present in LibreNMS mibs/
- **license_terms**: vendor MIB copyright notices (redistribution of MIB text generally permitted for use); not stated as open license
- **format**: ASN.1 SMIv2 text
- **total_size**: LibreNMS paths: mibs/raritan/PDU2-MIB 715 KB (1042 objects), mibs/sentry/Sentry4-MIB 161 KB (337), mibs/apc/PowerNet-MIB 2.8 MB (6451), mibs/eaton/EATON-EPDU-MIB 85 KB (218), mibs/geist/GEIST-V4-MIB 41 KB (101), mibs/vertiv/VERTIV-V5-MIB 154 KB (440), mibs/liebert/LIEBERT-GP-{PDU,ENVIRONMENTAL,POWER,...}-MIB (PDU 240, ENV 208), mibs/Stulz-WIB8000-MIB 838 KB (3221), mibs/rittal/RITTAL-CMC-III-MIB 194 KB (317), mibs/carel/{KELVIN-pCOWeb-Chiller,CAREL-ug40cdz,CAREL-RITTAL-LCP-3311,...}-MIB, mibs/enlogic, gude (24 EPC/ESB MIBs), schleifenbauer, panduit, cyberpower CPS-MIB, dantherm, socomec PDU
- **time_span**: n/a
- **sampling_interval**: n/a
- **processing**: raw
- **equipment_classes**: rack PDU, ~15 vendor MIBs; CRAC/CRAH/in-row, APC airIR*/Uniflair, Liebert ENV, Stulz, Rittal CMC-III/LCP, Carel x5, Dantherm; UPS, UPS-MIB RFC1628, XUPS, PowerNet, Liebert POWER, etc.
- **finest_granularity**: outlet
- **topology**: MIB tables encode inlet->pole/phase->OCP/branch->outlet relations (e.g. PDU2 outletPoleLine, outlet->OCP mapping)
- **events_alarms_faults**: trap/notification definitions and alarm-state enums in each MIB (e.g. LIEBERT-GP-CONDITIONS/NOTIFICATIONS)
- **linked_workload_weather**: none
- **quality_problems**: definitions only, no values
- **sample**: —
- **smallest_useful_subset**: n/a (definitions). git show HEAD:mibs/<path> for the files listed, ~6 MB.
- **synthetic_model_value**: Authoritative native point names, units and scaling for each vendor so synthetic points can be emitted exactly as a real SNMP->Haystack connector would see them.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| rack PDU (Raritan) | PDU2-MIB measurementsInletSensorValue / measurementsInletPoleSensorValue / measurementsOutletSensorValue / measurementsOutletPoleSensorValue / measurementsOverCurrentProtectorSensorValue / measurementsExternalSensorValue (+Signed/Min/Max), inletSensorUnits, outletSensorDecimalDigits, outletPoleLine; SensorTypeEnumeration rmsCurrent(1) peakCurrent(2) unbalancedCurrent(3) rmsVoltage(4) activePower(5) apparentPower(6) powerFactor(7) activeEnergy(8) apparentEnergy(9) temperature(10) humidity(11) airFlow(12) airPressure(13) onOff(14) trip(15) ... frequency(23) phaseAngle(24) residualCurrent(26) reactivePower(29) | SensorUnitsEnumeration volt(1) amp(2) watt(3) voltamp(4) wattHour(5) degreeC(7) hertz(8) percent(9) pascal(11) ...; value scaled by *SensorDecimalDigits | — |
| rack PDU (ServerTech Sentry4) | st4InputCordActivePower/ApparentPower/PowerFactor/Energy/State/Status, st4PhaseVoltage/Current/ActivePower/ApparentPower/PowerFactor/Energy/CurrentCrestFactor, st4BranchCurrent/CurrentUtilized/State, st4OcpStatus, st4OutletCurrent/Voltage/ActivePower/ApparentPower/PowerFactor/CurrentCrestFactor/Energy/State/ControlState, st4TempSensorValue, st4HumidSensorValue | st4OutletCurrent 'hundredth Amps', st4OutletVoltage 'tenth Volts', st4OutletActivePower 'Watts', st4OutletEnergy 'Watt-Hours', st4OutletPowerFactor 'hundredths', st4TempSensorValue 'tenth degrees' | UNITS clauses from MIB |
| rack PDU (APC rPDU2) | rPDU2DeviceStatusPower/PeakPower/Energy/ApparentPower/PowerFactor/LoadState, rPDU2PhaseStatusCurrent/Voltage/Power/ApparentPower/PowerFactor/LoadState, rPDU2BankStatusCurrent/LoadState, rPDU2OutletMeteredStatusCurrent/Power/PeakPower/Energy/State, rPDU2OutletSwitchedStatusState | per MIB (current tenths A, power hundredths kW, energy tenths kWh) | — |
| rack PDU (Eaton ePDU) | inputVoltage, inputCurrent, inputCurrentCrestFactor, inputCurrentPercentLoad, inputVA, inputWatts, inputWh, inputPowerFactor, inputVAR, inputTotalWatts/VA/Wh/PowerFactor, groupCurrent/Voltage/Watts/Wh/PowerFactor/BreakerStatus, outletVoltage, outletCurrent, outletCurrentCrestFactor, outletCurrentPercentLoad, outletVA, outletWatts, outletWh, outletPowerFactor, outletVAR, outletControlStatus, temperatureValue, humidityValue | per MIB (mA, mV, W, Wh) | — |
| rack PDU (Vertiv/Geist) | VERTIV-V5-MIB pduTotalRealPower/ApparentPower/PowerFactor, pduPhaseVoltage/Current/RealPower/ApparentPower/PowerFactor/CurrentCrestFactor, pduOutletMeterVoltage/Current/RealPower/ApparentPower/PowerFactor, pduOutletSwitchState; GEIST-V4-MIB rpmSensorVoltage/Current/RealPower, ccatSensorValue, a2dSensorValue | per MIB | — |
| floor PDU / RPP (Liebert) | LIEBERT-GP-PDU-MIB lgpPduPsEntryPwrTotal/EnergyAccum/EcNeutral/EcResidual, lgpPduPsLineEntryEpLN/EpLL/Ec/PwrLN, lgpPduRbEntryPwr/Ap/Pf/EnergyAccum/EcHundredths, lgpPduRbLineEntryEc/Pwr/Ap/Pf, lgpPduRcpEntryEp/Ec/PwrOut/Pf/EnergyAccum/PwrState/EcCrestFactor | per MIB (tenths/hundredths variants) | Rb = receptacle branch, Rcp = receptacle |
| in-row / CRAC (APC) | airIRRCUnitStatus{OperateMode,CoolOutput,CoolDemand,AirFlowMetric,RackInletTempMetric,SupplyAirTempMetric,ReturnAirTempMetric,ContainmtDPMetric,FilterDPMetric,FanSpeed,FluidValvePosition,FluidFlowMetric,EnteringFluidTemperatureMetric,LeavingFluidTemperatureMetric,LeakSensor}; airIRRCGroupStatus*; airIRRP100/RP500UnitStatus{Supply/ReturnHumidity, Humidify/Dehumidify/ReheatDemand, CompressorDriveSpeed/Power/Current}; airIRSCUnitStatus{SuctionTemp,SuperheatTemp,Suction/DischargePressure,EvaporatorFanSpeed,CondenserFanSpeed,Compressor}; airIRG2RDT2Status*; airIRG3RDUStatus* (refrigerant distribution unit: pumps, CWValvePosition, Inlet/OutletWaterTemp); airIRmPmUnit* (Uniflair: TemperatureC, Humidity, Evaporation/CondensationTemperature/Pressure) | Metric variants in tenths C / L/s / Pa per MIB | no separate airACRC/airACRD prefixes in this PowerNet-MIB version; ACRC = InRow RC (airIRRC) |
| CRAC (Liebert) | LIEBERT-GP-ENVIRONMENTAL-MIB lgpEnvTemperatureControlMode, lgpEnvStateCooling/Humidifying/Dehumidifying/Fan, lgpEnvStateCoolingCapacity/FanCapacity/FreeCoolingCapacity, lgpEnvValveState/ValvePositionTenths, lgpEnvConfigSupplyTempLowLimitDegC, lgpEnvConfigFanSpeedMode, lgpEnvStatisticsFanRunHr/CoolingModeHrs/FreeCoolRunHr, lgpEnvTemperatureSettingDegF ... | per MIB | — |
| CRAC (Stulz) | Stulz-WIB8000-MIB unitReturnAirTemperature, unitSupplyAirTemperature, unitReturnAirHumidity, unitSupplyAirHumidity, unitSetpointAirTratureCorrected, unitSetpointHumidityCorrected, returnAirDewpoint, supplyAirDewpoint, waterInTemperatu1ChillersPrimary, waterOutTemperatChillersPrimary, waterFlowVolume, unitCurrentWaterPressure, compr1Running, fan1Running, unitFreecoolingValve, ... | per MIB | truncated object names are as published |
| rack/LCP (Rittal CMC-III) | generic variable table: cmcIIIVarName, cmcIIIVarType, cmcIIIVarUnit, cmcIIIVarScale, cmcIIIVarValueInt, cmcIIIVarValueStr, cmcIIIVarQuality, cmcIIIVarLastChange | cmcIIIVarUnit string per variable | points are self-describing rows rather than fixed OIDs |
| CRAC/chiller (Carel pCOWeb) | CAREL-ug40cdz-MIB systemOn, compressore1..4, heating1/2, hotGasCoil, dehumidification, humidification, alarmRoomHT/LT/HH/LH, alarmFilter, alarmFlood, alarmAirFlow, alarmHP1/2, alarmLP1/2, alarmCWF ...; KELVIN-pCOWeb-Chiller-MIB | per MIB | Italian native names |

#### Vertiv Alber BDS / MPM-100 battery monitor Modbus protocol (`vertiv-alber-bds-mpm100-modbus`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Downloaded PDF, read register table head, 2026-11-27
- **operator_facility**: Vertiv (Alber) vendor doc
- **country**: US
- **facility_type**: other
- **cooling_architecture**: n/a
- **access_mode**: download
- **urls**: https://www.vertiv.com/4ab422/globalassets/shared/alber-bds-and-mpm-100-modbus-protocol-.pdf
- **doi**: —
- **access_friction**: none
- **license_terms**: not stated
- **format**: PDF
- **total_size**: 427 KB
- **time_span**: n/a
- **sampling_interval**: n/a
- **processing**: raw
- **equipment_classes**: UPS battery string monitor, 1 family
- **finest_granularity**: other
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: n/a
- **synthetic_model_value**: Point schema for UPS battery cell-level monitoring.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| battery monitor | Cell Voltage 1..512 (40001-40512), Intercell 1.. (40513-), current/historical resistances, intertier resistance | per doc | — |

#### Vertiv CoolLoop Chiller Screw Communication Points List (Modbus/BACnet/SNMP) (`vertiv-coolloop-chiller-points`)

- **tier**: 4
- **status**: Confirmed
- **verification**: Downloaded PDF, extracted text, read register tables, 2026-11-27
- **operator_facility**: Vertiv (vendor doc 80340 rev A 10-25)
- **country**: international
- **facility_type**: other
- **cooling_architecture**: air-cooled screw chiller with free cooling (DC chilled-water plant)
- **access_mode**: download
- **urls**: https://www.vertiv.com/4aad3b/globalassets/shared/80340-coolloop-chiller-screw-communication-rev-a_10-25.pdf
- **doi**: —
- **access_friction**: none
- **license_terms**: vendor copyright; not stated
- **format**: PDF (Modbus, BACnet section 5, SNMP section 6)
- **total_size**: 9.3 MB
- **time_span**: n/a
- **sampling_interval**: n/a
- **processing**: raw
- **equipment_classes**: chiller, 1 family
- **finest_granularity**: other
- **topology**: —
- **events_alarms_faults**: alarm table AlarmsData[0..n] with Alarm/Warning/Message class
- **linked_workload_weather**: ambient temperature point
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: n/a
- **synthetic_model_value**: Native chiller/free-cooling point names incl. power and virtual PUE for modeling the CHW plant layer.
- **channel**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| chiller | 49203 UnitInletTempVal 'Unit Inlet Temperature' (x10, C); 49205 EvapOutletTempVal 'Unit Outlet Temperature'; 49207 FC_Active; 49211 FC_Info.FC_VlvReq 'Freecooling Valve Position' %; 49253 kWtot 'Instant Power Consumption' kW x10; 49289 EnEff_FCCapacityF; 49358/49359 Freecooling/Mechanical Cooling Capacity 24; 49361 EnEff_RollVirtualPUE24 'Virtual PUE'; 49408/49409 FC pump speed; 49482-49484 supply line power factor; 405xx AlarmsData[n].Active (probe failures, compressor thermal protection, Missing Primary Water Flow, Power Failure) | as stated (x10 scaling) | — |

#### BAI-InfraSim v1.1 synthetic AI-infrastructure telemetry (IEEE DataPort) (`bai-infrasim-synthetic`)

- **tier**: 4
- **status**: Probable
- **verification**: Opened DataPort page and read abstract/instructions; files not downloaded (login), 2026-11-27
- **operator_facility**: independent author (V. Sherkar), IEEE DataPort
- **country**: —
- **facility_type**: other
- **cooling_architecture**: n/a (synthetic 'thermal pressure' scenario)
- **access_mode**: download
- **urls**: https://ieee-dataport.org/documents/bai-infrasim-synthetic-dataset-bounded-autonomous-ai-infrastructure
- **doi**: —
- **access_friction**: IEEE DataPort download requires (free) IEEE account login — not done
- **license_terms**: Creative Commons Attribution (page)
- **format**: ZIP: telemetry.csv + scenario annotations + Python generator
- **total_size**: 2880 telemetry rows
- **time_span**: 120 simulated minutes per run x 8 scenarios x 3 seeds
- **sampling_interval**: 1 min
- **processing**: simulated
- **equipment_classes**: storage/network/compute (synthetic), unknown
- **finest_granularity**: other
- **topology**: —
- **events_alarms_faults**: 8 designed conditions incl. thermal pressure, storage latency, network congestion
- **linked_workload_weather**: —
- **quality_problems**: explicitly hypothetical, not calibrated; no PDU/CRAC points stated
- **sample**: —
- **smallest_useful_subset**: whole zip
- **synthetic_model_value**: Low: illustrative synthetic anomaly scenarios only.
- **channel**: tier4

#### Chatsworth Products eConnect PDU live demo (Georgetown TX RD&T facility) and Power IQ for eConnect DCIM demo (`chatsworth-econnect-poweriq-demos`)

- **tier**: 4
- **status**: Probable
- **verification**: 2026-11-27: read both CPI demo pages (credentials quoted).
- **operator_facility**: Chatsworth Products (CPI), Research, Development and Training Facility, Georgetown, Texas
- **country**: US
- **facility_type**: lab
- **cooling_architecture**: n/a
- **access_mode**: live endpoint
- **urls**: https://www.chatsworth.com/en-us/resources/configurators-and-estimators/econnect-pdu-software-demo/; https://www.chatsworth.com/en-us/resources/configurators-and-estimators/power-iq-demonstration/
- **doi**: —
- **access_friction**: Not connected (brief). Vendor-published logins: eConnect PDU demo https://demo-econnect.cpiglobal.net/login.lp user SalesDemo / password salescpi123 ('protected subset' of settings; branch and outlet power measurement, alarm states, outlet grouping, Secure Array linked PDUs). Power IQ demo https://demo-piq8.cpiglobal.net/users/sign_in user demo / password CPIpiq1! (outlet-level monitoring, PUE tracking, cabinet capacity, environment). No polling limits published.
- **license_terms**: not stated
- **format**: web UI; Power IQ has REST API (vendor docs, not verified)
- **total_size**: n/a
- **time_span**: live; Power IQ retains history (not inspected)
- **sampling_interval**: unknown
- **processing**: raw (PDU); aggregated (Power IQ)
- **equipment_classes**: rack PDU (eConnect), several (Secure Array); DCIM (Power IQ), 1
- **finest_granularity**: outlet
- **topology**: Secure Array PDU chain; Power IQ may hold rack/row hierarchy (not inspected)
- **events_alarms_faults**: alarm states (vendor)
- **linked_workload_weather**: —
- **quality_problems**: Lab loads, not production
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Power IQ demo could expose a realistic DCIM data model (rack/PDU/outlet hierarchy, PUE) to mirror in Haystack; only with explicit permission.
- **channel**: operators-vendors

| Class | Native name | Unit | Notes |
|---|---|---|---|
| branch/outlet power | not inspected | — | vendor claim |

#### Data Sets for Evaluation of Building Fault Detection and Diagnostics Algorithms (AHU/RTU, incl. ASHRAE RP-1312 contributions) (`oedi-910-afdd-datasets`)

- **tier**: 4
- **status**: Probable
- **verification**: Opened OEDI submission page and read description/resource list; CSV contents not inspected, 2026-11-27
- **operator_facility**: LBNL, PNNL, NREL, ORNL, ASHRAE RP-1312 (Drexel)
- **country**: US
- **facility_type**: other
- **cooling_architecture**: AHU/RTU in PNNL large office model
- **access_mode**: download
- **urls**: https://data.openei.org/submissions/910
- **doi**: 10.25984/1824861
- **access_friction**: download links rendered by JS on page; not fetched
- **license_terms**: Creative Commons Attribution (per OEDI page footer 'CC BY 4.0 unless otherwise noted')
- **format**: zip of CSV (6.69 MB) + inventory PDF (1.17 MB)
- **total_size**: 7.85 MB
- **time_span**: not inspected
- **sampling_interval**: not inspected
- **processing**: simulated (+ RP-1312 experimental per description)
- **equipment_classes**: AHU/RTU, unknown
- **finest_granularity**: other
- **topology**: —
- **events_alarms_faults**: labeled faults (per description)
- **linked_workload_weather**: —
- **quality_problems**: earlier/smaller version of LBNL FDD collection; original RP-1312 experimental AHU data not found as separate public download
- **sample**: —
- **smallest_useful_subset**: whole zip 6.69 MB
- **synthetic_model_value**: Additional labeled AHU fault cases.
- **channel**: tier4

#### HW group HWg-cloud.com / SensDesk portal demo account (Poseidon/Damocles/STE environmental sensors) (`hwg-cloud-demo-account`)

- **tier**: 4
- **status**: Probable
- **verification**: 2026-11-27: read HWg-cloudcom page; demo device list not found.
- **operator_facility**: HW group s.r.o., Prague (vendor portal demo)
- **country**: CZ
- **facility_type**: lab
- **cooling_architecture**: n/a
- **access_mode**: live endpoint
- **urls**: https://hw-group.com/software/hwg-cloudcom; https://hw-group.com/devices
- **doi**: —
- **access_friction**: Vendor page: 'Clicking on the TRY DEMO button, the demo user is filled in. Using the LOG IN button, the portal is entered.' Credentials are auto-filled (not printed on page). Not logged in (brief). Older HWg manuals mention 'public online demo' devices but no current device URLs/IPs found on hw-group.com.
- **license_terms**: not stated
- **format**: web portal; devices speak SNMP/XML/HTTP/Modbus per vendor docs (not verified)
- **total_size**: n/a
- **time_span**: live + portal history (unknown)
- **sampling_interval**: unknown
- **processing**: raw
- **equipment_classes**: environmental monitoring units (temp/RH/dry contacts), unknown
- **finest_granularity**: rack
- **topology**: —
- **events_alarms_faults**: alarm ranges (vendor)
- **linked_workload_weather**: —
- **quality_problems**: Office/demo sensors, not DC
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Low; reference for rack environmental sensor point naming.
- **channel**: operators-vendors

#### KEPCO data center electricity supply status by region (2023-12-31) (`kepco-datacenter-supply-2023`)

- **tier**: 4
- **status**: Probable
- **verification**: Opened data.go.kr page and read description/columns; file not downloaded, 2026-11-27
- **operator_facility**: Korea Electric Power Corporation (AI혁신단)
- **country**: South Korea
- **facility_type**: other
- **cooling_architecture**: n/a
- **access_mode**: download
- **urls**: https://www.data.go.kr/data/15127315/fileData.do
- **doi**: —
- **access_friction**: none
- **license_terms**: data.go.kr: free, no usage restriction
- **format**: CSV, 11 rows (지역명, 고객호수, 계약전력(MW))
- **total_size**: <1 KB
- **time_span**: snapshot 2023-12-31
- **sampling_interval**: n/a
- **processing**: aggregated
- **equipment_classes**: —
- **finest_granularity**: facility
- **topology**: none
- **events_alarms_faults**: none
- **linked_workload_weather**: none
- **quality_problems**: not telemetry; one-off snapshot
- **sample**: —
- **smallest_useful_subset**: n/a
- **synthetic_model_value**: Context only (contracted MW per region); no time series.
- **channel**: apac-cloud

| Class | Native name | Unit | Notes |
|---|---|---|---|
| region | 계약전력(MW) | MW | contracted capacity of DC customers per region |

#### Kaggle 'Chiller Energy Data' (commercial building chiller plant, Singapore) (`kaggle-chiller-energy-singapore`)

- **tier**: 4
- **status**: Probable
- **verification**: Read Kaggle API metadata and opened dataset page (HTTP 200), 2026-11-27; files not downloaded (login)
- **operator_facility**: unnamed commercial building, Singapore (uploader 'Chiller_Energy')
- **country**: Singapore
- **facility_type**: other
- **cooling_architecture**: chilled-water plant (non-DC)
- **access_mode**: download
- **urls**: https://www.kaggle.com/api/v1/datasets/view/chillerenergy/chiller-energy-data; https://www.kaggle.com/datasets/chillerenergy/chiller-energy-data
- **doi**: —
- **access_friction**: Kaggle login needed to download files
- **license_terms**: Unknown (Kaggle metadata)
- **format**: CSV (per Kaggle)
- **total_size**: 747 KB
- **time_span**: 2019-08-18 to 2020-06-01
- **sampling_interval**: not stated (13,561 samples over ~9.5 months suggests ~30 min)
- **processing**: cleaned (outliers and missing removed)
- **equipment_classes**: chiller plant, 1
- **finest_granularity**: facility
- **topology**: none
- **events_alarms_faults**: none
- **linked_workload_weather**: weather columns included
- **quality_problems**: Non-DC building; provenance/licence unclear; files not inspected
- **sample**: —
- **smallest_useful_subset**: whole dataset (0.75 MB) via Kaggle CLI with an account
- **synthetic_model_value**: Real tropical chiller-plant load/energy vs weather relationships to shape chiller-level points; not DC-specific.
- **channel**: apac-cloud

| Class | Native name | Unit | Notes |
|---|---|---|---|
| chiller plant | Chilled Water Rate (L/sec) | L/s | — |
| chiller plant | Cooling Water Temperature (C) | °C | — |
| chiller plant | Building Load (RT) | RT | — |
| chiller plant | Total Energy (kWh) | kWh | — |
| weather | Temperature (F), Dew Point (F), Humidity (%), Wind Speed (mph), Pressure (in) | — | — |

#### Kaggle 'Hyperscale Data Center Dataset' and 'Green AI Data Center Telemetry Dataset' (deeplumiere) (`kaggle-synthetic-dc-telemetry-deeplumiere`)

- **tier**: 4
- **status**: Probable
- **verification**: Read Kaggle API metadata/description (unauthenticated datasets/view), files not downloaded, 2026-11-27
- **operator_facility**: none (synthetic)
- **country**: n/a
- **facility_type**: other
- **cooling_architecture**: simulated (multiple cooling types)
- **access_mode**: download
- **urls**: https://www.kaggle.com/api/v1/datasets/view/deeplumiere/hyperscale-data-center-dataset; https://www.kaggle.com/api/v1/datasets/view/deeplumiere/green-ai-data-center-telemetry-dataset
- **doi**: —
- **access_friction**: Kaggle login needed to download files
- **license_terms**: MIT (Kaggle metadata)
- **format**: CSV (per Kaggle)
- **total_size**: 21.3 MB and 0.95 MB
- **time_span**: n/a
- **sampling_interval**: n/a
- **processing**: synthetic
- **equipment_classes**: —
- **finest_granularity**: rack
- **topology**: rack position field (per description)
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: Self-described synthetic with 'engineered causal relationships'
- **sample**: —
- **smallest_useful_subset**: n/a
- **synthetic_model_value**: None as training truth; at most a baseline to compare a synthetic generator against.
- **channel**: apac-cloud

| Class | Native name | Unit | Notes |
|---|---|---|---|
| various | inlet/exhaust temperature, fan speed, airflow, rack position, PUE, power kW (per description) | — | not inspected |

#### NETIO public online-demo smart PDUs/sockets (PowerPDU 8QS/4C/4PS, PowerBOX, PowerCable, PowerDIN, NETIO 4/4All) (`netio-online-demo-devices`)

- **tier**: 4
- **status**: Probable
- **verification**: 2026-11-27: read vendor demo page. Endpoints and vendor-published credentials: NETIO Cloud https://cloud.netio-products.com login demo@netio.eu / demodemo (MQTTS device link); PowerPDU 8QS http://powerpdu-8qs.netio-products.com web demo/demo, protocol JSON; PowerPDU 4C http://netio-4c.netio-products.com web 80, M2M 8080, HTTPS, web demo/demo, M2M read no password, write password demo, SNMP v3 write password demo; PowerDIN 4Pz http://powerdin-4pz.netio-products.com:22888/ JSON, demo/demo; PowerCable 2KZ http://powercable-2kz.netio-products.com JSON demo/demo; PowerCable 2PZ http://powercable-2pz.netio-products.com/ JSON demo/demo; PowerCable REST 101x http://pc-rest.netio-products.com:22888 JSON demo/demo; PowerPDU 4PS http://powerpdu-4ps.netio-products.com:22888 SNMP v1, web demo/demo; PowerBOX 3Px http://powerbox-3px.netio-products.com:22888 JSON demo/demo; PowerBOX 4Kx http://powerbox-4kx.netio-products.com/ XML, read no password, write netio/demo; PowerCable MQTT 101x (obsolete) http://pc-mqtt.netio-products.com:22888 MQTT via HiveMQ (AN40); PowerCable Modbus 101x (obsolete) http://pc-modbus.netio-products.com:22888 Modbus/TCP; NETIO 4All (obsolete) http://netio-4all.netio-products.com web 80/M2M 8080 no M2M password, SNMP v1 read-only; NETIO 4 (obsolete) http://netio-4.netio-products.com M2M write password demo, SNMP v1 read-only. No polling limit published. Note: these hosts are HTTP on non-443 ports, unreachable through this session's 443-only proxy anyway.
- **operator_facility**: NETIO Products a.s. (vendor demo devices on public IPs)
- **country**: CZ
- **facility_type**: lab
- **cooling_architecture**: n/a
- **access_mode**: live endpoint
- **urls**: https://www.netio-products.com/en/glossary/online-demo
- **doi**: —
- **access_friction**: Vendor-published public demo devices; NOT connected to (brief forbids logging in to live devices). Vendor warns devices can be slow/unavailable due to robot load; configuration cannot be changed.
- **license_terms**: not stated
- **format**: per device: JSON or XML HTTP M2M API, SNMP v1/v3, Modbus/TCP, MQTT; NETIO Cloud via MQTTS/HTTPS
- **total_size**: n/a (live)
- **time_span**: live only
- **sampling_interval**: on request
- **processing**: raw
- **equipment_classes**: small switched/metered PDU / smart socket, 12 demo devices listed
- **finest_granularity**: outlet
- **topology**: none (desk demo devices)
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: Demo loads, not data-center equipment; Status Probable because not connected
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Reference for NETIO API payload shapes and point naming only; not facility telemetry.
- **channel**: operators-vendors

| Class | Native name | Unit | Notes |
|---|---|---|---|
| outlet state/metering | not inspected (vendor M2M JSON/XML API) | — | Per-output metering exists on metered models per vendor (not verified here) |

#### Raritan (Legrand) PX4 iPDU Test Drive (live installation, form-gated) (`raritan-legrand-px4-test-drive`)

- **tier**: 4
- **status**: Probable
- **verification**: 2026-11-27: read Raritan test-drive landing page and Marketo form definition (read-only GET).
- **operator_facility**: Raritan / Legrand (vendor demo unit)
- **country**: US
- **facility_type**: lab
- **cooling_architecture**: n/a
- **access_mode**: request
- **urls**: https://www.raritan.com/resources/test-drives; https://www.raritan.com/landing/px-ipdu-test-drive; https://app-aba.marketo.com/index.php/form/getForm?munchkinId=004-BTR-463&form=3661&callback=x; https://legrand.com/datacenter/en/px-ipdu-test-drive
- **doi**: —
- **access_friction**: Form-gated: 'Complete this short form to receive instant and unaided IP access to a working iPDU'. Marketo form 3661 ('Access It Now!', captcha enabled) asks: Full Name*, Business Email*, Country*, State, Postal Code*, Initial Product Interest*, consent checkbox (+ hidden UTM fields). Not submitted. Legrand mirror page returned Akamai 403 Access Denied (site-side).
- **license_terms**: Raritan Terms of Use (not read)
- **format**: web UI; JSON-RPC/SNMP/Modbus per Raritan docs (not verified)
- **total_size**: n/a
- **time_span**: live only
- **sampling_interval**: —
- **processing**: raw
- **equipment_classes**: rack PDU (PX4), 1+
- **finest_granularity**: outlet
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Reference for Raritan PDU2-MIB style point naming (inlet/outlet/OCP sensor types), which also matches Wikimedia's PRO4X metrics.
- **channel**: operators-vendors

#### Server Technology (Legrand) online demo rack PDUs: PRO2 Switched, Switched POPS/PIPS, -48VDC, PRO4X Smart/Switched/POPS (`servertech-online-demo-pdus`)

- **tier**: 4
- **status**: Probable
- **verification**: 2026-11-27: read the 6 vendor demo pages (credentials and IPs as quoted above).
- **operator_facility**: Server Technology Inc., Reno NV (vendor demo units)
- **country**: US
- **facility_type**: lab
- **cooling_architecture**: n/a
- **access_mode**: live endpoint
- **urls**: https://www.servertech.com/products/product-demos; https://www.servertech.com/products/product-demos/48vdc_online_demo/; https://www.servertech.com/products/product-demos/pro2_switched_pdu_online_demo/; https://www.servertech.com/products/product-demos/switched_pops_pips_demo/; https://www.servertech.com/products/product-demos/pro4x_smart_pdu_online_demo/; https://www.servertech.com/products/product-demos/pro4x_switched_pdu_online_demo/; https://www.servertech.com/products/product-demos/pro4x_switched_pops_rack_pdu_online_demo/
- **doi**: —
- **access_friction**: Not connected (brief). Vendor-published credentials: -48VDC demo web IP 66.214.208.186 user admn / password admn (also Telnet); PRO2 Switched 1-phase 208V 60-outlet (STV-4501C) IP 66.214.208.191 admn/admn (web+telnet); PRO2 Switched POPS 3-phase delta 208V 120 outlets (primary + 3 expansion via STI Star-Linking) IP 66.214.208.190 admn/admn; Switched POPS/PIPS 3-phase 208V 48 outlets (CWG-24V5Z458A9 + CXG-24V5Z458A9) IP 66.214.208.180 admn/admn. PRO4X Smart / Switched (C4W36RA-2CBE2FE2) / Switched POPS demos are form-gated ('Complete this short form to receive instant access ... save the URL and login credentials'); form fields not visible in static HTML. PRO2 and POPS/PIPS pages are no longer linked from the current demo index. No polling limits published.
- **license_terms**: not stated
- **format**: web UI, Telnet/SSH CLI, SNMP (Sentry3/Sentry4 MIBs), JSON API on PRO2/PRO4X (vendor docs, not verified)
- **total_size**: n/a
- **time_span**: live only
- **sampling_interval**: on request
- **processing**: raw
- **equipment_classes**: rack PDU, 4 open demos + 3 form-gated
- **finest_granularity**: outlet
- **topology**: linked primary/expansion units under one IP
- **events_alarms_faults**: SNMP traps, syslog, email (vendor)
- **linked_workload_weather**: —
- **quality_problems**: Demo loads only
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Same vendor family (Sentry4 / PRO4X) as the Wikimedia real fleet; useful to see full per-outlet POPS point set that Wikimedia's units lack.
- **channel**: operators-vendors

| Class | Native name | Unit | Notes |
|---|---|---|---|
| per-outlet power (POPS) | not inspected | — | vendor: 'POPS technology - highly accurate, outlet-level power monitoring'; -48VDC: '16 individual outlet current meters'; optional temp/humidity probes |

#### Sunbird DCIM dcTrack and Power IQ full-featured test drives (form-gated) (`sunbird-dctrack-poweriq-test-drives`)

- **tier**: 4
- **status**: Probable
- **verification**: 2026-11-27: opened both landing pages (feature text read; form not visible). sunbirddcim.com/dcim-demo returned 404.
- **operator_facility**: Sunbird Software (vendor sandbox)
- **country**: US
- **facility_type**: other
- **cooling_architecture**: n/a
- **access_mode**: request
- **urls**: https://info2.sunbirddcim.com/power-iq-test-drive-1/; https://info2.sunbirddcim.com/dctrack-test-drive-1/
- **doi**: —
- **access_friction**: 'TRY IT FREE' form (fields injected by script, not visible in static HTML); credentials sent by email per vendor. Not submitted.
- **license_terms**: not stated
- **format**: web UI; REST API (vendor, not verified)
- **total_size**: n/a
- **time_span**: —
- **sampling_interval**: —
- **processing**: aggregated
- **equipment_classes**: DCIM demo dataset (rack PDUs, UPSs, RPPs, floor PDUs, branch circuits, busways, meters, sensors per vendor), unknown
- **finest_granularity**: outlet
- **topology**: 3D site visualization, floor map, asset connections (vendor)
- **events_alarms_faults**: alerts (vendor)
- **linked_workload_weather**: —
- **quality_problems**: Demo data likely synthetic/replayed
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: DCIM hierarchy template (site/room/row/rack/PDU/outlet + power chain) to mirror in Haystack.
- **channel**: operators-vendors

#### STULZ CyberHub ECO.DC monitoring software demo (cooling units) (`stulz-cyberhub-ecodc-demo`)

- **tier**: 4
- **status**: Unconfirmed
- **verification**: 2026-11-27: read product page; contact = page contact form.
- **operator_facility**: STULZ GmbH (vendor)
- **country**: DE
- **facility_type**: other
- **cooling_architecture**: CRAC/CRAH/chillers (STULZ products)
- **access_mode**: request
- **urls**: https://www.stulz.com/products/detail/cyberhub-ecodc/
- **doi**: —
- **access_friction**: Vendor: a demo webpage ('By clicking on the button below, you will be redirected' - link not present in static HTML) and a free demo version on request via contact form (installation instructions supplied). Not requested.
- **license_terms**: not stated
- **format**: software
- **total_size**: —
- **time_span**: —
- **sampling_interval**: —
- **processing**: raw
- **equipment_classes**: CRAC/CRAH (demo), unknown
- **finest_granularity**: row
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: Likely simulated demo data
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Potential STULZ point list for CRAC/CRAH units if demo obtained.
- **channel**: operators-vendors

#### Vertiv Geist rack PDU / Watchdog web demos (`vertiv-geist-web-demos`)

- **tier**: 4
- **status**: Unconfirmed
- **verification**: 2026-11-27: two vertiv.com demo URLs -> Cloudflare challenge 403.
- **operator_facility**: Vertiv (Geist) vendor demo units
- **country**: US
- **facility_type**: lab
- **cooling_architecture**: n/a
- **access_mode**: live endpoint
- **urls**: https://www.vertiv.com/en-us/products/brands/geist/web-demos/; https://www.vertiv.com/en-us/support/tools-applications/geist-web-demo/
- **doi**: —
- **access_friction**: Both pages returned a Cloudflare 'Just a moment...' challenge (HTTP 403) to this session; content not read. A search-engine snippet claims a shared login is published on the page; not verified, so not recorded as vendor-published.
- **license_terms**: not stated
- **format**: web UI; SNMP/JSON per Geist docs (not verified)
- **total_size**: n/a
- **time_span**: live
- **sampling_interval**: —
- **processing**: raw
- **equipment_classes**: rack PDU (monitored/switched/outlet-level), unknown
- **finest_granularity**: outlet
- **topology**: —
- **events_alarms_faults**: —
- **linked_workload_weather**: —
- **quality_problems**: —
- **sample**: —
- **smallest_useful_subset**: —
- **synthetic_model_value**: Low (reference only).
- **channel**: operators-vendors

#### Data Center Cold Source Control Dataset (Kaggle, programmer3) (`kaggle-datacenter-cold-source-control`)

- **tier**: 4
- **status**: Closed
- **verification**: Kaggle dataset page 404 + API 403 on 2026-11-27; columns/time range taken from public notebook source (kernels/pull API, input path /kaggle/input/data-center-cold-source-control-dataset/cold_source_control_dataset.csv); Informatica 49 (2025) paper section 3.1 gives the URL and 3,498 hourly records; Chinese searches (数据中心 冷源群控 数据集 竞赛) found no competition source
- **operator_facility**: unstated (Kaggle user 'programmer3')
- **country**: unknown
- **facility_type**: other
- **cooling_architecture**: chillers + AHUs (as described)
- **access_mode**: download
- **urls**: https://www.kaggle.com/api/v1/kernels/pull?userName=shauryaadityasingh&kernelSlug=data-for-creating-digital-twin-of-a-data-center; https://www.kaggle.com/api/v1/datasets/view/programmer3/datacenter-cold-source-control-dataset; https://www.kaggle.com/datasets/programmer3/datacenter-cold-source-control-dataset; https://www.informatica.si/index.php/informatica/article/view/9609/6373
- **doi**: 10.31449/inf.v49i37.9609 (paper that uses it)
- **access_friction**: dataset page now 404 and API 'Permission datasets.get was denied' (removed or private)
- **license_terms**: not stated (page unavailable)
- **format**: CSV cold_source_control_dataset.csv (per notebook)
- **total_size**: 3,498 rows x 12 columns
- **time_span**: 2025-01-01 to 2025-05-26 (per notebook EDA)
- **sampling_interval**: 1 h
- **processing**: unknown; appears generated
- **equipment_classes**: chiller/AHU (aggregate % usage), unknown
- **finest_granularity**: facility
- **topology**: none
- **events_alarms_faults**: Cooling_Strategy_Action label
- **linked_workload_weather**: ambient temperature column
- **quality_problems**: Strong signs of synthetic generation: zero missing values, 2025 dates, workload-chiller r=0.96, cost a near-linear function of workload, a designed action label, no facility/provenance; uploader 'programmer3' gives no origin. No Chinese competition origin found.
- **sample**: —
- **smallest_useful_subset**: n/a (no longer available)
- **synthetic_model_value**: Little: likely synthetic and only facility-level percentages; at most a schema example for chiller/AHU control-action labels.
- **channel**: apac-cloud
- **also_found_by**: tier4

| Class | Native name | Unit | Notes |
|---|---|---|---|
| IT | Server_Workload(%) | % | — |
| room | Inlet_Temperature(°C) | °C | — |
| room | Outlet_Temperature(°C) | °C | — |
| weather | Ambient_Temperature(°C) | °C | — |
| cooling | Cooling_Unit_Power_Consumption(kW) | kW | — |
| chiller | Chiller_Usage(%) | % | — |
| AHU | AHU_Usage(%) | % | — |
| cost | Total_Energy_Cost($) | $ | — |
| derived | Temperature_Deviation(°C) | °C | — |
| label | Cooling_Strategy_Action | category | control action label |
| time | Timestamp | — | — |
