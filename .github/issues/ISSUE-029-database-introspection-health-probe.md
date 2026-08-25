# [ISSUE-029] Implement Database Introspection & Health Check Diagnostics

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-029` |
| **Epic** | Epic 5: Database Administration & Service Lifecycle |
| **Labels** | `backend`, `mssql`, `wave-1`, `service-db`, `priority:medium` |
| **Target Codebase Files** | [odoo/service/db.py](file:///Users/agarwalsh/git/odoo/odoo/service/db.py) |
| **Dependencies / Blockers** | [ISSUE-025](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-025-database-creation-rcsi.md) |

---

## 1. User Story

> **As an Operations Monitoring Agent, I need exp_list() and database health check probes querying sys.databases on MSSQL (excluding system databases master, tempdb, model, msdb) so that database selector views and liveness probes report accurately.**

---

## 2. Detailed Technical Implementation Steps

1. In `odoo/service/db.py` `exp_list()`: query `SELECT name FROM sys.databases WHERE name NOT IN ('master', 'tempdb', 'model', 'msdb') AND state_desc = 'ONLINE'`.
2. Implement health check probe validating active connections, TempDB space availability, and RCSI status.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Database selector UI displays all tenant databases while hiding system databases.
- [ ] Health probe endpoint `/web/health` returns HTTP 200 with database readiness status.

---

## 4. Verification & Automated Test Command

```bash
python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; print('Active DBs:', odoo.service.db.exp_list())"
```
