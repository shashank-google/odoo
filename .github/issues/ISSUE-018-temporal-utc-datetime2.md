# [ISSUE-018] Implement Temporal UTC Normalization for DATETIME2(6)

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-018` |
| **Epic** | Epic 3: Data Types, Serialization & Collation Subsystem |
| **Labels** | `backend`, `mssql`, `wave-1`, `data-types`, `priority:medium` |
| **Target Codebase Files** | [odoo/orm/fields_temporal.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields_temporal.py) |
| **Dependencies / Blockers** | [ISSUE-014](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-014-mssql-data-type-mapping.md) |

---

## 1. User Story

> **As an Audit & Scheduling Engine, I need fields.Datetime and fields.Date values serialized to DATETIME2(6) in normalized UTC without timezone offsets so that dates roundtrip with microsecond precision.**

---

## 2. Detailed Technical Implementation Steps

1. In `odoo/orm/fields_temporal.py`: implement `convert_to_column()` ensuring datetimes are timezone-naive UTC strings or `datetime` objects.
2. In `convert_to_cache()`, parse string formats returned by ODBC driver into standard Odoo naive datetime representations.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Datetime fields store microsecond values accurately without precision loss.
- [ ] Cron schedules execute at exact specified UTC intervals.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_convert
```
