# FuelRoute India nationwide station geography audit

Audit date: 2026-12-08  
Repository branch inspected: `main`  
Scope: current committed station snapshots in `data/`; canonical geography checklist = 28 States + 8 Union Territories.

## Executive result

This is a **geographic-field coverage audit**, not a certification that every physical station in India has been captured or is operational. State labels, district fields, locality fields and coordinates are measured separately. A state with records is not proof that every district, town or village in that state is covered.

| Dataset | Records | Canonical states/UTs represented | Missing canonical states/UTs | Important field gaps |
|---|---:|---:|---|---|
| CNG | 1,499 | 29/36 | Goa; Himachal Pradesh; Sikkim; Jammu and Kashmir; Ladakh; Lakshadweep; Puducherry | 1,497 rows have no district; 676 have no city/locality |
| EV charging | 30,601 | 34/36 | Ladakh; Lakshadweep | 7 blank states; 239 blank districts; 9,208 blank city/locality values; 175 blank names |
| Petrol | 87,953 | 36/36 labels represented | None | 1,007 blank states; 3,248 blank districts; 86,485 valid India coordinates; no city/locality column |
| Diesel | 87,953 | 36/36 labels represented | None | 1,007 blank states; 3,248 blank districts; 86,485 valid India coordinates; no city/locality column |

## State and UT normalization

The existing EV file uses non-canonical labels including `Jammu & Kashmir`, `NCT of Delhi`, `Arunanchal Pradesh`, `Daman & Diu`, `Dadara & Nagar Havelli`, `Tamilnadu`, and `Andaman & Nicobar Island`. After normalizing these known aliases, EV coverage is 34/36, not 32/36. The two canonical areas not represented are Ladakh and Lakshadweep.

CNG has 28 raw state labels but one label is `Daman and Diu`, which belongs to the combined UT `Dadra and Nagar Haveli and Daman and Diu`. After normalization the correct coverage is 29/36, with seven missing areas listed above. Do not treat the missing-state list as proof that those places have no CNG outlets.

Petrol and diesel have records carrying all 36 canonical state/UT labels, but each dataset also contains 1,007 rows with a blank state. State presence therefore overstates complete geographic assignment.

## District and locality coverage

- CNG: 1,497/1,499 rows lack a district. The current CNG source file cannot support reliable district-level completeness checks.
- EV: 239 rows lack a district and 9,208 lack city/village/locality. The 30,601-row file has 5,953 distinct state/district/locality combinations under the supplied text fields; this is a raw-label count, not an LGD-validated village count.
- Petrol and diesel: each has 3,248 blank district fields. Neither extract has a dedicated city/village column, so the 87,953 rows cannot be used to claim town/village coverage. Some address text may contain locality clues but must be geocoded/parsed and validated separately.

No district-master join was performed in this report. A complete district gap count requires a dated LGD district master, normalized district codes and a state-aware join. Village completeness requires an LGD village/locality master or equivalent official geography source; Dataful's dataset-count totals are not a village or pump inventory.

## EV Dataful benchmark

Dataful dataset 23369 is published as a Ministry of Power / Bureau of Energy Efficiency dataset with 39,641 rows, 15 columns, all 36 state/UT labels, 39,368 rows with LGD district fields/codes, and 39,638 city/village values. The current FuelRoute EV snapshot has 30,601 rows, a raw difference of 9,040.

**The 9,040 difference is not a confirmed count of missing unique stations.** The two datasets may differ in site/connector granularity, date, source coverage, station naming and duplicate rules. The Dataful page marks the dataset Exclusive and displays CSV/XLSX/Parquet download options, but the downloadable station-level file and its reuse terms were not available in the repository snapshot inspected for this audit. Consequently, no station-by-station match status is claimed and no Dataful rows have been imported.

Required next action for this benchmark: obtain the official Dataful export under its access and reuse terms, place the unchanged export at `data/reference/dataful_ev_23369.csv`, record its download date and terms, then reconcile by coordinates, normalized location name, operator, LGD district code and connector details. Keep exact matches, likely matches, unmatched candidates and conflicts in separate review outputs; never delete legitimate nearby stations.

## Petrol and diesel interpretation

The petrol and diesel CSVs each contain 87,953 rows and come from the same upstream India Fuel Outlets source. They are fuel-specific views of outlet records and must not be added together as 175,906 distinct physical stations. The current extract has 86,485 valid India-range coordinates in each file. Preserve the upstream source ID and declaration fields; `not_stated` is not evidence that a fuel is unavailable.

## CNG verification warning

The 1,499 CNG rows include source labels such as `cgd_inferred`. A CGD service area, nearby pipeline or generic fuel outlet does not prove that a specific station dispenses CNG. The existing verification queue should remain open until each row has direct operator/CGD evidence, source URL or document reference, stable source ID, and coordinate/locality corroboration. Do not promote inferred rows to verified stations.

## Changes made in this audit

- Updated `scripts/audit_station_data.py` to normalize additional known state/UT spelling variants before calculating canonical coverage.
- This report records the exact committed dataset snapshot inspected on 8 December 2026.
- No station records were added, deleted, merged or relabelled.
- No Dataful data was imported without the station-level export and reuse-term confirmation.

## Acceptance gates still open

1. Reconcile Dataful EV export station-by-station, then compare other EV operator feeds.
2. Expand CNG verification against official CGD/operator station locators and company lists.
3. Join petrol/diesel records to official operator locator exports and reconcile ForceGT as an independent candidate source, not an additive count.
4. Add LGD district codes and a dated subdistrict/village master; report unmatched geography separately.
5. Review coordinate conflicts, exact duplicates and near-duplicate candidates without deleting legitimate nearby outlets.
6. Re-run the automated audit after each source refresh and retain the source licence/attribution for every record.
