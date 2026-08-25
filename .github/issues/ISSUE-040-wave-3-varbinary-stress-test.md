# [ISSUE-040] Heavy Attachment Streaming & Varbinary Stress Testing

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-040` |
| **Epic** | Epic 8: Wave 3 Certification (Cluster 3: Communication & Messaging - ~15 modules) |
| **Labels** | `wave-3`, `cluster-3`, `performance`, `qa`, `priority:high` |
| **Target Codebase Files** | [odoo/addons/base/models/ir_attachment.py](file:///Users/agarwalsh/git/odoo/odoo/addons/base/models/ir_attachment.py), [odoo/addons/mail](file:///Users/agarwalsh/git/odoo/odoo/addons/mail) |
| **Dependencies / Blockers** | [ISSUE-016](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-016-large-binary-streaming-varbinary.md), [ISSUE-038](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-038-wave-3-mail-chatter-core.md) |

---

## 1. User Story

> **As a Media Storage System, I need heavy attachment streaming (VARBINARY(MAX)) stress tested with concurrent multi-megabyte document uploads and downloads to certify zero memory leakage or stream corruption.**

---

## 2. Detailed Technical Implementation Steps

1. Construct benchmark script uploading 500 concurrent PDF/Image attachments ranging from 100KB to 20MB.
2. Verify memory footprint of Odoo worker process remains <= 8 MB overhead per worker.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] All 500 binary streams verify SHA256 integrity.
- [ ] No MemoryError or connection drop during heavy binary payload ingestion.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i mail --test-tags=test_attachment
```
