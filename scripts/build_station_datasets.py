#!/usr/bin/env python3
"""Build separate petrol/diesel CSV views and a provenance manifest."""
import csv
import gzip
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
source = DATA / "raw/fuel_outlets_india.csv.gz"

with gzip.open(source, "rt", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fields = list(reader.fieldnames or [])

if not rows or not fields:
    raise SystemExit("Fuel outlet source is empty or has no CSV header")

counts = {}
for fuel in ("petrol", "diesel"):
    output = DATA / f"{fuel}_stations.csv"
    declaration_field = f"{fuel}_declaration"
    declared_count = 0
    with output.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields + [declaration_field], extrasaction="ignore")
        writer.writeheader()
        for source_row in rows:
            row = dict(source_row)  # Do not leak the previous fuel's added column.
            fuels = {
                item.strip().lower().replace(" ", "_")
                for item in (row.get("fuels") or "").split(";")
                if item.strip()
            }
            declared = fuel in fuels
            row[declaration_field] = "declared" if declared else "not_stated"
            declared_count += int(declared)
            writer.writerow(row)
    counts[fuel] = {"outlets": len(rows), "declared": declared_count}

required = [
    DATA / "ev_charging_stations.csv",
    DATA / "cng_stations.json",
    DATA / "raw/fuel_outlets_india.csv.gz",
]
missing = [str(path.relative_to(ROOT)) for path in required if not path.exists() or path.stat().st_size == 0]
if missing:
    raise SystemExit("Missing downloaded source file(s): " + ", ".join(missing))

manifest = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "country": "India",
    "fuel_outlets": counts,
    "files": {
        "petrol": "petrol_stations.csv",
        "diesel": "diesel_stations.csv",
        "cng": "cng_stations.json",
        "ev_charging": "ev_charging_stations.csv",
        "raw_petrol_diesel_source": "raw/fuel_outlets_india.csv.gz",
    },
    "sources": {
        "petrol_diesel": {
            "url": "https://github.com/bertythomas/india-fuel-stations",
            "license": "CC BY 4.0",
        },
        "cng": {
            "url": "https://github.com/bash1401/cng-route-planner-india-data",
            "license": "ODbL 1.0 (verify upstream attribution/terms)",
        },
        "ev_charging": {
            "url": "https://github.com/reclaimchennai/india-ev-charging-dataset",
            "license": "ODbL 1.0",
        },
    },
    "data_quality": [
        "Third-party snapshots; not a live station-status feed.",
        "not_stated means the source did not declare that fuel; it does not mean unavailable.",
        "Check source attribution and licence obligations before redistribution or merging.",
    ],
}
(DATA / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print(f"Created petrol/diesel extracts for {len(rows)} outlets; manifest written.")
