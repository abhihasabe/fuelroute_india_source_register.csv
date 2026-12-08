# Dataful EV station benchmark comparison

Audit date: 2026-12-08

## External benchmark

Dataful dataset 23369, sourced from the Ministry of Power / Bureau of Energy Efficiency:
https://dataful.in/datasets/23369/

- Dataset rows: 39,641
- Data as of: 26 October 2025
- Last updated on Dataful: 4 November 2026
- State coverage: all 36 States and Union Territories
- District granularity: 39,368 rows have an LGD district name/code; 720 distinct LGD district names are reported
- City/village: 39,638 rows populated; 5,903 distinct values
- Coordinates: latitude and longitude columns are populated for all 39,641 rows
- Other useful fields: operator, government/private, location name, charger type, charger rating, connector rating, connector count

## Current FuelRoute EV dataset

From the repository audit:
- Existing EV rows: 30,601
- State coverage: records represented in 32 States/UTs in the state coverage report
- No EV rows currently represented for Andaman and Nicobar Islands, Arunachal Pradesh, Ladakh, and Lakshadweep
- District field supplied: 30,362
- District exact matches against the current LGD district master: 24,266
- City/town/village field supplied: 21,393
- Place exact matches against current LGD locality layers: 14,094

## Difference and interpretation

Dataful contains 9,040 more rows than the current FuelRoute EV dataset (39,641 - 30,601). This is a candidate reconciliation gap, NOT a confirmed count of missing unique charging stations. The datasets have different collection dates, sources, station/connector granularity, and possible duplicate rules.

Dataful's locality coverage is substantially richer than the current FuelRoute EV file. It is a high-priority source for station-by-station comparison because it supplies LGD district codes, city/village, location names and coordinates.

## Required next steps before merging

1. Obtain the downloadable CSV/XLSX/Parquet under Dataful's applicable access and reuse terms.
2. Compare rows using coordinates, normalized location name, operator, district LGD code and charger details.
3. Identify exact matches, likely matches, new candidate stations, conflicting coordinates and stale/closed records.
4. Preserve source attribution and any applicable licence/terms. Do not merge the dataset until reuse rights are confirmed.
5. Re-run coverage at state, district, subdistrict, city/village and station-coordinate levels.

## Important limitation

This benchmark only concerns public EV charging stations. It does not establish petrol, diesel or CNG pump completeness. Dataful's state-wise dataset counts supplied by the user are counts of datasets available for each state, not counts of fuel stations.
