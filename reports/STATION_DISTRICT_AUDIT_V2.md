# Validated station-to-district coverage audit (v2)

## Purpose

`scripts/rebuild_station_district_coverage.py` independently rebuilds the district coverage table from the current station inventory files and the Local Government Directory (LGD) state/district reference files.

It is intended to replace reliance on the earlier `station_coverage_by_district.csv` when identifying zero-count districts. The earlier report should be treated as untrusted until this independent rebuild is run and compared.

## Run

From the repository root:

```bash
python3 scripts/rebuild_station_district_coverage.py
```

The script uses only the Python standard library. It does not call a geocoder or scrape operator websites.

## Outputs

- `reports/station_coverage_by_district_validated.csv`: one row per LGD district and dataset, including zero exact-match counts.
- `reports/district_zero_station_candidates.csv`: districts with no current inventory record matching that district's LGD code.
- `reports/station_location_review_queue_v2.csv`: station rows with missing/unmatched state, district, or city/town/village fields, plus source URL and coordinates when present.
- `reports/station_district_reconciliation_summary_v2.csv`: dataset totals and matched/unmatched counts.
- `reports/station_district_audit_v2.json`: machine-readable method, totals, caveats and output paths.

## Interpretation and safety

- A district count is based on an existing station row whose state and district names match the LGD reference after conservative normalization.
- The district alias table is deliberately small. Add an alias only after confirming that it represents the same administrative district in the same state.
- A zero count means **zero exact matches in the current inventory**, not that the district has no operating pump. Investigate the official operator locators and other credible sources before drawing that conclusion.
- Missing district/locality values are not fabricated from a city name, pincode, or approximate coordinate.
- The script does not rewrite, delete, deduplicate, or mark any station as verified.
- Petrol and diesel are reported as separate fuel-availability datasets. Their rows may refer to the same physical retail outlet and must not be summed to estimate unique physical pumps.
- CNG records lacking a district and city remain in the review queue. Populate them only after a coordinate-to-administrative-boundary match or a primary operator source confirms the location.
- Petrol/diesel city, town and village enrichment requires a separately sourced locality match. A free-text address alone is not treated as verified administrative evidence.

## Next enrichment stage

After reviewing the generated queues, add a separate, auditable enrichment file keyed by stable station ID. Keep original source fields unchanged and record the chosen LGD state/district/subdistrict/village codes, match method, evidence URL, evidence date and reviewer status. Only promote those values into production station records after validation.
