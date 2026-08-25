# [ISSUE-023] Refactor base_data.sql & Table Inheritance (ir_actions Hierarchy)

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-023` |
| **Epic** | Epic 4: Schema DDL Generation & Reflection Engine |
| **Labels** | `backend`, `mssql`, `wave-1`, `ddl`, `priority:critical` |
| **Target Codebase Files** | [odoo/addons/base/data/base_data.sql](file:///Users/agarwalsh/git/odoo/odoo/addons/base/data/base_data.sql), [odoo/modules/db.py](file:///Users/agarwalsh/git/odoo/odoo/modules/db.py) |
| **Dependencies / Blockers** | [ISSUE-022](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-022-sequence-object-management.md) |

---

## 1. User Story

> **As a Base Module Initializer, I need PostgreSQL table inheritance (INHERITS (ir_actions)) in base_data.sql transformed into standard relational child tables with foreign key cascades referencing ir_actions(id) so that base module initialization succeeds on SQL Server.**

---

## 2. Detailed Technical Implementation Steps

1. In `base_data.sql` and `odoo/modules/db.py`: create base table `ir_actions` with sequence `ir_actions_id_seq`.
2. Create child tables `ir_act_window`, `ir_act_server`, `ir_act_report_xml`, `ir_act_url`, `ir_act_client` with `[id] INT NOT NULL, CONSTRAINT fk_ir_actions FOREIGN KEY ([id]) REFERENCES [ir_actions]([id]) ON DELETE CASCADE`.
3. Ensure data loader inserts parent `ir_actions` row before child action record.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Initial database population of `base_data.sql` completes with 0 syntax or relational errors.
- [ ] Window actions, server actions, and client actions load and resolve properly in web client.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i base
```
