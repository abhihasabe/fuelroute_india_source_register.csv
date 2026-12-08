#!/usr/bin/env python3
"""Production-readiness release gate for FuelRoute India.

This gate deliberately distinguishes a successful data-quality audit from proof
that every operating station has been independently reconciled. It never edits
station inventory rows. Run without --strict to write reports; --strict exits 1
while any acceptance criterion remains open.
"""
import argparse, csv, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA, REPORTS = ROOT / "data", ROOT / "reports"

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def gate(name, status, evidence, blocker):
    return {"criterion": name, "status": status, "evidence": evidence, "blocker": blocker}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="exit non-zero when any acceptance gate is not passed")
    args = ap.parse_args()
    results = []

    admin_path = REPORTS / "india_admin_coverage_by_state.csv"
    district_path = REPORTS / "station_district_audit_v2.json"
    data_audit_path = REPORTS / "data_audit.json"
    cgd_path = REPORTS / "cgd_operator_reconciliation_worklist.csv"
    metadata_path = DATA / "admin" / "source_metadata.json"

    admin = read_csv(admin_path) if admin_path.exists() else []
    admin_matched = sum(1 for r in admin if r.get("state_directory_match") == "matched")
    admin_total = len(admin)
    results.append(gate("All 36 States/UTs represented in administrative master",
        "PASS" if admin_total == 36 and admin_matched == 36 else "FAIL",
        f"{admin_matched}/{admin_total} state/UT rows matched",
        "Refresh and validate the canonical 28-state/8-UT LGD state master."))

    district = read_json(district_path) if district_path.exists() else {}
    district_count = district.get("districts_in_LGD_master", 0)
    ds = district.get("datasets", [])
    district_rows = sum(x.get("LGD_districts_with_one_or_more_matched_records", 0) +
                        x.get("LGD_districts_with_zero_exact_matches", 0) for x in ds)
    results.append(gate("All LGD districts audited for each fuel dataset",
        "PASS" if district_count > 0 and len(ds) == 4 and district_rows == district_count * 4 else "FAIL",
        f"{district_count} LGD districts; {len(ds)} datasets; {district_rows} district-dataset checks",
        "Run the independent district rebuild for CNG, EV, petrol and diesel."))

    metadata = read_json(metadata_path) if metadata_path.exists() else {}
    vm = metadata.get("village_source_metadata", {})
    village_state_count = vm.get("state_count")
    village_district_count = vm.get("district_count")
    village_subdistrict_count = vm.get("subdistrict_count")
    # Compare every published hierarchy count, not just states and districts.
    # The builder's canonical LGD subdistrict master is the current baseline.
    subdistrict_master_path = DATA / "admin" / "subdistricts.json"
    subdistrict_master = read_json(subdistrict_master_path) if subdistrict_master_path.exists() else []
    current_subdistrict_count = len(subdistrict_master)
    hierarchy_counts_match = (
        village_state_count == admin_matched == 36
        and village_district_count == district_count
        and village_subdistrict_count == current_subdistrict_count
    )
    results.append(gate("Village/subdistrict/district master version consistency",
        "PASS" if hierarchy_counts_match else "PARTIAL",
        f"Village snapshot metadata: {village_state_count} states, {village_district_count} districts, {village_subdistrict_count} subdistricts; current LGD masters: {admin_matched} states, {district_count} districts, {current_subdistrict_count} subdistricts",
        "Reconcile village-export state, district and subdistrict codes against current LGD masters; document additions, retirements, splits, merges and zero-village administrative units."))

    cgd = read_csv(cgd_path) if cgd_path.exists() else []
    captured = sum(1 for r in cgd if str(r.get("official_station_list_captured", "")).lower() == "yes")
    results.append(gate("CNG CGD operators individually reconciled",
        "PASS" if cgd and captured == len(cgd) else "FAIL",
        f"{captured}/{len(cgd)} authorised CGD entities have an archived official station list",
        "Capture each authorised entity's station locator/list with retrieval date, source URL and station-level records; aggregate GA counts are not station proof."))

    ev_register = DATA / "ev_operator_source_register.csv"
    ev_audit = read_json(data_audit_path).get("datasets", {}).get("ev_charging_stations.csv", {}) if data_audit_path.exists() else {}
    ev_operators = ev_audit.get("operators", {})
    ev_rows = read_csv(ev_register) if ev_register.exists() else []
    ev_labels = {r.get("operator_label", "") for r in ev_rows}
    ev_captured = sum(1 for r in ev_rows if r.get("capture_status") == "captured" and r.get("station_level_export_url"))
    ev_register_complete = set(ev_operators).issubset(ev_labels) and ev_captured == len(ev_operators) and len(ev_rows) >= len(ev_operators)
    results.append(gate("EV operators and connector inventories reconciled",
        "PASS" if ev_register_complete and ev_audit.get("blank_connectors", 1) == 0 else "FAIL",
        f"{len(ev_operators)} operator labels in snapshot; {len(ev_rows)} tracked in register; {ev_captured} with archived station-level exports; blank connector rows: {ev_audit.get('blank_connectors', 'not audited')}",
        "For every operator label, confirm the operator identity, capture an official station/connector feed with retrieval date and licence terms, reconcile station IDs and connector counts, and resolve blank connector records."))

    omc_register = DATA / "oil_marketing_company_source_register.csv"
    omc_rows = read_csv(omc_register) if omc_register.exists() else []
    omc_captured = sum(1 for r in omc_rows if r.get("station_list_captured", "").lower() == "yes" and r.get("station_level_export_url"))
    omc_complete = bool(omc_rows) and omc_captured == len(omc_rows)
    results.append(gate("Petrol and diesel OMC outlet reconciliation",
        "PASS" if omc_complete else "FAIL",
        f"{len(omc_rows)} OMC/discovery rows tracked; {omc_captured} with archived official station-level exports; petrol/diesel snapshots remain third-party source extracts",
        "Capture official IOCL, BPCL, HPCL and all other active retail-network locator exports, document licence terms, and reconcile outlet IDs, names, coordinates and fuel declarations."))

    verified = 0
    cng_verification = read_json(data_audit_path).get("cng_verification", {}) if data_audit_path.exists() else {}
    verified = cng_verification.get("verified_as_actual_cng_dispensers", 0)
    results.append(gate("Missing stations verified against primary sources",
        "PASS" if verified > 0 else "FAIL",
        f"{verified} CNG records currently evidenced as verified actual CNG dispensers by the automated audit; review queues are not verification",
        "Complete primary-source review and retain evidence per station. Do not add speculative records or interpret zero-match districts as station-free."))

    audit_data = read_json(data_audit_path) if data_audit_path.exists() else {}
    datasets = audit_data.get("datasets", {})
    coordinate_gaps = sum(v.get("invalid_or_missing_coordinates", v.get("invalid_or_missing_india_coordinates", 0))
                          for k, v in datasets.items() if k in ("petrol_stations.csv", "diesel_stations.csv", "ev_charging_stations.csv", "cng_stations.json"))
    blank_names = sum(v.get("blank_station_names", 0) for v in datasets.values())
    generic_cng_names = len(datasets.get("cng_stations.json", {}).get("generic_or_blank_names_row_numbers", []))
    name_coordinate_complete = coordinate_gaps == 0 and blank_names == 0 and generic_cng_names == 0
    results.append(gate("Full station names and valid coordinates retained",
        "PASS" if name_coordinate_complete else "PARTIAL",
        f"Missing/invalid coordinate records across four datasets: {coordinate_gaps}; blank names in CSV datasets: {blank_names}; generic/weak CNG names: {generic_cng_names}",
        "Resolve missing/out-of-India coordinates and weak or blank station names from source evidence; retain original names and never fill by guesswork."))

    manifest_path = DATA / "manifest.json"
    manifest = read_json(manifest_path) if manifest_path.exists() else {}
    source_meta = manifest.get("sources", {})
    source_keys = {"petrol_diesel": ("url", "license"), "cng": ("url", "license"), "ev_charging": ("url", "license")}
    manifest_complete = all(all(source_meta.get(k, {}).get(field) for field in fields)
                            for k, fields in source_keys.items())
    admin_attribution = metadata.get("attribution_required") or metadata.get("administrative_standard")
    results.append(gate("Source attribution and licence metadata preserved",
        "PASS" if manifest_complete and admin_attribution else "FAIL",
        f"Dataset source URLs/licences: {'present for all three upstream datasets' if manifest_complete else 'incomplete'}; LGD attribution: {'present' if admin_attribution else 'missing'}; per-station evidence remains subject to source reconciliation",
        "Preserve upstream source URL, licence, attribution and any share-alike obligations in redistributed datasets and generated derivatives."))

    audit_ok = data_audit_path.exists() and not audit_data.get("errors", [])
    results.append(gate("Automated schema/data audit",
        "PASS" if audit_ok else "FAIL",
        "reports/data_audit.json " + ("exists with no validation errors" if audit_ok else "missing or contains validation errors"),
        "Run scripts/audit_station_data.py and resolve schema, coordinate and source-manifest errors."))

    passed = sum(x["status"] == "PASS" for x in results)
    open_count = len(results) - passed
    report = {
        "purpose": "Release gate; a successful script run does not certify station completeness.",
        "criteria_passed": passed,
        "criteria_total": len(results),
        "production_ready": open_count == 0,
        "gates": results,
        "safety": [
            "No station rows are changed, deleted, merged or marked verified by this gate.",
            "Operator authorisation lists and aggregate totals are not station-level evidence.",
            "Unmatched districts/localities are review candidates, not proof of missing or absent stations."
        ]
    }
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "production_readiness_gate.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = ["# FuelRoute India production-readiness gate", "",
             f"**Result: {'PASS' if report['production_ready'] else 'BLOCKED'} — {passed}/{len(results)} criteria passed.**", "",
             "| Criterion | Status | Evidence |", "|---|---|---|"]
    for x in results:
        lines.append(f"| {x['criterion']} | **{x['status']}** | {x['evidence']} |")
    lines += ["", "## Required action", ""]
    for x in results:
        if x["status"] != "PASS":
            lines.append(f"- **{x['criterion']}:** {x['blocker']}")
    lines += ["", "## Safety", ""] + [f"- {x}" for x in report["safety"]]
    (REPORTS / "PRODUCTION_READINESS_GATE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 1 if args.strict and not report["production_ready"] else 0

if __name__ == "__main__":
    raise SystemExit(main())
