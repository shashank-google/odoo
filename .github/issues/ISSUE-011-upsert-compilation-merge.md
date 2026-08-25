# [ISSUE-011] Implement Upsert Compilation (MERGE INTO ... WITH HOLDLOCK)

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-011` |
| **Epic** | Epic 2: SQL AST & Dialect Compiler Engine |
| **Labels** | `backend`, `mssql`, `wave-1`, `query-compiler`, `priority:high` |
| **Target Codebase Files** | [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py), [odoo/orm/fields_relational.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields_relational.py) |
| **Dependencies / Blockers** | [ISSUE-007](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-007-pluggable-dialect-compiler-spi.md) |

---

## 1. User Story

> **As an ORM Relational Engine, I need ON CONFLICT (col1, col2) DO UPDATE/NOTHING operations translated into atomic T-SQL MERGE INTO [table] WITH (HOLDLOCK) statements so that relational link tables and dynamic registries upsert cleanly without concurrency races.**

---

## 2. Detailed Technical Implementation Steps

1. Implement `compile_upsert_query(table, conflict_cols, update_cols, values)` in dialect layer.
2. For MSSQL, generate: `MERGE INTO [table] WITH (HOLDLOCK) AS target USING (VALUES (...)) AS source (...) ON target.col1 = source.col1 AND target.col2 = source.col2 WHEN MATCHED THEN UPDATE ... WHEN NOT MATCHED THEN INSERT ...`.
3. Integrate upsert generator into `odoo/orm/fields_relational.py` for Many2many relationship links.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Concurrent Many2many relational inserts do not fail with duplicate key violation.
- [ ] `MERGE` includes `WITH (HOLDLOCK)` preventing concurrency race conditions under high worker loads.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_convert
```
