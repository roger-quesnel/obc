# repositories channel log (2026-11-27)

Helper scripts are in the scratchpad subfolder `repositories/`, and all records are in /home/user/workers/repositories.json (10 records).
Downloads came to about 25 MB in total: small files, HTTP Range reads, and Parquet footer/column-chunk reads.

## Zenodo (zenodo.org/api/records, type=dataset after round 1)
- R1: "rack PDU" 0; rPDU 0; "intelligent PDU" 2 (junk); "data center" telemetry 12777 (noise; added type=dataset); "data centre" temperature (noise); CRAC "data center" (biology noise).
- R2 (type=dataset): "data center" AND temperature 183 -> 10069402; "data centre" AND (temperature OR cooling) 96 -> 22797095; "data center" AND cooling AND measurement 4; "PDU" AND "data center" 2 -> 23292970; "server room" 5 -> 21262042, 6778782, 3610078 (CFD), 24114200; "data center" AND power AND dataset 33 -> 23237930, 14163174 (later); "computer room air" 0; DCIM 681 (drone noise); "power usage effectiveness" 4; "operational data analytics" 1 -> HPC-ODA (LRZ; lead).
- R3: CRAH/CRAC/"air handler" 0; "rear door heat exchanger" 0; "in-row" 1 (noise); "precision air conditioning" 0; "chilled water" AND "data center" 0; "digital twin" 3 -> DC-CoolTwin (physics-based, tier 4); "thermal management" 7; "rack" AND "inlet temperature" 0; "branch circuit" 0; "outlet" AND PDU 2 -> **19456383 ORFEO pdu_power (NEW, tier 1)**; "air-cooled" 3; iPDU 0; humidity 18 -> 14163174 WEDISTRICT (NEW).
- R4: "HPC infrastructure measures" 21 (all 13 ORFEO tables); datacenter AND (cooling OR PUE OR power) 45 -> M100 (CINECA, lead), 10050368 HazardNet (CINECA, lead), 13685426 (SURF, lead).
- R5: "power distribution unit" 4; netbotz 0; "InRow" 4 (noise); "coolant distribution unit" 0; "chiller" AND "data center" 1 (DC-CoolTwin); "micro data center" 1; "edge data center" 0; "HPC" AND power AND telemetry 3 -> GWDG GPU telemetry 21932615 (lead); EPMS/BMS 1 (noise). "free cooling" 1 -> 17468985 (reanalysis; reject). Round 5 found nothing new, so I stopped.

## IEEE DataPort (through DataCite prefix=10.21227; the site search /search/node returned 404)
- R1: "data center" 33; "data centre" 7; datacenter 2; chiller 4; "interval control" 0; PDU 3; CRAC OR CRAH 0; "server room" 0; cooling AND server 9.
- New: DC-HVAC-S12 (wn93-2472), CH3 interval control (3dtf-rt63, the seed "Interval control dataset"), DC Health UFRN (e870-4e87). Others were judged not real telemetry: 9hb2-de87 says it "does not represent any single real data center facility"; bw1g-v447 is a simulation; sb14-fq81 is "Multi-Scale Hourly Electrical Load ... AI-Driven DCs", for which I read only the title; s6by-pf22 is synthetic; t88h-e712 is load-balancing traces with no telemetry described.
- Access friction for the seeds:
  - DT23 needs a subscription. The page is server-cached, and its documentation link was an expired signed S3 URL (403).
  - S12 needs a subscription, but its readme can be downloaded without login.
  - CH3 needs a subscription.
  - ESPOL Data Server Energy is Open Access but needs a free IEEE login.
  - I did not log in to any of them.

## Figshare (api.figshare.com/v2/articles/search, item_type=3)
- R1 (free text): rack PDU 0; mixed-word queries returned unrelated recent items, because the AND/space syntax is unreliable.
- R2 (quoted phrases): "data center" 25, "data centre" 25, "datacenter" 13, "server room" 2, "PDU" 25, "power usage effectiveness" 7, "data center cooling" 3, "liquid cooling" 11. None was real DC telemetry.
- Rejects: 26438938 (6SigmaDC simulated, password by email); 29816651 (immersion proof-of-concept figure data); 25442194 (LCA table).

## Dryad (datadryad.org/api/v2/search)
- R1/R2: "data center" 10, "data centre" 4, datacenter 0, "server room" 0, PDU rack 0, "data center" cooling 0, "server temperature power" 0, "data center energy" 112 (noise). Nothing relevant.

## Harvard Dataverse (api/search, type=dataset; the index also includes ICPSR/openICPSR)
- R1: "data center" 1252 (noise), "data centre" 361, datacenter 11, "server room" 0, rack AND PDU 0, "computer room" 0, "data center" AND cooling 7.
- R2: PUE 0, energy AND measurement 9, "server" AND "inlet temperature" 0, HPC power 0, chiller 1, UPS 1.
- Nothing relevant (openICPSR E119603 holds server thermal images: reject).

## DataCite (api.datacite.org/dois, resource-type-id=dataset)
- R1: "rack PDU" 1; "power distribution unit" AND (rack OR outlet) 4 (ORFEO); "data center" AND (CRAC OR CRAH OR in-row) 14 -> ScienceDB 10.57760/sciencedb.10792 (Kasetsart original; covered by literature-testbeds); "data center" AND telemetry 589 (noise, plus Kaggle "Green AI Data Center Telemetry"); "data centre" AND temperature/cooling AND measurement 143 (NERC noise; AAU/PSNC); "server room" 14 (AAU Danish versions); "chilled water" 0; "datacenter" AND (temperature OR power) 64 -> C3 Datacenter Hourly Power Usage 10.48806/3018497 (INL/OSTI, US lab lead).

## Mendeley Data (through DataCite prefix=10.17632; the site API /api/research-data/search ignored my query and returned the whole index)
- R1: "data center" 233, "data centre" 67, datacenter 9, "server room" 0, PDU 5, CRAC OR CRAH 17 (biology), rack AND temperature 2, chiller 44.
- Checked and rejected: rw5zf3mptb "Data Center Data" (file is "Solar and temp and wind data.xlsx"); vtnfbdkgr9 (review-paper documents); 4kkxxh4h8h (simulation forecasts); yzrjftx6tj (BOPTEST simulation; tier 4 chiller FDD).

## Hugging Face (api/datasets?search=, limit up to 1000)
- R1: data center 54, datacenter 27, data-center 54, data centre 58, data_center 54, hvac 30, cooling 20, pue 45, telemetry 177, dcim 1, server power 0, crac 193, chiller 1, thermal 152, power distribution 1, server room 0, rack pdu 0, smart pdu 0, ups 315.
- New: **David-Fit/Data_Centre_Electrical_Telemetry**, a validated Parquet derivative of the Kasetsart DC data (24 meters incl. CRAC1-6 and ULC1-12, 1-min, 2018-12 to 2022-04), also on Zenodo 22143264. The coordinator said Kasetsart is covered by literature-testbeds, so I did not keep a record. I did leave the sample I had already pulled (crac1 Jan 2022 subset and the footer) in /home/user/samples/hf-kasetsart-validated/ for the literature channel to use.
- Rejected:
  - Memtrace "datacenter-traces" repos (CPU simulation traces).
  - ClarusC64 "coherence-risk" sets (synthetic).
  - nvidia/PhysicsNeMo-Datacenter-CFD (simulation, tier 4).
  - tensorust (site registry).
  - dchub (index).
  - songboy2025/DCIM (one PDF).
  - simgar/h200 (lab GPU side-channel).
  - aeoxxian (GPU experiment outputs).
- R2: ipmi, power trace, gpu power, hpc, supercomputer, energy consumption, facility, rack, inlet, bms, building management, ups battery, chilled, cooling tower, thermal management, digital twin, server room, smart meter, electrical telemetry. Nothing new beyond David-Fit, so I stopped.

## OSF (api.osf.io/v2/nodes title filter; /v2/search returned 404)
- data center 30, data centre 5, datacenter 13, server room 1, PDU 1, CRAC 579 (substring noise). I checked files of mev2x (preprint PDFs), swzv7 (CAD files) and jc6bk (paper PDF). None had data.

## 4TU.ResearchData (data.4tu.nl/v2/articles/search)
- data center / data centre / server room / rack temperature / cooling servers each returned 25 fuzzy unrelated results. datacenter 0, PUE 0. Nothing relevant.

## GitLab (gitlab.com/api/v4/projects?search=)
- data center telemetry 3, datacenter dataset 0, rack pdu 1, pdu dataset 0, dcim 22 (NetBox/openDCIM code), crac 30 (noise), data centre 28, datacenter monitoring 4, server room temperature 3.
- ecs-lab ".../chatbot-for-data-center-telemetry-data" (ExaSage, UniBo) has only NER jsonl, no telemetry. It is a lead for the CINECA/ExaMon channel.
- ohwr/project/dces holds CERN OHWR DC environmental sensor hardware designs (tier 4, no data seen).

## GitHub
- **Blocked**: api.github.com, including search/repositories and code search, returns 403 "No linked GitHub account", and github.com HTML returns 403. The add_repo request was denied by the permission classifier.
- Only raw.githubusercontent.com works, and only for known paths. I used it for the Xarepo/RISE-green-data README and the cchantra/energydata README.
- I could not run GitHub sweeps.

## AWS Open Data Registry (registry.opendata.aws HTML, 1385 datasets)
- Keyword scan found only "dcc" (MIT Supercloud; covered by us-labs). The "datacenter" tag hits are NASA DAACs. Nothing else.

## Google Dataset Search (datasetsearch.research.google.com is fetchable; the first page of results is in the HTML)
- Queries: data center cooling (100+), rack PDU (100+ trade data), data center temperature measurements, server room temperature (50), data centre telemetry (49), CRAC data center (41), data center power consumption, PDU outlet power (8), data center PUE time series (1), chiller plant data center (50), in-row cooling, data center energy dataset.
- New: Zenodo 17468985 (reanalysis; reject). The rest were already known (NTU TDC2, DT23, AAU, ScienceDB Kasetsart) or Kaggle items for another channel ("Data Centre Warm Channel Temperature prediction", "Hyperscale Data Center Dataset", "AI Data Center Energy Efficiency Dataset 2026", "Green AI Data Center Telemetry Dataset", "Global Data Centre Energy Footprints", "Green Quantum Data Center Operations"). Most other results were market reports.

## Seeds
- DC-HVAC-DT23: Probable (subscription).
- Interval control (CH3): Probable (subscription).
- Data Server Energy (ESPOL): Probable (free login).
- Zenodo 7035829 (Kuzay): Confirmed during my sweep. The in-row cooler has 9 airIRG2* points at 10 s for about 4 h. I dropped my record because literature-testbeds covers it.
- RISE-green-data: Probable (README only). The larger RISE ICE measurement database looks partner-only. A web search says membership includes "access to a static open research database", with data delivered by ftp or a Kafka stream. ri.se/en/ice-data-center/partnering-program returned 403 to curl.

## Found by sweep, dropped as covered by literature-testbeds (per coordinator)
- Kuzay 7035829/19735846.
- AAU/PSNC 22797095.
- RISE HEATWISE 23237930.
- Ilager UCC'23 10069402.
- Kasetsart (ScienceDB 10.57760/sciencedb.10792, HF David-Fit derivative, Zenodo 22143264).
- I deleted my duplicate sample folders for these.

## Rejects
- Zenodo:
  - 16763789 (PDF of a simulation study).
  - 24114200 (LaTeX package).
  - 3610078 (CFD results, tier 4).
  - 23576763 DC-CoolTwin (physics-based, tier 4).
  - 23292970 PUE benchmarks (published annual PUE figures, not series; tier 3 at best).
  - 17468985 (climate reanalysis).
  - 20621054 (lab climate, not a DC).
- IEEE:
  - 9hb2-de87 (not a real facility).
  - bw1g-v447 (simulation).
  - s6by-pf22 (synthetic).
  - fc5m-qt51 (chiller simulated data).
- Figshare: 26438938 (simulated, password-gated); 29816651 (lab immersion figures).
- Mendeley: rw5zf3mptb (weather only); 4kkxxh4h8h, y6pgrd2chj (simulation).
- HF: see the list above.

## Blocked hosts / friction
- api.github.com and github.com: 403 "No linked GitHub account" (not a network block).
- ieee-dataport.org: files need login or subscription. Signed S3 doc links on cached pages expire (403 AccessDenied "Request has expired").
- www.ri.se: 403 to curl (looks like a site-side block).
- Mendeley site search API: query ignored; /public-api/datasets search 404.
- OSF /v2/search: 404.

## Leads for other channels
- European HPC:
  - CINECA HazardNet Marconi A2 inlet/outlet temperature and power (https://zenodo.org/api/records/10050368).
  - CINECA M100 (Zenodo 7588815 etc.).
  - LRZ HPC-ODA (Zenodo 4671477).
  - SURF "Generic and ML Workloads in an HPC Datacenter" (Zenodo 13685426).
  - GWDG GPU Node Telemetry (Zenodo 21932615; title seen only).
  - ExaSage chatbot repo (gitlab.com/ecs-lab/courses/lab-of-big-data/chatbot-for-data-center-telemetry-data).
- US labs: INL "C3 Datacenter Hourly Power Usage" DOI 10.48806/3018497 (DataCite metadata only; https://www.osti.gov/servlets/purl/3018497 not opened).
- Kaggle: "Green AI Data Center Telemetry Dataset" (10.34740/kaggle/dsv/17743576) and the Kaggle items listed under Google Dataset Search.
- Literature-testbeds: the Kasetsart validated Parquet derivative on HF (David-Fit/Data_Centre_Electrical_Telemetry) and Zenodo 22143264. It allows column-chunk range reads. The curator says the license is unspecified.
- Tier 4: nvidia/PhysicsNeMo-Datacenter-CFD (HF); Zenodo 23576763 DC-CoolTwin; OHWR dces sensor hardware.

## Unfinished
- GitHub sweeps were not possible (blocked).
- IEEE DataPort file contents were not inspected (paywall).
- The ORFEO ipmi_sensor table was not sampled (340 MB/day). The footer-only read was not done.
