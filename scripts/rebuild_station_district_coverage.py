#!/usr/bin/env python3
"""Rebuild station-to-LGD district coverage without silently assigning locations.

Reads the existing CNG, EV, petrol and diesel inventories plus the LGD state and
district masters. Exact normalized name matches are counted against canonical
LGD district codes. Unmatched and missing source values remain in a review queue.
A zero-count district is a candidate for source investigation, not proof that no
station exists there. No station record is deleted or modified.
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
ADMIN = DATA / "admin"
REPORTS = ROOT / "reports"
REPORTS.mkdir(parents=True, exist_ok=True)

DATASETS = [
    ("cng", DATA / "cng_stations.json", "json"),
    ("ev", DATA / "ev_charging_stations.csv", "csv"),
    ("petrol", DATA / "petrol_stations.csv", "csv"),
    ("diesel", DATA / "diesel_stations.csv", "csv"),
]

STATE_ALIASES = {
    "jammu&kashmir": "jammuandkashmir",
    "jammukashmir": "jammuandkashmir",
    "jammuandkashmir": "jammuandkashmir",
    "nctofdelhi": "delhi",
    "newdelhi": "delhi",
    "orissa": "odisha",
    "pondicherry": "puducherry",
    "uttaranchal": "uttarakhand",
    "dadra&nagarhavelianddaman&diu": "thedadraandnagarhavelianddamananddiu",
    "dadraandnagarhavelianddamananddiu": "thedadraandnagarhavelianddamananddiu",
    "dadranagarhavelianddamandiu": "thedadraandnagarhavelianddamananddiu",
    "dadranagarhavelianddamananddiu": "thedadraandnagarhavelianddamananddiu",
}
# Only unambiguous, documented administrative renames are normalized here.
DISTRICT_ALIASES = {
    ("27", "ahmednagar"): "ahilyanagar",
}

def norm(value: object) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value or "").strip().lower())

def state_key(value: object) -> str:
    key = norm(value)
    return STATE_ALIASES.get(key, key)

def read_json(path: Path):
    with path.open(encoding="utf-8-sig") as handle:
        return json.load(handle)

def read_rows(path: Path, kind: str):
    if kind == "json":
        return read_json(path)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))

def write_csv(path: Path, rows: list[dict], fields: list[str]):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

def get_first(row: dict, *keys: str) -> str:
    for key in keys:
        value = row.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""

def main():
    states = read_json(ADMIN / "states.json")
    districts = read_json(ADMIN / "districts.json")

    states_by_name = {state_key(s["name"]): s for s in states}
    districts_by_state_name = {}
    districts_by_code = {}
    for district in districts:
        scode = str(district.get("stateCode", ""))
        canonical = norm(district.get("name"))
        districts_by_state_name[(scode, canonical)] = district
        districts_by_code[(scode, str(district.get("code", "")))] = district

    # One counter per dataset and canonical district code. The key includes
    # stateCode so same-named districts in different states never collide.
    counts = Counter()
    dataset_totals = Counter()
    state_counts = Counter()
    review_rows = []
    unmatched_counts = Counter()

    for dataset, path, kind in DATASETS:
        if not path.exists():
            review_rows.append({
                "dataset": dataset, "station_id": "", "station_name": "",
                "state": "", "district": "", "city": "", "latitude": "",
                "longitude": "", "issue": "dataset_file_missing",
                "source_url": "",
            })
            continue

        rows = read_rows(path, kind)
        for index, row in enumerate(rows, start=2 if kind == "csv" else 1):
            dataset_totals[dataset] += 1
            state = get_first(row, "state", "state_name")
            district_name = get_first(row, "district", "district_name")
            city = get_first(row, "city", "town", "village", "locality")
            station_name = get_first(row, "name", "station_name")
            station_id = get_first(row, "id", "source_id", "station_id")
            lat = get_first(row, "latitude", "lat")
            lon = get_first(row, "longitude", "lon", "lng")
            source_url = get_first(row, "source_url", "url")

            state_obj = states_by_name.get(state_key(state))
            scode = str(state_obj.get("code")) if state_obj else ""
            district_norm = norm(district_name)
            district_norm = DISTRICT_ALIASES.get((scode, district_norm), district_norm)
            district_obj = districts_by_state_name.get((scode, district_norm)) if scode and district_norm else None

            if state_obj:
                state_counts[(dataset, scode)] += 1

            issues = []
            if not state:
                issues.append("state_missing")
            elif not state_obj:
                issues.append("state_unmatched_to_LGD")
            if not district_name:
                issues.append("district_missing_in_station_source")
            elif not district_obj:
                issues.append("district_unmatched_to_LGD_within_state")
            else:
                counts[(dataset, scode, str(district_obj["code"]))] += 1

            if not city:
                # Petrol/diesel sources currently publish a single-line address;
                # this script deliberately does not guess city/town/village from it.
                issues.append("city_town_village_missing")
            if not lat or not lon:
                issues.append("coordinates_missing")
            if issues:
                unmatched_counts[(dataset, ";".join(issues))] += 1
                review_rows.append({
                    "dataset": dataset,
                    "station_id": station_id,
                    "station_name": station_name,
                    "state": state,
                    "district": district_name,
                    "city": city,
                    "latitude": lat,
                    "longitude": lon,
                    "issue": ";".join(issues),
                    "source_url": source_url,
                })

    district_report = []
    zero_candidates = []
    for dataset, _, _ in DATASETS:
        if dataset not in dataset_totals:
            continue
        for district in districts:
            scode = str(district.get("stateCode", ""))
            dcode = str(district.get("code", ""))
            count = counts[(dataset, scode, dcode)]
            state_name = district.get("stateName", "")
            row = {
                "dataset": dataset,
                "state_code": scode,
                "state_name": state_name,
                "district_code": dcode,
                "district_name": district.get("name", ""),
                "station_records_with_exact_LGD_district_match": count,
                "coverage_status": "matched_records_present" if count else "zero_exact_matches_in_current_inventory",
                "interpretation": "Zero means no current inventory row matched this LGD district code; it does not prove no station exists.",
            }
            district_report.append(row)
            if count == 0:
                zero_candidates.append(row)

    summary = []
    for dataset, _, _ in DATASETS:
        total = dataset_totals[dataset]
        matched = sum(v for (ds, _, _), v in counts.items() if ds == dataset)
        summary.append({
            "dataset": dataset,
            "station_records": total,
            "records_with_exact_LGD_district_match": matched,
            "records_not_counted_in_an_LGD_district": total - matched,
            "LGD_districts_with_one_or_more_matched_records": sum(
                1 for (ds, _, _), value in counts.items() if ds == dataset and value > 0
            ),
            "LGD_districts_with_zero_exact_matches": sum(
                1 for row in district_report
                if row["dataset"] == dataset and row["station_records_with_exact_LGD_district_match"] == 0
            ),
            "review_queue_records": sum(1 for row in review_rows if row["dataset"] == dataset),
            "warning": "Coverage is based on existing inventory records and exact normalized district names, not an independent census of operating stations.",
        })

    write_csv(
        REPORTS / "station_coverage_by_district_validated.csv",
        district_report,
        ["dataset", "state_code", "state_name", "district_code", "district_name",
         "station_records_with_exact_LGD_district_match", "coverage_status", "interpretation"],
    )
    write_csv(
        REPORTS / "district_zero_station_candidates.csv",
        zero_candidates,
        ["dataset", "state_code", "state_name", "district_code", "district_name",
         "station_records_with_exact_LGD_district_match", "coverage_status", "interpretation"],
    )
    write_csv(
        REPORTS / "station_location_review_queue_v2.csv",
        review_rows,
        ["dataset", "station_id", "station_name", "state", "district", "city",
         "latitude", "longitude", "issue", "source_url"],
    )
    write_csv(
        REPORTS / "station_district_reconciliation_summary_v2.csv",
        summary,
        ["dataset", "station_records", "records_with_exact_LGD_district_match",
         "records_not_counted_in_an_LGD_district", "LGD_districts_with_one_or_more_matched_records",
         "LGD_districts_with_zero_exact_matches", "review_queue_records", "warning"],
    )

    result = {
        "method": "Independent rebuild from station inventories and LGD state/district masters",
        "states_in_LGD_master": len(states),
        "districts_in_LGD_master": len(districts),
        "datasets": summary,
        "unmatched_issue_counts": [
            {"dataset": ds, "issue": issue, "records": count}
            for (ds, issue), count in sorted(unmatched_counts.items())
        ],
        "outputs": [
            "reports/station_coverage_by_district_validated.csv",
            "reports/district_zero_station_candidates.csv",
            "reports/station_location_review_queue_v2.csv",
            "reports/station_district_reconciliation_summary_v2.csv",
        ],
        "safety": [
            "No station records are changed or deleted.",
            "No district is inferred from a city name or unverified coordinate.",
            "Zero-match districts are investigation candidates, not confirmed station-free districts.",
            "Petrol and diesel inventories are audited separately as fuel declarations, not counted as independent physical outlets.",
        ],
    }
    (REPORTS / "station_district_audit_v2.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
