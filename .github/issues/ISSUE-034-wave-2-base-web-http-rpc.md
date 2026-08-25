# [ISSUE-034] Certify Foundation Core: base, web, http_routing, rpc

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-034` |
| **Epic** | Epic 7: Wave 2 Certification (Cluster 2: Foundation & Utilities - 25 modules) |
| **Labels** | `wave-2`, `cluster-2`, `foundation`, `qa`, `priority:critical` |
| **Target Codebase Files** | [odoo/addons/base](file:///Users/agarwalsh/git/odoo/odoo/addons/base), [odoo/addons/web](file:///Users/agarwalsh/git/odoo/odoo/addons/web), [odoo/addons/http_routing](file:///Users/agarwalsh/git/odoo/odoo/addons/http_routing) |
| **Dependencies / Blockers** | [ISSUE-033](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-033-wave-1-quality-gate-sign-off.md) |

---

## 1. User Story

> **As a Core Platform Team, I need base, web, http_routing, and rpc certified green on SQL Server 2022 so that web UI controllers, user sessions, HTTP routing, and JSON-RPC APIs function flawlessly.**

---

## 2. Detailed Technical Implementation Steps

1. Initialize clean database with `base` and `web`.
2. Execute web test suites including session storage, JSON-RPC endpoints, and user preferences.
3. Validate HTTP routing and static bundle asset serving.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Full Odoo web client loads and authenticates successfully against SQL Server 2022.
- [ ] 100% test pass rate across `base` and `web` test suites.

---

## 4. Verification & Automated Test Command

```bash
python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i base,web,http_routing
```
