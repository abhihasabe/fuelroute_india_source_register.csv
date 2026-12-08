# FuelRoute India station data

This directory is populated by the **Sync India station datasets** GitHub Actions workflow.

## Files

- `petrol_stations.csv` — outlet-level petrol view from the India Fuel Outlets source.
- `diesel_stations.csv` — outlet-level diesel view from the same source.
- `cng_stations.json` — CNG station records from CNG Route Planner India dataset.
- `ev_charging_stations.csv` — public EV charging station records from EV Charge India.
- `raw/fuel_outlets_india.csv.gz` — original upstream petrol/diesel outlet dataset.

The petrol and diesel extracts intentionally retain every upstream outlet. Their declaration fields are `declared` or `not_stated`; **not_stated does not mean unavailable**. The upstream publisher documents that missing fuel declarations are incomplete.

## Upstream sources and licences

| Dataset | Upstream | Licence / notes |
|---|---|---|
| Petrol and diesel outlets | [bertyThomas/india-fuel-stations](https://github.com/bertythomas/india-fuel-stations) | CC BY 4.0; 87,953 outlets, coordinates on 86,485 |
| CNG stations | [bash1401/cng-route-planner-india-data](https://github.com/bash1401/cng-route-planner-india-data) | ODbL 1.0; verify the upstream metadata and attribution |
| EV charging stations | [reclaimchennai/india-ev-charging-dataset](https://github.com/reclaimchennai/india-ev-charging-dataset) | ODbL 1.0; derivative databases must remain open under ODbL |

## Data quality

These are third-party snapshots, not live availability feeds. Stations may be closed, moved, duplicated across providers, or missing coordinates and attributes. Preserve source identifiers and attribution, run spatial deduplication before combining datasets, and verify station status before presenting it as operational.

Run **Actions → Sync India station datasets → Run workflow** to refresh the files.
