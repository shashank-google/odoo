# [ISSUE-049] Certify Point of Sale & Real-Time Ticket Concurrency: point_of_sale, pos_sale, pos_discount

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-049` |
| **Epic** | Epic 10: Wave 5 Certification (Cluster 5: Enterprise Transactional Suite - 25 modules) |
| **Labels** | `wave-5`, `cluster-5`, `pos`, `concurrency`, `priority:critical` |
| **Target Codebase Files** | [odoo/addons/point_of_sale](file:///Users/agarwalsh/git/odoo/odoo/addons/point_of_sale), [odoo/addons/pos_sale](file:///Users/agarwalsh/git/odoo/odoo/addons/pos_sale), [odoo/addons/pos_discount](file:///Users/agarwalsh/git/odoo/odoo/addons/pos_discount) |
| **Dependencies / Blockers** | [ISSUE-045](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-045-wave-5-financial-accounting-suite.md), [ISSUE-047](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-047-wave-5-inventory-quant-concurrency.md) |

---

## 1. User Story

> **As a Retail & POS Platform Team, I need point_of_sale, pos_sale, and pos_discount certified on MSSQL so that high-frequency POS session cash control, offline order synchronization, customer invoice creation, and payment closing operate reliably.**

---

## 2. Detailed Technical Implementation Steps

1. Execute POS unit tests and integration tests for session openings, order syncing, and payment settlements.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] 100% test pass rate across `point_of_sale`, `pos_sale`, and `pos_discount`.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i point_of_sale,pos_sale,pos_discount
```
