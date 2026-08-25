# [ISSUE-054] Enterprise Authentication: Microsoft Entra ID & Kerberos Integration

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-054` |
| **Epic** | Epic 11: Enterprise Security, Podman CI Pipeline & High Availability |
| **Labels** | `security`, `enterprise-auth`, `azure-ad`, `kerberos`, `priority:high` |
| **Target Codebase Files** | [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py), [odoo/tools/config.py](file:///Users/agarwalsh/git/odoo/odoo/tools/config.py) |
| **Dependencies / Blockers** | [ISSUE-002](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-002-mssql-connection-pool-pyodbc.md) |

---

## 1. User Story

> **As an Enterprise Security Officer, I need Odoo to authenticate to SQL Server / Azure SQL via Microsoft Entra ID (Managed Identity / Service Principal) and Windows Integrated Kerberos (GSSAPI) without hardcoded database passwords.**

---

## 2. Detailed Technical Implementation Steps

1. In `build_mssql_connection_string()` in `odoo/sql_db.py`:
2.   - Add support for `mssql_auth_mode = 'azure_msi'` (`Authentication=ActiveDirectoryMsi`).
3.   - Add support for `mssql_auth_mode = 'azure_service_principal'` (`Authentication=ActiveDirectoryServicePrincipal`).
4.   - Add support for `mssql_auth_mode = 'integrated'` (`Trusted_Connection=Yes`).

---

## 3. Acceptance Criteria & Quality Gates

- [ ] Passwordless authentication succeeds in Azure VM / AKS environments using Managed Identity.
- [ ] TLS 1.3 encryption is strictly enforced.

---

## 4. Verification & Automated Test Command

```bash
python3 -c "import odoo; odoo.tools.config['mssql_auth_mode']='sql'; print('Auth Mode Configured')"
```
