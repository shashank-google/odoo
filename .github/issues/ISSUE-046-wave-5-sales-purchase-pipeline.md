# [ISSUE-046] Certify Sales & Purchase Order Pipeline: sale, purchase, sale_management, purchase_stock

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-046` |
| **Epic** | Epic 10: Wave 5 Certification (Cluster 5: Enterprise Transactional Suite - 25 modules) |
| **Labels** | `wave-5`, `cluster-5`, `sales-purchase`, `qa`, `priority:critical` |
| **Target Codebase Files** | [odoo/addons/sale](file:///Users/agarwalsh/git/odoo/odoo/addons/sale), [odoo/addons/purchase](file:///Users/agarwalsh/git/odoo/odoo/addons/purchase), [odoo/addons/sale_management](file:///Users/agarwalsh/git/odoo/odoo/addons/sale_management), [odoo/addons/purchase_stock](file:///Users/agarwalsh/git/odoo/odoo/addons/purchase_stock) |
| **Dependencies / Blockers** | [ISSUE-045](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-045-wave-5-financial-accounting-suite.md) |

---

## 1. User Story

> **As a Sales & Procurement Team, I need sale and purchase certified on MSSQL so that quotation lifecycles, RFQs, purchase orders, dropshipping, and automated invoice creation function seamlessly.**

---

## 2. Detailed Technical Implementation Steps

1. Test end-to-end sales flow: Quotation -> Sale Order -> Delivery -> Invoice -> Payment.
2. Test purchase flow: RFQ -> PO -> Receipt -> Vendor Bill.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] 100% test pass rate across `sale`, `purchase`, `sale_management`, and `purchase_stock`.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i sale,purchase,sale_management,purchase_stock
```
