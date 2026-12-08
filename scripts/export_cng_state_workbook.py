#!/usr/bin/env python3
"""Export the current national CNG register into one workbook with one tab per Indian State/UT."""
import json
from pathlib import Path
from collections import Counter
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "cng_stations.json"
OUTPUT = ROOT / "exports" / "FuelRoute_India_CNG_Pumps_By_State_UT.xlsx"
STATES = [
"Andhra Pradesh","Arunachal Pradesh","Assam","Bihar","Chhattisgarh","Goa","Gujarat","Haryana",
"Himachal Pradesh","Jharkhand","Karnataka","Kerala","Madhya Pradesh","Maharashtra","Manipur",
"Meghalaya","Mizoram","Nagaland","Odisha","Punjab","Rajasthan","Sikkim","Tamil Nadu","Telangana",
"Tripura","Uttar Pradesh","Uttarakhand","West Bengal","Andaman and Nicobar Islands","Chandigarh",
"Dadra and Nagar Haveli and Daman and Diu","Delhi","Jammu and Kashmir","Ladakh","Lakshadweep","Puducherry"
]
FIELDS = ["id","name","address","city","state","district","village","locality","pincode","operator",
"latitude","longitude","PumpType","source","source_url","source_station_id","captured_at",
"cng_product_declared","verification_status","availability_status","additional_sources"]
records = json.loads(SOURCE.read_text(encoding="utf-8"))
wb = Workbook()
ws = wb.active
ws.title = "National Summary"
ws.append(["FuelRoute India — CNG Pumps by State/UT"])
ws.append(["Source file", "data/cng_stations.json"])
ws.append(["Exported records", len(records)])
ws.append(["Important", "Repository snapshot only; not a complete or PNGRB-verified census. Unknown availability is not evidence of operational status."])
ws.append(["State/UT", "Records in register", "Verified operational", "Unverified / other", "Missing district", "Missing coordinates"])
for cell in ws[5]:
    cell.font = Font(bold=True, color="FFFFFF")
    cell.fill = PatternFill("solid", fgColor="1F4E78")
counts = Counter((r.get("state") or "").strip() for r in records)
for state in STATES:
    subset = [r for r in records if (r.get("state") or "").strip().casefold() == state.casefold()]
    verified = sum(1 for r in subset if r.get("verification_status") == "verified" and r.get("availability_status") == "available")
    missing_district = sum(1 for r in subset if not r.get("district"))
    missing_coords = sum(1 for r in subset if r.get("latitude") is None or r.get("longitude") is None)
    ws.append([state, len(subset), verified, len(subset)-verified, missing_district, missing_coords])
    sh = wb.create_sheet(state[:31])
    sh.append(FIELDS)
    for r in subset:
        sh.append([json.dumps(r.get(k), ensure_ascii=False) if isinstance(r.get(k), (list,dict)) else r.get(k) for k in FIELDS])
    for c in sh[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
        c.alignment = Alignment(wrap_text=True, vertical="center")
    sh.freeze_panes = "A2"
    sh.auto_filter.ref = sh.dimensions
    sh.row_dimensions[1].height = 32
    widths = [22,30,55,22,24,24,24,28,14,24,14,14,14,26,55,24,25,20,30,22,40]
    for i,w in enumerate(widths,1): sh.column_dimensions[get_column_letter(i)].width = w
    if subset:
        ref = f"A1:{get_column_letter(len(FIELDS))}{len(subset)+1}"
        tab = Table(displayName="T"+str(len(wb.sheetnames)), ref=ref)
        tab.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True, showColumnStripes=False)
        sh.add_table(tab)
# Records without a recognized State/UT are retained separately rather than silently dropped.
unassigned = [r for r in records if not (r.get("state") or "").strip() or (r.get("state") or "").strip().casefold() not in {s.casefold() for s in STATES}]
if unassigned:
    sh = wb.create_sheet("State Not Identified")
    sh.append(FIELDS)
    for r in unassigned:
        sh.append([json.dumps(r.get(k), ensure_ascii=False) if isinstance(r.get(k), (list,dict)) else r.get(k) for k in FIELDS])
    sh.freeze_panes = "A2"; sh.auto_filter.ref = sh.dimensions
    for c in sh[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1F4E78")
    for i,w in enumerate([22,30,55,22,24,24,24,28,14,24,14,14,14,26,55,24,25,20,30,22,40],1):
        sh.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = "A6"
for col,w in {"A":42,"B":22,"C":22,"D":22,"E":20,"F":22}.items(): ws.column_dimensions[col].width=w
for row in ws.iter_rows(min_row=6):
    for cell in row: cell.alignment = Alignment(vertical="top")
ws["A4"].alignment = Alignment(wrap_text=True, vertical="top")
ws.row_dimensions[4].height = 42
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
wb.save(OUTPUT)
print(f"Created {OUTPUT} with {len(records)} source records and {len(STATES)} State/UT tabs.")
