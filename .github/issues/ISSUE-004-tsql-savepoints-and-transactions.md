# [ISSUE-004] Implement T-SQL Transaction and Savepoint Semantics

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-004` |
| **Epic** | Epic 1: Database Driver, Connection Pool & Cursor Layer |
| **Labels** | `backend`, `mssql`, `wave-1`, `driver`, `priority:critical` |
| **Target Codebase Files** | [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) |
| **Dependencies / Blockers** | [ISSUE-003](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-003-mssql-cursor-execution.md) |

---

## 1. User Story

> **As an ORM Transaction Coordinator, I need nested transaction savepoints mapped to T-SQL SAVE TRANSACTION <name> and ROLLBACK TRANSACTION <name> with a no-op handler for RELEASE SAVEPOINT so that nested business transactions and rollback recovery behave identically to PostgreSQL.**

---

## 2. Detailed Technical Implementation Steps

1. Implement `MSSQLSavepoint(Savepoint)` in [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) generating safe identifiers (`sp_<uuid[:28]>`).
2. Execute `SAVE TRANSACTION <name>` upon savepoint initialization.
3. Execute `ROLLBACK TRANSACTION <name>` upon rollback.
4. Treat `RELEASE SAVEPOINT` as a no-op since T-SQL does not require or support explicit savepoint releases.
5. Implement `MSSQLCursor.commit()` and `MSSQLCursor.rollback()` with full precommit/postcommit/prerollback/postrollback lifecycle hook dispatch.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Nested `with cr.savepoint():` blocks isolate exceptions and rollback inner changes without rolling back the outer transaction.
- [ ] Successful exit of savepoint context commits data upon outer `cr.commit()`.
- [ ] No T-SQL syntax errors are thrown for omitted `RELEASE SAVEPOINT`.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_orm --test-tags=test_savepoint
```
