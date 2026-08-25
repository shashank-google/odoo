# [ISSUE-019] Implement System Catalog Reflection SPI in odoo/tools/sql.py

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-019` |
| **Epic** | Epic 4: Schema DDL Generation & Reflection Engine |
| **Labels** | `backend`, `mssql`, `wave-1`, `ddl`, `priority:critical` |
| **Target Codebase Files** | [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py) |
| **Dependencies / Blockers** | [ISSUE-001](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-001-base-cursor-and-pool.md) |

---

## 1. User Story

> **As an ORM Schema Synchronizer, I need catalog introspection functions (table_exists, table_columns, get_foreign_keys, get_indexes, get_constraints) targeting SQL Server system tables (sys.tables, sys.columns, sys.foreign_keys, sys.indexes) so that the ORM can accurately reflect existing table schemas.**

---

## 2. Detailed Technical Implementation Steps

1. Implement `table_exists_mssql(cr, tablename)` querying `sys.tables` in `dbo` schema.
2. Implement `table_columns_mssql(cr, tablename)` querying `sys.columns` joined with `sys.types`.
3. Implement `get_foreign_keys_mssql(cr, tablename1, col1, tablename2, col2, ondelete)` querying `sys.foreign_keys`.
4. Implement `get_indexes_mssql(cr, tablename)` querying `sys.indexes` and `sys.index_columns`.
5. Dispatch introspection methods based on `tools.config.get('db_backend')`.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] `table_exists()` accurately reports table existence.
- [ ] `table_columns()` returns column data types, max lengths, and nullability flags.
- [ ] Foreign keys and index reflection functions match physical schema state.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_inherits
```
