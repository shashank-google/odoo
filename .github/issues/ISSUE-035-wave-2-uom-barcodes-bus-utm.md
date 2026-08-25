# [ISSUE-035] Certify Technical Utilities: uom, barcodes, bus, utm, resource

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-035` |
| **Epic** | Epic 7: Wave 2 Certification (Cluster 2: Foundation & Utilities - 25 modules) |
| **Labels** | `wave-2`, `cluster-2`, `utilities`, `qa`, `priority:high` |
| **Target Codebase Files** | [odoo/addons/uom](file:///Users/agarwalsh/git/odoo/odoo/addons/uom), [odoo/addons/barcodes](file:///Users/agarwalsh/git/odoo/odoo/addons/barcodes), [odoo/addons/bus](file:///Users/agarwalsh/git/odoo/odoo/addons/bus), [odoo/addons/utm](file:///Users/agarwalsh/git/odoo/odoo/addons/utm), [odoo/addons/resource](file:///Users/agarwalsh/git/odoo/odoo/addons/resource) |
| **Dependencies / Blockers** | [ISSUE-034](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-034-wave-2-base-web-http-rpc.md) |

---

## 1. User Story

> **As a Technical Utilities Team, I need uom, barcodes, bus, utm, and resource certified on MSSQL so that unit of measure math, barcode scanning rules, longpolling notifications, and calendar resource schedules operate reliably.**

---

## 2. Detailed Technical Implementation Steps

1. Run unit test suites for `uom`, `barcodes`, `bus`, `utm`, `resource`.
2. Verify that `bus.bus` longpolling table queries execute without locking contention under RCSI.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] 100% test pass rate across all 5 technical utility modules.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i uom,barcodes,bus,utm,resource
```
