#!/usr/bin/env python3
"""Import pump records whose published product list explicitly includes CNG.

Source: ForceGT/india-fuel-pumps. This is an unofficial compilation of public
OMC locator data. A CNG product declaration is source evidence, not PNGRB
certification or a live availability guarantee. Preserve provenance.
"""
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
BASE = "https://raw.githubusercontent.com/ForceGT/india-fuel-pumps/main/dataset/"
INDEX_URL = BASE + "index.json"
OUTPUT = DATA / "cng_station_candidates.json"


def fetch_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "FuelRouteIndia-data-import/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def main():
    index = fetch_json(INDEX_URL)
    found, failed = {}, []
    for shard in index.get("shards", []):
        try:
            payload = fetch_json(BASE + shard["file"])
        except Exception as exc:
            failed.append({"file": shard["file"], "error": str(exc)})
            continue
        for outlet in payload.get("outlets", []):
            cng_products = [p for p in (outlet.get("products") or [])
                            if str(p.get("name", "")).strip().casefold() == "cng"]
            if not cng_products or outlet.get("lat") is None or outlet.get("lng") is None:
                continue
            key = str(outlet.get("stationId") or f'{outlet.get("brand")}:{outlet.get("outletId")}')
            found[key] = {
                "id": "omc-cng-" + key,
                "name": outlet.get("name") or "Unnamed CNG outlet",
                "operator": outlet.get("brand"),
                "latitude": float(outlet["lat"]),
                "longitude": float(outlet["lng"]),
                "city": outlet.get("city") or "",
                "state": outlet.get("state") or "",
                "address": outlet.get("address") or "",
                "pincode": outlet.get("pincode"),
                "source": "ForceGT/india-fuel-pumps",
                "source_url": outlet.get("sourceUrl"),
                "source_station_id": outlet.get("stationId"),
                "captured_at": outlet.get("capturedAt"),
                "cng_product_declared": True,
                "verification_status": "source_declared_unverified",
                "availability_status": "unknown",
            }

    records = sorted(found.values(), key=lambda r: (r["state"], r["city"], r["name"]))
    DATA.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_index": INDEX_URL,
        "source_generated_at": index.get("generatedAt"),
        "source_total_outlets": index.get("totalOutlets"),
        "source_shards": len(index.get("shards", [])),
        "shards_failed": failed,
        "cng_declared_records": len(records),
        "verification_status": "source_declared_unverified",
        "note": "Only outlets whose source products array explicitly lists CNG are included. Not a PNGRB-verified census or live availability feed.",
    }
    (DATA / "cng_import_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if failed:
        raise SystemExit(f'{len(failed)} shard(s) failed; inspect cng_import_report.json')


if __name__ == "__main__":
    main()
