# [ISSUE-020] Implement DDL Table and Column Lifecycle Engine for MSSQL

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-020` |
| **Epic** | Epic 4: Schema DDL Generation & Reflection Engine |
| **Labels** | `backend`, `mssql`, `wave-1`, `ddl`, `priority:critical` |
| **Target Codebase Files** | [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py) |
| **Dependencies / Blockers** | [ISSUE-019](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-019-system-catalog-reflection-spi.md) |

---

## 1. User Story

> **As a Schema Migration Engine, I need create_model_table(), create_column(), rename_column(), drop_column(), and set_not_null() to generate valid T-SQL DDL statements so that models and module upgrades provision tables correctly.**

---

## 2. Detailed Technical Implementation Steps

1. Implement `create_model_table_mssql(cr, tablename, comment)`: generate `CREATE TABLE [tablename] ([id] INT NOT NULL, CONSTRAINT [tablename_pk] PRIMARY KEY CLUSTERED ([id]))`.
2. Implement `create_column_mssql(cr, tablename, colname, coltype, comment)`: generate `ALTER TABLE [tablename] ADD [colname] <coltype>`.
3. Implement `set_not_null_mssql(cr, tablename, colname)`: inspect column type and execute `ALTER TABLE [tablename] ALTER COLUMN [colname] <coltype> NOT NULL`.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Tables and columns create with valid T-SQL syntax and primary keys.
- [ ] Module upgrade scripts add and alter columns without data loss.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_inherits_depends
```
