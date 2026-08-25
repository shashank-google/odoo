# [ISSUE-005] Implement Normalized Diagnostics and Exception Mapping Subsystem

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-005` |
| **Epic** | Epic 1: Database Driver, Connection Pool & Cursor Layer |
| **Labels** | `backend`, `mssql`, `wave-1`, `driver`, `priority:high` |
| **Target Codebase Files** | [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py), [odoo/orm/models.py](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py) |
| **Dependencies / Blockers** | [ISSUE-003](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-003-mssql-cursor-execution.md) |

---

## 1. User Story

> **As an Application User / Developer, I need SQL Server native error numbers (2627, 2601, 547, 515, 1205, 1222) normalized into Odoo exception structures (UniqueViolation, ForeignKeyViolation, NotNullViolation, DeadlockDetected, LockNotAvailable) so that business validation messages display clean, localized user feedback.**

---

## 2. Detailed Technical Implementation Steps

1. Define `NormalizedDiagnostics` class holding `table_name`, `constraint_name`, `column_name`, and `message_detail`.
2. Define `OdooDBError` and subclasses (`UniqueViolation`, `ForeignKeyViolation`, `NotNullViolation`, `DeadlockDetected`, `LockNotAvailable`, `CheckViolation`).
3. Implement `translate_mssql_exception(exc, cr)`: parse SQL Server error numbers from ODBC exception strings and populate `NormalizedDiagnostics` using regular expressions (`RE_UNIQUE_CONSTRAINT`, `RE_FK_CONSTRAINT`, `RE_NOT_NULL`).
4. Ensure `odoo/orm/models.py` exception handlers inspect `exc.diag` uniformly across both PostgreSQL and MSSQL.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Unique constraint violations (Error 2627/2601) raise user-friendly `odoo.exceptions.ValidationError` containing field/constraint names.
- [ ] Foreign key violations (Error 547) raise `ForeignKeyViolation`.
- [ ] Deadlocks (Error 1205) trigger automated transaction retry in HTTP dispatcher.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_access_rights
```
