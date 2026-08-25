# [ISSUE-031] Validate Test Suites: test_access_rights, test_inherits, test_inherits_depends

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-031` |
| **Epic** | Epic 6: Wave 1 Certification (Cluster 1: ORM Kernel Tests - 17 modules) |
| **Labels** | `wave-1`, `cluster-1`, `orm-kernel`, `qa`, `priority:critical` |
| **Target Codebase Files** | [odoo/addons/test_access_rights](file:///Users/agarwalsh/git/odoo/odoo/addons/test_access_rights), [odoo/addons/test_inherits](file:///Users/agarwalsh/git/odoo/odoo/addons/test_inherits), [odoo/addons/test_inherits_depends](file:///Users/agarwalsh/git/odoo/odoo/addons/test_inherits_depends) |
| **Dependencies / Blockers** | [ISSUE-030](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-030-wave-1-test-convert-read-group.md) |

---

## 1. User Story

> **As a QA / Test Engineer, I need test_access_rights, test_inherits, and test_inherits_depends executing on MSSQL to certify that security ACL rules, multi-table _inherits joins, and dependency recalculations pass 100% green.**

---

## 2. Detailed Technical Implementation Steps

1. Execute unit test suites with `--db_backend=mssql`.
2. Verify that `_inherits` model table joins (`JOIN parent ON child.parent_id = parent.id`) resolve accurately.
3. Validate ir.rule and ir.model.access security evaluations.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] 100% test pass rate across `test_access_rights`, `test_inherits`, and `test_inherits_depends`.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_access_rights,test_inherits,test_inherits_depends
```
