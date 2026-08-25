# [ISSUE-012] Implement DML Returning Compilation (OUTPUT Clause with Trigger Support)

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-012` |
| **Epic** | Epic 2: SQL AST & Dialect Compiler Engine |
| **Labels** | `backend`, `mssql`, `wave-1`, `query-compiler`, `priority:high` |
| **Target Codebase Files** | [odoo/orm/models.py](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py), [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py) |
| **Dependencies / Blockers** | [ISSUE-007](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-007-pluggable-dialect-compiler-spi.md) |

---

## 1. User Story

> **As an ORM CRUD Engine, I need INSERT ... RETURNING id and UPDATE ... RETURNING ... translated to OUTPUT inserted.id (with table variable buffering OUTPUT INTO @temp when DML triggers are present) so that record IDs and computed fields are retrieved efficiently in a single roundtrip.**

---

## 2. Detailed Technical Implementation Steps

1. In `odoo/orm/models.py` `_create()` and `write()`: translate `RETURNING <cols>` to `OUTPUT inserted.<cols>` on MSSQL.
2. Detect if table has active triggers; if triggers exist, wrap in T-SQL block with table variable: `DECLARE @tbl_out TABLE (id INT); INSERT INTO ... OUTPUT inserted.id INTO @tbl_out VALUES (...); SELECT id FROM @tbl_out;`.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] `Model.create({'name': 'Test'})` creates record and returns new ID in one query execution.
- [ ] Bulk insert `Model.create([vals1, vals2])` returns list of all generated IDs.
- [ ] Tables with active triggers execute insert without raising MSSQL Error 334.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_orm --test-tags=test_create
```
