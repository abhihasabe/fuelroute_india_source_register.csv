#!/usr/bin/env python3
"""Validate GeoJSON FeatureCollection or newline-delimited GeoJSON, optionally gzip."""
import argparse
import gzip
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAXONOMY = ROOT / "config" / "road_taxonomy.json"
BOUNDS = (6.0, 67.0, 38.5, 99.5)

def iter_features(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as stream:
        first = stream.read(1)
        stream.seek(0)
        if first == "{":
            data = json.load(stream)
            if data.get("type") == "FeatureCollection":
                yield from data.get("features", [])
            else:
                yield data
        else:
            for line_no, line in enumerate(stream, 1):
                if line.strip():
                    try:
                        yield json.loads(line)
                    except json.JSONDecodeError as exc:
                        raise ValueError(f"Invalid JSON on line {line_no}: {exc}") from exc

def iter_coordinates(coords):
    if not isinstance(coords, list):
        return
    if len(coords) >= 2 and all(isinstance(v, (int, float)) for v in coords[:2]):
        yield coords
    else:
        for item in coords:
            yield from iter_coordinates(item)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--report", default="reports/road_network_validation.json")
    args = parser.parse_args()
    taxonomy = json.loads(TAXONOMY.read_text(encoding="utf-8"))
    classes = {item["code"] for item in taxonomy["primary_classes"]}
    tags = {item["code"] for item in taxonomy["functional_tags"]}
    required = set(taxonomy["required_fields"])
    class_counts = Counter()
    tag_counts = Counter()
    issues = []
    seen_ids = set()
    total = 0

    for number, feature in enumerate(iter_features(args.input), 1):
        total += 1
        props = feature.get("properties") or {}
        geometry = feature.get("geometry") or {}
        missing = sorted(key for key in required if props.get(key) in (None, ""))
        if missing:
            issues.append({"feature": number, "issue": "missing_required_fields", "fields": missing})
        road_class = props.get("primary_class")
        if road_class not in classes:
            issues.append({"feature": number, "issue": "invalid_primary_class", "value": road_class})
        else:
            class_counts[road_class] += 1
        unknown = sorted(set(props.get("functional_tags") or []) - tags)
        if unknown:
            issues.append({"feature": number, "issue": "unknown_functional_tags", "tags": unknown})
        if geometry.get("type") not in ("LineString", "MultiLineString"):
            issues.append({"feature": number, "issue": "invalid_geometry_type", "value": geometry.get("type")})
            continue
        points = list(iter_coordinates(geometry.get("coordinates")))
        if len(points) < 2:
            issues.append({"feature": number, "issue": "insufficient_coordinates"})
            continue
        outside = [[point[0], point[1]] for point in points if not (
            math.isfinite(point[0]) and math.isfinite(point[1])
            and BOUNDS[1] <= point[0] <= BOUNDS[3]
            and BOUNDS[0] <= point[1] <= BOUNDS[2])]
        if outside:
            issues.append({"feature": number, "issue": "coordinates_outside_india_bounds", "sample": outside[:3]})
        source_id = props.get("source_id")
        if source_id:
            key = (props.get("source_name"), str(source_id))
            if key in seen_ids:
                issues.append({"feature": number, "issue": "duplicate_source_id_candidate", "source_id": str(source_id)})
            seen_ids.add(key)
        for tag in props.get("functional_tags") or []:
            tag_counts[tag] += 1

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "input": args.input,
        "features": total,
        "features_with_issues": len({item["feature"] for item in issues}),
        "primary_class_counts": dict(sorted(class_counts.items())),
        "functional_tag_counts": dict(sorted(tag_counts.items())),
        "issues": issues,
        "limitations": [
            "Structural validation does not prove legal road class, authority, existence, current status or station access.",
            "Missing LGD codes remain expected until official administrative boundary enrichment is run.",
            "Duplicate source IDs are review candidates and are never automatically deleted."
        ]
    }
    output = ROOT / args.report
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "issues"}, indent=2))
    return 1 if issues else 0

if __name__ == "__main__":
    raise SystemExit(main())
