# [ISSUE-025] Implement MSSQL Database Creation with RCSI & Snapshot Isolation

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-025` |
| **Epic** | Epic 5: Database Administration & Service Lifecycle |
| **Labels** | `backend`, `mssql`, `wave-1`, `service-db`, `priority:critical` |
| **Target Codebase Files** | [odoo/service/db.py](file:///Users/agarwalsh/git/odoo/odoo/service/db.py) |
| **Dependencies / Blockers** | [ISSUE-002](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-002-mssql-connection-pool-pyodbc.md) |

---

## 1. User Story

> **As a Database Lifecycle Service, I need exp_create_database() on MSSQL to create the database with Latin1_General_100_CI_AI_SC_UTF8 collation and immediately enable READ_COMMITTED_SNAPSHOT and ALLOW_SNAPSHOT_ISOLATION so that the database is ready for high-concurrency Odoo operations.**

---

## 2. Detailed Technical Implementation Steps

1. In `odoo/service/db.py`: connect to `master` database with autocommit enabled.
2. Execute `CREATE DATABASE [dbname] COLLATE Latin1_General_100_CI_AI_SC_UTF8`.
3. Execute `ALTER DATABASE [dbname] SET READ_COMMITTED_SNAPSHOT ON WITH ROLLBACK IMMEDIATE`.
4. Execute `ALTER DATABASE [dbname] SET ALLOW_SNAPSHOT_ISOLATION ON`.
5. Initialize schema metadata and trigger base module installation.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Database creation succeeds from Odoo Web database manager `/web/database/manager`.
- [ ] Created database has `is_read_committed_snapshot_on = 1` and `snapshot_isolation_state = 1` in `sys.databases`.

---

## 4. Verification & Automated Test Command

```bash
python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; odoo.service.db.exp_create_database('test_create_db', False, 'admin', 'admin'); print('DB Created Successfully')"
```
