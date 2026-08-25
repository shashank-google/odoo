# [ISSUE-041] Certify Fleet, Survey & Event Management Verticals

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-041` |
| **Epic** | Epic 9: Wave 4 Certification (Cluster 4: Leaf Business Apps - 366 modules) |
| **Labels** | `wave-4`, `cluster-4`, `leaf-apps`, `qa`, `priority:high` |
| **Target Codebase Files** | [odoo/addons/fleet](file:///Users/agarwalsh/git/odoo/odoo/addons/fleet), [odoo/addons/survey](file:///Users/agarwalsh/git/odoo/odoo/addons/survey), [odoo/addons/event](file:///Users/agarwalsh/git/odoo/odoo/addons/event) |
| **Dependencies / Blockers** | [ISSUE-038](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-038-wave-3-mail-chatter-core.md) |

---

## 1. User Story

> **As a Business Applications Team, I need fleet (vehicle management), survey (feedback/certifications), and event (ticketing/registration) certified green on SQL Server 2022.**

---

## 2. Detailed Technical Implementation Steps

1. Execute unit test suites for `fleet`, `survey`, and `event`.
2. Validate survey question logic and event ticket registration flows.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] 100% test pass rate across `fleet`, `survey`, and `event`.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i fleet,survey,event
```
