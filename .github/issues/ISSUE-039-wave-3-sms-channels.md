# [ISSUE-039] Certify Communications Channels: sms, snailmail, fetchmail, digest, partner_autocomplete, phone_validation

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-039` |
| **Epic** | Epic 8: Wave 3 Certification (Cluster 3: Communication & Messaging - ~15 modules) |
| **Labels** | `wave-3`, `cluster-3`, `messaging`, `qa`, `priority:high` |
| **Target Codebase Files** | [odoo/addons/sms](file:///Users/agarwalsh/git/odoo/odoo/addons/sms), [odoo/addons/snailmail](file:///Users/agarwalsh/git/odoo/odoo/addons/snailmail), [odoo/addons/fetchmail](file:///Users/agarwalsh/git/odoo/odoo/addons/fetchmail), [odoo/addons/digest](file:///Users/agarwalsh/git/odoo/odoo/addons/digest), [odoo/addons/partner_autocomplete](file:///Users/agarwalsh/git/odoo/odoo/addons/partner_autocomplete), [odoo/addons/phone_validation](file:///Users/agarwalsh/git/odoo/odoo/addons/phone_validation) |
| **Dependencies / Blockers** | [ISSUE-038](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-038-wave-3-mail-chatter-core.md) |

---

## 1. User Story

> **As an Omnichannel Messaging Team, I need sms, snailmail, fetchmail, digest, partner_autocomplete, and phone_validation certified on MSSQL so that SMS dispatching, POP/IMAP fetchmail ingestion, digest emails, and partner lookups operate reliably.**

---

## 2. Detailed Technical Implementation Steps

1. Run unit test suites for SMS queues, digest generation cron jobs, and phone formatting.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] 100% test pass rate across all 6 communication channel modules.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i sms,snailmail,fetchmail,digest,partner_autocomplete,phone_validation
```
