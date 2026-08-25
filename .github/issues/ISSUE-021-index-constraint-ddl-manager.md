# [ISSUE-021] Implement Index and Constraint DDL Manager for MSSQL

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-021` |
| **Epic** | Epic 4: Schema DDL Generation & Reflection Engine |
| **Labels** | `backend`, `mssql`, `wave-1`, `ddl`, `priority:high` |
| **Target Codebase Files** | [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py) |
| **Dependencies / Blockers** | [ISSUE-020](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-020-ddl-table-column-lifecycle.md) |

---

## 1. User Story

> **As a Database Performance Administrator, I need index creation (create_index(), unique constraints, foreign keys, filtered indexes WHERE active = 1) to generate optimized T-SQL index definitions so that queries are fast and referential integrity is preserved.**

---

## 2. Detailed Technical Implementation Steps

1. Implement `create_index_mssql(cr, indexname, tablename, expressions, method, where)`: map partial index `where` clauses (`active = true` -> `WHERE [active] = 1`) into T-SQL Filtered Indexes.
2. Generate `CREATE NONCLUSTERED INDEX [indexname] ON [tablename] (...) WHERE ...`.
3. Implement `add_foreign_key_mssql(cr, tablename1, col1, tablename2, col2, ondelete)`.
4. Implement `add_unique_constraint_mssql(cr, tablename, constraint_name, cols)`.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Filtered indexes on `WHERE active = 1` create successfully and optimize query plans.
- [ ] Foreign keys enforce referential actions (`ON DELETE CASCADE`, `SET NULL`, `RESTRICT`).

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_search_panel
```
