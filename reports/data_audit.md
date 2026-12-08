# FuelRoute India automated data audit

Generated: 2026-12-08T17:27:40.126811+00:00

> Coverage is measured against the 28 states and 8 UT names listed in this validator. Missing geography means no row carries that state label; it does not prove no station exists there.

## petrol_stations.csv
- Records: 87953
- Valid India coordinates: 86485
- States present: 36/36
- Missing state/UT labels: None
- Unique districts/cities: 1893/0
- Rows missing state/district/city: 1007/3248/87953
- Near-duplicate candidates within 30m (review only): 399

## diesel_stations.csv
- Records: 87953
- Valid India coordinates: 86485
- States present: 36/36
- Missing state/UT labels: None
- Unique districts/cities: 1893/0
- Rows missing state/district/city: 1007/3248/87953
- Near-duplicate candidates within 30m (review only): 399

## ev_charging_stations.csv
- Records: 30601
- Valid India coordinates: 30601
- States present: 34/36
- Missing state/UT labels: Ladakh, Lakshadweep
- Unique districts/cities: 706/4585
- Rows missing state/district/city: 7/239/9208
- Near-duplicate candidates within 30m (review only): 201
- EV operators: 235
- Rows missing connector detail: 15713

## cng_stations.json
- Records: 1499
- Valid India coordinates: see CNG checks
- States present: 29/36
- Missing state/UT labels: Goa, Himachal Pradesh, Jammu and Kashmir, Ladakh, Lakshadweep, Puducherry, Sikkim
- Unique districts/cities: 1/245
- Rows missing state/district/city: 0/1497/676
- Near-duplicate candidates within 30m (review only): 0
- CNG source labels: {'all_india_fuel': 567, 'cgd_inferred': 273, 'wikidata': 1, 'nominatim_grid': 20, 'osm': 254, 'osm_allstations': 39, 'gail_pdf': 217, 'mngl': 122, 'igl_mgl': 4, 'cngwala': 2}
- Generic/blank station names: 124

## CNG primary-source verification
- Records queued for evidence review: 1499
- Records verified as actual CNG dispensing stations: 0
- Verification status: not_verified_by_available_dataset
- Priority counts: {'normal': 1177, 'high': 322}
- Every record remains unverified until corroborated by an official operator/CGD source and a direct source reference.
- Detailed row-by-row review file: reports/cng_verification_queue.csv

## Validation errors

- None

## Important limitations
- This report measures the supplied snapshots only; it cannot certify all physical stations in India.
- Proximity candidates are review flags, not deletions. Nearby stations are retained.
- CNG inference, actual fuel availability, operating status and station ownership require source verification.
- Preserve CC BY 4.0 attribution for petrol/diesel and ODbL attribution/share-alike obligations for CNG/EV-derived databases.
