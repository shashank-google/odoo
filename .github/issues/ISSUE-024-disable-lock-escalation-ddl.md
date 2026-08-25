# [ISSUE-024] Implement Table Lock Escalation Disabling DDL for Transactional Tables

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-024` |
| **Epic** | Epic 4: Schema DDL Generation & Reflection Engine |
| **Labels** | `backend`, `mssql`, `wave-1`, `ddl`, `concurrency`, `priority:high` |
| **Target Codebase Files** | [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py), [odoo/modules/db.py](file:///Users/agarwalsh/git/odoo/odoo/modules/db.py) |
| **Dependencies / Blockers** | [ISSUE-020](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-020-ddl-table-column-lifecycle.md) |

---

## 1. User Story

> **As a High-Concurrency Architecture Subsystem, I need high-volume transactional tables (stock_quant, account_move_line, mail_message, ir_attachment) configured with LOCK_ESCALATION = DISABLE so that row locks do not escalate to exclusive table locks under heavy multi-worker loads.**

---

## 2. Detailed Technical Implementation Steps

1. Implement `disable_lock_escalation_mssql(cr, tablename)`: execute `ALTER TABLE [tablename] SET (LOCK_ESCALATION = DISABLE)`.
2. Invoke this helper during table creation for high-volume transactional models.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Targeted tables have `lock_escalation_desc = 'DISABLE'` in `sys.tables`.
- [ ] Bulk updates (>5,000 rows) maintain row-level locks without blocking concurrent un-related rows.

---

## 4. Verification & Automated Test Command

```bash
podman exec -i odoo-mssql-2022 /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P "StrongPassword!123" -C -Q "SELECT name, lock_escalation_desc FROM sys.tables WHERE name = 'stock_quant'"
```
