# [ISSUE-006] Implement Server Clock cr.now() and Snapshot Isolation Configuration

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-006` |
| **Epic** | Epic 1: Database Driver, Connection Pool & Cursor Layer |
| **Labels** | `backend`, `mssql`, `wave-1`, `driver`, `priority:medium` |
| **Target Codebase Files** | [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) |
| **Dependencies / Blockers** | [ISSUE-003](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-003-mssql-cursor-execution.md) |

---

## 1. User Story

> **As an Audit & ORM Subsystem, I need cr.now() to return high-precision UTC time using SELECT SYSUTCDATETIME() and connections to execute under SNAPSHOT / RCSI isolation so that timestamps and transaction views match PostgreSQL MVCC semantics.**

---

## 2. Detailed Technical Implementation Steps

1. Implement `MSSQLCursor.now()` executing `SELECT SYSUTCDATETIME()` and caching `_now` timestamp for transaction duration.
2. In `MSSQLConnectionPool.borrow()`, configure session transaction isolation level to `READ COMMITTED` (with RCSI enabled on DB) or `SNAPSHOT`.
3. Reset `self._now = None` on `commit()` and `rollback()`.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] `cr.now()` returns timezone-naive UTC datetime matching server UTC clock.
- [ ] Repeated calls to `cr.now()` within the same transaction return identical cached timestamps.
- [ ] Read queries do not acquire shared S locks or block concurrent writers.

---

## 4. Verification & Automated Test Command

```bash
python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; cr=odoo.sql_db.db_connect('test_odoo_mssql').cursor(); t1=cr.now(); t2=cr.now(); assert t1==t2; print('cr.now() verified:', t1)"
```
