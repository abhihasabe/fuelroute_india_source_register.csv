# Pan-India CNG station reconciliation

## Regulatory benchmark

PNGRB's homepage reports **9,338 CNG stations** for October 2026, sourced from CGD entities. This is an aggregate national benchmark, not a station-level download. See [PNGRB](https://pngrb.gov.in/eng-web/).

PNGRB's September 2026 CGD MIS reports 9,266 stations nationally and includes GA/entity-level achievement columns. The Q1 FY 2026-27 report gives 9,026 as of 30 June 2026. These are useful reconciliation controls, not pump inventories.

## Current FuelRoute baseline (branch snapshot)

The national register currently contains 1,558 candidate/source records. In the snapshot audited on 9 December 2026:
- 1,224 are marked `source_record_unverified`;
- 273 are marked `location_inferred_unverified`;
- 61 are marked `source_declared_unverified`;
- 1,455 have no operator populated.

All 1,558 have coordinates and a state value, but coordinate presence is not proof that the coordinate is the pump entrance or that the site dispenses CNG. Do not label the current register complete or operationally verified.

## Required ingestion order

1. Use PNGRB's entity/GA directory to map each GA, district and authorized CGD entity.
2. Extract each operator's own station locator/list. Archive the raw response/page/PDF, URL and retrieval timestamp before transformation.
3. Preserve the operator's outlet identifier and exact station name/address; do not normalize away the original source fields.
4. Geocode only when coordinates are absent. Keep geocoded coordinates separately attributed and do not upgrade verification solely because a geocoder returned a point.
5. Deduplicate using operator outlet ID first; otherwise use name/address plus spatial review. Nearby outlets must not be merged automatically.
6. Cross-check every operator's station count against the latest PNGRB GA/entity achievement totals where comparable.
7. Keep station existence, CNG product declaration, live dispensing and temporary closure as separate statuses.
8. Publish coverage gaps by state, district, GA and operator. Never add synthetic rows to force the national total to 9,338.

## Priority official sources

- [PNGRB entity weblinks / GA-to-entity mapping](https://pngrb.gov.in/eng-web/entity-weblinks.html)
- [PNGRB state/entity/GA list](https://pngrb.gov.in/pdf/faqs/List_entities_with_States&GA's.pdf)
- [IGL CNG station locator](https://www.iglonline.net/cng-stations-locations)
- [Adani Total Gas CNG locator](https://www.adanigas.com/en/cng/cng-locate)
- [Gujarat Energy station list](https://www.gujarat-energy.com/cng/cng-stations/)
- [Torrent Gas CNG station locator](https://connect.torrentgas.com/Home/CNGStationLocator)
- [MNGL CNG stations](https://mngl.in/cng/cylinders-filling-stations)
- [HPOIL Gas CNG locator](https://hpoilgas.in/cng-locator.php)
- [Aavantika Gas CNG stations](https://www.aglonline.net/corporate/cng-stations/)
- [IndianOil CNG](https://iocl.com/pages/cng)
- [AGP Pratham CNG](https://www.agppratham.com/cng)
- [Megha Gas CNG price/GA page](https://meghagas.com/check-cng-price) (not itself a station inventory)
- [GAIL Gas operating-area pages](https://gailgas.com/operation/bengaluru) (verify whether each page exposes outlet-level data)

## PNGRB data request

Request the station-wise list (or a machine-readable extract) submitted by each authorized CGD entity for the October 2026 dashboard, including station name, address, GA ID, district, operator, coordinates if held, commissioning/operational status, and station identifier. Ask for the date of the underlying submissions and whether CNG daughter-booster stations are included. PNGRB's Q1 report lists `e-statistics@pngrb.gov.in` for queries.

## Release gate

Do not mark national CNG coverage complete until every GA/operator has been reconciled, station-level duplicates have been reviewed, and unresolved count differences are documented. The 9,338 figure is a benchmark—not a row-count target to manufacture.

## Additional national discovery source: CNGRadar (candidate cross-check only)

CNGRadar publicly states that its map contains 7,294 indicative CNG station locations across 1,021+ cities, 28 states and 56 gas networks. Its methodology says it combines operator locators and a national aggregator, merges nearby points at approximately 55 m, and warns that locations are indicative rather than official/live. It also states that only 258 stations carry a PIN code and 533 carry an indicative price.

Source pages:
- https://cngradar.in/
- https://cngradar.in/methodology
- https://cngradar.in/map

Use this source to identify geographic/operator coverage gaps and potential missing-station candidates only. Do not copy or bulk-import its database unless its owner grants an appropriate data licence/API/export permission. Even with permission, retain CNGRadar as a distinct provenance source and independently validate each station against an operator locator, authoritative map evidence, or direct operator confirmation.

The 7,294 count is not directly comparable to PNGRB's 9,338 aggregate because the sources use different coverage, deduplication and verification methods. It is not proof that exactly 2,044 stations are missing.

## Expanded acquisition priority

Acquire station-level records from every authorized CGD entity, not just the largest consumer-facing brands. The PNGRB entity-wise GA table identifies a broad long tail of operators, including PSU/OMC entities and regional CGD companies. Build an operator-by-GA checklist and mark each locator as: extractable list, interactive-only, PDF-only, no public locator, or data-request required.

Priority acquisition groups:
1. Large multi-GA operators: IGL, MGL, Gujarat Gas/Gujarat Energy, Adani Total Gas, Torrent Gas, GAIL Gas, IOCL, BPCL and HPCL.
2. Regional operators: MNGL, Aavantika Gas, Green Gas, CUGL, Bhagyanagar Gas, Sabarmati Gas, AG&P Pratham, Think Gas, Megha Gas, Haryana City Gas, Rajasthan State Gas, IRM Energy, Unison Enviro and others.
3. PSU/consortium and smaller authorized CGD entities: capture each authorized GA and its entity from PNGRB's latest register, then request station lists where no public locator exists.

For each source, preserve raw source snapshots and extraction metadata. Report discovered candidates separately from independently verified stations.
