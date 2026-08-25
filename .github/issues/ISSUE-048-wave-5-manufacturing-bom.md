# [ISSUE-048] Certify Manufacturing & Bill of Materials: mrp, mrp_account, mrp_subcontracting

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-048` |
| **Epic** | Epic 10: Wave 5 Certification (Cluster 5: Enterprise Transactional Suite - 25 modules) |
| **Labels** | `wave-5`, `cluster-5`, `manufacturing`, `qa`, `priority:critical` |
| **Target Codebase Files** | [odoo/addons/mrp](file:///Users/agarwalsh/git/odoo/odoo/addons/mrp), [odoo/addons/mrp_account](file:///Users/agarwalsh/git/odoo/odoo/addons/mrp_account), [odoo/addons/mrp_subcontracting](file:///Users/agarwalsh/git/odoo/odoo/addons/mrp_subcontracting) |
| **Dependencies / Blockers** | [ISSUE-047](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-047-wave-5-inventory-quant-concurrency.md) |

---

## 1. User Story

> **As a Manufacturing Applications Team, I need mrp, mrp_account, and mrp_subcontracting certified on MSSQL so that multi-level Bills of Materials (BOM), work orders, routing operations, and manufacturing cost absorption execute cleanly.**

---

## 2. Detailed Technical Implementation Steps

1. Execute test suites for production order creation, component consumption, work center tracking, and unbuild orders.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] 100% test pass rate across `mrp`, `mrp_account`, and `mrp_subcontracting`.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i mrp,mrp_account,mrp_subcontracting
```
