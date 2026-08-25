# [ISSUE-038] Certify Mail & Chatter Core: mail, mail_bot, mail_plugin

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-038` |
| **Epic** | Epic 8: Wave 3 Certification (Cluster 3: Communication & Messaging - ~15 modules) |
| **Labels** | `wave-3`, `cluster-3`, `messaging`, `qa`, `priority:critical` |
| **Target Codebase Files** | [odoo/addons/mail](file:///Users/agarwalsh/git/odoo/odoo/addons/mail), [odoo/addons/mail_bot](file:///Users/agarwalsh/git/odoo/odoo/addons/mail_bot), [odoo/addons/mail_plugin](file:///Users/agarwalsh/git/odoo/odoo/addons/mail_plugin) |
| **Dependencies / Blockers** | [ISSUE-037](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-037-wave-2-milestone-sign-off.md) |

---

## 1. User Story

> **As a Communications Engineering Team, I need mail, mail_bot, and mail_plugin certified on MSSQL so that chatter message threads, follower notifications, subtype filtering, and bot automated responses operate flawlessly.**

---

## 2. Detailed Technical Implementation Steps

1. Execute `mail` test suite including message tracking, activity scheduling, and alias routing.
2. Verify that `mail_message` queries with parent thread joins execute efficiently.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] 100% test pass rate across `mail`, `mail_bot`, and `mail_plugin`.
- [ ] Posting messages, attaching documents, and following records operates cleanly.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i mail,mail_bot,mail_plugin
```
