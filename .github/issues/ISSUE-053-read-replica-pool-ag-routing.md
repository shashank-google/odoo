# [ISSUE-053] Read Replica Connection Pool & AG Routing

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-053` |
| **Epic** | Epic 11: Enterprise Security, Podman CI Pipeline & High Availability |
| **Labels** | `high-availability`, `read-replica`, `scaling`, `priority:high` |
| **Target Codebase Files** | [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py), [odoo/tools/config.py](file:///Users/agarwalsh/git/odoo/odoo/tools/config.py) |
| **Dependencies / Blockers** | [ISSUE-002](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-002-mssql-connection-pool-pyodbc.md) |

---

## 1. User Story

> **As an Enterprise Scaling Architect, I need read-only queries (cr.readonly == True) routed to secondary Always On Availability Group replicas via ApplicationIntent=ReadOnly connection pools so that enterprise reporting workloads do not impact OLTP write throughput.**

---

## 2. Detailed Technical Implementation Steps

1. In `odoo/sql_db.py`, create `_Pool_readonly` instance configured with `ApplicationIntent=ReadOnly` and `MultiSubnetFailover=Yes`.
2. In `odoo/http.py` and ORM query dispatcher, borrow read-only cursor for pure read requests.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Read-only cursors connect successfully to secondary replica listener endpoints.
- [ ] Write attempts on read-only cursors raise descriptive `ReadOnlyError`.

---

## 4. Verification & Automated Test Command

```bash
python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; cr=odoo.sql_db.db_connect('test_odoo_mssql', readonly=True).cursor(); print('Read-only Cursor Connected')"
```
