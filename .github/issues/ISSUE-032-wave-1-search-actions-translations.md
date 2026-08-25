# [ISSUE-032] Validate Test Suites: test_search_panel, test_action_bindings, test_mimetypes, test_translation_import, test_data_module, test_lint

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-032` |
| **Epic** | Epic 6: Wave 1 Certification (Cluster 1: ORM Kernel Tests - 17 modules) |
| **Labels** | `wave-1`, `cluster-1`, `orm-kernel`, `qa`, `priority:high` |
| **Target Codebase Files** | [odoo/addons/test_search_panel](file:///Users/agarwalsh/git/odoo/odoo/addons/test_search_panel), [odoo/addons/test_action_bindings](file:///Users/agarwalsh/git/odoo/odoo/addons/test_action_bindings), [odoo/addons/test_mimetypes](file:///Users/agarwalsh/git/odoo/odoo/addons/test_mimetypes), [odoo/addons/test_translation_import](file:///Users/agarwalsh/git/odoo/odoo/addons/test_translation_import), [odoo/addons/test_data_module](file:///Users/agarwalsh/git/odoo/odoo/addons/test_data_module), [odoo/addons/test_lint](file:///Users/agarwalsh/git/odoo/odoo/addons/test_lint) |
| **Dependencies / Blockers** | [ISSUE-031](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-031-wave-1-test-access-rights-inherits.md) |

---

## 1. User Story

> **As a QA / Test Engineer, I need the remaining Cluster 1 test suites verified on SQL Server 2022 to certify search panels, action bindings, binary mimetypes, translation loading, and lint checks.**

---

## 2. Detailed Technical Implementation Steps

1. Execute remaining Wave 1 test modules against MSSQL.
2. Confirm PO translation file loading and XML ID binding accuracy.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] 100% test pass rate across all 6 target modules.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_search_panel,test_action_bindings,test_mimetypes,test_translation_import,test_data_module,test_lint
```
