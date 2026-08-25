# [ISSUE-015] Implement JSON Translation & Properties Subsystem (JSON_VALUE/QUERY/MODIFY)

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-015` |
| **Epic** | Epic 3: Data Types, Serialization & Collation Subsystem |
| **Labels** | `backend`, `mssql`, `wave-1`, `data-types`, `priority:critical` |
| **Target Codebase Files** | [odoo/orm/fields.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields.py), [odoo/orm/fields_properties.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields_properties.py), [odoo/orm/fields_textual.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields_textual.py) |
| **Dependencies / Blockers** | [ISSUE-014](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-014-mssql-data-type-mapping.md) |

---

## 1. User Story

> **As a Multi-Language & Dynamic Properties Engine, I need JSON extraction (->>), company-dependent fallback (to_jsonb), and mutation operations compiled into T-SQL JSON_VALUE(), JSON_QUERY(), and JSON_MODIFY() so that translatable fields and custom properties work identically to PostgreSQL JSONB.**

---

## 2. Detailed Technical Implementation Steps

1. In translatable field accessors: replace `col->>'en_US'` with `JSON_VALUE(col, '$.en_US')`.
2. In company-dependent field fallback queries: replace `COALESCE(col->'1', to_jsonb(fallback))` with `COALESCE(JSON_QUERY(col, '$.1'), JSON_QUERY(fallback))`.
3. In dynamic property updates in `fields_properties.py`: compile updates to `JSON_MODIFY(properties, '$.key', 'val')`.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Multi-language partner names store and retrieve translations per active user language.
- [ ] Company-dependent default values fallback cleanly across parent and child companies.
- [ ] Dynamic field properties evaluate without JSON syntax errors.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_translation_import
```
