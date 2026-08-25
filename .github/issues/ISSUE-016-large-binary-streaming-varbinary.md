# [ISSUE-016] Implement Large Binary Object Streaming (VARBINARY(MAX) & pyodbc.Binary)

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-016` |
| **Epic** | Epic 3: Data Types, Serialization & Collation Subsystem |
| **Labels** | `backend`, `mssql`, `wave-1`, `data-types`, `priority:high` |
| **Target Codebase Files** | [odoo/orm/fields_binary.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields_binary.py), [odoo/addons/base/models/ir_attachment.py](file:///Users/agarwalsh/git/odoo/odoo/addons/base/models/ir_attachment.py) |
| **Dependencies / Blockers** | [ISSUE-003](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-003-mssql-cursor-execution.md) |

---

## 1. User Story

> **As an Attachment & Media Storage Subsystem, I need binary fields (fields.Binary, ir.attachment) to wrap byte streams in pyodbc.Binary and configure connection maxwrite buffer so that large documents (>8KB to >50MB) persist and stream without truncation.**

---

## 2. Detailed Technical Implementation Steps

1. In `odoo/orm/fields_binary.py` `convert_to_column()`: wrap raw bytes in `pyodbc.Binary(bytes(val))` when `db_backend == 'mssql'`.
2. In `MSSQLCursor`, configure connection attribute `maxwrite = 1024 * 1024 * 1024` (1GB) and handle stream chunking.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Attachments of sizes 1KB, 100KB, 5MB, and 25MB save and read back with 100% byte-for-byte SHA256 match.
- [ ] Worker memory consumption remains bounded during binary file transfers.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_mimetypes
```
