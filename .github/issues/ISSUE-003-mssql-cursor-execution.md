# [ISSUE-003] Implement MSSQLCursor Execution, Parameter Adaptation and Result Fetching

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-003` |
| **Epic** | Epic 1: Database Driver, Connection Pool & Cursor Layer |
| **Labels** | `backend`, `mssql`, `wave-1`, `driver`, `priority:critical` |
| **Target Codebase Files** | [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) |
| **Dependencies / Blockers** | [ISSUE-002](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-002-mssql-connection-pool-pyodbc.md) |

---

## 1. User Story

> **As an ORM Engine, I need MSSQLCursor to transparently convert PostgreSQL %s and %(name)s parameter placeholders into ODBC ? positional markers and coerce Python data types (bool -> 0/1, dict/list -> JSON string, bytes -> pyodbc.Binary) so that queries execute seamlessly without manual SQL rewrites in business modules.**

---

## 2. Detailed Technical Implementation Steps

1. Implement `_prepare_query_and_params(query, params)` in `MSSQLCursor`: extract `code` and `params` from `SQL` instances, convert `%(key)s` named parameters to `?` markers preserving order, and convert `%s` to `?` preserving escaped `%%`.
2. Implement `_adapt_param_value(val)`: convert `bool` to `1`/`0`, `bytes`/`memoryview` to `pyodbc.Binary()`, and `dict`/`list` to `json.dumps()`.
3. Implement `dictfetchone()` and `dictfetchall()` mapping row tuples to dictionary keys via `cursor.description` while gracefully handling non-query execution results.
4. Implement `mogrify(query, params)` for debugging and query profiling.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Given query `SELECT * FROM res_partner WHERE name = %s AND active = %s` with `('Acme', True)`, `MSSQLCursor` executes `SELECT * FROM res_partner WHERE name = ? AND active = ?` with `['Acme', 1]`.
- [ ] Dictionary parameter dictionaries `%(key)s` convert correctly into positional `?` sequences.
- [ ] Binary data parameters are wrapped in `pyodbc.Binary` preventing byte truncation.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_convert
```
