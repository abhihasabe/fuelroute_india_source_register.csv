#!/usr/bin/env python3
"""Build an India-wide LGD village master and cross-check station place fields."""
import csv, gzip, hashlib, json, re, urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/"data"; ADMIN=DATA/"admin"; REPORTS=ROOT/"reports"
ADMIN.mkdir(parents=True,exist_ok=True); REPORTS.mkdir(parents=True,exist_ok=True)
UPSTREAM="https://raw.githubusercontent.com/vanga/india-local-government-directory/main/data/"
ATTRIBUTION="Local Government Directory (LGD), Government of India"
EXPECTED=["Andaman and Nicobar Islands","Andhra Pradesh","Arunachal Pradesh","Assam","Bihar","Chandigarh","Chhattisgarh","Dadra and Nagar Haveli and Daman and Diu","Delhi","Goa","Gujarat","Haryana","Himachal Pradesh","Jammu and Kashmir","Jharkhand","Karnataka","Kerala","Ladakh","Lakshadweep","Madhya Pradesh","Maharashtra","Manipur","Meghalaya","Mizoram","Nagaland","Odisha","Puducherry","Punjab","Rajasthan","Sikkim","Tamil Nadu","Telangana","Tripura","Uttar Pradesh","Uttarakhand","West Bengal"]
ALIASES={"jammukashmir":"jammuandkashmir","orissa":"odisha","pondicherry":"puducherry","uttaranchal":"uttarakhand","nctofdelhi":"delhi","dadraandnagarhavelianddamanddiu":"thedadraandnagarhavelianddamanddiu"}
def norm(v):
 s=re.sub(r"[^a-z0-9]","",str(v or "").lower()); return ALIASES.get(s,s)
def readj(p): return json.loads(p.read_text(encoding="utf-8"))
def download(url,path):
 req=urllib.request.Request(url,headers={"User-Agent":"FuelRoute-India-Location-Audit/1.0"})
 with urllib.request.urlopen(req,timeout=180) as r,path.open("wb") as f:
  while True:
   b=r.read(1024*1024)
   if not b: break
   f.write(b)
def writecsv(path,rows,fields):
 with path.open("w",encoding="utf-8",newline="") as f:
  w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore"); w.writeheader(); w.writerows(rows)

# Retrieve the upstream public LGD village export and verify its published checksum.
parquet=Path("/tmp/lgd_villages.parquet"); meta_file=Path("/tmp/lgd_villages.metadata.json")
download(UPSTREAM+"lgd_villages.parquet",parquet); download(UPSTREAM+"lgd_villages.metadata.json",meta_file)
meta=readj(meta_file); digest=hashlib.sha256(parquet.read_bytes()).hexdigest()
if meta.get("parquet_sha256") and digest!=meta["parquet_sha256"]: raise SystemExit("LGD village parquet checksum mismatch")
import pandas as pd
villages=pd.read_parquet(parquet)
expected_rows=int(meta.get("village_count") or meta.get("row_count") or 0)
if expected_rows and len(villages)!=expected_rows: raise SystemExit(f"LGD row count mismatch: {len(villages)} != {expected_rows}")
required={"state_code","state_name","district_code","district_name","subdistrict_code","subdistrict_name","village_code","village_name"}
if not required.issubset(villages.columns): raise SystemExit("LGD village export missing required columns")
villages.to_csv(ADMIN/"villages.csv.gz",index=False,compression="gzip",encoding="utf-8")

states=readj(ADMIN/"states.json"); districts=readj(ADMIN/"districts.json")
subdistricts=readj(ADMIN/"subdistricts.json"); ulbs=readj(ADMIN/"urban_local_bodies.json")
state_by_norm={norm(x["name"]):x for x in states}; district_by_state=defaultdict(dict)
for d in districts: district_by_state[str(d.get("stateCode") or "")][norm(d["name"])]=d
village_names=defaultdict(set); subdistrict_names=defaultdict(set); ulb_names=defaultdict(set)
for x in villages[["state_code","village_name"]].dropna().itertuples(index=False): village_names[str(x.state_code)].add(norm(x.village_name))
for x in subdistricts: subdistrict_names[str(x.get("stateCode") or "")].add(norm(x.get("name")))
for x in ulbs: ulb_names[str(x.get("stateCode") or "")].add(norm(x.get("name")))
vc=Counter(villages["state_code"].astype(str)); dc=Counter(str(x.get("stateCode") or "") for x in districts)
sc=Counter(str(x.get("stateCode") or "") for x in subdistricts); uc=Counter(str(x.get("stateCode") or "") for x in ulbs)
state_rows=[]
for st in states:
 code=str(st["code"]); state_rows.append({"state_code":code,"state_name":st["name"],"state_type":st.get("type",""),"district_count":dc[code],"subdistrict_count":sc[code],"urban_local_body_count":uc[code],"village_count":vc[code],"state_directory_match":"matched"})
known={norm(x["name"]) for x in states}
for name in EXPECTED:
 if norm(name) not in known: state_rows.append({"state_code":"","state_name":name,"state_type":"","district_count":0,"subdistrict_count":0,"urban_local_body_count":0,"village_count":0,"state_directory_match":"missing_from_state_master"})
writecsv(REPORTS/"india_admin_coverage_by_state.csv",state_rows,["state_code","state_name","state_type","district_count","subdistrict_count","urban_local_body_count","village_count","state_directory_match"])

# Cross-check every station row; exact matches only. Unmatched cities can be valid
# localities not represented by the ULB/subdistrict/village name layers.
datasets=[("cng",DATA/"cng_stations.json","json"),("ev",DATA/"ev_charging_stations.csv","csv"),("petrol",DATA/"petrol_stations.csv","csv"),("diesel",DATA/"diesel_stations.csv","csv")]
summary=Counter(); reviews=[]; fields=["dataset","station_id","station_name","state","district","place","state_match","district_match","place_match","review_reason","source_url"]
for ds,path,kind in datasets:
 if not path.exists(): continue
 if kind=="json": records=readj(path)
 else:
  with path.open(encoding="utf-8-sig",newline="") as f: records=list(csv.DictReader(f))
 for row in records:
  state=row.get("state") or row.get("state_name") or ""; district=row.get("district") or row.get("district_name") or ""
  place=row.get("city") or row.get("town") or row.get("village") or ""
  st=state_by_norm.get(norm(state)); code=str(st["code"]) if st else ""
  dmatch=bool(district and norm(district) in district_by_state.get(code,{}))
  p=norm(place); kinds=[]
  if p and code:
   if p in ulb_names[code]: kinds.append("urban_local_body")
   if p in subdistrict_names[code]: kinds.append("subdistrict")
   if p in village_names[code]: kinds.append("village")
  smatch=bool(st); pmatch=bool(kinds); reasons=[]
  if not smatch: reasons.append("state_not_exactly_matched_to_LGD")
  if not district: reasons.append("district_not_supplied_by_source")
  elif not dmatch: reasons.append("district_not_exactly_matched_to_LGD")
  if not place: reasons.append("city_village_not_supplied_by_source")
  elif not pmatch: reasons.append("place_not_exactly_matched_to_ULB_subdistrict_or_village_name")
  summary[(ds,"records")]+=1; summary[(ds,"state_match")]+=int(smatch)
  summary[(ds,"district_supplied")]+=int(bool(district)); summary[(ds,"district_match")]+=int(dmatch)
  summary[(ds,"place_supplied")]+=int(bool(place)); summary[(ds,"place_match")]+=int(pmatch)
  if reasons:
   reviews.append({"dataset":ds,"station_id":row.get("id") or row.get("source_id") or row.get("station_id") or "","station_name":row.get("name") or row.get("station_name") or "","state":state,"district":district,"place":place,"state_match":"exact_LGD_name" if smatch else "unmatched","district_match":"exact_LGD_name" if dmatch else ("not_supplied" if not district else "unmatched"),"place_match":";".join(kinds) if kinds else ("not_supplied" if not place else "no_exact_name_match"),"review_reason":";".join(reasons),"source_url":row.get("source_url") or row.get("url") or ""})
with gzip.open(REPORTS/"station_location_review_queue.csv.gz","wt",encoding="utf-8",newline="") as f:
 w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(reviews)
summary_rows=[]
for ds,_,_ in datasets:
 n=summary[(ds,"records")]
 if not n: continue
 summary_rows.append({"dataset":ds,"records":n,"state_exact_match":summary[(ds,"state_match")],"district_supplied":summary[(ds,"district_supplied")],"district_exact_match":summary[(ds,"district_match")],"place_supplied":summary[(ds,"place_supplied")],"place_exact_match":summary[(ds,"place_match")],"review_queue_rows":sum(1 for x in reviews if x["dataset"]==ds),"interpretation":"Exact administrative-name comparison only; unmatched city names may be legitimate localities not represented as LGD ULB/subdistrict/village names."})
writecsv(REPORTS/"station_location_crosscheck_summary.csv",summary_rows,["dataset","records","state_exact_match","district_supplied","district_exact_match","place_supplied","place_exact_match","review_queue_rows","interpretation"])
source_meta={"administrative_standard":"Local Government Directory (LGD), Government of India","official_source":"https://lgdirectory.gov.in/","open_data_catalog":"https://data.gov.in/catalog/local-government-directory-lgd","village_source_mirror":"https://github.com/vanga/india-local-government-directory","village_source_metadata":meta,"village_parquet_sha256_verified":digest,"state_district_subdistrict_ulb_snapshot":"2026-09-23","attribution_required":"Local Government Directory (LGD), Government of India","limitations":["LGD administrative names and codes are not fuel-station inventories.","Village export may lag the latest LGD portal.","Urban Local Bodies are separate from revenue villages; informal city/locality names may not exactly equal ULB names.","A station place-name match does not prove that the station exists, is open, or dispenses a fuel.","Do not auto-delete nearby station records or overwrite original source fields based only on name matching."]}
(ADMIN/"source_metadata.json").write_text(json.dumps(source_meta,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
result={"states_in_directory":len(states),"expected_state_ut_names":len(EXPECTED),"districts":len(districts),"subdistricts":len(subdistricts),"urban_local_bodies":len(ulbs),"villages":len(villages),"village_snapshot_generated_at":meta.get("generated_at"),"station_records_crosschecked":sum(summary[(d,"records")] for d,_,_ in datasets),"station_records_in_review_queue":len(reviews),"files":["data/admin/villages.csv.gz","reports/india_admin_coverage_by_state.csv","reports/station_location_crosscheck_summary.csv","reports/station_location_review_queue.csv.gz"]}
(REPORTS/"india_location_crosscheck_summary.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
print(json.dumps(result,indent=2))
