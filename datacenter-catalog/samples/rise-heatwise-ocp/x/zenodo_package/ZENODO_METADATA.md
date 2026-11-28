# Zenodo upload form: values to enter

Items marked **CONFIRM** must be checked with the authors before publishing.

| Field | Value |
|---|---|
| Resource type | Dataset |
| Title | Dataset for: Performance evaluation of two-phase direct-to-chip liquid cooling combined with air cooling for data centers |
| Publication date | Date of publication |
| Creators (same order as the paper) | 1. Ebrahimpour Ahmadi, Vahid, ORCID 0000-0001-9153-4128 <br> 2. Barestrand, Henrik A., ORCID 0009-0000-5614-0246 (corresponding author of the article) <br> 3. Summers, Jon, ORCID 0000-0001-8266-5038 <br> 4. Yilmaz, Cagatay, ORCID 0000-0002-2412-0811 <br> Affiliation for all: RISE Research Institutes of Sweden (Data Center Systems, Luleå). ORCID iDs supplied by Richa Upadhyay; all pass the ORCID check-digit test. |
| Contributors | Upadhyay, Richa, type **Data curator**, affiliation RISE Research Institutes of Sweden, ORCID 0000-0001-9604-7193 |
| Version | 1.0 |
| Languages | English |
| Licence | CC BY 4.0 (**CONFIRM**) |
| Access | Open (public files) |
| Related works | 10.1016/j.csite.2026.107650, relation "is supplement to", resource type Publication / Journal article |
| Funding | European Commission, Horizon Europe, grant 101138491 (HEATWISE). Zenodo's funder lookup should find it by the number. Also mention SERI contract 23.00606 in Additional notes |
| Keywords | data center cooling; two-phase liquid cooling; hybrid cooling; direct-to-chip; air cooling; Open Compute Project; server wind tunnel; energy efficiency; heat recovery; thermal throttling; boiling heat transfer; dielectric coolant |
| Subjects / Additional notes | Measurements 2024-09-20 to 2024-09-23 (hybrid) and 2024-10-31 to 2024-11-05 (air). Time zone not stated in sources. SERI contract No. 23.00606. |

## Description (paste into the form)

Experimental time series from nine air-cooled Open Compute Project (OCP) Winterfell servers (two Intel Xeon E5-2678 v3 CPUs each) tested in the RISE server wind tunnel, Luleå, Sweden. The servers were tested with air cooling only (five cases, inlet air 25-45 °C, differential pressure 2-10 kPa) and with a ZutaCore HyperCool two-phase direct-to-chip system retrofitted on the CPUs (three cases, inlet air 25, 35 and 45 °C, vapor setpoint 45 °C, refrigerant Opteon SF33). Each case stepped the IT load through 100, 75, 50, 25 % and idle.

The dataset contains 5-minute values of server and CPU power, CPU/DIMM/PCH temperatures, CPU frequencies (including per-core frequencies for the hybrid runs), server and wind-tunnel inlet/outlet temperatures, airflow, differential pressure, relative humidity, and, for the hybrid runs, refrigerant temperature and pressure, heat-rejection-unit and facility water loop data. A case table and a data dictionary with units and sensor uncertainties are included.

The data support the results of the article: CPU temperatures fall from 93 °C (air) to 56 °C (hybrid) at 25 °C inlet under full load, and the two-phase loop captures a growing share of the heat at higher inlet temperatures.

Funded by the HEATWISE project (EU Horizon Europe grant 101138491; Swiss SERI contract 23.00606).
