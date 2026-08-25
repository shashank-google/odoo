# [ISSUE-008] Implement MSSQL Pagination Compiler (OFFSET...FETCH NEXT)

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-008` |
| **Epic** | Epic 2: SQL AST & Dialect Compiler Engine |
| **Labels** | `backend`, `mssql`, `wave-1`, `query-compiler`, `priority:critical` |
| **Target Codebase Files** | [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py) |
| **Dependencies / Blockers** | [ISSUE-007](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-007-pluggable-dialect-compiler-spi.md) |

---

## 1. User Story

> **As an ORM Search Engine, I need limit and offset compiled into T-SQL OFFSET %s ROWS FETCH NEXT %s ROWS ONLY with a guaranteed deterministic ORDER BY fallback so that paginated searches execute without ANSI SQL syntax errors.**

---

## 2. Detailed Technical Implementation Steps

1. In `MSSQLDialectCompiler.render_pagination(order, limit, offset, main_table)`:
2. Check if limit or offset is requested; if not, return standard `ORDER BY` or empty `SQL()`.
3. Ensure deterministic order fallback: `effective_order = order or SQL.identifier(main_table, 'id')`.
4. When `limit` is present, render `ORDER BY %s OFFSET %s ROWS FETCH NEXT %s ROWS ONLY`.
5. When only `offset` is present, render `ORDER BY %s OFFSET %s ROWS`.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] `search(..., limit=10, offset=20)` generates valid T-SQL `ORDER BY [id] ASC OFFSET 20 ROWS FETCH NEXT 10 ROWS ONLY`.
- [ ] `search(..., limit=5)` without explicit order automatically injects `ORDER BY [main_table].[id] ASC`.
- [ ] Subqueries and count operations correctly bypass offset clauses.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_read_group
```
