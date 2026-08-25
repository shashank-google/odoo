# [ISSUE-027] Implement MSSQL Database Cloning & Duplication Engine

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-027` |
| **Epic** | Epic 5: Database Administration & Service Lifecycle |
| **Labels** | `backend`, `mssql`, `wave-1`, `service-db`, `priority:high` |
| **Target Codebase Files** | [odoo/service/db.py](file:///Users/agarwalsh/git/odoo/odoo/service/db.py) |
| **Dependencies / Blockers** | [ISSUE-025](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-025-database-creation-rcsi.md) |

---

## 1. User Story

> **As a System Administrator, I need exp_duplicate_database() to clone an existing MSSQL database (via native backup/restore clone or Azure DB copy) along with its filestore so that staging and test instances can be spun up on demand.**

---

## 2. Detailed Technical Implementation Steps

1. In `odoo/service/db.py`: flush and disconnect connections to source database.
2. Execute copy backup of source DB: `BACKUP DATABASE [source] TO DISK = %s WITH COPY_ONLY`.
3. Execute restore to destination database: `RESTORE DATABASE [dest] FROM DISK = %s WITH MOVE ...`.
4. Ensure RCSI and Snapshot Isolation are enabled on cloned database.
5. Copy filestore directory from source to destination.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Database duplication produces an exact duplicate with full relational integrity and active filestore.
- [ ] Cloned database operates independently without locking the source database.

---

## 4. Verification & Automated Test Command

```bash
python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; odoo.service.db.exp_duplicate_database('test_odoo_mssql', 'test_odoo_mssql_clone'); print('Clone Success')"
```
