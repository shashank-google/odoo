# [ISSUE-014] Implement MSSQL Data Type Mapping & Column Type Registry

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-014` |
| **Epic** | Epic 3: Data Types, Serialization & Collation Subsystem |
| **Labels** | `backend`, `mssql`, `wave-1`, `data-types`, `priority:critical` |
| **Target Codebase Files** | [odoo/orm/fields.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields.py), [odoo/orm/types.py](file:///Users/agarwalsh/git/odoo/odoo/orm/types.py) |
| **Dependencies / Blockers** | [ISSUE-001](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-001-base-cursor-and-pool.md) |

---

## 1. User Story

> **As an ORM Field Engine, I need all field definitions (Char, Text, Integer, Float, Monetary, Boolean, Date, Datetime, Binary, Json) mapped to exact MSSQL physical column types (NVARCHAR, INT, FLOAT(53), DECIMAL(19,4), BIT, DATE, DATETIME2(6), VARBINARY(MAX)) so that database schemas are correctly provisioned.**

---

## 2. Detailed Technical Implementation Steps

1. Refactor `Field.column_type` in [odoo/orm/fields.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields.py) to resolve dialect-specific physical types:
2.   - Boolean: ('bit', 'BIT')
3.   - Char: ('nvarchar', 'NVARCHAR(%(size)s)') or NVARCHAR(256)
4.   - Text / Html: ('nvarchar', 'NVARCHAR(MAX)')
5.   - Monetary: ('decimal', 'DECIMAL(19,4)')
6.   - Datetime: ('datetime2', 'DATETIME2(6)')
7.   - Binary: ('varbinary', 'VARBINARY(MAX)')
8.   - Json: ('nvarchar', 'NVARCHAR(MAX)')

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Schema synchronization creates tables with correct T-SQL column definitions.
- [ ] Monetary amounts and high-precision floats maintain exact numeric precision.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_converter
```
