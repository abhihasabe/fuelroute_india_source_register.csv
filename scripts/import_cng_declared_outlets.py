#!/usr/bin/env python3
"""Merge source-declared CNG outlets into the single national station register.
ForceGT is an unofficial compilation of public OMC locator data. A product
declaration is source evidence, not PNGRB certification or live availability.
"""
import json, math, urllib.request
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data"
BASE="https://raw.githubusercontent.com/ForceGT/india-fuel-pumps/main/dataset/"
INDEX_URL=BASE+"index.json"
OUTPUT=DATA/"cng_stations.json"
def fetch_json(url):
    req=urllib.request.Request(url,headers={"User-Agent":"FuelRouteIndia-data-import/1.0"})
    with urllib.request.urlopen(req,timeout=60) as response: return json.load(response)
def distance_m(a,b):
    r=6371000;p=math.pi/180;la=a["latitude"]*p
    dlat=(b["latitude"]-a["latitude"])*p;dlon=(b["longitude"]-a["longitude"])*p
    h=math.sin(dlat/2)**2+math.cos(la)*math.cos(b["latitude"]*p)*math.sin(dlon/2)**2
    return 2*r*math.asin(math.sqrt(h))
def normalize(x):
    inferred="inferred" in str(x.get("source","")).casefold()
    return {"id":x.get("id"),"name":x.get("name") or "Unnamed CNG station",
      "address":x.get("address"),"city":x.get("city") or None,"state":x.get("state") or None,
      "district":x.get("district"),"village":x.get("village"),"locality":x.get("locality"),
      "pincode":x.get("pincode"),"operator":x.get("operator"),
      "latitude":x.get("latitude"),"longitude":x.get("longitude"),"PumpType":"CNG",
      "source":x.get("source") or "unknown","source_url":x.get("source_url"),
      "source_station_id":x.get("source_station_id"),"captured_at":x.get("captured_at"),
      "cng_product_declared":x.get("cng_product_declared"),
      "verification_status":x.get("verification_status") or ("location_inferred_unverified" if inferred else "source_record_unverified"),
      "availability_status":x.get("availability_status") or "unknown",
      **({"additional_sources":x["additional_sources"]} if x.get("additional_sources") else {})}
def main():
    index=fetch_json(INDEX_URL);found={};failed=[]
    for shard in index.get("shards",[]):
      try: payload=fetch_json(BASE+shard["file"])
      except Exception as exc: failed.append({"file":shard["file"],"error":str(exc)});continue
      for outlet in payload.get("outlets",[]):
        if not any(str(p.get("name","")).strip().casefold()=="cng" for p in (outlet.get("products") or [])): continue
        if outlet.get("lat") is None or outlet.get("lng") is None: continue
        key=str(outlet.get("stationId") or f'{outlet.get("brand")}:{outlet.get("outletId")}')
        found[key]={"id":"omc-cng-"+key,"name":outlet.get("name") or "Unnamed CNG outlet",
          "operator":outlet.get("brand"),"latitude":float(outlet["lat"]),"longitude":float(outlet["lng"]),
          "city":outlet.get("city") or "","state":outlet.get("state") or "",
          "address":outlet.get("address") or None,"pincode":outlet.get("pincode"),
          "source":"ForceGT/india-fuel-pumps","source_url":outlet.get("sourceUrl"),
          "source_station_id":outlet.get("stationId"),"captured_at":outlet.get("capturedAt"),
          "cng_product_declared":True,"verification_status":"source_declared_unverified","availability_status":"unknown"}
    existing=json.loads(OUTPUT.read_text(encoding="utf-8")) if OUTPUT.exists() else []
    stations=[normalize(x) for x in existing];added=duplicates=0
    for raw in found.values():
      c=normalize(raw);match=None
      if c["latitude"] is not None and c["longitude"] is not None:
        for s in stations:
          if s["latitude"] is None or s["longitude"] is None: continue
          if abs(s["latitude"]-c["latitude"])>.002 or abs(s["longitude"]-c["longitude"])>.002: continue
          if distance_m(s,c)<100: match=s;break
      if match:
        same_source_id = c["source_station_id"] and (
            match.get("source_station_id") == c["source_station_id"] or any(
                item.get("source_station_id") == c["source_station_id"]
                for item in match.get("additional_sources", [])
            )
        )
        if not same_source_id:
          match.setdefault("additional_sources",[]).append({"source":c["source"],"source_url":c["source_url"],"source_station_id":c["source_station_id"],"verification_status":c["verification_status"]})
        duplicates+=1
      else: stations.append(c);added+=1
    stations.sort(key=lambda x:(x.get("state") or "",x.get("city") or "",x.get("name") or ""))
    OUTPUT.write_text(json.dumps(stations,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    report={"generated_at":datetime.now(timezone.utc).isoformat(),"source_index":INDEX_URL,
      "source_generated_at":index.get("generatedAt"),"source_total_outlets":index.get("totalOutlets"),
      "source_shards":len(index.get("shards",[])),"shards_failed":failed,
      "cng_declared_records_in_source":len(found),"new_records_added":added,
      "duplicate_source_matches":duplicates,"national_file_records":len(stations),
      "verification_status":"source_declared_unverified",
      "note":"Single national CNG file. Dataset record count is not a PNGRB-verified census or live availability feed."}
    (DATA/"cng_import_report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))
    if failed: raise SystemExit(f'{len(failed)} shard(s) failed; inspect cng_import_report.json')
if __name__=="__main__": main()
