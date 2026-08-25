# [ISSUE-007] Architect Pluggable DialectCompiler SPI in odoo/tools/query.py

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-007` |
| **Epic** | Epic 2: SQL AST & Dialect Compiler Engine |
| **Labels** | `backend`, `mssql`, `wave-1`, `query-compiler`, `priority:critical` |
| **Target Codebase Files** | [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py), [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py) |
| **Dependencies / Blockers** | [ISSUE-001](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-001-base-cursor-and-pool.md) |

---

## 1. User Story

> **As a Core Query Engine, I need odoo.tools.query.Query refactored into a dialect-compiler architecture (DialectCompiler, PostgresDialectCompiler, MSSQLDialectCompiler) so that query generation can cleanly produce dialect-specific clauses (pagination, lock hints, unnesting) without fragile string regexes.**

---

## 2. Detailed Technical Implementation Steps

1. Define abstract base class `DialectCompiler` with interface methods: `render_select()`, `render_from_table()`, `render_pagination()`, `render_ordered_unnest()` in [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py).
2. Implement `PostgresDialectCompiler` encapsulating PostgreSQL string formatting (`LIMIT/OFFSET`, `FOR UPDATE`, `unnest()`).
3. Implement `MSSQLDialectCompiler` providing base AST generation for SQL Server.
4. Refactor `Query.select()` and `Query.subselect()` to delegate syntax rendering to the active dialect compiler.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] `Query.select()` delegates syntax generation cleanly to the configured dialect compiler.
- [ ] PostgreSQL queries continue to emit 100% bit-for-bit identical SQL strings.
- [ ] Query compilation benchmark demonstrates zero latency overhead.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init -i base --test-tags=test_query
```
