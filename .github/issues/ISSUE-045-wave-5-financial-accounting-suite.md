# [ISSUE-045] Certify Financial & Invoicing Suite: account, account_payment, account_edi

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-045` |
| **Epic** | Epic 10: Wave 5 Certification (Cluster 5: Enterprise Transactional Suite - 25 modules) |
| **Labels** | `wave-5`, `cluster-5`, `accounting`, `qa`, `priority:critical` |
| **Target Codebase Files** | [odoo/addons/account](file:///Users/agarwalsh/git/odoo/odoo/addons/account), [odoo/addons/account_payment](file:///Users/agarwalsh/git/odoo/odoo/addons/account_payment), [odoo/addons/account_edi](file:///Users/agarwalsh/git/odoo/odoo/addons/account_edi) |
| **Dependencies / Blockers** | [ISSUE-044](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-044-wave-4-batch-leaf-addons.md) |

---

## 1. User Story

> **As a Financial Engineering Team, I need account (General Ledger, Invoicing, Journal Entries), account_payment (payment reconciliation), and account_edi (electronic invoicing) certified on MSSQL with 100% balance consistency and exact decimal rounding.**

---

## 2. Detailed Technical Implementation Steps

1. Execute comprehensive accounting test suite: journal posting, tax computations, multi-currency valuation, credit notes, and bank reconciliation.
2. Validate that `account_move_line` queries with balance aggregations compute accurately.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] 100% test pass rate across `account`, `account_payment`, `account_edi`.
- [ ] Balanced debit/credit enforcement verified with zero rounding divergence.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i account,account_payment,account_edi
```
