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
ALIASES={"jammukashmir":"jammuandkashmir","orissa":"odisha","pondicherry":"puducherry","uttaranchal":"uttarakhand","nctofdelhi":"delhi","thedadraandnagarhavelianddamananddiu":"dadraandnagarhavelianddamananddiu"}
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
village_names_by_district=defaultdict(set); village_names_by_state=defaultdict(set)
subdistrict_names_by_district=defaultdict(set); ulb_names_by_state=defaultdict(set)
for x in villages[["state_code","district_code","village_name"]].dropna().itertuples(index=False):
 state_code=str(x.state_code); district_code=str(x.district_code); name=norm(x.village_name)
 village_names_by_district[(state_code,district_code)].add(name); village_names_by_state[state_code].add(name)
for x in subdistricts:
 state_code=str(x.get("stateCode") or ""); district_code=str(x.get("districtCode") or "")
 subdistrict_names_by_district[(state_code,district_code)].add(norm(x.get("name")))
for x in ulbs: ulb_names_by_state[str(x.get("stateCode") or "")].add(norm(x.get("name")))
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
summary=Counter(); reviews=[]; state_station=Counter(); district_station=Counter(); place_station=Counter(); subdistrict_station=Counter(); fields=["dataset","station_id","station_name","state","district","place","state_match","district_match","place_match","review_reason","source_url"]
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
  district_obj=district_by_state.get(code,{}).get(norm(district)) if district else None
  district_code=str(district_obj.get("code") or "") if district_obj else ""
  if p and code:
   # Prefer strict state + district hierarchy whenever a district is supplied.
   if district_code:
    if p in village_names_by_district[(code,district_code)]: kinds.append("village_in_matched_district")
    if p in subdistrict_names_by_district[(code,district_code)]: kinds.append("subdistrict_in_matched_district")
   # ULB source currently has no districtCode, so only a state-scoped fallback is possible.
   if p in ulb_names_by_state[code]: kinds.append("urban_local_body_state_scope")
   # If district was not supplied, retain a lower-confidence state-only candidate for review.
   if not district:
    if p in village_names_by_state[code]: kinds.append("village_state_only_candidate")
    if any(p in names for (state_code,_),names in subdistrict_names_by_district.items() if state_code==code):
     kinds.append("subdistrict_state_only_candidate")
  smatch=bool(st); pmatch=bool(kinds); reasons=[]
  lat=row.get("latitude") or row.get("lat") or ""; lon=row.get("longitude") or row.get("lon") or row.get("lng") or ""
  state_key=(ds,code if code else "UNMATCHED",st["name"] if st else (state or "NOT_SUPPLIED"))
  state_station[(state_key,"records")]+=1
  state_station[(state_key,"district_matched")]+=int(dmatch)
  state_station[(state_key,"place_matched")]+=int(pmatch)
  state_station[(state_key,"district_missing")]+=int(not bool(district))
  state_station[(state_key,"place_missing")]+=int(not bool(place))
  state_station[(state_key,"coordinates_missing")]+=int(not (lat and lon))
  district_key=(ds,code if code else "UNMATCHED",str(district_obj.get("code") or "") if district_obj else "",district_obj.get("name") if district_obj else (district or "NOT_SUPPLIED"))
  district_station[(district_key,"records")]+=1
  district_station[(district_key,"district_matched")]+=int(dmatch)
  district_station[(district_key,"place_matched")]+=int(pmatch)
  district_station[(district_key,"place_missing")]+=int(not bool(place))
  district_station[(district_key,"coordinates_missing")]+=int(not (lat and lon))
  if place:
   place_key=(ds,code if code else "UNMATCHED",st["name"] if st else state,district_obj.get("name") if district_obj else district,place)
   place_station[(place_key,"records")]+=1
   place_station[(place_key,"place_matched")]+=int(pmatch)
   if district_code:
    for sub in subdistricts:
     if str(sub.get("stateCode") or "")==code and str(sub.get("districtCode") or "")==district_code and norm(sub.get("name"))==p:
      sub_key=(ds,code,district_code,str(sub.get("code") or ""),sub.get("name",""))
      subdistrict_station[(sub_key,"records")]+=1
  if not smatch: reasons.append("state_not_exactly_matched_to_LGD")
  if not district: reasons.append("district_not_supplied_by_source")
  elif not dmatch: reasons.append("district_not_exactly_matched_to_LGD")
  if not place: reasons.append("city_village_not_supplied_by_source")
  elif not pmatch: reasons.append("place_not_matched_within_supplied_district_or_state_scoped_ULB")
  elif district and dmatch and not any(k.endswith("_in_matched_district") for k in kinds) and "urban_local_body_state_scope" in kinds:
   reasons.append("place_only_matched_to_state_scoped_ULB_district_not_encoded_in_ULB_master")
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
 summary_rows.append({"dataset":ds,"records":n,"state_exact_match":summary[(ds,"state_match")],"district_supplied":summary[(ds,"district_supplied")],"district_exact_match":summary[(ds,"district_match")],"place_supplied":summary[(ds,"place_supplied")],"place_exact_match":summary[(ds,"place_match")],"review_queue_rows":sum(1 for x in reviews if x["dataset"]==ds),"interpretation":"Hierarchical exact-name comparison; ULB source has state scope only because districtCode is absent; unmatched names may be legitimate localities."})
writecsv(REPORTS/"station_location_crosscheck_summary.csv",summary_rows,["dataset","records","state_exact_match","district_supplied","district_exact_match","place_supplied","place_exact_match","review_queue_rows","interpretation"])
# Nationwide station coverage reports, with zero-count administrative districts retained.
state_rows_out=[]
for ds,_,_ in datasets:
 for st in states:
  code=str(st["code"]); sk=(ds,code,st["name"])
  state_rows_out.append({"dataset":ds,"state_code":code,"state_name":st["name"],"station_records":state_station[(sk,"records")],"district_matched_records":state_station[(sk,"district_matched")],"place_matched_records":state_station[(sk,"place_matched")],"district_missing_records":state_station[(sk,"district_missing")],"place_missing_records":state_station[(sk,"place_missing")],"coordinates_missing_records":state_station[(sk,"coordinates_missing")]})
writecsv(REPORTS/"station_coverage_by_state.csv",state_rows_out,["dataset","state_code","state_name","station_records","district_matched_records","place_matched_records","district_missing_records","place_missing_records","coordinates_missing_records"])
district_rows_out=[]
for ds,_,_ in datasets:
 for d in districts:
  code=str(d.get("stateCode") or ""); so=next((x for x in states if str(x["code"])==code),{})
  dk=(ds,code,str(d.get("code") or ""),d.get("name",""))
  district_rows_out.append({"dataset":ds,"state_code":code,"state_name":so.get("name",""),"district_code":dk[2],"district_name":dk[3],"station_records":district_station[(dk,"records")],"district_matched_records":district_station[(dk,"district_matched")],"place_matched_records":district_station[(dk,"place_matched")],"place_missing_records":district_station[(dk,"place_missing")],"coordinates_missing_records":district_station[(dk,"coordinates_missing")]})
for key in set(k[0] for k in district_station):
 if key[2] and not any(str(d.get("code") or "")==key[2] and str(d.get("stateCode") or "")==key[1] for d in districts):
  district_rows_out.append({"dataset":key[0],"state_code":key[1],"state_name":key[1],"district_code":key[2],"district_name":key[3],"station_records":district_station[(key,"records")],"district_matched_records":district_station[(key,"district_matched")],"place_matched_records":district_station[(key,"place_matched")],"place_missing_records":district_station[(key,"place_missing")],"coordinates_missing_records":district_station[(key,"coordinates_missing")]})
writecsv(REPORTS/"station_coverage_by_district.csv",district_rows_out,["dataset","state_code","state_name","district_code","district_name","station_records","district_matched_records","place_matched_records","place_missing_records","coordinates_missing_records"])
subdistrict_rows_out=[]
for ds,_,_ in datasets:
 for sub in subdistricts:
  code=str(sub.get("stateCode") or ""); dcode=str(sub.get("districtCode") or "")
  so=next((x for x in states if str(x["code"])==code),{})
  dname=next((x.get("name","") for x in districts if str(x.get("code") or "")==dcode and str(x.get("stateCode") or "")==code),"")
  sk=(ds,code,dcode,str(sub.get("code") or ""),sub.get("name",""))
  subdistrict_rows_out.append({"dataset":ds,"state_code":code,"state_name":so.get("name",""),"district_code":dcode,"district_name":dname,"subdistrict_code":sk[3],"subdistrict_name":sk[4],"station_records":subdistrict_station[(sk,"records")]})
writecsv(REPORTS/"station_coverage_by_subdistrict.csv",subdistrict_rows_out,["dataset","state_code","state_name","district_code","district_name","subdistrict_code","subdistrict_name","station_records"])
place_rows_out=[]
for key in set(k[0] for k in place_station):
 place_rows_out.append({"dataset":key[0],"state_code":key[1],"state_name":key[2],"district_name":key[3],"place_name":key[4],"station_records":place_station[(key,"records")],"place_matched_records":place_station[(key,"place_matched")]})
writecsv(REPORTS/"station_coverage_by_place.csv",place_rows_out,["dataset","state_code","state_name","district_name","place_name","station_records","place_matched_records"])

source_meta={"administrative_standard":"Local Government Directory (LGD), Government of India","official_source":"https://lgdirectory.gov.in/","open_data_catalog":"https://data.gov.in/catalog/local-government-directory-lgd","village_source_mirror":"https://github.com/vanga/india-local-government-directory","village_source_metadata":meta,"village_parquet_sha256_verified":digest,"state_district_subdistrict_ulb_snapshot":"2026-09-23","attribution_required":"Local Government Directory (LGD), Government of India","limitations":["LGD administrative names and codes are not fuel-station inventories.","Village export may lag the latest LGD portal.","Urban Local Bodies are separate from revenue villages; informal city/locality names may not exactly equal ULB names.","A station place-name match does not prove that the station exists, is open, or dispenses a fuel.","Do not auto-delete nearby station records or overwrite original source fields based only on name matching."]}
(ADMIN/"source_metadata.json").write_text(json.dumps(source_meta,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
result={"states_in_directory":len(states),"expected_state_ut_names":len(EXPECTED),"districts":len(districts),"subdistricts":len(subdistricts),"urban_local_bodies":len(ulbs),"villages":len(villages),"village_snapshot_generated_at":meta.get("generated_at"),"station_records_crosschecked":sum(summary[(d,"records")] for d,_,_ in datasets),"station_records_in_review_queue":len(reviews),"files":["data/admin/villages.csv.gz","reports/india_admin_coverage_by_state.csv","reports/station_location_crosscheck_summary.csv","reports/station_location_review_queue.csv.gz","reports/station_coverage_by_state.csv","reports/station_coverage_by_district.csv","reports/station_coverage_by_place.csv","reports/station_coverage_by_subdistrict.csv"]}
(REPORTS/"india_location_crosscheck_summary.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
print(json.dumps(result,indent=2))
