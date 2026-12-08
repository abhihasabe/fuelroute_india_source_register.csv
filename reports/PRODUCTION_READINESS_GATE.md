# FuelRoute India production-readiness gate

**Result: BLOCKED — 3/8 criteria passed.**

| Criterion | Status | Evidence |
|---|---|---|
| All 36 States/UTs represented in administrative master | **PASS** | 36/36 state/UT rows matched |
| All LGD districts audited for each fuel dataset | **PASS** | 784 LGD districts; 4 datasets; 3136 district-dataset checks |
| Village/subdistrict/district master version consistency | **PARTIAL** | Village snapshot metadata: 35 states, 781 districts, 7073 subdistricts; current district master: 784 |
| CNG CGD operators individually reconciled | **FAIL** | 0/59 authorised CGD entities have an archived official station list |
| EV operators and connector inventories reconciled | **FAIL** | 235 operator labels in current EV snapshot; operator source register missing; blank connector rows: 15713 |
| Petrol and diesel OMC outlet reconciliation | **FAIL** | OMC primary-source register missing; petrol/diesel snapshots are third-party source extracts |
| Missing stations verified against primary sources | **FAIL** | 0 CNG records currently evidenced as verified actual CNG dispensers by the automated audit; review queues are not verification |
| Automated schema/data audit | **PASS** | reports/data_audit.json exists with no validation errors |

## Required action

- **Village/subdistrict/district master version consistency:** Reconcile village-export codes against the current LGD state/district/subdistrict masters; document retired, split and zero-village administrative units.
- **CNG CGD operators individually reconciled:** Capture each authorised entity's station locator/list with retrieval date, source URL and station-level records; aggregate GA counts are not station proof.
- **EV operators and connector inventories reconciled:** Create and populate an operator-by-operator primary-source register, archive station/connector feeds and reconcile each site and connector. A list of operator labels is not source reconciliation.
- **Petrol and diesel OMC outlet reconciliation:** Capture official IOCL, BPCL, HPCL and other active retail-network locator exports and reconcile outlet IDs, names, coordinates and fuel declarations.
- **Missing stations verified against primary sources:** Complete primary-source review and retain evidence per station. Do not add speculative records or interpret zero-match districts as station-free.

## Safety

- No station rows are changed, deleted, merged or marked verified by this gate.
- Operator authorisation lists and aggregate totals are not station-level evidence.
- Unmatched districts/localities are review candidates, not proof of missing or absent stations.
