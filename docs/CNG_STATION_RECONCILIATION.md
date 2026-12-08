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


## Third-party public CNG sources reviewed (9 Dec 2026)

The following public sources were inspected. Their advertised totals are source claims, not additive station counts:

- Nawgati / CNG Eco Connect Google Play listing: claims 4,000+ CNG stations and route discovery. Treat as a data-partnership lead; do not reverse-engineer authenticated app endpoints. Contact the publisher for a licensed export/API.
- CNGWALA: advertises 7,000+ stations and publishes city pages and station detail pages. A public Pune city page lists 68 candidate station rows with names and addresses. A 68-row transcription is stored separately in `data/cng_source_observations_cngwala_pune.csv`; these are candidate observations, not verified additions to the production register. The page count includes nearby towns/places and should not be interpreted as Pune municipal limits.
- CNGbunk: homepage advertises 14,594 records and renders station names, addresses, network labels and detail/map links. This count is a source claim; request permission/export terms before bulk ingestion.
- CNGRadar: advertises 7,294 locations across 1,021+ cities and 56 networks. Its methodology explicitly calls locations indicative and describes ~55 m duplicate merging. Use as a comparison/candidate source; seek permission before bulk copying its database.

Source URLs:
- https://play.google.com/store/apps/details?id=in.cng.ecoconnect&hl=en_IN
- https://www.cngwala.com/
- https://www.cngwala.com/city/pune
- https://cngbunk.com/
- https://cngradar.in/
- https://cngradar.in/methodology

A polite public-HTML extractor is provided at `scripts/extract_cng_web_sources.py`. It checks robots.txt, uses a descriptive user-agent and delay, limits pages, does not access private APIs/authenticated app traffic, and emits observations only when structured data is parseable. Review each site's terms and obtain permission for bulk reuse. The script is an initial framework: site-specific selectors/HTML parsing must be added after permitted source access; it does not claim to have downloaded the advertised national totals.

Do not treat any third-party "active" label or community queue report as confirmed operational status. Preserve raw observations and source URLs; independently validate station identity, coordinates and CNG product before production import.


### Extracted public-page candidate batches (9 Dec 2026)

- `data/cng_source_observations_cngwala_pune.csv`: 68 observations transcribed from the CNGWALA Pune city page.
- `data/cng_source_observations_cngbunk_mumbai_pune.csv`: 25 observations transcribed from the Mumbai–Pune corridor station list embedded in a CNGbunk station detail page.
- Combined: 93 source observations in two separate raw-evidence files. These have intentionally not been merged into `data/cng_stations.json`, because they lack independent identity/coordinate verification and may overlap the existing 1,558 records.

CNGbunk's homepage advertises 14,594 records, while its individual detail page footer also describes 480+ verified bunks and says 14,000+ are verified. This presentation is internally ambiguous; do not treat either figure as a verified national station count without clarification from the publisher. The 25 corridor rows are only the route-list entries visible on the inspected page, not a full export.

The extraction framework is committed but has not been run against the live websites from CI in this change. Its crawl must first pass robots.txt and publisher terms checks; any source that disallows automated collection is skipped. The 93 rows above were manually transcribed from public page text and retain the exact page URL as provenance.


### CNGRadar city coverage index (9 Dec 2026)

Added `data/cng_source_city_coverage_cngradar_top24.csv` with 24 city-page aggregate observations from CNGRadar's national landing page. The advertised counts sum to 2183 across these 24 named city pages, but this is a page-coverage subtotal, not a count of unique stations: city boundaries may overlap (for example Mumbai/Navi Mumbai), city labels may include wider regions, and the source describes locations as indicative. Do not add this subtotal to the station inventory or compare it directly to PNGRB's GA/state aggregate.

The CSV preserves each city's own source page URL and marks every row `city_aggregate_not_station_rows` / `source_claim_unverified`. It is useful for prioritizing detailed city-page extraction and gap checks only.


### CNGRadar Pune station-detail observations

Added `data/cng_source_observations_cngradar_pune_first10.csv` containing 10 individually opened public station detail pages. The observations include published station/host-pump name, address, Torrent Gas network label, host fuel brand, indicative price, coordinates, and the exact source detail URL.

These 10 are a sample from the 145 entries advertised on CNGRadar's Pune city page, not a complete Pune export. The city page includes outlying settlements such as Manchar, Narayangaon, Bhigwan, Bhor, Khalad, Dalaj and Pabal under its Pune label. Keep the source city label separate from independently resolved administrative city/district. All rows remain candidate_unverified and unknown availability; coordinates and prices are source-indicative, not operator-confirmed.


A second batch of 10 individually opened CNGRadar Pune detail pages is stored in `data/cng_source_observations_cngradar_pune_next10.csv`. This brings the CNGRadar Pune detail-page sample to 20 observations (first 10 + next 10). Several addresses are in outlying talukas/settlements such as Shirur, Khed/Rajgurunagar, Ambegaon, Kurkumbh, Alephata and Mulshi even though the source city page labels them Pune. This is direct evidence that source city labels must not be blindly copied into FuelRoute's administrative district fields.


### CNGRadar Maharashtra state-city coverage observations (9 Dec 2026)

Added `data/cng_source_city_coverage_cngradar_maharashtra.csv` with the 96 city/area labels and advertised counts displayed on CNGRadar's Maharashtra state page. The page reports 963 locations across 96 cities; the 96 displayed city/area counts sum to 963. These are source-published city aggregates, not 963 independently inspected station records. Preserve the source labels exactly: entries include municipal areas, wider regions, industrial areas and nearby settlements (for example Mumbai/Navi Mumbai, Pune/Pimpri Chinchwad, MIHAN and Umbergaon). Do not assume these labels correspond to LGD districts, towns or villages, and do not sum them with other city pages because boundaries can overlap.

Source: https://www.cngradar.in/state/maharashtra
All rows are marked `city_aggregate_not_station_rows` and `source_claim_unverified`. Use this file to prioritize subsequent station-level acquisition and administrative-boundary reconciliation only. CNGRadar's methodology states that its location data is indicative, not official/live.


### CNGRadar India state-level coverage index (9 Dec 2026)

Added `data/cng_source_state_coverage_cngradar.csv` from the publisher's `/states` directory. It captures all 28 displayed labels, their advertised station totals and city counts, and the corresponding state-page URLs. The displayed totals sum to 7,294 locations across 1,021 city labels, matching CNGRadar's national headline. This is a reconciliation of the publisher's own aggregates only; it is not an independent census, station-level dataset, or verified operational count.

Important scope caveats: the directory has 28 labels, not India's 36 State/UT administrative units. It includes non-standard labels such as Central Region and NCT, and legacy names such as Pondicherry and Daman and Diu. Some actual States/UTs are not represented as distinct entries. Do not map these labels directly to LGD State/UT codes or interpret an absent page as zero CNG stations. The 28-row file is a source coverage index, not a substitute for the official 36-unit coverage matrix.

Source directory: https://www.cngradar.in/states
Methodology: https://cngradar.in/methodology
Every row is marked `state_aggregate_not_station_rows`, `source_claim_unverified`, and `not_reconciled_to_lgd`. Do not merge aggregate counts into `data/cng_stations.json` or add them to other city-level aggregate files.

### CNGRadar to official LGD State/UT reconciliation (9 Dec 2026)

Added `data/cngradar_lgd_state_ut_reconciliation.csv`, a 36-unit administrative coverage matrix plus one separate unmatched-source row. The matrix uses the 36 State/UT names and numeric LGD codes in the LGD-derived 1 October 2026 export; the Ministry of Panchayati Raj describes LGD as the maintained standard directory for administrative units and assigns unique LGD codes. The OGD Platform's LGD States resource is updated monthly.

Reference sources:
- LGD States resource (Ministry of Panchayati Raj, OGD Platform): https://data.gov.in/resource/local-government-directory-lgd-states
- LGD overview (Ministry of Panchayati Raj): https://panchayat.gov.in/lgd/
- State/UT list and numeric codes, LGD-derived export dated 1 October 2026: https://buildsetu.app/talukas.php?lang=en
- CNGRadar source directory: https://www.cngradar.in/states

Mapping decisions:
- Exact-name matches are retained as source aggregates only; they are not independently verified station counts.
- `Pondicherry` is mapped to the current administrative name `Puducherry` as a legacy-name alias.
- `NCT` is provisionally associated with Delhi, but is marked as requiring publisher confirmation before the count is treated as Delhi coverage.
- CNGRadar's separate `Dadra and Nagar Haveli` and `Daman and Diu` labels are treated as legacy constituent-area labels of the current merged Union Territory. Their advertised counts (7 and 4) are deliberately not summed or assigned to the merged UT because station-level spatial reconciliation is required.
- `Central Region` is retained as an unmatched non-administrative source label and is not assigned to any State/UT.
- All State/UT units without a distinct CNGRadar directory entry have blank count fields and `not_represented_not_zero` status. Blank does not mean zero CNG stations.

The matrix is a name/code coverage reconciliation, not a confirmation that the aggregator's geography is correct. Numeric codes and names should be refreshed against the current LGD export before downstream production joins. No aggregate observations were added to `data/cng_stations.json`; the 1,558-row candidate register is unchanged.


### CNGRadar city coverage — first four high-count states (9 Dec 2026)

Added `data/cng_source_city_coverage_cngradar_top4_states.csv` with all city/area labels displayed on the CNGRadar state pages for the four largest advertised state totals:

| Source state page | Displayed labels | Sum of displayed counts | Page headline |
|---|---:|---:|---:|
| Gujarat | 147 | 1,203 | 1,203 |
| Uttar Pradesh | 131 | 1,122 | 1,122 |
| Haryana | 50 | 952 | 952 |
| Karnataka | 79 | 471 | 471 |
| **Total** | **407** | **3,748** | **3,748** |

The count sums reconcile exactly to each page's own headline. This is only an internal arithmetic check of CNGRadar's published aggregates, not independent verification of station existence or uniqueness. Every row remains `city_aggregate_not_station_rows`, `source_claim_unverified`, and `not_reconciled_to_lgd`; source labels are preserved verbatim and no city counts have been added to `data/cng_stations.json`.

Source pages:
- Gujarat: https://www.cngradar.in/state/gujarat
- Uttar Pradesh: https://www.cngradar.in/state/uttar-pradesh
- Haryana: https://www.cngradar.in/state/haryana
- Karnataka: https://www.cngradar.in/state/karnataka
- Methodology: https://cngradar.in/methodology

Administrative warning: these pages mix district names, municipal places, towns, industrial areas and wider localities. They also contain apparent cross-boundary or ambiguous labels: Haryana's page includes `New Delhi` (414) and `Bhiwadi`; Gujarat's page includes `Dungarpur`; Uttar Pradesh's page includes `Udham Singh Nagar`; Karnataka's page includes several industrial-area/locality labels. These must remain source labels until each station is geospatially resolved against authoritative LGD boundaries. Do not assign the whole city aggregate to the named state/district simply because it appears on that state page.

This first batch prioritizes the four largest source-page totals. It is not the complete national city coverage index: the other CNGRadar state pages still need extraction. Next, acquire station-detail pages from the largest cities and compare their candidate locations with official CGD operator locators.


## Additional CNGRadar city aggregate coverage — next four states

Captured the published city/area labels from the CNGRadar state pages for Rajasthan, Tamil Nadu, Madhya Pradesh and Punjab in `data/cng_source_city_coverage_cngradar_next4_states.csv`.

| Source state page | Published labels | Advertised locations |
|---|---:|---:|
| Rajasthan | 40 | 376 |
| Tamil Nadu | 63 | 363 |
| Madhya Pradesh | 42 | 305 |
| Punjab | 45 | 302 |
| **Total** | **190** | **1,346** |

Each state's sum of city/area counts matches the page headline at capture time. These are publisher aggregates, not station-level records or independently verified counts. All rows remain `city_aggregate_not_station_rows`, `source_claim_unverified` and `not_reconciled_to_lgd`; none are merged into `data/cng_stations.json`. Source labels such as industrial areas, localities and urban names are retained verbatim and must not be assumed to be LGD districts or municipalities. Recheck the live source before using these values operationally.

Sources: [Rajasthan](https://www.cngradar.in/state/rajasthan), [Tamil Nadu](https://www.cngradar.in/state/tamil-nadu), [Madhya Pradesh](https://www.cngradar.in/state/madhya-pradesh), [Punjab](https://www.cngradar.in/state/punjab), [CNGRadar methodology](https://cngradar.in/methodology).


## First station-detail candidate sample — four priority cities

Added `data/cng_source_station_detail_candidates_cngradar_sample.csv` with 13 station-detail candidates: Jaipur (4), Chennai (3), Indore (4) and Patiala (2). Each row stores the publisher's detail URL, source name, operator/fuel claims, verbatim address, coordinates, pincode/indicative price where present, and explicit verification/geographic review statuses.

These are **not verified production outlets**. All 13 remain `source_claim_unverified`; all official operator cross-checks remain `not_yet_station_matched`. No candidate was merged into `data/cng_stations.json`.

### Geographic and source-quality exceptions to resolve
- Jaipur's Mohini Filling Station is listed under Jaipur but its source address says Kothputli; hold district assignment for spatial/LGD review.
- Jaipur's RSGL listing needs direct operator confirmation because the Rajasthan government CGD directory identifies RSGL's authorized area as Kota City; the directory mismatch is a review flag, not proof the station claim is false.
- Chennai entries at Thirumazhisai and Siruseri/Egattur are listed under Chennai but need exact district/GA reconciliation.
- Indore's Adani Gas entry has a serious internal inconsistency: its address names Tikamgarh while the city label is Indore and the listed coordinates are near Indore. Quarantine from geographic assignment.
- Patiala's Sandhu Filling Station address says Rajpura while its city label is Patiala; resolve the exact district/locality from coordinates.

CNGRadar explicitly describes its locations/prices as indicative and says it does not report real-time station status or queue length. Official operator matching and spatial review are still required before any production promotion.

Source city indexes: [Jaipur](https://www.cngradar.in/city/jaipur), [Chennai](https://www.cngradar.in/city/chennai), [Indore](https://www.cngradar.in/city/indore), [Patiala](https://www.cngradar.in/city/patiala). Official jurisdiction reference: [Rajasthan government CGD entity directory](https://cgd.rajasthan.gov.in/Home/Servicespage) and [PNGRB entity weblinks](https://www.pngrb.gov.in/eng-web/entity-weblinks.html).
