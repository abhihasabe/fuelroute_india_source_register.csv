# FuelRoute India production-readiness gate

**Result: BLOCKED — 4/10 criteria passed.**

| Criterion | Status | Evidence |
|---|---|---|
| All 36 States/UTs represented in administrative master | **PASS** | 36/36 state/UT rows matched |
| All LGD districts audited for each fuel dataset | **PASS** | 784 LGD districts; 4 datasets; 3136 district-dataset checks |
| Village/subdistrict/district master version consistency | **PARTIAL** | Village snapshot metadata: 35 states, 781 districts, 7073 subdistricts; current LGD masters: 36 states, 784 districts, 7092 subdistricts |
| CNG CGD operators individually reconciled | **FAIL** | 0/59 authorised CGD entities have an archived official station list |
| EV operators and connector inventories reconciled | **FAIL** | 235 operator labels in snapshot; 235 tracked in register; 0 with archived station-level exports; blank connector rows: 15713 |
| Petrol and diesel OMC outlet reconciliation | **FAIL** | 7 OMC/discovery rows tracked; 0 with archived official station-level exports; petrol/diesel snapshots remain third-party source extracts |
| Missing stations verified against primary sources | **FAIL** | 0 CNG records currently evidenced as verified actual CNG dispensers by the automated audit; review queues are not verification |
| Full station names and valid coordinates retained | **PARTIAL** | Missing/invalid coordinate records across four datasets: 2936; blank names in CSV datasets: 175; generic/weak CNG names: 124 |
| Source attribution and licence metadata preserved | **PASS** | Dataset source URLs/licences: present for all three upstream datasets; LGD attribution: present; per-station evidence remains subject to source reconciliation |
| Automated schema/data audit | **PASS** | reports/data_audit.json exists with no validation errors |

## Required action

- **Village/subdistrict/district master version consistency:** Reconcile village-export state, district and subdistrict codes against current LGD masters; document additions, retirements, splits, merges and zero-village administrative units.
- **CNG CGD operators individually reconciled:** Capture each authorised entity's station locator/list with retrieval date, source URL and station-level records; aggregate GA counts are not station proof.
- **EV operators and connector inventories reconciled:** For every operator label, confirm the operator identity, capture an official station/connector feed with retrieval date and licence terms, reconcile station IDs and connector counts, and resolve blank connector records.
- **Petrol and diesel OMC outlet reconciliation:** Capture official IOCL, BPCL, HPCL and all other active retail-network locator exports, document licence terms, and reconcile outlet IDs, names, coordinates and fuel declarations.
- **Missing stations verified against primary sources:** Complete primary-source review and retain evidence per station. Do not add speculative records or interpret zero-match districts as station-free.
- **Full station names and valid coordinates retained:** Resolve missing/out-of-India coordinates and weak or blank station names from source evidence; retain original names and never fill by guesswork.

## Safety

- No station rows are changed, deleted, merged or marked verified by this gate.
- Operator authorisation lists and aggregate totals are not station-level evidence.
- Unmatched districts/localities are review candidates, not proof of missing or absent stations.
