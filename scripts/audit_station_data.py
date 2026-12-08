#!/usr/bin/env python3
"""Audit FuelRoute India datasets without deleting or rewriting source records."""
import csv, json, math, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "reports"
STATES = {
"Andhra Pradesh","Arunachal Pradesh","Assam","Bihar","Chhattisgarh","Goa","Gujarat","Haryana",
"Himachal Pradesh","Jharkhand","Karnataka","Kerala","Madhya Pradesh","Maharashtra","Manipur",
"Meghalaya","Mizoram","Nagaland","Odisha","Punjab","Rajasthan","Sikkim","Tamil Nadu","Telangana",
"Tripura","Uttar Pradesh","Uttarakhand","West Bengal"}
UTS = {"Andaman and Nicobar Islands","Chandigarh","Dadra and Nagar Haveli and Daman and Diu",
"Delhi","Jammu and Kashmir","Ladakh","Lakshadweep","Puducherry"}
ALIASES = {"Jammu & Kashmir":"Jammu and Kashmir","NCT of Delhi":"Delhi","New Delhi":"Delhi",
"Dadra & Nagar Haveli and Daman & Diu":"Dadra and Nagar Haveli and Daman and Diu",
"Daman & Diu":"Dadra and Nagar Haveli and Daman and Diu","Daman and Diu":"Dadra and Nagar Haveli and Daman and Diu",
"Dadara & Nagar Havelli":"Dadra and Nagar Haveli and Daman and Diu",
"Andaman & Nicobar Island":"Andaman and Nicobar Islands","Andaman and Nicobar Islands":"Andaman and Nicobar Islands",
"Andaman and Nicobar Island":"Andaman and Nicobar Islands","Arunanchal Pradesh":"Arunachal Pradesh","Tamilnadu":"Tamil Nadu"}
REQUIRED = {
"petrol_stations.csv":{"source","source_id","brand","name","lat","lon","state","district","petrol_declaration"},
"diesel_stations.csv":{"source","source_id","brand","name","lat","lon","state","district","diesel_declaration"},
"ev_charging_stations.csv":{"name","operator","state","district","city","lat","lng","connectors","max_power_kw","ac_points","dc_points","n_points"},
}
GENERIC = {"cng station","petrol bunk","petrol pump","fuel station","gas station","cng","unknown",""}

def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))
def norm_state(v): return ALIASES.get((v or "").strip(), (v or "").strip())
def valid_coord(lat, lon):
    try:
        a,b=float(lat),float(lon)
        return math.isfinite(a) and math.isfinite(b) and -90<=a<=90 and -180<=b<=180 and 6<=a<=38 and 67<=b<=99
    except (TypeError,ValueError): return False
def haversine(a,b,c,d):
    r=6371000
    p1,p2=math.radians(a),math.radians(c)
    dp=math.radians(c-a); dl=math.radians(d-b)
    x=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.asin(math.sqrt(x))

def geo_duplicates(rows, lat_key, lon_key, name_key="name", threshold=30):
    # Grid-based candidate search; pairs are flagged, never removed.
    cells=defaultdict(list); pairs=[]
    for i,row in enumerate(rows):
        if not valid_coord(row.get(lat_key),row.get(lon_key)): continue
        lat,lon=float(row[lat_key]),float(row[lon_key])
        key=(round(lat,4),round(lon,4))
        for x in range(-1,2):
            for y in range(-1,2):
                for j,other in cells.get((key[0]+x*.0001,key[1]+y*.0001),[]):
                    olat,olon=other
                    dist=haversine(lat,lon,olat,olon)
                    if dist<=threshold:
                        pairs.append({"row_a":j+2,"row_b":i+2,"distance_m":round(dist,1),
                          "name_a":rows[j].get(name_key,""),"name_b":row.get(name_key,"")})
        cells[key].append((i,(lat,lon)))
    return pairs

def coverage(rows, state_key="state", district_key="district", city_key="city"):
    by=Counter(); districts=defaultdict(set); cities=defaultdict(set); blank_state=blank_district=blank_city=0
    for r in rows:
        s=norm_state(r.get(state_key))
        if not s: blank_state+=1
        else: by[s]+=1
        d=(r.get(district_key) or "").strip()
        c=(r.get(city_key) or "").strip()
        if not d: blank_district+=1
        elif s: districts[s].add(d)
        if not c: blank_city+=1
        elif s: cities[s].add(c)
    return {"states_present":sorted(by),"states_missing":sorted((STATES|UTS)-set(by)),
      "unexpected_states":sorted(set(by)-(STATES|UTS)),"state_counts":dict(sorted(by.items())),
      "districts_by_state":{k:len(v) for k,v in sorted(districts.items())},
      "cities_by_state":{k:len(v) for k,v in sorted(cities.items())},
      "unique_districts":sum(map(len,districts.values())),"unique_cities":sum(map(len,cities.values())),
      "blank_state":blank_state,"blank_district":blank_district,"blank_city":blank_city}

def main():
    OUT.mkdir(exist_ok=True)
    report={"generated_at":__import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
      "expected_geographies":{"states":28,"union_territories":8,"total":36},"datasets":{},"issues":[]}
    errors=[]
    for filename,required in REQUIRED.items():
        p=DATA/filename
        if not p.exists(): errors.append(f"Missing required file: data/{filename}"); continue
        rows=read_csv(p); headers=set(rows[0]) if rows else set()
        missing=sorted(required-headers)
        if missing: errors.append(f"{filename}: missing columns {missing}")
        state_cov=coverage(rows, city_key="city") if "city" in headers else coverage(rows, city_key="city")
        coords=sum(valid_coord(r.get("lat"),r.get("lon",r.get("lng"))) for r in rows)
        report["datasets"][filename]={"records":len(rows),"missing_columns":missing,
          "valid_india_coordinates":coords,"invalid_or_missing_coordinates":len(rows)-coords,
          "blank_station_names":sum(not (r.get("name") or "").strip() for r in rows),
          "coverage":state_cov}
        if filename in ("petrol_stations.csv","diesel_stations.csv"):
            decl=next((k for k in headers if k.endswith("_declaration")),None)
            if decl: report["datasets"][filename]["declaration_counts"]=dict(Counter(r.get(decl,"") for r in rows))
            report["datasets"][filename]["near_duplicate_candidates_30m"]=geo_duplicates(rows,"lat","lon")
        if filename=="ev_charging_stations.csv":
            report["datasets"][filename]["operators"]=dict(Counter((r.get("operator") or "").strip() or "[blank]" for r in rows).most_common())
            report["datasets"][filename]["blank_connectors"]=sum(not (r.get("connectors") or "").strip() for r in rows)
            report["datasets"][filename]["near_duplicate_candidates_30m"]=geo_duplicates(rows,"lat","lng")
    cngp=DATA/"cng_stations.json"
    if cngp.exists():
        cng=json.loads(cngp.read_text(encoding="utf-8-sig"))
        normalized=[]
        for r in cng:
            normalized.append({"state":r.get("state",""),"district":r.get("district",""),
              "city":r.get("city",""),"name":r.get("name",""),"latitude":r.get("latitude"),"longitude":r.get("longitude")})
        cov=coverage(normalized)
        bad_names=[i+1 for i,r in enumerate(cng) if str(r.get("name","")).strip().lower() in GENERIC]
        bad_coords=[i+1 for i,r in enumerate(cng) if not valid_coord(r.get("latitude"),r.get("longitude"))]
        source_counts=Counter(r.get("source","[blank]") for r in cng)
        report["datasets"]["cng_stations.json"]={"records":len(cng),"coverage":cov,
          "source_counts":dict(source_counts),"generic_or_blank_names_row_numbers":bad_names,
          "blank_station_names":sum(not str(r.get("name") or "").strip() for r in cng),
          "invalid_or_missing_india_coordinates":len(bad_coords),
          "invalid_or_missing_india_coordinates_row_numbers":bad_coords,
          "near_duplicate_candidates_30m":geo_duplicates(cng,"latitude","longitude")}
        report["issues"].append("CNG source labels and inferred records require upstream/source-level verification; automated checks cannot prove a station dispenses CNG.")
    else: errors.append("Missing required file: data/cng_stations.json")
    # Reconcile petrol and diesel snapshots by stable upstream source + source_id.
    petrolp, dieselp = DATA/"petrol_stations.csv", DATA/"diesel_stations.csv"
    if petrolp.exists() and dieselp.exists():
        pr, dr = read_csv(petrolp), read_csv(dieselp)
        pmap = {(r.get("source",""),r.get("source_id","")):r for r in pr}
        dmap = {(r.get("source",""),r.get("source_id","")):r for r in dr}
        common = set(pmap) & set(dmap)
        report["petrol_diesel_reconciliation"] = {
          "petrol_records":len(pr),"diesel_records":len(dr),
          "shared_source_id_records":len(common),
          "petrol_only_ids":len(set(pmap)-set(dmap)),
          "diesel_only_ids":len(set(dmap)-set(pmap)),
          "name_mismatches":[{"source":k[0],"source_id":k[1],"petrol_name":pmap[k].get("name"),"diesel_name":dmap[k].get("name")}
            for k in sorted(common) if (pmap[k].get("name") or "").strip().casefold() != (dmap[k].get("name") or "").strip().casefold()][:500],
          "coordinate_mismatches":[{"source":k[0],"source_id":k[1]} for k in sorted(common)
            if pmap[k].get("lat") != dmap[k].get("lat") or pmap[k].get("lon") != dmap[k].get("lon")][:500]
        }
        manifestp=DATA/"manifest.json"
    if manifestp.exists():
        manifest=json.loads(manifestp.read_text(encoding="utf-8-sig"))
        report["licensing_and_sources"]={"sources":manifest.get("sources",{}),"data_quality":manifest.get("data_quality",[])}
        for k in ("petrol_diesel","cng","ev_charging"):
            if not manifest.get("sources",{}).get(k,{}).get("url"): errors.append(f"manifest.json missing source URL: {k}")
            if not manifest.get("sources",{}).get(k,{}).get("license"): errors.append(f"manifest.json missing licence: {k}")
    else: errors.append("Missing data/manifest.json")
    # Build a review queue for every CNG record. A source label alone is not proof
    # that a physical site currently dispenses CNG; keep all source records intact.
    if cngp.exists():
        queue_path = OUT / "cng_verification_queue.csv"
        cng_rows = json.loads(cngp.read_text(encoding="utf-8-sig"))
        fields = ["id","name","source","state","district","city","latitude","longitude",
                  "verification_status","priority","review_reason","missing_evidence"]
        with queue_path.open("w", encoding="utf-8-sig", newline="") as qf:
            writer = csv.DictWriter(qf, fieldnames=fields)
            writer.writeheader()
            source_counter = Counter()
            priority_counter = Counter()
            for r in cng_rows:
                name = str(r.get("name") or "").strip()
                source = str(r.get("source") or "").strip()
                low_name = name.casefold()
                reasons = []
                missing = []
                if source == "cgd_inferred":
                    reasons.append("CNG inferred from CGD/geographic context; dispensing site not proven")
                elif source in ("osm", "osm_allstations", "nominatim_grid"):
                    reasons.append("Map/geocoding source label is not independent proof of CNG dispensing")
                elif source in ("all_india_fuel", "gail_pdf", "mngl", "igl_mgl", "cngwala", "wikidata"):
                    reasons.append("Upstream record requires source-document/operator cross-check")
                else:
                    reasons.append("Unknown or blank source label")
                if low_name in GENERIC or len(name) < 4:
                    reasons.append("Generic or weak station name")
                if not any(token in low_name for token in ("cng", "gas", "compressed natural")):
                    reasons.append("Station name does not explicitly identify CNG")
                if not r.get("district"):
                    missing.append("district")
                if not r.get("city"):
                    missing.append("city/locality")
                if not r.get("source_url"):
                    missing.append("direct source URL/document reference")
                if not r.get("operator"):
                    missing.append("CNG distribution/operator identity")
                if not r.get("source_id"):
                    missing.append("stable upstream source ID")
                if not valid_coord(r.get("latitude"), r.get("longitude")):
                    reasons.append("Invalid or out-of-India coordinates")
                priority = "high" if source == "cgd_inferred" or low_name in GENERIC else "normal"
                source_counter[source or "[blank]"] += 1
                priority_counter[priority] += 1
                writer.writerow({
                    "id": r.get("id",""), "name": name, "source": source,
                    "state": r.get("state",""), "district": r.get("district",""),
                    "city": r.get("city",""), "latitude": r.get("latitude",""),
                    "longitude": r.get("longitude",""),
                    "verification_status": "unverified_pending_primary_evidence",
                    "priority": priority, "review_reason": "; ".join(reasons),
                    "missing_evidence": "; ".join(missing)
                })
        report["cng_verification"] = {
            "records_queued": len(cng_rows),
            "verified_as_actual_cng_dispensers": 0,
            "status": "not_verified_by_available_dataset",
            "priority_counts": dict(priority_counter),
            "source_counts": dict(source_counter),
            "required_evidence": [
                "operator or CGD company station locator / official station list",
                "direct station page, official PDF, or dated operator confirmation",
                "stable source ID and source URL",
                "coordinates and state/district/locality corroboration"
            ],
            "queue_file": "reports/cng_verification_queue.csv",
            "note": "No record is marked verified solely from its source label or station name."
        }
    else:
        errors.append("Cannot create CNG verification queue: data/cng_stations.json missing")
    report["errors"]=errors
    (OUT/"data_audit.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    lines=["# FuelRoute India automated data audit","",f"Generated: {report['generated_at']}","",
      "> Coverage is measured against the 28 states and 8 UT names listed in this validator. Missing geography means no row carries that state label; it does not prove no station exists there.",""]
    for name,d in report["datasets"].items():
        lines += [f"## {name}",f"- Records: {d['records']}",f"- Valid India coordinates: {d.get('valid_india_coordinates','see CNG checks')}",
          f"- States present: {len(d['coverage']['states_present'])}/36",
          f"- Missing state/UT labels: {', '.join(d['coverage']['states_missing']) or 'None'}",
          f"- Unique districts/cities: {d['coverage']['unique_districts']}/{d['coverage']['unique_cities']}",
          f"- Rows missing state/district/city: {d['coverage']['blank_state']}/{d['coverage']['blank_district']}/{d['coverage']['blank_city']}",
          f"- Near-duplicate candidates within 30m (review only): {len(d.get('near_duplicate_candidates_30m',[]))}"]
        if "source_counts" in d: lines += [f"- CNG source labels: {d['source_counts']}",f"- Generic/blank station names: {len(d['generic_or_blank_names_row_numbers'])}"]
        if "operators" in d: lines += [f"- EV operators: {len(d['operators'])}",f"- Rows missing connector detail: {d['blank_connectors']}"]
        lines.append("")
    if "cng_verification" in report:
        cv = report["cng_verification"]
        lines += ["## CNG primary-source verification",
          f"- Records queued for evidence review: {cv['records_queued']}",
          f"- Records verified as actual CNG dispensing stations: {cv['verified_as_actual_cng_dispensers']}",
          f"- Verification status: {cv['status']}",
          f"- Priority counts: {cv['priority_counts']}",
          "- Every record remains unverified until corroborated by an official operator/CGD source and a direct source reference.",
          "- Detailed row-by-row review file: reports/cng_verification_queue.csv", ""]
    lines += ["## Validation errors",""] + ([f"- {e}" for e in errors] or ["- None"])
    lines += ["","## Important limitations","- This report measures the supplied snapshots only; it cannot certify all physical stations in India.",
      "- Proximity candidates are review flags, not deletions. Nearby stations are retained.",
      "- CNG inference, actual fuel availability, operating status and station ownership require source verification.",
      "- Preserve CC BY 4.0 attribution for petrol/diesel and ODbL attribution/share-alike obligations for CNG/EV-derived databases."]
    (OUT/"data_audit.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print("\n".join(lines))
    return 1 if errors else 0
if __name__=="__main__": sys.exit(main())
