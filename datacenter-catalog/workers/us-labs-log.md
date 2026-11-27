# us-labs log (US national labs, HPC centers, US gov catalogs)

## ORNL / OLCF
- R1: Figshare API article 24391240 (Frontier HPC & Facility Data) -> downloaded 20 MB xlsx, read Readme dictionary, full year 10-min. CONFIRMED.
- R1: OSTI API doi=10.13139/OLCF/1861393; Constellation page; GitHub README (raw.githubusercontent). Summit = node-level BMC only; no MTW/cooling tower/RDHX facility points in variable list. Globus-only.
- R2: OSTI q="Summit power thermal dataset", "supercomputer power dataset", "HPC telemetry dataset" -> new: Frontier Job-Centric Telemetry (10.13139/OLCF/3013979, 470 GB Globus), Summit GPU DBE snapshots (10.13139/OLCF/1970187, 60.5 GB Globus).
- Globus: transfer.api.globus.org endpoint info returns AuthenticationFailed w/o credentials; no HTTPS direct links found.
- Note: OSTI API product_type filter returns []; filter client-side instead.

## NREL / NLR
- R1: OSTI q="power usage effectiveness data center" -> NLR PUE 10.7799/3015212 -> resolves to data.nlr.gov/submissions/300 (503).
- R1: data.openei.org search PUE, Eagle, Kestrel, Peregrine, ESIF, HPC, "data center", "Research Support Facility" -> submissions 8616 (PUE), 8615 (Eagle node power), 8617 (Eagle GPU 6 nodes), 5860 (Eagle 11M jobs), 8642 (Eagle jobs+energy), 8213 (Eagle jobs 3 mo), 8643 (Kestrel jobs), 8651 (GenAI power profiles), 8284 (Peregrine), 358/8146 (RSF 2011 measured incl. Total Data Center kW).
- All newer submissions' files point to data.nrel.gov/system/files/<n>/ or data.nlr.gov/system/files/<n>/ ; none mirrored at data.openei.org/files/<n>/ (404 for 8616). Old ones (5860, 358) are hosted on data.openei.org/files and were retrieved.
- OEDI S3 oedi-data-lake top-level listing: no HPC/ESIF prefix. Buckets nrel-pds-hpc / nlr-pds-hpc: NoSuchBucket.
- Wayback (web.archive.org) CDX: TLS/tunnel closes (ws_closed_mid_exchange) twice; archive.org/wayback/available returned 429. Gave up (lead also confirmed no snapshot).
- RSF data center sub-meter rumor: CONFIRMED as 'Total Data Center (kW)' hourly 2011 column in rsfmeasureddata2011.csv.

## ALCF (Argonne)
- R1: reports.alcf.anl.gov/data catalog + machine pages + data dictionaries.
- Mira "TH" files = TASK_HISTORY (job task records: ID, CONTROLSYSTEM_TASKID, LOCATION, TIME_START/END, COBALT_JOBID, EXITSTATUS, SHAPEA-E ...). NOT thermal / coolant monitoring.
- Mira RAS_EVENT has categories Coolant_Monitor, Fan, Temp_Sensor, AC_TO_DC_PWR (events, rack location).
- New: POLARIS_GPU_NODE (GPU power/temp per GPU, 2023-09..2026-11, 4.6 GB gz for 2023 file). No Theta/Polaris node or facility power dataset; Theta has GEOPM power-cap experiments.
- Downloads gated: data/<file>.csv.gz -> 302 login.html form (First/Last name, Email, Comments). Not filled.

## MIT SuperCloud
- dcc.mit.edu: v1 on public S3 (CC BY-NC-ND). V2 "MIT AI Systems Dataset: Environmental, Compute, and Workload Traces" (HPEC 2026) - page still says "Coming soon (October 2026)", DUA via DocuSign "not yet available" -> Unconfirmed.
- S3 also has 2022-hpca/ (restrictive use terms) and challenges/.

## data.gov
- R1: catalog.data.gov CKAN API (/api/3/action/package_search) now 404; new catalog.data.gov/search?q= JSON returns few/irrelevant hits for "data center", "power usage effectiveness", "PDU", "CRAC", "cooling tower supercomputer", "HPC power", "NLR HPC", "Eagle", "supercomputer", "datacenter", "data center energy". Nothing new (only NASA Sustainability Base plug loads, ENERGY STAR data center storage product lists, "Data Center Energy Efficiency Focus Groups" - not telemetry).

## LLNL
- R1: web search "LLNL LAST dataset Lassen"; OSTI record 2446528 (Lassen Job Data, DOI 10.11579/2446528, no description). git clone --filter=blob:none of github.com/LLNL/LAST (github.com HTML returned 403 to curl, but git + raw/media.githubusercontent worked).
- LAST contains: Lassen-Supercomputer-Job-Dataset (CSM job/node energy, 715 MB node history) and Power-Provisioning-Dataset (Perlmutter 60 s, Cori 30 s full system kW; Summit/Sierra quartile summaries; Marconi100, Lumi, Hawk). Downloaded Perlmutter full (trimmed to 4 weeks), Cori head. CONFIRMED.
- R2: OSTI "job power dataset", "rack power dataset", "PDU power data", "LDMS dataset": nothing new for LLNL.

## LANL
- usrc.lanl.gov pages now 404; current page www.lanl.gov/engage/organizations/aldsct/hpc/usrc/data lists: ATLAS (CMU PDL), VPIC restart files, Trinity Open Science Environmental Sensors (SEDC: voltage, temp, fan speed, water flow; 2016-02-09..18), Memory Usage Statistics (Grizzly/Badger/Snow), 1995-2005 failure data, storage stats.
- Trinity SEDC file is FTP-only (ftp://hpc-ftp.lanl.gov/data/operational/trinity_open_science_SEDC.tar.gz); https on that host resets TLS; FTP not possible via 443 proxy. Probable.
- No Mutrino/Grizzly power or thermal dataset found.

## Sandia
- RAIICE data catalog (sandia.gov/raiice) "Building, HVAC & Data Center Operations" category (13 posts): DC-relevant entries are only re-listings of Frontier figshare, Summit, IM3 data center load projections; others are building/HVAC FDD (LBNL FDD, ASHRAE RP-1043 chillers, etc.).
- Web search for Sandia LDMS Eclipse/Astra public data: none released. Unconfirmed / nothing to record.

## NCSA Blue Waters
- bluewaters.ncsa.illinois.edu/data-sets: Globus collection 'Blue Waters System Monitoring Data Set'. SEDC cabinet data (CAB_KILOWATTS, INLET_TEMP, XDP_AIRTEMP, FANSPEED, VALERE rectifier V/I/temps, XDPALARM, door status) -> best tier-1 candidate in channel, but Globus-login gated. Illinois Databank has only Monet network dataset (not pursued).

## NERSC
- OMNI: no public release found (only papers/slides). Public NERSC power = LAST Perlmutter/Cori system kW.

## TACC / Purdue
- FRESCO (frescodata.xyz) job/failure data incl. Stampede; partitions withheld until 2026-12-12. No TACC power dataset found (TACC Stats/HPCPerfStats tooling only).

## NCAR
- No NWSC facility dataset found; opensky.ucar.edu behind Cloudflare challenge. Unconfirmed.

## PNNL
- Only pnnl/Smisc R package PowerData.RData (209 bytes, "altered subset of total rack power for one rack") -> rejected as trivial. PNNL-38601 report on AI data center synthetic data generation (not opened; lead).

## OSC (Ohio Supercomputer Center)
- arXiv 2608.12993 HTML opened: confirms "Power is measured directly at rack PDUs every [30] sec ... downloaded through the center's Prometheus metrics API with access provided by the data center ... this data set is manually collected and not publicly available." 74 racks, 6 days (2026-03-13..18), mean 883.8 kW. -> CLOSED (reject).

## LBNL
- datacenters.lbl.gov benchmarking: only historical case-study reports / summary tables (2003-2010), no time-series downloads found -> not recorded.
- LBNL FDD datasets (OpenEI 5763) recorded as tier 4.

## ORNL extra
- OSTI q=ExaDigiT: RAPS software (code-127899), LC-Opt (Frontier cooling Modelica RL benchmark), tech report "Providing Thermal Stability for an Exascale Supercomputer: Frontier's Cooling System" (10.2172/3013860, paper, no data). RAPS README says Frontier telemetry is not public; public Frontier SWF workload trace (github.com/ORNL/redi) exists - not opened.

## Stopping
- OSTI: 3 rounds (seed DOIs; 5 generic dataset queries; 12 more specific queries + ExaDigiT). Round 3 produced only already-known datasets -> stopped.
- OpenEI: 2 rounds (8 + 3 queries); last round only non-DC FDD. Stopped.
- data.gov: 1 round of 11 queries, nothing relevant; API changed (CKAN endpoint 404) -> stopped.
- Web search: ~9 queries across sub-channels; last 3 (Sandia, TACC, generic Zenodo US lab) gave nothing new for this channel.

## Rejects
- OSC rack-PDU 30 s trace (arXiv 2608.12993): explicitly not publicly available (Closed).
- PNNL Smisc PowerData: 209-byte illustrative altered sample, not useful.
- ALCF Mira "TH" files: they are TASK_HISTORY job records, not thermal (kept within alcf-job-and-status-datasets, tier 3).
- LBNL data center benchmarking database: static summary tables, no series found.
- usrc.lanl.gov legacy pages: 404 (moved to lanl.gov).

## Blocked / unreachable hosts
- data.nrel.gov: connect_unreachable 502 (rechecked at end of run: still down).
- data.nlr.gov: 503 maintenance (submissions and /system/files/) - rechecked at end: still 503. Affects NLR PUE (300), Eagle node power (288), Eagle GPU (301), Eagle jobs (295, 152), Kestrel jobs (302), GenAI power (312), Peregrine (235).
- web.archive.org: TLS tunnel closed mid-exchange (ws_closed_mid_exchange) x3; archive.org/wayback/available 429.
- hpc-ftp.lanl.gov: FTP only; HTTPS connection reset.
- github.com / api.github.com: 403 'No linked GitHub account' (account linkage, NOT a network block); used raw.githubusercontent.com, media.githubusercontent.com (LFS) and anonymous git clone instead.
- opensky.ucar.edu: Cloudflare turnstile challenge.
- Not blocked but gated: Globus (ORNL Constellation, NCSA Blue Waters) needs login; ALCF downloads need name/email form; MIT DCC v2 needs DUA (not yet available).

## Unfinished
- Verify NLR files (PUE, Eagle node power, Eagle GPU, Peregrine, GenAI) when data.nlr.gov returns; then pull PUE parquet (likely small) and one Eagle year partition.
- Summit / Frontier job-centric / Blue Waters SEDC require a Globus account to sample.
- ALCF POLARIS_GPU_NODE requires form submission.
- MIT DCC v2 environmental release: recheck dcc.mit.edu.
- Cori full-file end date not checked.

## Leads for other channels
- HazardNet dataset (CINECA Marconi A2, inlet/outlet temps + power, 3312 nodes, 2019) zenodo.org/records/10050368 (seen in search only).
- IEEE DataPort "DC-HVAC-DT23 data center cooling telemetry" (experimental DC cooling, rack inlet temps, 2025-2026) (search only).
- Marconi100 job_table.parquet zenodo.org/records/10127767; Adastra MI250 zenodo.org/records/14007065 (from RAPS README).
- LAST Power-Provisioning also includes Marconi100 60 s, Lumi 10 min, Hawk 15 min system power (EU channel).
- ASHRAE RP-1043 chiller fault dataset (via RAIICE).

## Process notes (after lead message)
- Helper scripts and scratch HTML moved to scratchpad/us-labs/ (bin/add.py writes only /home/user/workers/us-labs.json). Before the lead's note I used generic scratch names at the scratchpad root (s.html, l.html, c.html, t.out, dg.html, rc.html, r1-3.html); these may have collided with other workers' files of the same name during the run.
- Downloads done this run (~33 MB total): Frontier xlsx 20 MB (full), Perlmutter CSV 10.9 MB (full), RSF CSV 0.47 MB, MIT GPU CSV 0.57 MB, plus Range-limited heads (Cori, Lassen, MIT node-data; ALCF returned a redirect). Any further pulls should use curl --max-filesize as some servers ignore Range.
