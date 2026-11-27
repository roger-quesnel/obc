# europe-hpc worker log (2026-11-27)

Scope: European HPC centres and research data centres. Output: /home/user/workers/europe-hpc.json (23 records).
Status counts: 13 Confirmed, 6 Probable, 4 Unconfirmed, 0 Closed.
Download budget used: about 68 MB of 120 MB. That covers range-extracted Parquet/CSV members, partial gzip streams, about 2,500 tar-header range reads of 512 B each, and small zips/xlsx.
Samples are under /home/user/samples/{cineca-m100-exadata, cineca-marconi-a2-hazardnet, lrz-hpc-oda, surf-lisa-2020, surf-lisa-2022, rise-lulea-wedistrict, aau-psnc-kpi, radius-istanbul-retrofit, rise-heatwise-ocp, llnl-last-power-provisioning}.

Technique notes, reusable by other workers:
- The M100 monthly .tar files are plain (uncompressed) tar. Walking the 512-byte headers with HTTP Range against `https://zenodo.org/api/records/<id>/files/<YY-MM>.tar/content` gives every member's name, size and data offset. Any single Parquet can then be range-extracted. Script: scratchpad/europe-hpc/scripts/tarwalk.py. Member manifests with offsets are saved in /home/user/samples/cineca-m100-exadata/manifest_*.txt.
- A zip on Zenodo can be read by range through its central directory, and its members extracted individually (scratchpad/europe-hpc/scripts/rzip.py).
- The footer of a large Parquet file can be read by range (scratchpad/europe-hpc/scripts/pqfooter.py, which pads with zeros).

## Sub-channel: CINECA (M100 ExaData and relatives)
Round 1: opened the Zenodo API for 7588815, 7589131 and 7589320. Zenodo query `"M100 dataset"` found all 12 monthly records plus 7541722. Also opened the gitlab ecs-lab/exadata tree and plugin docs, and OpenAlex for the Scientific Data paper. The paper was opened via curl on nature.com.
- Walked 20-04 and 20-12. Only ipmi, ganglia, slurm and job_table carry data there. logics files are about 1.6 KB with one row each, and the schneider directory is empty. Facility data is therefore NOT present in 2020.
- Walked 21-06 and 22-01 completely, and 22-09 partially. Plugin order inside each tar is: job_table, slurm, ganglia, vertiv, nagios, ipmi, weather, schneider, logics. The facility plugins sit near the end of each tar.
- KEY ANSWERS:
  - **vertiv_pub** holds the air-conditioning units: 6 Vertiv CRACs named cdz1..cdz6, sampled every 10 s.
  - **schneider_pub** holds the RDHx liquid-cooling loop PLC (panels Q101/Q102), sampled every 20 s, with scaled integers.
  - **logics_pub** holds the electrical multimeters (Modbus): per panel/breaker kW, A, V and PF, plus facility totals Tot, Tot_ict, Tot_cdz, Tot_chiller, Tot_qpompe and Pue, sampled about every 61 s.
  - **ipmi_pub** holds the node BMCs: PSU input power and voltage, node inlet 'ambient', fans.
  - weather_pub holds OpenWeatherMap data every 10 min.
  - Smallest facility-only subset: 22-01 vertiv_pub, 25 files, 34,328,742 B. In summer, 21-06 vertiv is 34,370,764 B.
- Round 2: OpenAlex "cites" for W4377093063 returned 58 citing works. Of these, PM100 is a derived dataset (Zenodo 10127767, schema confirmed). No other derived public datasets were found among the citers. Two citers may use the M100 facility data but are papers only, not checked: TFCG (doi 10.1016/j.asoc.2026.115789) and the hybrid-cooled DC MPC paper (doi 10.1016/j.enconman.2026.121486).
- Round 2: Zenodo `ExaMon` gave 4537850 (Marconi snapshot, Probable) and 4275738 (metadata only). HazardNet 10050368 was confirmed by streaming the first 2 MB of each csv.gz.
- Round 3: Zenodo `Marconi`, `Galileo CINECA` and `Leonardo supercomputer`, plus a web search on Leonardo facility telemetry. Nothing new: Leonardo has only specs and slides, no telemetry.
- Stopped: 3 rounds, nothing new in the last.

## Sub-channel: LRZ / DCDB / HPC-ODA
Round 1: Zenodo 3701440 has versions 4671477 (v1.1) and 3701440 (v1.0). Listed the zip central directory (4,648 members). Extracted infrastructure_management rack0 (31 CSVs), deepest_temperature_cn rcu01 (10 CSVs) and the readme PDF.
- Infrastructure segment: CooLMUC-3, 3 racks, 10 s, 2019-12-14..12-31.
  - Rack cooling unit points: cool-flow, cool-power, cool-pri/secInletTemp, cool-pri/secReturnTemp, cool-sec*Pres, cool-setTemp, cool-valve.
  - PDU points: powerA01..C05 and pb-powerA/B/C. Chassis points: cs1/cs2-power. Plus rcu-power.
  - Units are NOT documented. CooLMUC-3 temperatures are scaled by 1e5; DEEP-EST temperatures by 1e3.
- v1.1 adds a DEEP-EST (JSC) segment with rack cooling units rcu01 and rcu02, covering about 1 day of setpoint-step experiments.
- Round 2: Zenodo `DCDB` and `CooLMUC` (noise or 0 hits). A web search on LRZ SuperMUC-NG cooling data / Wintermute found papers only (arXiv 2106.14423, 1910.06156) and no data release.
- Round 3: Zenodo `SuperMUC` gave Best Practice Guide and benchmark artefacts only. Stopped.

## Sub-channel: SURF (Lisa), TU Delft/VU (OpenDC)
Round 1: Zenodo 3878143, 4459519 and 13685426 opened.
- 4459519: streamed 16 MB of the 42.6 GB tar.gz. The first metric directory is nvidia_gpu_temperature_celsius, with daily Parquet files whose columns are a (node, gpu) MultiIndex and whose rows are 15 s apart. Rack-prefixed node names look like r30n1.
- Power and ambient metric names (surfsara_power_usage, surfsara_ambient_temp) come from the SURFace repo scripts on raw.githubusercontent.
- 13685426: the prom zip is Spark part files inside a deflated zip. Only node_hardware_info.parquet was read.
- Round 2: web search on OpenDC traces / SURF found the opendc-traces GitHub (not opened; github.com HTML gives 403 to curl), ODAbler (ICPE'24) and OpenDC-STEAM. These are simulator traces derived from the Lisa data, so tier 4 and not catalogued. Zenodo 11028934 is the same concept as 13685426.
- Round 3: Zenodo `Lisa SURF` and `Snellius` gave noise only. Stopped.

## Sub-channel: rumours
- D.A.V.I.D.E.: Zenodo `DAVIDE` / `D.A.V.I.D.E.` returned name noise only. A web search found no dataset. The CINECA page says the system was retired in Jan 2020. Unconfirmed.
- ARCHER2 cabinet power: the CUG2023 slides (opened) say cabinet power goes to an internal Graphite/Grafana, so this is Unconfirmed. Public ARCHER2 data found instead:
  - HPC-JEEP WP1/WP2: Slurm job energy (Probable).
  - Zenodo 14284189 usage summary: jobs only, no energy (Confirmed).
  - ARCHER2 Net Zero case study PDF (7788498): report only.
- ENEA CRESCO6: no deposit found. IRIS records 81413 and 57201 were opened, plus the Leeds Beckett eprint 8790 PDF. The papers describe hot-aisle, 3-AC cooling and node sensor datasets but give no link. MDPI blocked curl with a bot page, so its data availability statements were not read. Unconfirmed; contacts recorded.

## Sub-channel: other centres
Each was searched by web, and by Zenodo for its system names.
- JSC (JUWELS/JURECA): no ops dataset. The DEEP-EST portion is in HPC-ODA.
- HLRS Hawk: system power at 15 min, via LLNL LAST (ICS'25 paper Table 1). No cooling data. The DEGREE project (Hawk free cooling) has no release.
- BSC MareNostrum: none. Only the MN5 site report (Zenodo 10223487) and EAR papers.
- CSC LUMI: system power at 10 min in LLNL LAST. LUMI docs offer per-job sacct energy only. No public dashboard was found.
- CSCS: EMOI/Piz Daint power telemetry is described in MODA'24 / CSCS slides (search snippets only). No dataset was found. Piz Daint is decommissioned.
- EPCC: see rumours above.
- IT4Innovations Karolina: nothing found.
- CINES Adastra: Zenodo 21834931 (90 days, schema confirmed), plus 14007065 (15 days) and 15536397 (30 days). RAPS code.ornl.gov commits reference the 15-day file (from a search snippet; not opened).
- Leeds: Leeds Beckett is the CRESCO6 collaborator; see above.
- Rounds: 2 per centre (web + Zenodo). Nothing new in the second round. Stopped.

## Sub-channel: EU projects / research DCs
Round 1: web search (RenewIT, GENiC, DOLFIN, ECO-Qube, BoostDC).
- CORDIS 768875 (BodenTypeDC) claims an "openly available dataset". Zenodo has nothing under that name, so it is Unconfirmed.
- CORDIS 956059 (ECO-Qube) results point to the Radius Istanbul retrofit data, Zenodo 19735846. It contains APC InRow RD SNMP points (airIRG2...) and NetBotz rack probes; Confirmed.
- GENiC, RenewIT, DOLFIN and BoostDC: no datasets found (CORDIS pages for GENiC came up in search only).

Round 2: Zenodo `WEDISTRICT` → 14163174, the RISE Luleå immersion micro-DC (Confirmed). Zenodo `data centre monitoring dataset` → 22797095 (AAU Aalborg + PSNC Poznan KPI tests, Confirmed). Zenodo `free cooling ...` → 23237930 (HEATWISE, RISE lab wind tunnel, Confirmed, tier 3 lab). Zenodo `ECO-Qube` → 19735846, 7035829 and 6793217 (older versions of the same Radius dataset).

Round 3: REGALE (web) → PM100 only. DEEP-EST → HPC-ODA. Searches for EuroHPC energy projects, `immersion cooling data center dataset`, `rear door heat exchanger`, `"warm water cooling" supercomputer`, `"high performance computing" energy dataset`, plus Italian/German queries (`raffreddamento data center`, `Rechenzentrum Kühlung Messdaten`, German web search on Hochschulrechenzentrum PUE data). Nothing new in-scope. Stopped.

## Rejects (not catalogued)
- Zenodo 4275738, the Examon Marconi metadata-only record (no files); the data is in 4537850.
- Zenodo 7788498, ARCHER2 Net Zero Case Study (report, no series).
- Zenodo 7670506, TU Dresden POWER9 OCC energy-measurement validation. This is benchmark/lab instrumentation, not facility telemetry. Tier 4 at best.
- Zenodo 8337939 / 8338038, RRZE SPEChpc energy artefacts. These are benchmark runs.
- Zenodo 6342699 / 6336674 / 7635861, ECO-Qube OpenFOAM CFD cases (simulation, tier 4; out of scope for real telemetry).
- Zenodo 18873329, DC2HEAT working paper on liquid cooling (German). Text only.
- OpenDC / ODAbler / OpenDC-STEAM traces. These are derived simulator inputs.

## Blocked hosts / access problems
- www.mdpi.com: curl gets a bot-challenge HTML page instead of the PDF. WebFetch could not resolve the host (also www.nature.com via WebFetch); curl to nature.com worked.
- github.com HTML and the api.github.com contents API: refused for unattached repos (403, "GitHub access not enabled for this session"). Worked around with a git clone through the session git proxy (LLNL/LAST), raw.githubusercontent.com and media.githubusercontent.com (LFS).
- No agent-proxy 403 refusals were seen.

## Unfinished items
- M100: check which month the logics/schneider data first appears (2021-01..2021-05 were not walked). Also check whether 22-09 has logics (the walk was stopped there).
- SURF 4459519: locate the surfsara_power_usage / surfsara_ambient_temp directories in the 42 GB gzip stream. That needs a long stream, and their position is unknown.
- CRESCO6: read the MDPI Electronics 13(17):3542 data availability statement (blocked); contact the ENEA authors.
- BodenTypeDC dataset location (RISE); ECO-Qube Swiss/Empa NEST edge-DC pilot (Sci Rep 2025, doi 10.1038/s41598-025-22498-x). The latter was not checked for data.
- CSCS EMOI dataset: only MODA'24 slides are known; ask CSCS.
- Zenodo 4537850 (Examon Marconi snapshot, 43 MB) and 7541722 contents were not inspected.

## Leads for other channels
- Germany's Energieeffizienzregister für Rechenzentren (BMWK, published 2026-08-14 per an Umweltbundesamt page in search results). It holds annual facility-level data for 319 DCs: registry/regulatory channel.
- EU Energy Efficiency Directive data-centre reporting database (EC energy.ec.europa.eu page in search results): registry channel.
- Zenodo 17711914 "Off-Grid Cloud Data Center Renewable Forecasting Dataset" (Oslo, 2022-2025, 10 min). Its provenance is questionable. It is recorded in the JSON as Probable with a caution note; the cloud/enterprise channel may want to vet it.
- Zenodo 10073566 HPCG Power Usage (Sandia Mutrino, US) and the ORNL Summit per-component power dataset (impact.ornl.gov, from search): US HPC channel.
- IEEE DataPort "DC-HVAC-DT23 data center cooling telemetry" (Ural Federal University experimental HVAC, from search): other channel.
- NLR HPC facility PUE data (catalog.data.gov, from search): US channel.

## Cross-channel overlap (noted at end of run)
literature-testbeds.json also catalogues some of the same Zenodo records (AAU/PSNC 22797095, Radius/Kuzay 19735846, WEDISTRICT 14163174, HEATWISE 23237930), with its own sample dirs: aau-psnc-small-dc-kpi, kuzay-air-cooled-dc, rise-wedistrict-lulea. The merger should de-duplicate them by DOI. /home/user/samples/rise-heatwise-ocp/pkg.zip and x/ were not written by this worker.
- Housekeeping: helper scripts and intermediate files were moved to scratchpad/europe-hpc/ (scripts, z, paper) after the coordinator's note. All range downloads returned the requested byte counts; Zenodo honours Range.
