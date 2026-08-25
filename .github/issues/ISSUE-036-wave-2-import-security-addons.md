# [ISSUE-036] Certify Data & Security Addons: base_import, auth_totp, base_sparse_field, attachment_indexation, social_media, web_tour

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-036` |
| **Epic** | Epic 7: Wave 2 Certification (Cluster 2: Foundation & Utilities - 25 modules) |
| **Labels** | `wave-2`, `cluster-2`, `data-security`, `qa`, `priority:high` |
| **Target Codebase Files** | [odoo/addons/base_import](file:///Users/agarwalsh/git/odoo/odoo/addons/base_import), [odoo/addons/auth_totp](file:///Users/agarwalsh/git/odoo/odoo/addons/auth_totp), [odoo/addons/base_sparse_field](file:///Users/agarwalsh/git/odoo/odoo/addons/base_sparse_field), [odoo/addons/attachment_indexation](file:///Users/agarwalsh/git/odoo/odoo/addons/attachment_indexation), [odoo/addons/social_media](file:///Users/agarwalsh/git/odoo/odoo/addons/social_media), [odoo/addons/web_tour](file:///Users/agarwalsh/git/odoo/odoo/addons/web_tour) |
| **Dependencies / Blockers** | [ISSUE-035](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-035-wave-2-uom-barcodes-bus-utm.md) |

---

## 1. User Story

> **As a Platform Security & Data Team, I need base_import, auth_totp (2FA), base_sparse_field, attachment_indexation, social_media, and web_tour certified on MSSQL so that CSV/Excel imports, multi-factor auth, and indexing execute cleanly.**

---

## 2. Detailed Technical Implementation Steps

1. Test bulk CSV and XLSX data imports via `base_import`.
2. Verify TOTP QR code generation and secret token verification in `auth_totp`.
3. Validate sparse JSON column updates in `base_sparse_field`.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Bulk importing 10,000 partner records executes successfully without transaction timeout.
- [ ] 100% test pass rate across all 6 target modules.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i base_import,auth_totp,base_sparse_field,attachment_indexation,social_media,web_tour
```
