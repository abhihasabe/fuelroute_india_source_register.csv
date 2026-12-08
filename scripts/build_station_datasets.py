#!/usr/bin/env python3
"""Create separate petrol and diesel views without treating missing declarations as false."""
import csv
import gzip
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "data/raw/fuel_outlets_india.csv.gz"

def tokens(value):
    if not value:
        return set()
    return {x.strip().lower().replace(" ", "_") for x in value.split(";") if x.strip()}

with gzip.open(source, "rt", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fields = list(reader.fieldnames or [])

# Keep every outlet in both extracts. The upstream publisher warns that a blank
# fuels declaration means "not stated", not "does not sell this fuel".
for fuel in ("petrol", "diesel"):
    out = ROOT / f"data/{fuel}_stations.csv"
    extra = [f"{fuel}_declaration"]
    with out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields + extra)
        writer.writeheader()
        for row in rows:
            declared = fuel in tokens(row.get("fuels", ""))
            row[f"{fuel}_declaration"] = "declared" if declared else "not_stated"
            writer.writerow(row)

print(f"Created petrol_stations.csv and diesel_stations.csv from {len(rows)} source outlets")
