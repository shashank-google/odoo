# [ISSUE-026] Implement Active Connection Termination & Database Drop

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-026` |
| **Epic** | Epic 5: Database Administration & Service Lifecycle |
| **Labels** | `backend`, `mssql`, `wave-1`, `service-db`, `priority:critical` |
| **Target Codebase Files** | [odoo/service/db.py](file:///Users/agarwalsh/git/odoo/odoo/service/db.py) |
| **Dependencies / Blockers** | [ISSUE-025](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-025-database-creation-rcsi.md) |

---

## 1. User Story

> **As a Database Lifecycle Service, I need exp_drop() on MSSQL to terminate active client connections via ALTER DATABASE [<db>] SET SINGLE_USER WITH ROLLBACK IMMEDIATE before executing DROP DATABASE [<db>] so that database deletion never hangs on active worker pools.**

---

## 2. Detailed Technical Implementation Steps

1. In `odoo/service/db.py`: close connection pools via `sql_db.close_db(db_name)` and clear registry `Registry.delete(db_name)`.
2. Connect to `master` database: execute `ALTER DATABASE [dbname] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [dbname];`.
3. Delete associated filestore folder from disk.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Dropping database completes instantaneously without hanging even when idle connections were held.
- [ ] Database is cleanly removed from `sys.databases` and filestore is purged.

---

## 4. Verification & Automated Test Command

```bash
python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; odoo.service.db.exp_drop('test_create_db'); print('DB Dropped Successfully')"
```
