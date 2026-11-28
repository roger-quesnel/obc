# Acquired data (step 1)

Downloaded 2026-11-27/28 into `datacenter-catalog/acquired/`. That folder is git-ignored (about 2.2 GB), so this file is the record of what is there and how to fetch it again.
The commands are the ones that were run; each source's licence is in `catalog.json`.

| Folder | Source | What | Span | Interval | Size | Licence |
|---|---|---|---|---|---|---|
| `ntu-tdc2/TDC2.zip` | NTU Singapore TDC2.0, doi:10.21979/N9/BLBQ2T | 12 racks × 2 rPDUs × 24 outlets (kW, V, A, PF, kWh) plus PDU totals; rack front/back temp+RH at 3 heights; 2 DX CRACs (PCU-4, PCU-5): supply/return air T+RH, supply air velocity, refrigerant line temps and pressures, power of main, compressors, evaporator and condenser fans; outdoor T+RH; cold-aisle differential pressure; dehumidifier power. Also `test-plan.xlsx` (setpoint experiments) and the sensor schematic | 2022-09-01 to 2023-02 (the zip's folders stop at 2023-02; the README figure mentions 2023-03) | 30 s | 1.52 GB, 129,922 files; zip test passed | CC BY-NC 4.0 |
| `orfeo/` | ORFEO, Trieste; Zenodo 19456383 (pdu_power), 19453592 (energy_meter) | 195 outlets on 15 PDUs, outlet W with connected device; building 3-phase line meter (P, Q, cosφ, V L-N and L-L, I per line, kWh) | 2026-03-02 00:00 to 2026-03-29 00:00, 27 daily files each, no day missing | 30 s | 34 MB | CC BY 4.0 |
| `cineca-m100/21-06/`, `22-01/` | CINECA Marconi100 ExaData, Zenodo 7589131 (21-06), 7589942 (22-01), byte ranges from the monthly tar | `vertiv_pub` 6 CRACs (25 metrics), `schneider_pub` RDHx water loop PLC (164 metrics), `logics_pub` panels and breakers incl. facility totals and PUE (37 metrics), `weather_pub` (10 metrics). Plugin docs in `cineca-m100/docs/` | June 2021 and January 2022 (summer and winter) | 10 s / 20 s / ~61 s / 10 min | 260 MB, 472 Parquet files, sizes and PAR1 headers verified | CC BY 4.0 |
| `lrz-hpc-oda/rack0..rack2/` | LRZ HPC-ODA CooLMUC-3 infrastructure segment, Zenodo 4671477 (members range-extracted from the 1.56 GB zip) | Per-rack warm-water cooling unit (primary/secondary inlet and return temp, pressures, flow, valve, setpoint, removed heat) and 21 power channels | 2019-12-14 00:00:10 to 2019-12-31 22:59:50 | 10 s | 340 MB uncompressed (93 CSVs) | CC BY 4.0 |
| `kasetsart/power_test.csv.gz` | Kasetsart Univ., Energy Informatics 2024 | Circutor 3-phase meters: 2 CRACs (ADB1_CRAC3, ADB1_CRAC4), 2 rack load centres (UDB1_ULC_5, UDB2_ULC_6), 58 columns | 2018-05-16 14:41 to 2018-07-10 10:21 (about 8 weeks, not the 3 months the catalog stated) | 30–31 s or 45–46 s per meter (not ~15 s) | 21.8 MB | paper CC BY 4.0; repo licence not stated |
| `frontier/frontier2023.xlsx` | ORNL Frontier, Figshare 24391240 | 3 cooling subloops (return temp, flow), overall supply temp and flow, waste heat, compute/accessory/total power, PUE; units in row 2 of sheet `Frontier2023` | 2023-01-01 to 2023-12-31 | 10 min | 20 MB | CC BY 4.0 |
| `google-powerdata-2019/` | Google cluster-data PowerData2019, `gs://powerdata_2019` | 57 power domains (normalised power utilisation) + machine→domain mapping | May 2019 | 5 min | 3.3 MB, 58 files | CC BY 4.0 |

## Re-fetch commands

```bash
# NTU TDC2.0 (whole zip only; the server ignores Range)
curl -L -o TDC2.zip https://researchdata.ntu.edu.sg/api/access/datafile/114645
# ORFEO: list files then download each
curl -s https://zenodo.org/api/records/19456383 | python3 -c 'import json,sys;[print(f["key"],f["links"]["self"]) for f in json.load(sys.stdin)["files"]]' | while read k u; do curl -sL -o "$k" "$u"; done
# CINECA: one metric by byte range (offsets in samples/cineca-m100-exadata/manifest_<yy-mm>_facility_members.txt; end = offset + size - 1)
curl -r 11084573184-11086072153 -o Return_Air_Temperature.parquet https://zenodo.org/api/records/7589942/files/22-01.tar/content
# LRZ: range-extract members from the zip (script in the session's tools/rzip.py)
python3 rzip.py https://zenodo.org/api/records/4671477/files/HPC-ODA_Dataset_Collection.zip/content get out infrastructure_management/sensors/rack0/rack0.cool-flow.csv
curl -L -o power_test.csv.gz https://raw.githubusercontent.com/cchantra/energydata/master/power_test.csv.gz
curl -L -o frontier2023.xlsx https://ndownloader.figshare.com/files/47812750
curl -O https://storage.googleapis.com/powerdata_2019/cella_pdu6.csv.gz   # list: https://storage.googleapis.com/storage/v1/b/powerdata_2019/o
```

## Format notes
- NTU: headerless TAB-separated, `YYYY-MM-DD HH:mm:ss` local Singapore time (assumed); PF as a fraction on rPDU files but in % on SensorGW-5 single-phase meters. The schematic is marked "Restricted - Confidential" by the integrator but is shipped inside the public dataset.
- CINECA: Parquet `timestamp` (UTC), `value`, plus `device` (vertiv), `panel` (schneider) or `panel`+`device` (logics). Scaled integers in schneider (×10, ×50, ×100). Metric sets differ between months.
- LRZ: `Time` is Unix nanoseconds, `Value` integers with undocumented scaling (see crosswalk).
- Kasetsart: `Timestamp` is `DD/MM/YYYY HH:MM:SS`; one row per meter reading with `dev_name`.
- Google: `time` is microseconds from the trace start (May 2019, US/Pacific per the docs).
