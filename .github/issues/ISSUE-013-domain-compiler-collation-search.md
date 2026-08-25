# [ISSUE-013] Refactor Domain Compiler for Collation-Aware Text Search

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-013` |
| **Epic** | Epic 2: SQL AST & Dialect Compiler Engine |
| **Labels** | `backend`, `mssql`, `wave-1`, `query-compiler`, `priority:high` |
| **Target Codebase Files** | [odoo/orm/domains.py](file:///Users/agarwalsh/git/odoo/odoo/orm/domains.py), [odoo/osv/expression.py](file:///Users/agarwalsh/git/odoo/odoo/osv/expression.py) |
| **Dependencies / Blockers** | [ISSUE-007](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-007-pluggable-dialect-compiler-spi.md) |

---

## 1. User Story

> **As a Search & Filter Subsystem, I need domain expressions (ilike, =ilike, like) compiled to standard SQL LIKE operators leveraging SQL Server's _CI_AI collation while omitting unaccent() wrappers so that text searches are fast and indexable.**

---

## 2. Detailed Technical Implementation Steps

1. In [odoo/orm/domains.py](file:///Users/agarwalsh/git/odoo/odoo/orm/domains.py) and [odoo/osv/expression.py](file:///Users/agarwalsh/git/odoo/odoo/osv/expression.py):
2. When `db_backend == 'mssql'`, compile `('field', 'ilike', 'val')` to `[field] LIKE N'%val%'`.
3. Bypass PostgreSQL `unaccent()` wrapper functions.
4. Support standard wildcard pattern transformations (`%`, `_`).

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Domain `[('name', 'ilike', 'cafe')]` matches records containing `'Café'`, `'CAFE'`, and `'cafe'`.
- [ ] Queries on text columns leverage standard non-clustered B-Tree indexes on MSSQL.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i base --test-tags=test_expression
```
