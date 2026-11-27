# apac-cloud log (hyperscaler/cloud releases, competitions, APAC HPC)

Date: 2026-11-27. Catalog: /home/user/workers/apac-cloud.json (12 records).
Download used: about 9 MB of samples plus about 25 MB of papers and docs in the scratchpad, so about 35 MB of the 120 MB budget.

## Seeds
- **Google PowerData2019**: I read the README, PowerData2019.md and power_trace_documentation.pdf (dated 2024-02-15). I listed the public GCS bucket `powerdata_2019` through the JSON API: 58 objects, 3.25 MB in total. I downloaded `cella_pdu6.csv.gz` and `machine_to_pdu_mapping.csv.gz`.
  - Columns: `time` (microseconds since 600 s before 2019-05-01 00:00 PT), cell, pdu, measured_power_util, production_power_util, and two bad_* flags.
  - Each file has 8,928 rows at 5-minute intervals and covers the whole of May 2019.
  - In this dataset "PDU" means a Google power domain of about 300-2,800 machines, not a rack PDU. Tier 2, Confirmed.
- **Kaggle "Data Center Cold Source Control Dataset"**: the dataset is `programmer3/datacenter-cold-source-control-dataset`, cited in Informatica 49 (2025), doi 10.31449/inf.v49i37.9609.
  - The Kaggle page now returns 404, and the API returns 403 "Permission datasets.get was denied", so the dataset has been removed or made private.
  - I recovered the columns and time range from a public notebook's source through `kernels/pull`. There are 3,498 hourly rows from 2025-01-01 to 2025-05-26 with 12 columns, including a Cooling_Strategy_Action label.
  - It is almost certainly synthetic: no gaps at all, 2025 dates, workload-to-chiller correlation r=0.96, cost a near-linear function of workload, and no stated provenance.
  - Chinese searches (数据中心 冷源群控 数据集 竞赛) found no competition as its origin. Status Closed, tier 4.

## Sub-channel: hyperscalers
- **Round 1**: Alibaba clusterdata README plus a blobless git clone of the full file tree; Azure Public Dataset README; Microsoft LLMPower/POLCA paper; Meta (web search); DeepMind cooling (web search).
- **Round 2**: Alibaba schemas grepped for power/temp/energy (none found); Azure GreenSKU and LLM 2024 docs; Huawei (sir-lab/data-release, serverless only); Tencent and Baidu (nothing); arXiv 2603.18383 and 2610.38315 (not APAC, lab GPU traces).
- **Round 3**: another search for Azure "power traces" on GitHub; Meta OSDI'26 PDF. Nothing new.
- **New records**: alibaba-clusterdata (T3, Confirmed, no power fields; GPU v2026 has an `asw_id` rack-domain field), azure-public-dataset (T3, Probable), meta-powersight-osdi26 (Unconfirmed, release promised).
- **Stopped** after round 3 produced nothing new.

## Sub-channel: competitions and dataset platforms
- **Kaggle**: the API `datasets/list` returns 404/401 without login, but `datasets/view/<owner>/<slug>` and `kernels/pull` work. Searches ran via WebSearch restricted to kaggle.com in 3 rounds: "cold source", "server room temperature", "PDU/CRAC", "data center energy PUE".
  - Results were only synthetic data (deeplumiere x2), estimate tables, and non-DC buildings.
  - Added `kaggle-synthetic-dc-telemetry-deeplumiere` (T4) and `kaggle-chiller-energy-singapore` (T4, real chiller plant but not a DC).
- **Tianchi**: the dataset search page loads through JavaScript, and the list API returns "api access denied!". WebSearch restricted to site:tianchi found only the Alibaba scheduling dataset (6287, same as clusterdata) and weather sets. Nothing DC-cooling related.
- **DataFountain**: I pulled the full competition list through `/api/competitions` (370 competitions) and grepped for DC, energy, temperature and cooling terms.
  - The only DC-related item is competition 1103, "电算协同促进能效提升探索与实践" (DCIC 2025, State Grid Fujian). It is a case or proposal competition with no dataset (cmptDataDescription is empty).
  - No CCF BDCI data-center energy competition exists in the list.
- **Hugging Face**: searched the API for "data center", datacenter, data-center, "server room", PDU, CRAC, HVAC, PUE, cooling, "gpu power", "power trace" and rack. The hits are memtrace bundles, document extractions, single-GPU experiments, synthetic "ClarusC64" sets, nvidia/PhysicsNeMo-Datacenter-CFD (simulated) and a commercial sample. Nothing real for DC telemetry.
- **Zenodo**: searched for fugaku, ABCI, TSUBAME, Nurion, Pawsey, Gadi, Sunway, Tianhe, "data center cooling", "datacenter power trace", "chiller data center" and "PUE data center". The only APAC hit was F-DATA.
- **Stopped** after 3 rounds with nothing new.

## Sub-channel: APAC HPC and testbeds
- **Fugaku F-DATA** (Zenodo 11467483, CC-BY): 38 monthly Parquet files, about 25 GB in total. I read the 21_04 footer and power columns through HTTP range requests. Job-level econ, avgpcon, minpcon and maxpcon. T3, Confirmed.
  - The ExaDigiT RAPS README mentions Fugaku in its UI notes; the loader itself was not inspected.
- **NTU Singapore TDC1.0 and TDC2.0** (DR-NTU Dataverse doi:10.21979/N9/R1KU6R and N9/BLBQ2T): I found these through the TSUSC papers' bit.ly links.
  - TDC1.0 has 328 files, about 1.26 GB, CC BY-NC 4.0, sampled every 5 s, with rack power per PDU feed (R1-1..R4-2), cold/hot-aisle temperature and RH at 3 heights, AC power, PUE and setpoints.
  - **The literature-testbeds channel had already recorded both as Confirmed tier 1**, so I did not duplicate the records. I deleted my extra sample files from /home/user/samples/ntu-tdc1/; README.pdf is the same file.
- **ABCI (AIST)**: the search snippet said its monitoring collects 1 s sensor data (rack inlet temperature, humidity, power), but the AIST.pdf on r-ccs.riken.jp now returns 404. No public release found, so I made no record. Unconfirmed lead.
- **TSUBAME (Tokyo Tech / ISCT)**: Japanese and English searches turned up only spec sheets and IPSJ papers. No data release.
- **Univ. Tokyo, Kyushu, Wisteria**: operations reports only.
- **KISTI Nurion/Neuron**: a 2020 KIPS paper describes per-node power collection. No release; recorded as Unconfirmed with a contact.
- **Pawsey and NCI**: no public telemetry. A 2019 arXiv paper (1912.05834) says Pawsey supplied data on request.
- **Chinese national supercomputing centers (Tianhe, Sunway)**: nothing found.
- **Stopped** after 3 rounds.

## Sub-channel: national portals (KR, CN, JP)
- **data.go.kr**: keyword searches for 데이터센터, 전산실, 항온항습(기), 서버실, PUE, 전산센터, "IDC 전기", 냉동기, "데이터센터 에너지" and "UPS 전력".
  - New: KHNP HQ DC 2020 monthly electricity split by UPS1-4, three water-cooled CRAH groups, the UPS-room CRAC and the turbo chiller (T3, Confirmed, sample saved).
  - New: Incheon city IDC monthly total for 2020-2021 (T3, Confirmed).
  - New: KEPCO regional DC contracted MW (T4, Probable).
  - To download, the read-only GET `selectFileDataDownload.do` returns an atchFileId, then `/cmm/cmm/fileDownload.do`. This needs a session cookie, and a captcha may appear when used heavily.
- **AI Hub (aihub.or.kr)**: site search plus WebSearch restricted to the site. No DC or cooling dataset. Dataset 239 (power-quality meters on factory equipment) is not a DC, and downloads are limited to Korean nationals. Rejected.
- **Chinese searches**: 数据中心 精密空调 数据集; 机房 空调 回风温度 数据; 数据中心 能耗 数据集; 冷源 控制; PUE 数据集; 冷水机组 运行数据 github; 飞桨 AI Studio; scidb.cn.
  - The only real DC dataset found was Kasetsart University (Thailand) on scidb, which literature-testbeds already covers.
  - The scidb API requires a POST, which I did not use.
- **Japanese searches**: データセンター 空調 データセット; 消費電力 計測; TSUBAME 消費電力 冷却 データ; スーパーコンピュータ 運用データ 公開. No dataset releases found.
- **Stopped**: 3 rounds per language with nothing new.

## Rejects (Closed or not a data source)
- **Kaggle programmer3 cold source control dataset**: removed (404/403) and likely synthetic. Kept in the JSON with status Closed because it was a seed.
- **Google DeepMind DC cooling data**: not public. The 2016 blog only promised to share methods in "an upcoming publication"; the 2018 post describes 5-minute snapshots of the internal sensors. Closed.
- **Microsoft "Characterizing Power Management Opportunities for LLMs in the Cloud" / POLCA (ASPLOS'24)**: the paper PDF (foci.uw.edu) has no data release, and aka.ms/LLMPower redirects to an MSR page that returns 403. Closed, no dataset.
- **DataFountain 1103 (DCIC 2025 电算协同)**: proposal competition with no data.
- **Huawei Cloud sir-lab/data-release**: serverless invocation traces only, with no infrastructure or power fields (based on search snippets; files not opened).
- **AI Hub 239**: factory equipment power quality, not a DC.
- **PolyU "global energy impact of raising space temperature" (Cell Rep Phys Sci 2023)**: model-based, no telemetry.
- **NTU DATA2018 paper**: superseded by the TDC1.0 and TDC2.0 releases (covered by literature-testbeds).

## Blocked hosts and site-side blocks
- community.oracle.com returns 403 (site-side Akamai block).
- www.microsoft.com/en-us/research returns 403 (site-side).
- WebFetch cannot resolve www.kaggle.com or community.oracle.com (tool network); curl works for kaggle.com.
- api.github.com and github.com API return 403 "No linked GitHub account". Use raw.githubusercontent.com instead; `git clone --filter=blob:none` worked.
- Tianchi list API returns "api access denied!" (application-level, not the proxy).
- shorturl.at returns 403.
- No CONNECT 403s from the proxy itself.

## Unfinished
- ABCI monitoring data: no reachable source.
- Nurion: email contact only.
- Pawsey: data on request only.
- Azure VM trace sampling interval not verified.
- The Alibaba v2018 and v2020 licence files were not read.

## Leads for other channels
- **IEEE DataPort "DC HVAC DT23"** (DATARK/DATCHECK, Yekaterinburg, Russia): an in-row DX unit on a one-rack testbed, 15-minute data from April 2025 to January 2026. It has 23 points, including compressor and outdoor-unit power, HGBP valve position, superheat, supply and return air temperature, rack inlet temperature and PUE. Belongs to literature-testbeds.
- **Zenodo 23237930** (RISE HEATWISE OCP two-phase D2C, Sweden): 5-minute server and CPU power and temperatures.
- **Zenodo 14067535** (CENITS Spain, PUE analysis and tuning, 3 MB zip).
- **Zenodo 13685426** (SURF Lisa node energy, arXiv 2409.08949).
- **LLM-PowerTrace** (arXiv 2610.38315): per-GPU 100 ms traces, release pending.
- **nvidia/PhysicsNeMo-Datacenter-CFD** on Hugging Face: simulated CFD, tier 4.
- **Kasetsart University DC energy meters** on scidb.cn (doi 10.57760/sciencedb.10792 from search snippet, not opened; already covered by literature-testbeds).
