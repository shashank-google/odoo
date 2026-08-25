# [ISSUE-042] Certify HR & Expense Verticals: hr, hr_expense, hr_holidays, hr_contract

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-042` |
| **Epic** | Epic 9: Wave 4 Certification (Cluster 4: Leaf Business Apps - 366 modules) |
| **Labels** | `wave-4`, `cluster-4`, `leaf-apps`, `qa`, `priority:high` |
| **Target Codebase Files** | [odoo/addons/hr](file:///Users/agarwalsh/git/odoo/odoo/addons/hr), [odoo/addons/hr_expense](file:///Users/agarwalsh/git/odoo/odoo/addons/hr_expense), [odoo/addons/hr_holidays](file:///Users/agarwalsh/git/odoo/odoo/addons/hr_holidays), [odoo/addons/hr_contract](file:///Users/agarwalsh/git/odoo/odoo/addons/hr_contract) |
| **Dependencies / Blockers** | [ISSUE-041](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-041-wave-4-fleet-survey-event.md) |

---

## 1. User Story

> **As an HR Applications Team, I need hr (employee directory), hr_expense (expense reports), hr_holidays (time off), and hr_contract certified green on MSSQL.**

---

## 2. Detailed Technical Implementation Steps

1. Execute test suites for employee lifecycle, leave allocation, and expense submission workflows.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] 100% test pass rate across `hr`, `hr_expense`, `hr_holidays`, and `hr_contract`.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i hr,hr_expense,hr_holidays,hr_contract
```
