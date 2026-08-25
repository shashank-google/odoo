# [ISSUE-043] Certify Project & Task Management Verticals: project, project_todo

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-043` |
| **Epic** | Epic 9: Wave 4 Certification (Cluster 4: Leaf Business Apps - 366 modules) |
| **Labels** | `wave-4`, `cluster-4`, `leaf-apps`, `qa`, `priority:high` |
| **Target Codebase Files** | [odoo/addons/project](file:///Users/agarwalsh/git/odoo/odoo/addons/project), [odoo/addons/project_todo](file:///Users/agarwalsh/git/odoo/odoo/addons/project_todo) |
| **Dependencies / Blockers** | [ISSUE-042](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-042-wave-4-hr-expense-verticals.md) |

---

## 1. User Story

> **As a Project Management Team, I need project and project_todo certified on MSSQL so that kanban stages, task dependencies, burndown charts, and timesheets operate seamlessly.**

---

## 2. Detailed Technical Implementation Steps

1. Execute test suites for `project` task creation, stage transitions, and subtask trees.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] 100% test pass rate across `project` and `project_todo`.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i project,project_todo
```
