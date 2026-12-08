#!/usr/bin/env python3
"""Validate normalized FuelRoute road-segment GeoJSON without modifying source data."""
import argparse
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAXONOMY = ROOT / "config" / "road_taxonomy.json"
INDIA_BOUNDS = (6.0, 67.0, 38.5, 99.5)

def walk_coords(coords):
    if not isinstance(coords, list):
        return
    if len(coords) >= 2 and all(isinstance(v, (int, float)) for v in coords[:2]):
        yield coords
    else:
        for item in coords:
            yield from walk_coords(item)

def line_length_km(coords):
    # Haversine segment length; suitable for QA screening, not survey-grade chainage.
    points = list(walk_coords(coords))
    total = 0.0
    for a, b in zip(points, points[1:]):
        lon1, lat1 = map(math.radians, a[:2])
        lon2, lat2 = map(math.radians, b[:2])
        dlat, dlon = lat2-lat1, lon2-lon1
        h = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
        total += 6371.0088 * 2 * math.asin(math.sqrt(h))
    return total

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="GeoJSON FeatureCollection path")
    parser.add_argument("--report", default="reports/road_network_validation.json")
    args = parser.parse_args()

    taxonomy = json.loads(TAXONOMY.read_text(encoding="utf-8"))
    classes = {x["code"] for x in taxonomy["primary_classes"]}
    tags = {x["code"] for x in taxonomy["functional_tags"]}
    required = set(taxonomy["required_fields"])
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    features = data.get("features", [])
    issues, class_counts, state_counts = [], Counter(), defaultdict(int)
    seen_source_ids = set()
    valid = 0

    for idx, feature in enumerate(features, start=1):
        props = feature.get("properties") or {}
        geom = feature.get("geometry") or {}
        missing = sorted(k for k in required if props.get(k) in (None, ""))
        if missing:
            issues.append({"feature": idx, "issue": "missing_required_fields", "fields": missing})
        cls = props.get("primary_class")
        if cls not in classes:
            issues.append({"feature": idx, "issue": "invalid_primary_class", "value": cls})
        else:
            class_counts[cls] += 1
        unknown_tags = sorted(set(props.get("functional_tags") or []) - tags)
        if unknown_tags:
            issues.append({"feature": idx, "issue": "unknown_functional_tags", "tags": unknown_tags})
        if geom.get("type") not in ("LineString", "MultiLineString"):
            issues.append({"feature": idx, "issue": "invalid_geometry_type", "value": geom.get("type")})
            continue
        coords = geom.get("coordinates")
        points = list(walk_coords(coords))
        if len(points) < 2:
            issues.append({"feature": idx, "issue": "insufficient_coordinates"})
            continue
        outside = []
        for point in points:
            lon, lat = point[:2]
            if not (math.isfinite(lon) and math.isfinite(lat) and INDIA_BOUNDS[1] <= lon <= INDIA_BOUNDS[3] and INDIA_BOUNDS[0] <= lat <= INDIA_BOUNDS[2]):
                outside.append(point[:2])
        if outside:
            issues.append({"feature": idx, "issue": "coordinates_outside_india_bounds", "sample": outside[:3]})
        source_id = props.get("source_id")
        if source_id:
            key = (props.get("source_name"), str(source_id))
            if key in seen_source_ids:
                issues.append({"feature": idx, "issue": "duplicate_source_id_candidate", "source_name": key[0], "source_id": key[1]})
            seen_source_ids.add(key)
        state_code = str(props.get("state_lgd_code") or "")
        if state_code:
            state_counts[state_code] += 1
        if not missing and cls in classes and not unknown_tags and not outside:
            valid += 1

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "input": str(Path(args.input)),
        "features": len(features),
        "features_passing_basic_validation": valid,
        "features_with_issues": len({x["feature"] for x in issues}),
        "primary_class_counts": dict(sorted(class_counts.items())),
        "state_lgd_code_segment_counts": dict(sorted(state_counts.items())),
        "issues": issues,
        "limitations": [
            "Basic structural validation only; not proof of road authority, existence or current status.",
            "Haversine length is QA-only; use projected/geodesic GIS tooling for production chainage.",
            "Duplicate source IDs are review candidates, never automatically deleted.",
            "Empty states/districts must be added from the authoritative LGD master to measure zero coverage."
        ]
    }
    output = ROOT / args.report
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "issues"}, indent=2))
    print(f"Detailed report: {output}")
    return 1 if issues else 0

if __name__ == "__main__":
    raise SystemExit(main())
