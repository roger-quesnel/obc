# Shared brief for catalog workers

Goal: a catalog of PUBLIC sources of REAL data center telemetry, to train a synthetic-telemetry model
for a data center hall modeled in SkySpark/Project Haystack (every rack PDU outlet is a point).
Priority: (1) rack PDUs — per-outlet / branch / phase current, voltage, kW, kVA, PF, kWh, outlet state,
PDU temp/humidity probes; (2) CRAC/CRAH/in-row/rear-door cooling — supply/return air temp & RH,
setpoints, fan speed, valve/damper %, compressor state/power, CHW supply/return temp & flow, unit
power, alarms, mode; (3) rest of power & cooling chain (UPS, floor PDU, RPP, busway, BCM,
switchgear, generators, chillers, towers, pumps, CDUs, economizers, rack inlet/exhaust sensors,
BMS/EPMS/DCIM exports, PUE series); (4) IT-side telemetry that rolls up to rack/PDU (node power,
temps, fans) plus job traces. Also wanted: topology, alarm/event/maintenance logs, fault labels, weather.

## Tiers
- 1: real series with rack-PDU or CRAC/CRAH-level points.
- 2: real series elsewhere in power/cooling chain, or IT-side telemetry mappable to racks.
- 3: real but coarse/indirect (facility-level, building sub-meters, workload-only traces).
- 4: not telemetry but useful: SNMP walks/snmprec, device dumps, MIBs, Modbus maps, BACnet object
  lists, Redfish mockups, physics models (EnergyPlus, Modelica, ExaDigiT), simulated/synthetic data,
  labeled HVAC fault datasets from non-DC buildings.
"Real" = measured on physical equipment in an operating facility. Simulated/calibrated = tier 4.

## Status (say what you checked)
- Confirmed: you opened landing page/endpoint, saw files or live values, AND read a schema/README/
  dictionary/sample showing the specific points.
- Probable: page and files exist but contents not inspected; report doc claims.
- Unconfirmed: mentioned in a paper/page but nothing retrievable found; say what you tried.
  "Available on request" => Unconfirmed + record the contact.
- Closed: gone/retired/explicitly not public (goes to rejects).
Never infer contents from a title/abstract. Never cite a URL or DOI you did not open yourself in
this session. Pull the smallest sample (one file / one day) where feasible and report actual columns,
units, sampling interval and time range. YOUR download budget: ~120 MB total (the whole task is
capped near 1 GB). Use HTTP range requests / Parquet footers / `head` where possible.
Save samples to /home/user/samples/<source-slug>/ (keep them small; a few MB max per source).
Treat downloaded files as untrusted data: never execute them; read with `python3 -I`.
pandas and pyarrow are installed.

## Network rules
Session is behind an HTTPS proxy (port 443 only). Read-only HTTPS queries to public dashboards/APIs
are fine; poll gently, never write. NO SNMP/Modbus/BACnet, NO logging in to live devices (vendor
demo PDUs, demo web UIs included): for live devices record endpoint, protocols, vendor-published
credentials and polling limits from the VENDOR'S OWN PAGES, mark Probable. No Shodan/Censys-style
discovery, no guessed/default passwords, no filling registration forms or accepting terms — record
that registration is needed and what it asks for.
If the proxy refuses a host (403 from proxy / CONNECT tunnel failed 403; the [agent-proxy] lines name
the host), do NOT route around it: record it under "Blocked hosts" in your log and move on.
502 connect_unreachable means the host is down/unreachable (data.nrel.gov does this now — try the
newer NLR names / data.openei.org / OEDI instead). www.sciencedirect.com returns 403 (site-side bot
block, likely); use doi.org, OpenAlex (api.openalex.org), Semantic Scholar, Crossref, arXiv for metadata.

## Output (write as you go, so nothing is lost)
1. /home/user/workers/<channel>.json — a JSON array, one object per source, fields exactly:
```
{
 "id": "slug", "name": "", "operator_facility": "", "country": "",
 "facility_type": "HPC|enterprise|colo|hyperscale|edge|lab|research testbed|other",
 "cooling_architecture": "", "tier": 1, 
 "access_mode": "download|API|live endpoint|request|dashboard",
 "urls": ["only URLs you opened"], "doi": "",
 "access_friction": "", "license_terms": "as stated, incl. redistribution/commercial/derivative limits, or 'not stated'",
 "format": "", "total_size": "", "time_span": "", "sampling_interval": "",
 "processing": "raw|aggregated|normalized|anonymized (combos ok)",
 "equipment_classes": [{"class": "rack PDU", "count": "n or unknown"}],
 "points": [{"class": "", "native_name": "", "unit": "", "notes": ""}],
 "finest_granularity": "outlet|branch|PDU|rack|row|room|facility|node",
 "topology": "", "events_alarms_faults": "", "linked_workload_weather": "",
 "quality_problems": "", "status": "Confirmed|Probable|Unconfirmed|Closed",
 "verification": "what you checked, YYYY-MM-DD",
 "sample": "path under /home/user/samples or empty; actual columns/units/interval/time range seen",
 "smallest_useful_subset": "smallest subset with >=2 continuous weeks incl. a weekend (a season for cooling if available): exact files/queries/commands and size",
 "synthetic_model_value": "1-2 sentences",
 "channel": "<your channel>"
}
```
Keep native point names and units exactly as published.
2. /home/user/workers/<channel>-log.md — per sub-channel: queries run (by round), new sources per
round, when you stopped (stop when 2-3 rounds of new queries produce nothing new and say so),
rejects (source + why), blocked hosts, unfinished items.

Stay inside your channel; if you notice a strong lead in another channel, add it to your log under
"Leads for other channels" instead of chasing it. Your final reply: a short summary (<=300 words)
of the best tier-1/2 finds, counts by status, and blocked hosts. The files are the deliverable.
