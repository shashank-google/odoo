# [ISSUE-051] Podman Container Infrastructure & Compose Configuration

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-051` |
| **Epic** | Epic 11: Enterprise Security, Podman CI Pipeline & High Availability |
| **Labels** | `infrastructure`, `podman`, `devops`, `ci-cd`, `priority:critical` |
| **Target Codebase Files** | `podman-compose.yml`, `setup/podman_mssql.sh` |
| **Dependencies / Blockers** | None |

---

## 1. User Story

> **As a DevOps Engineer / Developer, I need Podman container scripts and podman-compose.yml running mcr.microsoft.com/mssql/server:2022-latest with automatic RCSI initialization so that every developer and CI runner can spin up an identical test environment with a single command.**

---

## 2. Detailed Technical Implementation Steps

1. Create `podman-compose.yml` declaring `mssql` service with port 1433, SA password, and persistent volume.
2. Create startup helper script `setup/podman_mssql.sh` checking container health and executing RCSI enablement script via `sqlcmd`.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Running `podman-compose up -d` brings up healthy SQL Server 2022 instance within 15 seconds.
- [ ] Database `test_odoo_mssql` is provisioned with RCSI and Snapshot Isolation enabled.

---

## 4. Verification & Automated Test Command

```bash
podman run -d --name odoo-mssql-2022 -e "ACCEPT_EULA=Y" -e "MSSQL_SA_PASSWORD=StrongPassword!123" -p 1433:1433 mcr.microsoft.com/mssql/server:2022-latest
```
