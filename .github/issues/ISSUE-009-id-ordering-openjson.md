# [ISSUE-009] Implement Recordset ID Ordering Preservation via OPENJSON()

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-009` |
| **Epic** | Epic 2: SQL AST & Dialect Compiler Engine |
| **Labels** | `backend`, `mssql`, `wave-1`, `query-compiler`, `priority:critical` |
| **Target Codebase Files** | [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py) |
| **Dependencies / Blockers** | [ISSUE-007](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-007-pluggable-dialect-compiler-spi.md) |

---

## 1. User Story

> **As an ORM Recordset Engine, I need Query.set_result_ids(ids, ordered=True) to use OPENJSON() with ordinal key extraction on MSSQL instead of unnest() WITH ORDINALITY so that records are fetched in the exact order requested.**

---

## 2. Detailed Technical Implementation Steps

1. In `Query.set_result_ids(ids, ordered=True)` in [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py):
2. When `ordered=True` and `backend == 'mssql'`: serialize ID list to JSON string (e.g. `[4, 1, 9]`).
3. Generate join subquery: `JOIN (SELECT CAST(value AS INT) AS id, CAST([key] AS INT) AS ordinality FROM OPENJSON(?)) AS ids ON table.id = ids.id`.
4. Set `self.order = SQL.identifier(alias, 'ordinality')`.
5. When `ordered=False`, render standard `WHERE table.id IN (...)`.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] `env['res.partner'].browse([3, 1, 2]).mapped('id')` returns `[3, 1, 2]` preserving input order.
- [ ] Empty ID list produces `WHERE 1 = 0`.
- [ ] Handles large ID collections (5,000+ IDs) with high performance.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_orm --test-tags=test_browse
```
