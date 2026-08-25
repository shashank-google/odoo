# [ISSUE-022] Implement Sequence Object Management for Model Primary Keys

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-022` |
| **Epic** | Epic 4: Schema DDL Generation & Reflection Engine |
| **Labels** | `backend`, `mssql`, `wave-1`, `ddl`, `priority:critical` |
| **Target Codebase Files** | [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py), [odoo/modules/db.py](file:///Users/agarwalsh/git/odoo/odoo/modules/db.py) |
| **Dependencies / Blockers** | [ISSUE-020](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-020-ddl-table-column-lifecycle.md) |

---

## 1. User Story

> **As an ORM ID Generator, I need model primary keys linked to SQL Server native SEQUENCE objects (CREATE SEQUENCE <table_name>_id_seq) with default constraint DEFAULT (NEXT VALUE FOR <seq>) so that auto-increment IDs and explicit ID insertions work identically to PostgreSQL sequences.**

---

## 2. Detailed Technical Implementation Steps

1. Implement `create_sequence_mssql(cr, seq_name, start=1, increment=1)`: execute `CREATE SEQUENCE [seq_name] AS INT START WITH %s INCREMENT BY %s`.
2. Bind sequence to table creation: `[id] INT NOT NULL DEFAULT (NEXT VALUE FOR [tablename_id_seq])`.
3. Implement `set_sequence_value_mssql(cr, seq_name, val)` using `ALTER SEQUENCE [seq_name] RESTART WITH <val>`.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Inserting records without explicit ID automatically allocates sequence values.
- [ ] Inserting records with explicit ID succeeds without `IDENTITY_INSERT` errors.
- [ ] `setval()` equivalents restart sequences at appropriate high-water marks.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_data_module
```
