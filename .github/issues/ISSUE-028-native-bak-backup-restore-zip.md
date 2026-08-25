# [ISSUE-028] Implement Native Backup (.bak) & ZIP Package Dump/Restore Pipeline

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-028` |
| **Epic** | Epic 5: Database Administration & Service Lifecycle |
| **Labels** | `backend`, `mssql`, `wave-1`, `service-db`, `priority:high` |
| **Target Codebase Files** | [odoo/service/db.py](file:///Users/agarwalsh/git/odoo/odoo/service/db.py) |
| **Dependencies / Blockers** | [ISSUE-025](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-025-database-creation-rcsi.md) |

---

## 1. User Story

> **As a DevOps Engineer, I need dump_db() and restore_db() on MSSQL to support native compressed .bak files packaged inside standard Odoo .zip archives containing manifest.json and filestore so that backups are 100% interoperable with Odoo standard backup tools.**

---

## 2. Detailed Technical Implementation Steps

1. Implement `dump_db_mssql(db_name, stream, backup_format='zip', with_filestore=True)`: execute `BACKUP DATABASE [db] TO DISK = %s WITH FORMAT, INIT, COMPRESSION, CHECKSUM` and package `database.bak`, `manifest.json`, and `filestore/` into zip archive.
2. Implement `restore_db_mssql(db_name, dump_file)`: unpack zip archive, extract logical file names via `RESTORE FILELISTONLY`, restore database, configure RCSI, restore filestore.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Backup export downloads valid `.zip` file containing `.bak` dump.
- [ ] Restoring `.zip` package recreates database and filestore flawlessly.

---

## 4. Verification & Automated Test Command

```bash
python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; with open('/tmp/test_backup.zip', 'wb') as f: odoo.service.db.dump_db('test_odoo_mssql', f); print('Backup Complete')"
```
