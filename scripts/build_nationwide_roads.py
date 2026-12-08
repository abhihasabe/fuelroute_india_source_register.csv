#!/usr/bin/env python3
"""Build a nationwide OSM road baseline for FuelRoute India.

OSM is a coverage baseline, not an authoritative legal road-class register.
Uncertain road classes are explicitly marked inferred/unverified.
"""
import argparse, gzip, json, os, sys, tempfile, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from pyproj import Geod

INDIA_PBF = "https://download.geofabrik.de/asia/india-latest.osm.pbf"
TAXONOMY = {
    "NH":"National Highway","NE":"National Expressway","SH":"State Highway",
    "MDR":"Major District Road","ODR":"Other District Road","VR":"Village Road",
    "UR":"Urban Road","OTHER":"Other / unclassified"
}
TAG_MAP = {
    "motorway":"EXPRESSWAY", "motorway_link":"EXPRESSWAY",
    "trunk":"FEEDER", "trunk_link":"FEEDER",
    "primary":"LINK", "primary_link":"LINK",
    "secondary":"LINK", "secondary_link":"LINK",
    "tertiary":"LINK", "tertiary_link":"LINK",
    "residential":"URBAN", "living_street":"URBAN", "service":"URBAN",
    "unclassified":"RURAL", "track":"RURAL", "path":"RURAL",
}
FUNCTIONAL_TAGS = {"EXPRESSWAY","BYPASS","RING_ROAD","FEEDER","LINK","BORDER","HILL_GHAT","COASTAL","INDUSTRIAL","PORT","URBAN","RURAL"}

def clean(v):
    if v is None: return None
    if isinstance(v, (list, tuple, set)): return ";".join(map(str,v))
    return str(v)

def classify(props):
    highway = (props.get("highway") or "").lower()
    ref = (props.get("ref") or "").upper().replace(" ","")
    name = (props.get("name") or "").lower()
    tags = set()
    candidate = "OTHER"
    status = "osm_inferred_unverified"
    if ref.startswith(("NE","NEX")):
        candidate = "NE"
    elif ref.startswith("NH"):
        candidate = "NH"
    elif ref.startswith("SH"):
        candidate = "SH"
    elif highway in ("motorway","motorway_link") and ("expressway" in name or "expressway" in (props.get("official_name") or "").lower()):
        candidate = "NE"
    elif highway in ("residential","living_street","service"):
        candidate = "UR"
    elif highway in ("track","path","unclassified"):
        candidate = "VR"
    elif highway in ("primary","primary_link","secondary","secondary_link","tertiary","tertiary_link"):
        candidate = "OTHER"
    if candidate in ("NH","NE","SH"):
        status = "osm_ref_candidate_requires_authority_verification"
    elif candidate in ("UR","VR"):
        status = "osm_function_inferred_not_legal_class"
    if highway in ("motorway","motorway_link"): tags.add("EXPRESSWAY")
    if highway in ("trunk","trunk_link"): tags.add("FEEDER")
    if highway in ("residential","living_street","service"): tags.add("URBAN")
    if highway in ("track","path","unclassified"): tags.add("RURAL")
    if any(x in name for x in ("bypass","by-pass")): tags.add("BYPASS")
    if "ring road" in name or "ringroad" in name: tags.add("RING_ROAD")
    if any(x in name for x in ("ghat","pass","hill road")): tags.add("HILL_GHAT")
    if "coastal" in name: tags.add("COASTAL")
    if any(x in name for x in ("industrial area","industrial estate")): tags.add("INDUSTRIAL")
    if "port" in name: tags.add("PORT")
    if not tags: tags.add("LINK")
    return candidate, status, sorted(tags)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--output-dir",default="data/roads/osm")
    ap.add_argument("--pbf",help="Use an existing India OSM PBF instead of downloading")
    ap.add_argument("--max-features",type=int,default=0,help="QA-only cap; 0 means all features")
    args=ap.parse_args()
    out=Path(args.output_dir); out.mkdir(parents=True,exist_ok=True)
    pbf=Path(args.pbf) if args.pbf else out/"india-latest.osm.pbf"
    if not args.pbf:
        print(f"Downloading {INDIA_PBF}",flush=True)
        urllib.request.urlretrieve(INDIA_PBF,pbf)
    try:
        from pyrosm import OSM
    except ImportError:
        print("Install requirements-road.txt (pyrosm, geopandas, shapely).",file=sys.stderr); return 2
    osm=OSM(str(pbf))
    roads=osm.get_network(network_type="driving",nodes=False)
    if roads is None or roads.empty:
        raise RuntimeError("No drivable road features returned from India PBF")
    geod=Geod(ellps="WGS84")
    stamp=datetime.now(timezone.utc).isoformat()
    report={"generated_at":stamp,"source":{"name":"OpenStreetMap via Geofabrik India extract","url":INDIA_PBF,
      "license":"ODbL 1.0","attribution":"© OpenStreetMap contributors","retrieved_at":stamp,
      "notes":"Community-mapped baseline; not an official road authority inventory."},
      "feature_count":0,"class_counts":{},"functional_tag_counts":{},"classification_status_counts":{},
      "missing_admin_lgd_codes":True,"max_features_qa_cap":args.max_features or None}
    class_counts={}; tag_counts={}; status_counts={}
    dest=out/"road_segments.geojsonl.gz"
    fields=roads.columns
    with gzip.open(dest,"wt",encoding="utf-8") as f:
        for idx,row in roads.iterrows():
            if args.max_features and report["feature_count"]>=args.max_features: break
            props={k:clean(row[k]) for k in fields if k!="geometry"}
            geom=row.geometry
            if geom is None or geom.is_empty: continue
            primary,status,tags=classify(props)
            props.update({
              "road_segment_id":f"osm:{props.get('id',idx)}",
              "road_number":props.get("ref"),
              "road_name":props.get("name") or props.get("official_name"),
              "length_km":round(abs(geod.geometry_length(geom))/1000,6),
              "source_id":clean(props.get("id",idx)),
              "source_name":"OpenStreetMap/Geofabrik",
              "source_url":INDIA_PBF,
              "source_license":"ODbL-1.0",
              "primary_class":primary,
              "primary_class_label":TAXONOMY[primary],
              "functional_tags":tags,
              "verification_status":status,
              "state_lgd_code":None,"district_lgd_code":None,"subdistrict_lgd_code":None,
              "admin_match_status":"pending_official_LGD_boundary_join",
              "geometry_crs":"EPSG:4326",
              "source_updated_at":None,
              "ingested_at":stamp
            })
            feature={"type":"Feature","properties":props,"geometry":geom.__geo_interface__}
            f.write(json.dumps(feature,separators=(",",":"),ensure_ascii=False)+"\n")
            report["feature_count"]+=1
            class_counts[primary]=class_counts.get(primary,0)+1
            status_counts[status]=status_counts.get(status,0)+1
            for t in tags: tag_counts[t]=tag_counts.get(t,0)+1
    report["class_counts"]=dict(sorted(class_counts.items()))
    report["functional_tag_counts"]=dict(sorted(tag_counts.items()))
    report["classification_status_counts"]=dict(sorted(status_counts.items()))
    report["output"]="road_segments.geojsonl.gz"
    (out/"road_ingestion_report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
