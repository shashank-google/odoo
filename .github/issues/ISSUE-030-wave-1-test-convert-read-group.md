# [ISSUE-030] Validate Test Suites: test_convert, test_converter, test_read_group

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-030` |
| **Epic** | Epic 6: Wave 1 Certification (Cluster 1: ORM Kernel Tests - 17 modules) |
| **Labels** | `wave-1`, `cluster-1`, `orm-kernel`, `qa`, `priority:critical` |
| **Target Codebase Files** | [odoo/addons/test_convert](file:///Users/agarwalsh/git/odoo/odoo/addons/test_convert), [odoo/addons/test_converter](file:///Users/agarwalsh/git/odoo/odoo/addons/test_converter), [odoo/addons/test_read_group](file:///Users/agarwalsh/git/odoo/odoo/addons/test_read_group) |
| **Dependencies / Blockers** | [ISSUE-001](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-001-base-cursor-and-pool.md), [ISSUE-008](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-008-mssql-pagination-offset-fetch.md), [ISSUE-014](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-014-mssql-data-type-mapping.md) |

---

## 1. User Story

> **As a QA / Test Engineer, I need test_convert, test_converter, and test_read_group executing against SQL Server 2022 on Podman to certify that type conversions, data parsing, and SQL GROUP BY aggregations pass 100% green.**

---

## 2. Detailed Technical Implementation Steps

1. Launch Podman container `odoo-mssql-2022`.
2. Execute unit tests for `test_convert`, `test_converter`, `test_read_group` with `--db_backend=mssql`.
3. Debug and remediate any SQL syntax errors in aggregation or grouping queries.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] 100% test pass rate across `test_convert`, `test_converter`, and `test_read_group`.
- [ ] Zero unhandled SQL Server dialect syntax errors.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_convert,test_converter,test_read_group
```
