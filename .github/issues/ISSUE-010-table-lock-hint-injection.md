# [ISSUE-010] Implement Table Lock Hint Injection (WITH UPDLOCK, ROWLOCK, READPAST)

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-010` |
| **Epic** | Epic 2: SQL AST & Dialect Compiler Engine |
| **Labels** | `backend`, `mssql`, `wave-1`, `query-compiler`, `concurrency`, `priority:critical` |
| **Target Codebase Files** | [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py), [odoo/orm/models.py](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py) |
| **Dependencies / Blockers** | [ISSUE-007](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-007-pluggable-dialect-compiler-spi.md) |

---

## 1. User Story

> **As an Inventory / Transaction System, I need ORM row locking methods (models.lock(), FOR UPDATE [NOWAIT|SKIP LOCKED]) compiled into T-SQL table hints (WITH (UPDLOCK, ROWLOCK [, READPAST|NOWAIT])) attached to FROM and JOIN table references rather than trailing query clauses.**

---

## 2. Detailed Technical Implementation Steps

1. Add `lock_mode` attribute to `Query` AST node.
2. Implement mapping in `MSSQLDialectCompiler`:
3.   - `'UPDATE'` -> `'UPDLOCK, ROWLOCK'`
4.   - `'UPDATE NOWAIT'` -> `'UPDLOCK, ROWLOCK, NOWAIT'`
5.   - `'UPDATE SKIP LOCKED'` -> `'UPDLOCK, ROWLOCK, READPAST'`
6.   - `'NO KEY UPDATE SKIP LOCKED'` -> `'UPDLOCK, ROWLOCK, READPAST'`
7. In `MSSQLDialectCompiler.render_from_table(alias, table, lock_mode)`, append `WITH (<hint>)` directly to table expression.
8. Omit trailing `FOR UPDATE` clause from final rendered SQL string on MSSQL.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Invoking `records.lock()` emits `FROM table WITH (UPDLOCK, ROWLOCK)`.
- [ ] Stock quant reservation with `SKIP LOCKED` translates to `WITH (UPDLOCK, ROWLOCK, READPAST)`.
- [ ] Trailing `FOR UPDATE` syntax is completely eliminated on SQL Server.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_orm --test-tags=test_lock
```
