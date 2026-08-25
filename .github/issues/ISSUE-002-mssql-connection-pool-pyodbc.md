# [ISSUE-002] Implement MSSQLConnectionPool with pyodbc & DSN Configuration

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-002` |
| **Epic** | Epic 1: Database Driver, Connection Pool & Cursor Layer |
| **Labels** | `backend`, `mssql`, `wave-1`, `driver`, `priority:critical` |
| **Target Codebase Files** | [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py), [odoo/tools/config.py](file:///Users/agarwalsh/git/odoo/odoo/tools/config.py) |
| **Dependencies / Blockers** | [ISSUE-001](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-001-base-cursor-and-pool.md) |

---

## 1. User Story

> **As a Database Administrator / System, I need an MSSQLConnectionPool managing pyodbc connections with ODBC Driver 18 connection string generation and pooling parameters so that the application maintains robust, secure connections to SQL Server.**

---

## 2. Detailed Technical Implementation Steps

1. Add configuration options in [odoo/tools/config.py](file:///Users/agarwalsh/git/odoo/odoo/tools/config.py): `db_backend`, `mssql_driver` (default: 'ODBC Driver 18 for SQL Server'), `mssql_auth_mode` ('sql', 'integrated', 'azure_msi', 'azure_service_principal'), `mssql_multisubnet_failover`, `db_ssl_verify`.
2. Implement `build_mssql_connection_string(dsn)` in [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) assembling ODBC connection string with `MARS_Connection=Yes`, `Encrypt=yes`, and authentication tokens.
3. Implement `MSSQLConnectionPool(BaseConnectionPool)` with thread-safe connection queue, DSN caching, and connection validation probe (`SELECT 1`).
4. Register backend via `@register_backend('mssql')`.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Connection pool initializes successfully against Podman container `odoo-mssql-2022:1433`.
- [ ] Connection string enables MARS (Multiple Active Result Sets) allowing concurrent cursor operations over a single connection.
- [ ] Invalid host/credentials raise clear `OperationalError`.

---

## 4. Verification & Automated Test Command

```bash
python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; odoo.tools.config['db_host']='localhost'; odoo.tools.config['db_port']=1433; odoo.tools.config['db_user']='sa'; odoo.tools.config['db_password']='StrongPassword!123'; cnx = odoo.sql_db.db_connect('master'); cr = cnx.cursor(); cr.execute('SELECT @@VERSION'); print(cr.fetchone()); cr.close()"
```
