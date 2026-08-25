# [ISSUE-001] Implement BaseCursor and BaseConnectionPool in odoo/sql_db.py

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-001` |
| **Epic** | Epic 1: Database Driver, Connection Pool & Cursor Layer |
| **Labels** | `backend`, `mssql`, `wave-1`, `driver`, `priority:critical` |
| **Target Codebase Files** | [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) |
| **Dependencies / Blockers** | None |

---

## 1. User Story

> **As an Odoo Framework Developer, I need odoo.sql_db refactored into abstract base classes (BaseCursor, BaseConnectionPool) and concrete engine implementations (PostgreSQLCursor, MSSQLCursor) so that Odoo can dynamically dispatch database operations to Microsoft SQL Server without breaking existing PostgreSQL workflows.**

---

## 2. Detailed Technical Implementation Steps

1. Extract abstract base class `BaseCursor` in [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) defining abstract methods: `execute()`, `commit()`, `rollback()`, `savepoint()`, `dictfetchone()`, `dictfetchall()`, `mogrify()`, `now()`, along with transaction lifecycle callback hooks (`precommit`, `postcommit`, `prerollback`, `postrollback`).
2. Refactor existing cursor implementation into `PostgreSQLCursor(BaseCursor)`, encapsulating all `psycopg2`-specific behaviors.
3. Extract abstract base class `BaseConnectionPool` in [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) defining `borrow()`, `give_back()`, `close_all()`, and backend registration decorator `register_backend()`.
4. Implement `db_connect(to, readonly=False, backend=None)` resolving backend dynamically via `tools.config.get('db_backend', 'postgresql')`.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Given `config['db_backend'] = 'postgresql'`, when `db_connect()` is called, then a `PostgreSQLCursor` instance is returned with zero regression in existing behavior.
- [ ] Given `config['db_backend'] = 'mssql'`, when `db_connect()` is called, then a `MSSQLCursor` instance is returned.
- [ ] All existing PostgreSQL test cases in `test_sql.py` continue to pass without error.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init -i test_orm --test-tags=test_sql
```
