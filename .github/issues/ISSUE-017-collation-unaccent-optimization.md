# [ISSUE-017] Implement Case/Accent Insensitive Collation & unaccent() Optimization

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-017` |
| **Epic** | Epic 3: Data Types, Serialization & Collation Subsystem |
| **Labels** | `backend`, `mssql`, `wave-1`, `data-types`, `priority:medium` |
| **Target Codebase Files** | [odoo/orm/registry.py](file:///Users/agarwalsh/git/odoo/odoo/orm/registry.py), [odoo/orm/fields.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields.py) |
| **Dependencies / Blockers** | [ISSUE-013](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-013-domain-compiler-collation-search.md) |

---

## 1. User Story

> **As a Database Performance Subsystem, I need database collation Latin1_General_100_CI_AI_SC_UTF8 enforced and registry.unaccent configured as a no-op so that string searches are natively accent-insensitive without CPU overhead.**

---

## 2. Detailed Technical Implementation Steps

1. In [odoo/orm/registry.py](file:///Users/agarwalsh/git/odoo/odoo/orm/registry.py): when `db_backend == 'mssql'`, set `registry.unaccent = lambda x: x` and `registry.has_unaccent = True`.
2. Verify database collation during registry setup; log warning if database collation is not `_CI_AI`.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Searching for `'helen'` returns records containing `'Hélène'`.
- [ ] No `unaccent()` SQL function calls are emitted in queries against SQL Server.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i base --test-tags=test_expression
```
