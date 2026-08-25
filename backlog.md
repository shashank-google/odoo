# Master Migration Backlog & Work Breakdown Structure (WBS)
## PostgreSQL to Microsoft SQL Server (MSSQL) Migration for Odoo Core & Enterprise Ecosystem

| Program Metadata | Specification |
| :--- | :--- |
| **Document Version** | 1.0.0-FINAL |
| **Author** | Lead Technical Program Manager (TPM) |
| **Architectural Baseline** | [Technical Architecture Document (TAD)](file:///Users/agarwalsh/git/odoo/architecture.md) |
| **Requirements Baseline** | [Product Requirements Document (PRD)](file:///Users/agarwalsh/git/odoo/prd.md) |
| **Target DBMS Engine** | Microsoft SQL Server 2022 (`mcr.microsoft.com/mssql/server:2022-latest`), SQL Server 2019 CU18+, Azure SQL DB |
| **Container Test Runtime** | **Podman** (rootless / containerized CI) |
| **Target Repository** | [odoo](file:///Users/agarwalsh/git/odoo) |
| **Total Epics** | 11 Epics |
| **Total User Stories (Issues)** | 55 Development Issues |

---

## 1. Program Overview & Milestone Schedule

The migration initiative is organized into six phased milestones executed across five progressive certification waves. The phased structure guarantees that foundational kernel abstractions, DDL generators, and AST compilers are certified green on standalone test modules before progressing to technical utilities, communication pipelines, leaf business modules, and enterprise transactional suites.

```mermaid
gantt
    title Master Program Roadmap & Milestone Timeline (10 Months)
    dateFormat  YYYY-MM-DD
    axisFormat  Month %m
    
    section Milestone 1: Foundation
    M1: Core Driver & AST Architecture (Epics 1-5)      :m1, 2026-09-01, 2026-10-31
    
    section Milestone 2: WBS & Tooling
    M2: Task Breakdown, Issue Backlog & Podman CI       :m2, 2026-10-01, 2026-10-31
    
    section Milestone 3: Wave 1 & 2
    M3: Wave 1 Certification (Cluster 1 Kernel)         :m3a, 2026-11-01, 2026-11-30
    M3: Wave 2 Certification (Cluster 2 Utilities)      :m3b, 2026-11-15, 2026-12-31
    
    section Milestone 4: Wave 3 & 4
    M4: Wave 3 Certification (Cluster 3 Messaging)      :m4a, 2027-01-01, 2027-01-31
    M4: Wave 4 Certification (Cluster 4 Leaf Apps)      :m4b, 2027-01-15, 2027-02-28
    
    section Milestone 5: Wave 5
    M5: Wave 5 Certification (Cluster 5 Enterprise Suite):m5, 2027-03-01, 2027-04-30
    
    section Milestone 6: Hardening & GA
    M6: Concurrency, Latency Parity, Security & GA Sign-off :m6, 2027-05-01, 2027-06-30
```

### 1.1 Milestone Schedule & Exit Criteria Matrix

| Milestone ID | Schedule | Primary Scope & Epics | Waves Certified | Strict Exit Criteria & Quality Gates |
| :--- | :--- | :--- | :--- | :--- |
| **Milestone 1** | Months 1–2 | [Epic 1](file:///Users/agarwalsh/git/odoo/backlog.md#epic-1-database-driver-connection-pool--cursor-layer), [Epic 2](file:///Users/agarwalsh/git/odoo/backlog.md#epic-2-sql-ast--dialect-compiler-engine), [Epic 3](file:///Users/agarwalsh/git/odoo/backlog.md#epic-3-data-types-serialization--collation-subsystem), [Epic 4](file:///Users/agarwalsh/git/odoo/backlog.md#epic-4-schema-ddl-generation--reflection-engine), [Epic 5](file:///Users/agarwalsh/git/odoo/backlog.md#epic-5-database-administration--service-lifecycle) | SPI & Engine Core | `BaseCursor`, `MSSQLCursor`, `pyodbc` pool, AST query generator, DDL schema reflection, and database management APIs operational against SQL Server 2022 on Podman. |
| **Milestone 2** | Month 2 | [Epic 11](file:///Users/agarwalsh/git/odoo/backlog.md#epic-11-enterprise-security-podman-ci-pipeline--high-availability) | WBS & CI Tooling | Master Backlog (`backlog.md`) complete; 55 GitHub Issues mapped; automated Podman containerized CI workflow operational. |
| **Milestone 3** | Months 3–4 | [Epic 6](file:///Users/agarwalsh/git/odoo/backlog.md#epic-6-wave-1-certification-cluster-1-orm-kernel-tests---17-modules), [Epic 7](file:///Users/agarwalsh/git/odoo/backlog.md#epic-7-wave-2-certification-cluster-2-foundation--utilities---25-modules) | **Wave 1 & Wave 2** (42 modules) | 100% test pass rate on Cluster 1 (`test_convert`, `test_read_group`, `test_inherits`) and Cluster 2 (`base`, `web`, `uom`, `bus`). Zero public API signature alterations. |
| **Milestone 4** | Months 5–6 | [Epic 8](file:///Users/agarwalsh/git/odoo/backlog.md#epic-8-wave-3-certification-cluster-3-communication--messaging---15-modules), [Epic 9](file:///Users/agarwalsh/git/odoo/backlog.md#epic-9-wave-4-certification-cluster-4-leaf-business-apps---366-modules) | **Wave 3 & Wave 4** (381 modules) | `mail`, `sms`, and attachment streaming (`VARBINARY(MAX)`) green; all 366 standalone leaf verticals (`fleet`, `survey`, `event`, `hr`, `project`) pass with 0 regressions. |
| **Milestone 5** | Months 7–8 | [Epic 10](file:///Users/agarwalsh/git/odoo/backlog.md#epic-10-wave-5-certification-cluster-5-enterprise-transactional-suite---25-modules) | **Wave 5** (25 modules) | Enterprise transactional suite (`account`, `sale`, `purchase`, `stock`, `mrp`, `point_of_sale`) certified green under row locking (`WITH (UPDLOCK, ROWLOCK)`). |
| **Milestone 6** | Months 9–10 | [Epic 11](file:///Users/agarwalsh/git/odoo/backlog.md#epic-11-enterprise-security-podman-ci-pipeline--high-availability) | Production GA | P95 transaction latency within $\le 5\%$ of PostgreSQL 16 baseline; 1,200 req/s load test passed; Microsoft Entra ID and HA Read Replica routing verified. |

---

## 2. Work Breakdown Structure (WBS) & Epic Hierarchy

```
OD-MSSQL-MIG: Odoo MSSQL Database Engine Migration Program
├── EPIC 1: Database Driver, Connection Pool & Cursor Layer (odoo/sql_db.py)
│   ├── ISSUE-001: Abstract BaseCursor & BaseConnectionPool Interfaces
│   ├── ISSUE-002: MSSQLConnectionPool & DSN / Connection String Configuration
│   ├── ISSUE-003: MSSQLCursor Execution, Parameter Adaptation (%s -> ?) & Fetching
│   ├── ISSUE-004: T-SQL Savepoint & Transaction Semantics (SAVE TRANSACTION)
│   ├── ISSUE-005: Normalized Diagnostics & Exception Mapping Framework
│   └── ISSUE-006: Server Clock cr.now() & Cursor Isolation Level Management
│
├── EPIC 2: SQL AST & Dialect Compiler Engine (odoo/tools/query.py, odoo/orm/domains.py)
│   ├── ISSUE-007: Pluggable DialectCompiler SPI & Postgres/MSSQL Compiler Split
│   ├── ISSUE-008: Pagination AST Compiler (LIMIT/OFFSET -> OFFSET...FETCH NEXT)
│   ├── ISSUE-009: Recordset ID Ordering Preservation via OPENJSON()
│   ├── ISSUE-010: Table Lock Hint Injection (WITH UPDLOCK, ROWLOCK, READPAST)
│   ├── ISSUE-011: Upsert Compilation (ON CONFLICT -> MERGE ... WITH HOLDLOCK)
│   ├── ISSUE-012: DML Returning Compilation (RETURNING -> OUTPUT with Trigger Handling)
│   └── ISSUE-013: Domain AST Compiler & Collation-Aware Text Search
│
├── EPIC 3: Data Types, Serialization & Collation Subsystem (odoo/orm/fields*.py)
│   ├── ISSUE-014: MSSQL Data Type Mapping Matrix & Column Type Registry
│   ├── ISSUE-015: JSON Translation Subsystem (JSON_VALUE, JSON_QUERY, JSON_MODIFY)
│   ├── ISSUE-016: Large Binary Object Streaming (VARBINARY(MAX) & pyodbc.Binary)
│   ├── ISSUE-017: Case/Accent Insensitive Collation & unaccent() Optimization
│   └── ISSUE-018: Temporal Normalization & UTC Datetime2(6) Serialization
│
├── EPIC 4: Schema DDL Generation & Reflection Engine (odoo/tools/sql.py, odoo/modules/db.py)
│   ├── ISSUE-019: System Catalog Reflection SPI (sys.tables, sys.columns, sys.indexes)
│   ├── ISSUE-020: DDL Table & Column Lifecycle Engine (CREATE/ALTER TABLE)
│   ├── ISSUE-021: DDL Index & Constraint Manager (Filtered Indexes, Unique Keys)
│   ├── ISSUE-022: Sequence Object Management (CREATE SEQUENCE for Model PKs)
│   ├── ISSUE-023: base_data.sql Refactoring & ir_actions Table Inheritance Resolution
│   └── ISSUE-024: Table Lock Escalation Disabling DDL for High-Volume Tables
│
├── EPIC 5: Database Administration & Service Lifecycle (odoo/service/db.py)
│   ├── ISSUE-025: Database Creation with RCSI & Snapshot Isolation Configuration
│   ├── ISSUE-026: Connection Termination (SET SINGLE_USER) & Database Drop
│   ├── ISSUE-027: Database Cloning & Duplication Engine
│   ├── ISSUE-028: Native Backup (.bak) & ZIP Package Dump/Restore Pipeline
│   └── ISSUE-029: Database Introspection & Health Check Diagnostics
│
├── EPIC 6: Wave 1 Certification (Cluster 1: ORM Kernel Tests - 17 modules)
│   ├── ISSUE-030: Wave 1 Kernel Test Suite Validation (Convert, Converter, ReadGroup)
│   ├── ISSUE-031: Wave 1 Security & Inheritance Validation (AccessRights, Inherits)
│   ├── ISSUE-032: Wave 1 Search & Action Bindings Validation (SearchPanel, ActionBindings)
│   └── ISSUE-033: Wave 1 Milestone Exit Review & Quality Gate QG-01/QG-02 Certification
│
├── EPIC 7: Wave 2 Certification (Cluster 2: Foundation & Utilities - 25 modules)
│   ├── ISSUE-034: Wave 2 Foundation Core Certification (base, web, http_routing, rpc)
│   ├── ISSUE-035: Wave 2 Technical Utilities Certification (uom, barcodes, bus, utm)
│   ├── ISSUE-036: Wave 2 Data & Security Addons Certification (base_import, auth_totp)
│   └── ISSUE-037: Wave 2 Milestone Exit Review & Schema Migration Parity Sign-off
│
├── EPIC 8: Wave 3 Certification (Cluster 3: Communication & Messaging - ~15 modules)
│   ├── ISSUE-038: Wave 3 Mail & Chatter Core Certification (mail, mail_bot, mail_plugin)
│   ├── ISSUE-039: Wave 3 Communications Channels Certification (sms, snailmail, digest)
│   └── ISSUE-040: Wave 3 Heavy Attachment Streaming & Varbinary Stress Testing
│
├── EPIC 9: Wave 4 Certification (Cluster 4: Leaf Business Apps - 366 modules)
│   ├── ISSUE-041: Wave 4 Fleet, Survey & Event Verticals Certification
│   ├── ISSUE-042: Wave 4 HR & Expense Verticals Certification (hr, hr_expense)
│   ├── ISSUE-043: Wave 4 Project & Task Management Certification (project)
│   └── ISSUE-044: Wave 4 Comprehensive Batch Test Harness for 350+ Leaf Addons
│
├── EPIC 10: Wave 5 Certification (Cluster 5: Enterprise Transactional Suite - 25 modules)
│   ├── ISSUE-045: Wave 5 Financial & Invoicing Suite Certification (account, account_edi)
│   ├── ISSUE-046: Wave 5 Sales & Purchase Order Pipeline Certification (sale, purchase)
│   ├── ISSUE-047: Wave 5 Inventory & Quant Concurrency Certification (stock)
│   ├── ISSUE-048: Wave 5 Manufacturing & Bill of Materials Certification (mrp)
│   ├── ISSUE-049: Wave 5 Point of Sale & Real-Time Ticket Concurrency (point_of_sale)
│   └── ISSUE-050: Wave 5 Multi-Worker Concurrency Load Test & Deadlock-Free Sign-Off
│
└── EPIC 11: Enterprise Security, Podman CI Pipeline & High Availability
    ├── ISSUE-051: Podman Container Infrastructure & Compose Test Matrix
    ├── ISSUE-052: Containerized CI Workflow Definition for Wave-Based Execution
    ├── ISSUE-053: Read Replica Pool & Always On Availability Groups Routing
    ├── ISSUE-054: Enterprise Authentication (Microsoft Entra ID & Kerberos)
    └── ISSUE-055: Performance Benchmark Suite & P95 OLTP Latency SLA Sign-Off
```

---

## 3. Granular Development User Stories (GitHub Issues)

### Epic 1: Database Driver, Connection Pool & Cursor Layer

#### [ISSUE-001] Implement BaseCursor and BaseConnectionPool in odoo/sql_db.py
* **Issue File**: [.github/issues/ISSUE-001-base-cursor-and-pool.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-001-base-cursor-and-pool.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `driver`, `priority:critical`
* **Target Codebase Files**: [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py)
* **User Story**:
  > As an Odoo Framework Developer, I need odoo.sql_db refactored into abstract base classes (BaseCursor, BaseConnectionPool) and concrete engine implementations (PostgreSQLCursor, MSSQLCursor) so that Odoo can dynamically dispatch database operations to Microsoft SQL Server without breaking existing PostgreSQL workflows.
* **Detailed Implementation Steps**:
  1. Extract abstract base class `BaseCursor` in [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) defining abstract methods: `execute()`, `commit()`, `rollback()`, `savepoint()`, `dictfetchone()`, `dictfetchall()`, `mogrify()`, `now()`, along with transaction lifecycle callback hooks (`precommit`, `postcommit`, `prerollback`, `postrollback`).
  2. Refactor existing cursor implementation into `PostgreSQLCursor(BaseCursor)`, encapsulating all `psycopg2`-specific behaviors.
  3. Extract abstract base class `BaseConnectionPool` in [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) defining `borrow()`, `give_back()`, `close_all()`, and backend registration decorator `register_backend()`.
  4. Implement `db_connect(to, readonly=False, backend=None)` resolving backend dynamically via `tools.config.get('db_backend', 'postgresql')`.
* **Acceptance Criteria**:
  - [ ] Given `config['db_backend'] = 'postgresql'`, when `db_connect()` is called, then a `PostgreSQLCursor` instance is returned with zero regression in existing behavior.
  - [ ] Given `config['db_backend'] = 'mssql'`, when `db_connect()` is called, then a `MSSQLCursor` instance is returned.
  - [ ] All existing PostgreSQL test cases in `test_sql.py` continue to pass without error.
* **Dependencies / Blockers**: None
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init -i test_orm --test-tags=test_sql
  ```

#### [ISSUE-002] Implement MSSQLConnectionPool with pyodbc & DSN Configuration
* **Issue File**: [.github/issues/ISSUE-002-mssql-connection-pool-pyodbc.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-002-mssql-connection-pool-pyodbc.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `driver`, `priority:critical`
* **Target Codebase Files**: [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py), [odoo/tools/config.py](file:///Users/agarwalsh/git/odoo/odoo/tools/config.py)
* **User Story**:
  > As a Database Administrator / System, I need an MSSQLConnectionPool managing pyodbc connections with ODBC Driver 18 connection string generation and pooling parameters so that the application maintains robust, secure connections to SQL Server.
* **Detailed Implementation Steps**:
  1. Add configuration options in [odoo/tools/config.py](file:///Users/agarwalsh/git/odoo/odoo/tools/config.py): `db_backend`, `mssql_driver` (default: 'ODBC Driver 18 for SQL Server'), `mssql_auth_mode` ('sql', 'integrated', 'azure_msi', 'azure_service_principal'), `mssql_multisubnet_failover`, `db_ssl_verify`.
  2. Implement `build_mssql_connection_string(dsn)` in [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) assembling ODBC connection string with `MARS_Connection=Yes`, `Encrypt=yes`, and authentication tokens.
  3. Implement `MSSQLConnectionPool(BaseConnectionPool)` with thread-safe connection queue, DSN caching, and connection validation probe (`SELECT 1`).
  4. Register backend via `@register_backend('mssql')`.
* **Acceptance Criteria**:
  - [ ] Connection pool initializes successfully against Podman container `odoo-mssql-2022:1433`.
  - [ ] Connection string enables MARS (Multiple Active Result Sets) allowing concurrent cursor operations over a single connection.
  - [ ] Invalid host/credentials raise clear `OperationalError`.
* **Dependencies / Blockers**: [ISSUE-001](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-001-base-cursor-and-pool.md)
* **Verification / Test Command**:
  ```bash
  python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; odoo.tools.config['db_host']='localhost'; odoo.tools.config['db_port']=1433; odoo.tools.config['db_user']='sa'; odoo.tools.config['db_password']='StrongPassword!123'; cnx = odoo.sql_db.db_connect('master'); cr = cnx.cursor(); cr.execute('SELECT @@VERSION'); print(cr.fetchone()); cr.close()"
  ```

#### [ISSUE-003] Implement MSSQLCursor Execution, Parameter Adaptation and Result Fetching
* **Issue File**: [.github/issues/ISSUE-003-mssql-cursor-execution.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-003-mssql-cursor-execution.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `driver`, `priority:critical`
* **Target Codebase Files**: [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py)
* **User Story**:
  > As an ORM Engine, I need MSSQLCursor to transparently convert PostgreSQL %s and %(name)s parameter placeholders into ODBC ? positional markers and coerce Python data types (bool -> 0/1, dict/list -> JSON string, bytes -> pyodbc.Binary) so that queries execute seamlessly without manual SQL rewrites in business modules.
* **Detailed Implementation Steps**:
  1. Implement `_prepare_query_and_params(query, params)` in `MSSQLCursor`: extract `code` and `params` from `SQL` instances, convert `%(key)s` named parameters to `?` markers preserving order, and convert `%s` to `?` preserving escaped `%%`.
  2. Implement `_adapt_param_value(val)`: convert `bool` to `1`/`0`, `bytes`/`memoryview` to `pyodbc.Binary()`, and `dict`/`list` to `json.dumps()`.
  3. Implement `dictfetchone()` and `dictfetchall()` mapping row tuples to dictionary keys via `cursor.description` while gracefully handling non-query execution results.
  4. Implement `mogrify(query, params)` for debugging and query profiling.
* **Acceptance Criteria**:
  - [ ] Given query `SELECT * FROM res_partner WHERE name = %s AND active = %s` with `('Acme', True)`, `MSSQLCursor` executes `SELECT * FROM res_partner WHERE name = ? AND active = ?` with `['Acme', 1]`.
  - [ ] Dictionary parameter dictionaries `%(key)s` convert correctly into positional `?` sequences.
  - [ ] Binary data parameters are wrapped in `pyodbc.Binary` preventing byte truncation.
* **Dependencies / Blockers**: [ISSUE-002](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-002-mssql-connection-pool-pyodbc.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_convert
  ```

#### [ISSUE-004] Implement T-SQL Transaction and Savepoint Semantics
* **Issue File**: [.github/issues/ISSUE-004-tsql-savepoints-and-transactions.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-004-tsql-savepoints-and-transactions.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `driver`, `priority:critical`
* **Target Codebase Files**: [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py)
* **User Story**:
  > As an ORM Transaction Coordinator, I need nested transaction savepoints mapped to T-SQL SAVE TRANSACTION <name> and ROLLBACK TRANSACTION <name> with a no-op handler for RELEASE SAVEPOINT so that nested business transactions and rollback recovery behave identically to PostgreSQL.
* **Detailed Implementation Steps**:
  1. Implement `MSSQLSavepoint(Savepoint)` in [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) generating safe identifiers (`sp_<uuid[:28]>`).
  2. Execute `SAVE TRANSACTION <name>` upon savepoint initialization.
  3. Execute `ROLLBACK TRANSACTION <name>` upon rollback.
  4. Treat `RELEASE SAVEPOINT` as a no-op since T-SQL does not require or support explicit savepoint releases.
  5. Implement `MSSQLCursor.commit()` and `MSSQLCursor.rollback()` with full precommit/postcommit/prerollback/postrollback lifecycle hook dispatch.
* **Acceptance Criteria**:
  - [ ] Nested `with cr.savepoint():` blocks isolate exceptions and rollback inner changes without rolling back the outer transaction.
  - [ ] Successful exit of savepoint context commits data upon outer `cr.commit()`.
  - [ ] No T-SQL syntax errors are thrown for omitted `RELEASE SAVEPOINT`.
* **Dependencies / Blockers**: [ISSUE-003](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-003-mssql-cursor-execution.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_orm --test-tags=test_savepoint
  ```

#### [ISSUE-005] Implement Normalized Diagnostics and Exception Mapping Subsystem
* **Issue File**: [.github/issues/ISSUE-005-exception-mapping-diagnostics.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-005-exception-mapping-diagnostics.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `driver`, `priority:high`
* **Target Codebase Files**: [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py), [odoo/orm/models.py](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py)
* **User Story**:
  > As an Application User / Developer, I need SQL Server native error numbers (2627, 2601, 547, 515, 1205, 1222) normalized into Odoo exception structures (UniqueViolation, ForeignKeyViolation, NotNullViolation, DeadlockDetected, LockNotAvailable) so that business validation messages display clean, localized user feedback.
* **Detailed Implementation Steps**:
  1. Define `NormalizedDiagnostics` class holding `table_name`, `constraint_name`, `column_name`, and `message_detail`.
  2. Define `OdooDBError` and subclasses (`UniqueViolation`, `ForeignKeyViolation`, `NotNullViolation`, `DeadlockDetected`, `LockNotAvailable`, `CheckViolation`).
  3. Implement `translate_mssql_exception(exc, cr)`: parse SQL Server error numbers from ODBC exception strings and populate `NormalizedDiagnostics` using regular expressions (`RE_UNIQUE_CONSTRAINT`, `RE_FK_CONSTRAINT`, `RE_NOT_NULL`).
  4. Ensure `odoo/orm/models.py` exception handlers inspect `exc.diag` uniformly across both PostgreSQL and MSSQL.
* **Acceptance Criteria**:
  - [ ] Unique constraint violations (Error 2627/2601) raise user-friendly `odoo.exceptions.ValidationError` containing field/constraint names.
  - [ ] Foreign key violations (Error 547) raise `ForeignKeyViolation`.
  - [ ] Deadlocks (Error 1205) trigger automated transaction retry in HTTP dispatcher.
* **Dependencies / Blockers**: [ISSUE-003](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-003-mssql-cursor-execution.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_access_rights
  ```

#### [ISSUE-006] Implement Server Clock cr.now() and Snapshot Isolation Configuration
* **Issue File**: [.github/issues/ISSUE-006-server-clock-now-isolation.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-006-server-clock-now-isolation.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `driver`, `priority:medium`
* **Target Codebase Files**: [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py)
* **User Story**:
  > As an Audit & ORM Subsystem, I need cr.now() to return high-precision UTC time using SELECT SYSUTCDATETIME() and connections to execute under SNAPSHOT / RCSI isolation so that timestamps and transaction views match PostgreSQL MVCC semantics.
* **Detailed Implementation Steps**:
  1. Implement `MSSQLCursor.now()` executing `SELECT SYSUTCDATETIME()` and caching `_now` timestamp for transaction duration.
  2. In `MSSQLConnectionPool.borrow()`, configure session transaction isolation level to `READ COMMITTED` (with RCSI enabled on DB) or `SNAPSHOT`.
  3. Reset `self._now = None` on `commit()` and `rollback()`.
* **Acceptance Criteria**:
  - [ ] `cr.now()` returns timezone-naive UTC datetime matching server UTC clock.
  - [ ] Repeated calls to `cr.now()` within the same transaction return identical cached timestamps.
  - [ ] Read queries do not acquire shared S locks or block concurrent writers.
* **Dependencies / Blockers**: [ISSUE-003](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-003-mssql-cursor-execution.md)
* **Verification / Test Command**:
  ```bash
  python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; cr=odoo.sql_db.db_connect('test_odoo_mssql').cursor(); t1=cr.now(); t2=cr.now(); assert t1==t2; print('cr.now() verified:', t1)"
  ```

### Epic 2: SQL AST & Dialect Compiler Engine

#### [ISSUE-007] Architect Pluggable DialectCompiler SPI in odoo/tools/query.py
* **Issue File**: [.github/issues/ISSUE-007-pluggable-dialect-compiler-spi.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-007-pluggable-dialect-compiler-spi.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `query-compiler`, `priority:critical`
* **Target Codebase Files**: [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py), [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py)
* **User Story**:
  > As a Core Query Engine, I need odoo.tools.query.Query refactored into a dialect-compiler architecture (DialectCompiler, PostgresDialectCompiler, MSSQLDialectCompiler) so that query generation can cleanly produce dialect-specific clauses (pagination, lock hints, unnesting) without fragile string regexes.
* **Detailed Implementation Steps**:
  1. Define abstract base class `DialectCompiler` with interface methods: `render_select()`, `render_from_table()`, `render_pagination()`, `render_ordered_unnest()` in [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py).
  2. Implement `PostgresDialectCompiler` encapsulating PostgreSQL string formatting (`LIMIT/OFFSET`, `FOR UPDATE`, `unnest()`).
  3. Implement `MSSQLDialectCompiler` providing base AST generation for SQL Server.
  4. Refactor `Query.select()` and `Query.subselect()` to delegate syntax rendering to the active dialect compiler.
* **Acceptance Criteria**:
  - [ ] `Query.select()` delegates syntax generation cleanly to the configured dialect compiler.
  - [ ] PostgreSQL queries continue to emit 100% bit-for-bit identical SQL strings.
  - [ ] Query compilation benchmark demonstrates zero latency overhead.
* **Dependencies / Blockers**: [ISSUE-001](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-001-base-cursor-and-pool.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init -i base --test-tags=test_query
  ```

#### [ISSUE-008] Implement MSSQL Pagination Compiler (OFFSET...FETCH NEXT)
* **Issue File**: [.github/issues/ISSUE-008-mssql-pagination-offset-fetch.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-008-mssql-pagination-offset-fetch.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `query-compiler`, `priority:critical`
* **Target Codebase Files**: [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py)
* **User Story**:
  > As an ORM Search Engine, I need limit and offset compiled into T-SQL OFFSET %s ROWS FETCH NEXT %s ROWS ONLY with a guaranteed deterministic ORDER BY fallback so that paginated searches execute without ANSI SQL syntax errors.
* **Detailed Implementation Steps**:
  1. In `MSSQLDialectCompiler.render_pagination(order, limit, offset, main_table)`:
  2. Check if limit or offset is requested; if not, return standard `ORDER BY` or empty `SQL()`.
  3. Ensure deterministic order fallback: `effective_order = order or SQL.identifier(main_table, 'id')`.
  4. When `limit` is present, render `ORDER BY %s OFFSET %s ROWS FETCH NEXT %s ROWS ONLY`.
  5. When only `offset` is present, render `ORDER BY %s OFFSET %s ROWS`.
* **Acceptance Criteria**:
  - [ ] `search(..., limit=10, offset=20)` generates valid T-SQL `ORDER BY [id] ASC OFFSET 20 ROWS FETCH NEXT 10 ROWS ONLY`.
  - [ ] `search(..., limit=5)` without explicit order automatically injects `ORDER BY [main_table].[id] ASC`.
  - [ ] Subqueries and count operations correctly bypass offset clauses.
* **Dependencies / Blockers**: [ISSUE-007](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-007-pluggable-dialect-compiler-spi.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_read_group
  ```

#### [ISSUE-009] Implement Recordset ID Ordering Preservation via OPENJSON()
* **Issue File**: [.github/issues/ISSUE-009-id-ordering-openjson.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-009-id-ordering-openjson.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `query-compiler`, `priority:critical`
* **Target Codebase Files**: [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py)
* **User Story**:
  > As an ORM Recordset Engine, I need Query.set_result_ids(ids, ordered=True) to use OPENJSON() with ordinal key extraction on MSSQL instead of unnest() WITH ORDINALITY so that records are fetched in the exact order requested.
* **Detailed Implementation Steps**:
  1. In `Query.set_result_ids(ids, ordered=True)` in [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py):
  2. When `ordered=True` and `backend == 'mssql'`: serialize ID list to JSON string (e.g. `[4, 1, 9]`).
  3. Generate join subquery: `JOIN (SELECT CAST(value AS INT) AS id, CAST([key] AS INT) AS ordinality FROM OPENJSON(?)) AS ids ON table.id = ids.id`.
  4. Set `self.order = SQL.identifier(alias, 'ordinality')`.
  5. When `ordered=False`, render standard `WHERE table.id IN (...)`.
* **Acceptance Criteria**:
  - [ ] `env['res.partner'].browse([3, 1, 2]).mapped('id')` returns `[3, 1, 2]` preserving input order.
  - [ ] Empty ID list produces `WHERE 1 = 0`.
  - [ ] Handles large ID collections (5,000+ IDs) with high performance.
* **Dependencies / Blockers**: [ISSUE-007](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-007-pluggable-dialect-compiler-spi.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_orm --test-tags=test_browse
  ```

#### [ISSUE-010] Implement Table Lock Hint Injection (WITH UPDLOCK, ROWLOCK, READPAST)
* **Issue File**: [.github/issues/ISSUE-010-table-lock-hint-injection.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-010-table-lock-hint-injection.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `query-compiler`, `concurrency`, `priority:critical`
* **Target Codebase Files**: [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py), [odoo/orm/models.py](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py)
* **User Story**:
  > As an Inventory / Transaction System, I need ORM row locking methods (models.lock(), FOR UPDATE [NOWAIT|SKIP LOCKED]) compiled into T-SQL table hints (WITH (UPDLOCK, ROWLOCK [, READPAST|NOWAIT])) attached to FROM and JOIN table references rather than trailing query clauses.
* **Detailed Implementation Steps**:
  1. Add `lock_mode` attribute to `Query` AST node.
  2. Implement mapping in `MSSQLDialectCompiler`:
  3.   - `'UPDATE'` -> `'UPDLOCK, ROWLOCK'`
  4.   - `'UPDATE NOWAIT'` -> `'UPDLOCK, ROWLOCK, NOWAIT'`
  5.   - `'UPDATE SKIP LOCKED'` -> `'UPDLOCK, ROWLOCK, READPAST'`
  6.   - `'NO KEY UPDATE SKIP LOCKED'` -> `'UPDLOCK, ROWLOCK, READPAST'`
  7. In `MSSQLDialectCompiler.render_from_table(alias, table, lock_mode)`, append `WITH (<hint>)` directly to table expression.
  8. Omit trailing `FOR UPDATE` clause from final rendered SQL string on MSSQL.
* **Acceptance Criteria**:
  - [ ] Invoking `records.lock()` emits `FROM table WITH (UPDLOCK, ROWLOCK)`.
  - [ ] Stock quant reservation with `SKIP LOCKED` translates to `WITH (UPDLOCK, ROWLOCK, READPAST)`.
  - [ ] Trailing `FOR UPDATE` syntax is completely eliminated on SQL Server.
* **Dependencies / Blockers**: [ISSUE-007](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-007-pluggable-dialect-compiler-spi.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_orm --test-tags=test_lock
  ```

#### [ISSUE-011] Implement Upsert Compilation (MERGE INTO ... WITH HOLDLOCK)
* **Issue File**: [.github/issues/ISSUE-011-upsert-compilation-merge.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-011-upsert-compilation-merge.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `query-compiler`, `priority:high`
* **Target Codebase Files**: [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py), [odoo/orm/fields_relational.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields_relational.py)
* **User Story**:
  > As an ORM Relational Engine, I need ON CONFLICT (col1, col2) DO UPDATE/NOTHING operations translated into atomic T-SQL MERGE INTO [table] WITH (HOLDLOCK) statements so that relational link tables and dynamic registries upsert cleanly without concurrency races.
* **Detailed Implementation Steps**:
  1. Implement `compile_upsert_query(table, conflict_cols, update_cols, values)` in dialect layer.
  2. For MSSQL, generate: `MERGE INTO [table] WITH (HOLDLOCK) AS target USING (VALUES (...)) AS source (...) ON target.col1 = source.col1 AND target.col2 = source.col2 WHEN MATCHED THEN UPDATE ... WHEN NOT MATCHED THEN INSERT ...`.
  3. Integrate upsert generator into `odoo/orm/fields_relational.py` for Many2many relationship links.
* **Acceptance Criteria**:
  - [ ] Concurrent Many2many relational inserts do not fail with duplicate key violation.
  - [ ] `MERGE` includes `WITH (HOLDLOCK)` preventing concurrency race conditions under high worker loads.
* **Dependencies / Blockers**: [ISSUE-007](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-007-pluggable-dialect-compiler-spi.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_convert
  ```

#### [ISSUE-012] Implement DML Returning Compilation (OUTPUT Clause with Trigger Support)
* **Issue File**: [.github/issues/ISSUE-012-dml-returning-output-clause.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-012-dml-returning-output-clause.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `query-compiler`, `priority:high`
* **Target Codebase Files**: [odoo/orm/models.py](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py), [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py)
* **User Story**:
  > As an ORM CRUD Engine, I need INSERT ... RETURNING id and UPDATE ... RETURNING ... translated to OUTPUT inserted.id (with table variable buffering OUTPUT INTO @temp when DML triggers are present) so that record IDs and computed fields are retrieved efficiently in a single roundtrip.
* **Detailed Implementation Steps**:
  1. In `odoo/orm/models.py` `_create()` and `write()`: translate `RETURNING <cols>` to `OUTPUT inserted.<cols>` on MSSQL.
  2. Detect if table has active triggers; if triggers exist, wrap in T-SQL block with table variable: `DECLARE @tbl_out TABLE (id INT); INSERT INTO ... OUTPUT inserted.id INTO @tbl_out VALUES (...); SELECT id FROM @tbl_out;`.
* **Acceptance Criteria**:
  - [ ] `Model.create({'name': 'Test'})` creates record and returns new ID in one query execution.
  - [ ] Bulk insert `Model.create([vals1, vals2])` returns list of all generated IDs.
  - [ ] Tables with active triggers execute insert without raising MSSQL Error 334.
* **Dependencies / Blockers**: [ISSUE-007](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-007-pluggable-dialect-compiler-spi.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_orm --test-tags=test_create
  ```

#### [ISSUE-013] Refactor Domain Compiler for Collation-Aware Text Search
* **Issue File**: [.github/issues/ISSUE-013-domain-compiler-collation-search.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-013-domain-compiler-collation-search.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `query-compiler`, `priority:high`
* **Target Codebase Files**: [odoo/orm/domains.py](file:///Users/agarwalsh/git/odoo/odoo/orm/domains.py), [odoo/osv/expression.py](file:///Users/agarwalsh/git/odoo/odoo/osv/expression.py)
* **User Story**:
  > As a Search & Filter Subsystem, I need domain expressions (ilike, =ilike, like) compiled to standard SQL LIKE operators leveraging SQL Server's _CI_AI collation while omitting unaccent() wrappers so that text searches are fast and indexable.
* **Detailed Implementation Steps**:
  1. In [odoo/orm/domains.py](file:///Users/agarwalsh/git/odoo/odoo/orm/domains.py) and [odoo/osv/expression.py](file:///Users/agarwalsh/git/odoo/odoo/osv/expression.py):
  2. When `db_backend == 'mssql'`, compile `('field', 'ilike', 'val')` to `[field] LIKE N'%val%'`.
  3. Bypass PostgreSQL `unaccent()` wrapper functions.
  4. Support standard wildcard pattern transformations (`%`, `_`).
* **Acceptance Criteria**:
  - [ ] Domain `[('name', 'ilike', 'cafe')]` matches records containing `'Café'`, `'CAFE'`, and `'cafe'`.
  - [ ] Queries on text columns leverage standard non-clustered B-Tree indexes on MSSQL.
* **Dependencies / Blockers**: [ISSUE-007](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-007-pluggable-dialect-compiler-spi.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i base --test-tags=test_expression
  ```

### Epic 3: Data Types, Serialization & Collation Subsystem

#### [ISSUE-014] Implement MSSQL Data Type Mapping & Column Type Registry
* **Issue File**: [.github/issues/ISSUE-014-mssql-data-type-mapping.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-014-mssql-data-type-mapping.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `data-types`, `priority:critical`
* **Target Codebase Files**: [odoo/orm/fields.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields.py), [odoo/orm/types.py](file:///Users/agarwalsh/git/odoo/odoo/orm/types.py)
* **User Story**:
  > As an ORM Field Engine, I need all field definitions (Char, Text, Integer, Float, Monetary, Boolean, Date, Datetime, Binary, Json) mapped to exact MSSQL physical column types (NVARCHAR, INT, FLOAT(53), DECIMAL(19,4), BIT, DATE, DATETIME2(6), VARBINARY(MAX)) so that database schemas are correctly provisioned.
* **Detailed Implementation Steps**:
  1. Refactor `Field.column_type` in [odoo/orm/fields.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields.py) to resolve dialect-specific physical types:
  2.   - Boolean: ('bit', 'BIT')
  3.   - Char: ('nvarchar', 'NVARCHAR(%(size)s)') or NVARCHAR(256)
  4.   - Text / Html: ('nvarchar', 'NVARCHAR(MAX)')
  5.   - Monetary: ('decimal', 'DECIMAL(19,4)')
  6.   - Datetime: ('datetime2', 'DATETIME2(6)')
  7.   - Binary: ('varbinary', 'VARBINARY(MAX)')
  8.   - Json: ('nvarchar', 'NVARCHAR(MAX)')
* **Acceptance Criteria**:
  - [ ] Schema synchronization creates tables with correct T-SQL column definitions.
  - [ ] Monetary amounts and high-precision floats maintain exact numeric precision.
* **Dependencies / Blockers**: [ISSUE-001](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-001-base-cursor-and-pool.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_converter
  ```

#### [ISSUE-015] Implement JSON Translation & Properties Subsystem (JSON_VALUE/QUERY/MODIFY)
* **Issue File**: [.github/issues/ISSUE-015-json-translation-properties.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-015-json-translation-properties.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `data-types`, `priority:critical`
* **Target Codebase Files**: [odoo/orm/fields.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields.py), [odoo/orm/fields_properties.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields_properties.py), [odoo/orm/fields_textual.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields_textual.py)
* **User Story**:
  > As a Multi-Language & Dynamic Properties Engine, I need JSON extraction (->>), company-dependent fallback (to_jsonb), and mutation operations compiled into T-SQL JSON_VALUE(), JSON_QUERY(), and JSON_MODIFY() so that translatable fields and custom properties work identically to PostgreSQL JSONB.
* **Detailed Implementation Steps**:
  1. In translatable field accessors: replace `col->>'en_US'` with `JSON_VALUE(col, '$.en_US')`.
  2. In company-dependent field fallback queries: replace `COALESCE(col->'1', to_jsonb(fallback))` with `COALESCE(JSON_QUERY(col, '$.1'), JSON_QUERY(fallback))`.
  3. In dynamic property updates in `fields_properties.py`: compile updates to `JSON_MODIFY(properties, '$.key', 'val')`.
* **Acceptance Criteria**:
  - [ ] Multi-language partner names store and retrieve translations per active user language.
  - [ ] Company-dependent default values fallback cleanly across parent and child companies.
  - [ ] Dynamic field properties evaluate without JSON syntax errors.
* **Dependencies / Blockers**: [ISSUE-014](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-014-mssql-data-type-mapping.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_translation_import
  ```

#### [ISSUE-016] Implement Large Binary Object Streaming (VARBINARY(MAX) & pyodbc.Binary)
* **Issue File**: [.github/issues/ISSUE-016-large-binary-streaming-varbinary.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-016-large-binary-streaming-varbinary.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `data-types`, `priority:high`
* **Target Codebase Files**: [odoo/orm/fields_binary.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields_binary.py), [odoo/addons/base/models/ir_attachment.py](file:///Users/agarwalsh/git/odoo/odoo/addons/base/models/ir_attachment.py)
* **User Story**:
  > As an Attachment & Media Storage Subsystem, I need binary fields (fields.Binary, ir.attachment) to wrap byte streams in pyodbc.Binary and configure connection maxwrite buffer so that large documents (>8KB to >50MB) persist and stream without truncation.
* **Detailed Implementation Steps**:
  1. In `odoo/orm/fields_binary.py` `convert_to_column()`: wrap raw bytes in `pyodbc.Binary(bytes(val))` when `db_backend == 'mssql'`.
  2. In `MSSQLCursor`, configure connection attribute `maxwrite = 1024 * 1024 * 1024` (1GB) and handle stream chunking.
* **Acceptance Criteria**:
  - [ ] Attachments of sizes 1KB, 100KB, 5MB, and 25MB save and read back with 100% byte-for-byte SHA256 match.
  - [ ] Worker memory consumption remains bounded during binary file transfers.
* **Dependencies / Blockers**: [ISSUE-003](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-003-mssql-cursor-execution.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_mimetypes
  ```

#### [ISSUE-017] Implement Case/Accent Insensitive Collation & unaccent() Optimization
* **Issue File**: [.github/issues/ISSUE-017-collation-unaccent-optimization.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-017-collation-unaccent-optimization.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `data-types`, `priority:medium`
* **Target Codebase Files**: [odoo/orm/registry.py](file:///Users/agarwalsh/git/odoo/odoo/orm/registry.py), [odoo/orm/fields.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields.py)
* **User Story**:
  > As a Database Performance Subsystem, I need database collation Latin1_General_100_CI_AI_SC_UTF8 enforced and registry.unaccent configured as a no-op so that string searches are natively accent-insensitive without CPU overhead.
* **Detailed Implementation Steps**:
  1. In [odoo/orm/registry.py](file:///Users/agarwalsh/git/odoo/odoo/orm/registry.py): when `db_backend == 'mssql'`, set `registry.unaccent = lambda x: x` and `registry.has_unaccent = True`.
  2. Verify database collation during registry setup; log warning if database collation is not `_CI_AI`.
* **Acceptance Criteria**:
  - [ ] Searching for `'helen'` returns records containing `'Hélène'`.
  - [ ] No `unaccent()` SQL function calls are emitted in queries against SQL Server.
* **Dependencies / Blockers**: [ISSUE-013](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-013-domain-compiler-collation-search.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i base --test-tags=test_expression
  ```

#### [ISSUE-018] Implement Temporal UTC Normalization for DATETIME2(6)
* **Issue File**: [.github/issues/ISSUE-018-temporal-utc-datetime2.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-018-temporal-utc-datetime2.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `data-types`, `priority:medium`
* **Target Codebase Files**: [odoo/orm/fields_temporal.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields_temporal.py)
* **User Story**:
  > As an Audit & Scheduling Engine, I need fields.Datetime and fields.Date values serialized to DATETIME2(6) in normalized UTC without timezone offsets so that dates roundtrip with microsecond precision.
* **Detailed Implementation Steps**:
  1. In `odoo/orm/fields_temporal.py`: implement `convert_to_column()` ensuring datetimes are timezone-naive UTC strings or `datetime` objects.
  2. In `convert_to_cache()`, parse string formats returned by ODBC driver into standard Odoo naive datetime representations.
* **Acceptance Criteria**:
  - [ ] Datetime fields store microsecond values accurately without precision loss.
  - [ ] Cron schedules execute at exact specified UTC intervals.
* **Dependencies / Blockers**: [ISSUE-014](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-014-mssql-data-type-mapping.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_convert
  ```

### Epic 4: Schema DDL Generation & Reflection Engine

#### [ISSUE-019] Implement System Catalog Reflection SPI in odoo/tools/sql.py
* **Issue File**: [.github/issues/ISSUE-019-system-catalog-reflection-spi.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-019-system-catalog-reflection-spi.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `ddl`, `priority:critical`
* **Target Codebase Files**: [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py)
* **User Story**:
  > As an ORM Schema Synchronizer, I need catalog introspection functions (table_exists, table_columns, get_foreign_keys, get_indexes, get_constraints) targeting SQL Server system tables (sys.tables, sys.columns, sys.foreign_keys, sys.indexes) so that the ORM can accurately reflect existing table schemas.
* **Detailed Implementation Steps**:
  1. Implement `table_exists_mssql(cr, tablename)` querying `sys.tables` in `dbo` schema.
  2. Implement `table_columns_mssql(cr, tablename)` querying `sys.columns` joined with `sys.types`.
  3. Implement `get_foreign_keys_mssql(cr, tablename1, col1, tablename2, col2, ondelete)` querying `sys.foreign_keys`.
  4. Implement `get_indexes_mssql(cr, tablename)` querying `sys.indexes` and `sys.index_columns`.
  5. Dispatch introspection methods based on `tools.config.get('db_backend')`.
* **Acceptance Criteria**:
  - [ ] `table_exists()` accurately reports table existence.
  - [ ] `table_columns()` returns column data types, max lengths, and nullability flags.
  - [ ] Foreign keys and index reflection functions match physical schema state.
* **Dependencies / Blockers**: [ISSUE-001](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-001-base-cursor-and-pool.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_inherits
  ```

#### [ISSUE-020] Implement DDL Table and Column Lifecycle Engine for MSSQL
* **Issue File**: [.github/issues/ISSUE-020-ddl-table-column-lifecycle.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-020-ddl-table-column-lifecycle.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `ddl`, `priority:critical`
* **Target Codebase Files**: [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py)
* **User Story**:
  > As a Schema Migration Engine, I need create_model_table(), create_column(), rename_column(), drop_column(), and set_not_null() to generate valid T-SQL DDL statements so that models and module upgrades provision tables correctly.
* **Detailed Implementation Steps**:
  1. Implement `create_model_table_mssql(cr, tablename, comment)`: generate `CREATE TABLE [tablename] ([id] INT NOT NULL, CONSTRAINT [tablename_pk] PRIMARY KEY CLUSTERED ([id]))`.
  2. Implement `create_column_mssql(cr, tablename, colname, coltype, comment)`: generate `ALTER TABLE [tablename] ADD [colname] <coltype>`.
  3. Implement `set_not_null_mssql(cr, tablename, colname)`: inspect column type and execute `ALTER TABLE [tablename] ALTER COLUMN [colname] <coltype> NOT NULL`.
* **Acceptance Criteria**:
  - [ ] Tables and columns create with valid T-SQL syntax and primary keys.
  - [ ] Module upgrade scripts add and alter columns without data loss.
* **Dependencies / Blockers**: [ISSUE-019](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-019-system-catalog-reflection-spi.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_inherits_depends
  ```

#### [ISSUE-021] Implement Index and Constraint DDL Manager for MSSQL
* **Issue File**: [.github/issues/ISSUE-021-index-constraint-ddl-manager.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-021-index-constraint-ddl-manager.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `ddl`, `priority:high`
* **Target Codebase Files**: [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py)
* **User Story**:
  > As a Database Performance Administrator, I need index creation (create_index(), unique constraints, foreign keys, filtered indexes WHERE active = 1) to generate optimized T-SQL index definitions so that queries are fast and referential integrity is preserved.
* **Detailed Implementation Steps**:
  1. Implement `create_index_mssql(cr, indexname, tablename, expressions, method, where)`: map partial index `where` clauses (`active = true` -> `WHERE [active] = 1`) into T-SQL Filtered Indexes.
  2. Generate `CREATE NONCLUSTERED INDEX [indexname] ON [tablename] (...) WHERE ...`.
  3. Implement `add_foreign_key_mssql(cr, tablename1, col1, tablename2, col2, ondelete)`.
  4. Implement `add_unique_constraint_mssql(cr, tablename, constraint_name, cols)`.
* **Acceptance Criteria**:
  - [ ] Filtered indexes on `WHERE active = 1` create successfully and optimize query plans.
  - [ ] Foreign keys enforce referential actions (`ON DELETE CASCADE`, `SET NULL`, `RESTRICT`).
* **Dependencies / Blockers**: [ISSUE-020](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-020-ddl-table-column-lifecycle.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_search_panel
  ```

#### [ISSUE-022] Implement Sequence Object Management for Model Primary Keys
* **Issue File**: [.github/issues/ISSUE-022-sequence-object-management.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-022-sequence-object-management.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `ddl`, `priority:critical`
* **Target Codebase Files**: [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py), [odoo/modules/db.py](file:///Users/agarwalsh/git/odoo/odoo/modules/db.py)
* **User Story**:
  > As an ORM ID Generator, I need model primary keys linked to SQL Server native SEQUENCE objects (CREATE SEQUENCE <table_name>_id_seq) with default constraint DEFAULT (NEXT VALUE FOR <seq>) so that auto-increment IDs and explicit ID insertions work identically to PostgreSQL sequences.
* **Detailed Implementation Steps**:
  1. Implement `create_sequence_mssql(cr, seq_name, start=1, increment=1)`: execute `CREATE SEQUENCE [seq_name] AS INT START WITH %s INCREMENT BY %s`.
  2. Bind sequence to table creation: `[id] INT NOT NULL DEFAULT (NEXT VALUE FOR [tablename_id_seq])`.
  3. Implement `set_sequence_value_mssql(cr, seq_name, val)` using `ALTER SEQUENCE [seq_name] RESTART WITH <val>`.
* **Acceptance Criteria**:
  - [ ] Inserting records without explicit ID automatically allocates sequence values.
  - [ ] Inserting records with explicit ID succeeds without `IDENTITY_INSERT` errors.
  - [ ] `setval()` equivalents restart sequences at appropriate high-water marks.
* **Dependencies / Blockers**: [ISSUE-020](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-020-ddl-table-column-lifecycle.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_data_module
  ```

#### [ISSUE-023] Refactor base_data.sql & Table Inheritance (ir_actions Hierarchy)
* **Issue File**: [.github/issues/ISSUE-023-base-data-table-inheritance-refactor.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-023-base-data-table-inheritance-refactor.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `ddl`, `priority:critical`
* **Target Codebase Files**: [odoo/addons/base/data/base_data.sql](file:///Users/agarwalsh/git/odoo/odoo/addons/base/data/base_data.sql), [odoo/modules/db.py](file:///Users/agarwalsh/git/odoo/odoo/modules/db.py)
* **User Story**:
  > As a Base Module Initializer, I need PostgreSQL table inheritance (INHERITS (ir_actions)) in base_data.sql transformed into standard relational child tables with foreign key cascades referencing ir_actions(id) so that base module initialization succeeds on SQL Server.
* **Detailed Implementation Steps**:
  1. In `base_data.sql` and `odoo/modules/db.py`: create base table `ir_actions` with sequence `ir_actions_id_seq`.
  2. Create child tables `ir_act_window`, `ir_act_server`, `ir_act_report_xml`, `ir_act_url`, `ir_act_client` with `[id] INT NOT NULL, CONSTRAINT fk_ir_actions FOREIGN KEY ([id]) REFERENCES [ir_actions]([id]) ON DELETE CASCADE`.
  3. Ensure data loader inserts parent `ir_actions` row before child action record.
* **Acceptance Criteria**:
  - [ ] Initial database population of `base_data.sql` completes with 0 syntax or relational errors.
  - [ ] Window actions, server actions, and client actions load and resolve properly in web client.
* **Dependencies / Blockers**: [ISSUE-022](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-022-sequence-object-management.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i base
  ```

#### [ISSUE-024] Implement Table Lock Escalation Disabling DDL for Transactional Tables
* **Issue File**: [.github/issues/ISSUE-024-disable-lock-escalation-ddl.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-024-disable-lock-escalation-ddl.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `ddl`, `concurrency`, `priority:high`
* **Target Codebase Files**: [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py), [odoo/modules/db.py](file:///Users/agarwalsh/git/odoo/odoo/modules/db.py)
* **User Story**:
  > As a High-Concurrency Architecture Subsystem, I need high-volume transactional tables (stock_quant, account_move_line, mail_message, ir_attachment) configured with LOCK_ESCALATION = DISABLE so that row locks do not escalate to exclusive table locks under heavy multi-worker loads.
* **Detailed Implementation Steps**:
  1. Implement `disable_lock_escalation_mssql(cr, tablename)`: execute `ALTER TABLE [tablename] SET (LOCK_ESCALATION = DISABLE)`.
  2. Invoke this helper during table creation for high-volume transactional models.
* **Acceptance Criteria**:
  - [ ] Targeted tables have `lock_escalation_desc = 'DISABLE'` in `sys.tables`.
  - [ ] Bulk updates (>5,000 rows) maintain row-level locks without blocking concurrent un-related rows.
* **Dependencies / Blockers**: [ISSUE-020](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-020-ddl-table-column-lifecycle.md)
* **Verification / Test Command**:
  ```bash
  podman exec -i odoo-mssql-2022 /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P "StrongPassword!123" -C -Q "SELECT name, lock_escalation_desc FROM sys.tables WHERE name = 'stock_quant'"
  ```

### Epic 5: Database Administration & Service Lifecycle

#### [ISSUE-025] Implement MSSQL Database Creation with RCSI & Snapshot Isolation
* **Issue File**: [.github/issues/ISSUE-025-database-creation-rcsi.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-025-database-creation-rcsi.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `service-db`, `priority:critical`
* **Target Codebase Files**: [odoo/service/db.py](file:///Users/agarwalsh/git/odoo/odoo/service/db.py)
* **User Story**:
  > As a Database Lifecycle Service, I need exp_create_database() on MSSQL to create the database with Latin1_General_100_CI_AI_SC_UTF8 collation and immediately enable READ_COMMITTED_SNAPSHOT and ALLOW_SNAPSHOT_ISOLATION so that the database is ready for high-concurrency Odoo operations.
* **Detailed Implementation Steps**:
  1. In `odoo/service/db.py`: connect to `master` database with autocommit enabled.
  2. Execute `CREATE DATABASE [dbname] COLLATE Latin1_General_100_CI_AI_SC_UTF8`.
  3. Execute `ALTER DATABASE [dbname] SET READ_COMMITTED_SNAPSHOT ON WITH ROLLBACK IMMEDIATE`.
  4. Execute `ALTER DATABASE [dbname] SET ALLOW_SNAPSHOT_ISOLATION ON`.
  5. Initialize schema metadata and trigger base module installation.
* **Acceptance Criteria**:
  - [ ] Database creation succeeds from Odoo Web database manager `/web/database/manager`.
  - [ ] Created database has `is_read_committed_snapshot_on = 1` and `snapshot_isolation_state = 1` in `sys.databases`.
* **Dependencies / Blockers**: [ISSUE-002](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-002-mssql-connection-pool-pyodbc.md)
* **Verification / Test Command**:
  ```bash
  python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; odoo.service.db.exp_create_database('test_create_db', False, 'admin', 'admin'); print('DB Created Successfully')"
  ```

#### [ISSUE-026] Implement Active Connection Termination & Database Drop
* **Issue File**: [.github/issues/ISSUE-026-connection-termination-drop-database.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-026-connection-termination-drop-database.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `service-db`, `priority:critical`
* **Target Codebase Files**: [odoo/service/db.py](file:///Users/agarwalsh/git/odoo/odoo/service/db.py)
* **User Story**:
  > As a Database Lifecycle Service, I need exp_drop() on MSSQL to terminate active client connections via ALTER DATABASE [<db>] SET SINGLE_USER WITH ROLLBACK IMMEDIATE before executing DROP DATABASE [<db>] so that database deletion never hangs on active worker pools.
* **Detailed Implementation Steps**:
  1. In `odoo/service/db.py`: close connection pools via `sql_db.close_db(db_name)` and clear registry `Registry.delete(db_name)`.
  2. Connect to `master` database: execute `ALTER DATABASE [dbname] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [dbname];`.
  3. Delete associated filestore folder from disk.
* **Acceptance Criteria**:
  - [ ] Dropping database completes instantaneously without hanging even when idle connections were held.
  - [ ] Database is cleanly removed from `sys.databases` and filestore is purged.
* **Dependencies / Blockers**: [ISSUE-025](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-025-database-creation-rcsi.md)
* **Verification / Test Command**:
  ```bash
  python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; odoo.service.db.exp_drop('test_create_db'); print('DB Dropped Successfully')"
  ```

#### [ISSUE-027] Implement MSSQL Database Cloning & Duplication Engine
* **Issue File**: [.github/issues/ISSUE-027-database-cloning-engine.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-027-database-cloning-engine.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `service-db`, `priority:high`
* **Target Codebase Files**: [odoo/service/db.py](file:///Users/agarwalsh/git/odoo/odoo/service/db.py)
* **User Story**:
  > As a System Administrator, I need exp_duplicate_database() to clone an existing MSSQL database (via native backup/restore clone or Azure DB copy) along with its filestore so that staging and test instances can be spun up on demand.
* **Detailed Implementation Steps**:
  1. In `odoo/service/db.py`: flush and disconnect connections to source database.
  2. Execute copy backup of source DB: `BACKUP DATABASE [source] TO DISK = %s WITH COPY_ONLY`.
  3. Execute restore to destination database: `RESTORE DATABASE [dest] FROM DISK = %s WITH MOVE ...`.
  4. Ensure RCSI and Snapshot Isolation are enabled on cloned database.
  5. Copy filestore directory from source to destination.
* **Acceptance Criteria**:
  - [ ] Database duplication produces an exact duplicate with full relational integrity and active filestore.
  - [ ] Cloned database operates independently without locking the source database.
* **Dependencies / Blockers**: [ISSUE-025](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-025-database-creation-rcsi.md)
* **Verification / Test Command**:
  ```bash
  python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; odoo.service.db.exp_duplicate_database('test_odoo_mssql', 'test_odoo_mssql_clone'); print('Clone Success')"
  ```

#### [ISSUE-028] Implement Native Backup (.bak) & ZIP Package Dump/Restore Pipeline
* **Issue File**: [.github/issues/ISSUE-028-native-bak-backup-restore-zip.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-028-native-bak-backup-restore-zip.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `service-db`, `priority:high`
* **Target Codebase Files**: [odoo/service/db.py](file:///Users/agarwalsh/git/odoo/odoo/service/db.py)
* **User Story**:
  > As a DevOps Engineer, I need dump_db() and restore_db() on MSSQL to support native compressed .bak files packaged inside standard Odoo .zip archives containing manifest.json and filestore so that backups are 100% interoperable with Odoo standard backup tools.
* **Detailed Implementation Steps**:
  1. Implement `dump_db_mssql(db_name, stream, backup_format='zip', with_filestore=True)`: execute `BACKUP DATABASE [db] TO DISK = %s WITH FORMAT, INIT, COMPRESSION, CHECKSUM` and package `database.bak`, `manifest.json`, and `filestore/` into zip archive.
  2. Implement `restore_db_mssql(db_name, dump_file)`: unpack zip archive, extract logical file names via `RESTORE FILELISTONLY`, restore database, configure RCSI, restore filestore.
* **Acceptance Criteria**:
  - [ ] Backup export downloads valid `.zip` file containing `.bak` dump.
  - [ ] Restoring `.zip` package recreates database and filestore flawlessly.
* **Dependencies / Blockers**: [ISSUE-025](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-025-database-creation-rcsi.md)
* **Verification / Test Command**:
  ```bash
  python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; with open('/tmp/test_backup.zip', 'wb') as f: odoo.service.db.dump_db('test_odoo_mssql', f); print('Backup Complete')"
  ```

#### [ISSUE-029] Implement Database Introspection & Health Check Diagnostics
* **Issue File**: [.github/issues/ISSUE-029-database-introspection-health-probe.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-029-database-introspection-health-probe.md)
* **Labels**: `backend`, `mssql`, `wave-1`, `service-db`, `priority:medium`
* **Target Codebase Files**: [odoo/service/db.py](file:///Users/agarwalsh/git/odoo/odoo/service/db.py)
* **User Story**:
  > As an Operations Monitoring Agent, I need exp_list() and database health check probes querying sys.databases on MSSQL (excluding system databases master, tempdb, model, msdb) so that database selector views and liveness probes report accurately.
* **Detailed Implementation Steps**:
  1. In `odoo/service/db.py` `exp_list()`: query `SELECT name FROM sys.databases WHERE name NOT IN ('master', 'tempdb', 'model', 'msdb') AND state_desc = 'ONLINE'`.
  2. Implement health check probe validating active connections, TempDB space availability, and RCSI status.
* **Acceptance Criteria**:
  - [ ] Database selector UI displays all tenant databases while hiding system databases.
  - [ ] Health probe endpoint `/web/health` returns HTTP 200 with database readiness status.
* **Dependencies / Blockers**: [ISSUE-025](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-025-database-creation-rcsi.md)
* **Verification / Test Command**:
  ```bash
  python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; print('Active DBs:', odoo.service.db.exp_list())"
  ```

### Epic 6: Wave 1 Certification (Cluster 1: ORM Kernel Tests - 17 modules)

#### [ISSUE-030] Validate Test Suites: test_convert, test_converter, test_read_group
* **Issue File**: [.github/issues/ISSUE-030-wave-1-test-convert-read-group.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-030-wave-1-test-convert-read-group.md)
* **Labels**: `wave-1`, `cluster-1`, `orm-kernel`, `qa`, `priority:critical`
* **Target Codebase Files**: [odoo/addons/test_convert](file:///Users/agarwalsh/git/odoo/odoo/addons/test_convert), [odoo/addons/test_converter](file:///Users/agarwalsh/git/odoo/odoo/addons/test_converter), [odoo/addons/test_read_group](file:///Users/agarwalsh/git/odoo/odoo/addons/test_read_group)
* **User Story**:
  > As a QA / Test Engineer, I need test_convert, test_converter, and test_read_group executing against SQL Server 2022 on Podman to certify that type conversions, data parsing, and SQL GROUP BY aggregations pass 100% green.
* **Detailed Implementation Steps**:
  1. Launch Podman container `odoo-mssql-2022`.
  2. Execute unit tests for `test_convert`, `test_converter`, `test_read_group` with `--db_backend=mssql`.
  3. Debug and remediate any SQL syntax errors in aggregation or grouping queries.
* **Acceptance Criteria**:
  - [ ] 100% test pass rate across `test_convert`, `test_converter`, and `test_read_group`.
  - [ ] Zero unhandled SQL Server dialect syntax errors.
* **Dependencies / Blockers**: [ISSUE-001](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-001-base-cursor-and-pool.md), [ISSUE-008](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-008-mssql-pagination-offset-fetch.md), [ISSUE-014](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-014-mssql-data-type-mapping.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_convert,test_converter,test_read_group
  ```

#### [ISSUE-031] Validate Test Suites: test_access_rights, test_inherits, test_inherits_depends
* **Issue File**: [.github/issues/ISSUE-031-wave-1-test-access-rights-inherits.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-031-wave-1-test-access-rights-inherits.md)
* **Labels**: `wave-1`, `cluster-1`, `orm-kernel`, `qa`, `priority:critical`
* **Target Codebase Files**: [odoo/addons/test_access_rights](file:///Users/agarwalsh/git/odoo/odoo/addons/test_access_rights), [odoo/addons/test_inherits](file:///Users/agarwalsh/git/odoo/odoo/addons/test_inherits), [odoo/addons/test_inherits_depends](file:///Users/agarwalsh/git/odoo/odoo/addons/test_inherits_depends)
* **User Story**:
  > As a QA / Test Engineer, I need test_access_rights, test_inherits, and test_inherits_depends executing on MSSQL to certify that security ACL rules, multi-table _inherits joins, and dependency recalculations pass 100% green.
* **Detailed Implementation Steps**:
  1. Execute unit test suites with `--db_backend=mssql`.
  2. Verify that `_inherits` model table joins (`JOIN parent ON child.parent_id = parent.id`) resolve accurately.
  3. Validate ir.rule and ir.model.access security evaluations.
* **Acceptance Criteria**:
  - [ ] 100% test pass rate across `test_access_rights`, `test_inherits`, and `test_inherits_depends`.
* **Dependencies / Blockers**: [ISSUE-030](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-030-wave-1-test-convert-read-group.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_access_rights,test_inherits,test_inherits_depends
  ```

#### [ISSUE-032] Validate Test Suites: test_search_panel, test_action_bindings, test_mimetypes, test_translation_import, test_data_module, test_lint
* **Issue File**: [.github/issues/ISSUE-032-wave-1-search-actions-translations.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-032-wave-1-search-actions-translations.md)
* **Labels**: `wave-1`, `cluster-1`, `orm-kernel`, `qa`, `priority:high`
* **Target Codebase Files**: [odoo/addons/test_search_panel](file:///Users/agarwalsh/git/odoo/odoo/addons/test_search_panel), [odoo/addons/test_action_bindings](file:///Users/agarwalsh/git/odoo/odoo/addons/test_action_bindings), [odoo/addons/test_mimetypes](file:///Users/agarwalsh/git/odoo/odoo/addons/test_mimetypes), [odoo/addons/test_translation_import](file:///Users/agarwalsh/git/odoo/odoo/addons/test_translation_import), [odoo/addons/test_data_module](file:///Users/agarwalsh/git/odoo/odoo/addons/test_data_module), [odoo/addons/test_lint](file:///Users/agarwalsh/git/odoo/odoo/addons/test_lint)
* **User Story**:
  > As a QA / Test Engineer, I need the remaining Cluster 1 test suites verified on SQL Server 2022 to certify search panels, action bindings, binary mimetypes, translation loading, and lint checks.
* **Detailed Implementation Steps**:
  1. Execute remaining Wave 1 test modules against MSSQL.
  2. Confirm PO translation file loading and XML ID binding accuracy.
* **Acceptance Criteria**:
  - [ ] 100% test pass rate across all 6 target modules.
* **Dependencies / Blockers**: [ISSUE-031](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-031-wave-1-test-access-rights-inherits.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_search_panel,test_action_bindings,test_mimetypes,test_translation_import,test_data_module,test_lint
  ```

#### [ISSUE-033] Wave 1 Milestone Exit Review & Quality Gate Certification
* **Issue File**: [.github/issues/ISSUE-033-wave-1-quality-gate-sign-off.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-033-wave-1-quality-gate-sign-off.md)
* **Labels**: `wave-1`, `cluster-1`, `governance`, `tpm`, `priority:critical`
* **Target Codebase Files**: [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py), [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py), [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py)
* **User Story**:
  > As Lead Technical Program Manager, I need to formally verify Quality Gates QG-01 (API Compatibility) and QG-02 (Test Pass Rate) across all 17 Cluster 1 modules so that Milestone 3 Wave 1 can be signed off.
* **Detailed Implementation Steps**:
  1. Run automated API signature scanner comparing AST of public methods against baseline PostgreSQL.
  2. Execute complete 17-module Wave 1 test runner on Podman CI.
  3. Document test results and sign off on Wave 1 exit report.
* **Acceptance Criteria**:
  - [ ] Zero public ORM API signature deviations.
  - [ ] 100% green test execution across all 17 Cluster 1 modules.
* **Dependencies / Blockers**: [ISSUE-030](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-030-wave-1-test-convert-read-group.md), [ISSUE-031](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-031-wave-1-test-access-rights-inherits.md), [ISSUE-032](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-032-wave-1-search-actions-translations.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i test_convert,test_converter,test_read_group,test_access_rights,test_inherits,test_inherits_depends,test_search_panel,test_action_bindings,test_mimetypes,test_translation_import,test_data_module,test_lint
  ```

### Epic 7: Wave 2 Certification (Cluster 2: Foundation & Utilities - 25 modules)

#### [ISSUE-034] Certify Foundation Core: base, web, http_routing, rpc
* **Issue File**: [.github/issues/ISSUE-034-wave-2-base-web-http-rpc.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-034-wave-2-base-web-http-rpc.md)
* **Labels**: `wave-2`, `cluster-2`, `foundation`, `qa`, `priority:critical`
* **Target Codebase Files**: [odoo/addons/base](file:///Users/agarwalsh/git/odoo/odoo/addons/base), [odoo/addons/web](file:///Users/agarwalsh/git/odoo/odoo/addons/web), [odoo/addons/http_routing](file:///Users/agarwalsh/git/odoo/odoo/addons/http_routing)
* **User Story**:
  > As a Core Platform Team, I need base, web, http_routing, and rpc certified green on SQL Server 2022 so that web UI controllers, user sessions, HTTP routing, and JSON-RPC APIs function flawlessly.
* **Detailed Implementation Steps**:
  1. Initialize clean database with `base` and `web`.
  2. Execute web test suites including session storage, JSON-RPC endpoints, and user preferences.
  3. Validate HTTP routing and static bundle asset serving.
* **Acceptance Criteria**:
  - [ ] Full Odoo web client loads and authenticates successfully against SQL Server 2022.
  - [ ] 100% test pass rate across `base` and `web` test suites.
* **Dependencies / Blockers**: [ISSUE-033](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-033-wave-1-quality-gate-sign-off.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i base,web,http_routing
  ```

#### [ISSUE-035] Certify Technical Utilities: uom, barcodes, bus, utm, resource
* **Issue File**: [.github/issues/ISSUE-035-wave-2-uom-barcodes-bus-utm.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-035-wave-2-uom-barcodes-bus-utm.md)
* **Labels**: `wave-2`, `cluster-2`, `utilities`, `qa`, `priority:high`
* **Target Codebase Files**: [odoo/addons/uom](file:///Users/agarwalsh/git/odoo/odoo/addons/uom), [odoo/addons/barcodes](file:///Users/agarwalsh/git/odoo/odoo/addons/barcodes), [odoo/addons/bus](file:///Users/agarwalsh/git/odoo/odoo/addons/bus), [odoo/addons/utm](file:///Users/agarwalsh/git/odoo/odoo/addons/utm), [odoo/addons/resource](file:///Users/agarwalsh/git/odoo/odoo/addons/resource)
* **User Story**:
  > As a Technical Utilities Team, I need uom, barcodes, bus, utm, and resource certified on MSSQL so that unit of measure math, barcode scanning rules, longpolling notifications, and calendar resource schedules operate reliably.
* **Detailed Implementation Steps**:
  1. Run unit test suites for `uom`, `barcodes`, `bus`, `utm`, `resource`.
  2. Verify that `bus.bus` longpolling table queries execute without locking contention under RCSI.
* **Acceptance Criteria**:
  - [ ] 100% test pass rate across all 5 technical utility modules.
* **Dependencies / Blockers**: [ISSUE-034](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-034-wave-2-base-web-http-rpc.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i uom,barcodes,bus,utm,resource
  ```

#### [ISSUE-036] Certify Data & Security Addons: base_import, auth_totp, base_sparse_field, attachment_indexation, social_media, web_tour
* **Issue File**: [.github/issues/ISSUE-036-wave-2-import-security-addons.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-036-wave-2-import-security-addons.md)
* **Labels**: `wave-2`, `cluster-2`, `data-security`, `qa`, `priority:high`
* **Target Codebase Files**: [odoo/addons/base_import](file:///Users/agarwalsh/git/odoo/odoo/addons/base_import), [odoo/addons/auth_totp](file:///Users/agarwalsh/git/odoo/odoo/addons/auth_totp), [odoo/addons/base_sparse_field](file:///Users/agarwalsh/git/odoo/odoo/addons/base_sparse_field), [odoo/addons/attachment_indexation](file:///Users/agarwalsh/git/odoo/odoo/addons/attachment_indexation), [odoo/addons/social_media](file:///Users/agarwalsh/git/odoo/odoo/addons/social_media), [odoo/addons/web_tour](file:///Users/agarwalsh/git/odoo/odoo/addons/web_tour)
* **User Story**:
  > As a Platform Security & Data Team, I need base_import, auth_totp (2FA), base_sparse_field, attachment_indexation, social_media, and web_tour certified on MSSQL so that CSV/Excel imports, multi-factor auth, and indexing execute cleanly.
* **Detailed Implementation Steps**:
  1. Test bulk CSV and XLSX data imports via `base_import`.
  2. Verify TOTP QR code generation and secret token verification in `auth_totp`.
  3. Validate sparse JSON column updates in `base_sparse_field`.
* **Acceptance Criteria**:
  - [ ] Bulk importing 10,000 partner records executes successfully without transaction timeout.
  - [ ] 100% test pass rate across all 6 target modules.
* **Dependencies / Blockers**: [ISSUE-035](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-035-wave-2-uom-barcodes-bus-utm.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i base_import,auth_totp,base_sparse_field,attachment_indexation,social_media,web_tour
  ```

#### [ISSUE-037] Wave 2 Milestone Exit Review & Schema Migration Parity Sign-Off
* **Issue File**: [.github/issues/ISSUE-037-wave-2-milestone-sign-off.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-037-wave-2-milestone-sign-off.md)
* **Labels**: `wave-2`, `cluster-2`, `governance`, `tpm`, `priority:critical`
* **Target Codebase Files**: [odoo/addons/base](file:///Users/agarwalsh/git/odoo/odoo/addons/base)
* **User Story**:
  > As Lead Technical Program Manager, I need to sign off on Milestone 3 Wave 2 certification after validating that all 25 Cluster 2 Foundation & Utility modules execute with 100% green tests.
* **Detailed Implementation Steps**:
  1. Execute consolidated Wave 2 test suite on Podman CI.
  2. Verify zero schema anomalies or foreign key constraint mismatches.
* **Acceptance Criteria**:
  - [ ] 100% green test pass rate across all 25 Wave 2 modules.
* **Dependencies / Blockers**: [ISSUE-034](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-034-wave-2-base-web-http-rpc.md), [ISSUE-035](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-035-wave-2-uom-barcodes-bus-utm.md), [ISSUE-036](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-036-wave-2-import-security-addons.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i base,web,uom,barcodes,bus,utm,resource,base_import,auth_totp,base_sparse_field,attachment_indexation,social_media,web_tour,http_routing
  ```

### Epic 8: Wave 3 Certification (Cluster 3: Communication & Messaging - ~15 modules)

#### [ISSUE-038] Certify Mail & Chatter Core: mail, mail_bot, mail_plugin
* **Issue File**: [.github/issues/ISSUE-038-wave-3-mail-chatter-core.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-038-wave-3-mail-chatter-core.md)
* **Labels**: `wave-3`, `cluster-3`, `messaging`, `qa`, `priority:critical`
* **Target Codebase Files**: [odoo/addons/mail](file:///Users/agarwalsh/git/odoo/odoo/addons/mail), [odoo/addons/mail_bot](file:///Users/agarwalsh/git/odoo/odoo/addons/mail_bot), [odoo/addons/mail_plugin](file:///Users/agarwalsh/git/odoo/odoo/addons/mail_plugin)
* **User Story**:
  > As a Communications Engineering Team, I need mail, mail_bot, and mail_plugin certified on MSSQL so that chatter message threads, follower notifications, subtype filtering, and bot automated responses operate flawlessly.
* **Detailed Implementation Steps**:
  1. Execute `mail` test suite including message tracking, activity scheduling, and alias routing.
  2. Verify that `mail_message` queries with parent thread joins execute efficiently.
* **Acceptance Criteria**:
  - [ ] 100% test pass rate across `mail`, `mail_bot`, and `mail_plugin`.
  - [ ] Posting messages, attaching documents, and following records operates cleanly.
* **Dependencies / Blockers**: [ISSUE-037](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-037-wave-2-milestone-sign-off.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i mail,mail_bot,mail_plugin
  ```

#### [ISSUE-039] Certify Communications Channels: sms, snailmail, fetchmail, digest, partner_autocomplete, phone_validation
* **Issue File**: [.github/issues/ISSUE-039-wave-3-sms-channels.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-039-wave-3-sms-channels.md)
* **Labels**: `wave-3`, `cluster-3`, `messaging`, `qa`, `priority:high`
* **Target Codebase Files**: [odoo/addons/sms](file:///Users/agarwalsh/git/odoo/odoo/addons/sms), [odoo/addons/snailmail](file:///Users/agarwalsh/git/odoo/odoo/addons/snailmail), [odoo/addons/fetchmail](file:///Users/agarwalsh/git/odoo/odoo/addons/fetchmail), [odoo/addons/digest](file:///Users/agarwalsh/git/odoo/odoo/addons/digest), [odoo/addons/partner_autocomplete](file:///Users/agarwalsh/git/odoo/odoo/addons/partner_autocomplete), [odoo/addons/phone_validation](file:///Users/agarwalsh/git/odoo/odoo/addons/phone_validation)
* **User Story**:
  > As an Omnichannel Messaging Team, I need sms, snailmail, fetchmail, digest, partner_autocomplete, and phone_validation certified on MSSQL so that SMS dispatching, POP/IMAP fetchmail ingestion, digest emails, and partner lookups operate reliably.
* **Detailed Implementation Steps**:
  1. Run unit test suites for SMS queues, digest generation cron jobs, and phone formatting.
* **Acceptance Criteria**:
  - [ ] 100% test pass rate across all 6 communication channel modules.
* **Dependencies / Blockers**: [ISSUE-038](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-038-wave-3-mail-chatter-core.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i sms,snailmail,fetchmail,digest,partner_autocomplete,phone_validation
  ```

#### [ISSUE-040] Heavy Attachment Streaming & Varbinary Stress Testing
* **Issue File**: [.github/issues/ISSUE-040-wave-3-varbinary-stress-test.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-040-wave-3-varbinary-stress-test.md)
* **Labels**: `wave-3`, `cluster-3`, `performance`, `qa`, `priority:high`
* **Target Codebase Files**: [odoo/addons/base/models/ir_attachment.py](file:///Users/agarwalsh/git/odoo/odoo/addons/base/models/ir_attachment.py), [odoo/addons/mail](file:///Users/agarwalsh/git/odoo/odoo/addons/mail)
* **User Story**:
  > As a Media Storage System, I need heavy attachment streaming (VARBINARY(MAX)) stress tested with concurrent multi-megabyte document uploads and downloads to certify zero memory leakage or stream corruption.
* **Detailed Implementation Steps**:
  1. Construct benchmark script uploading 500 concurrent PDF/Image attachments ranging from 100KB to 20MB.
  2. Verify memory footprint of Odoo worker process remains <= 8 MB overhead per worker.
* **Acceptance Criteria**:
  - [ ] All 500 binary streams verify SHA256 integrity.
  - [ ] No MemoryError or connection drop during heavy binary payload ingestion.
* **Dependencies / Blockers**: [ISSUE-016](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-016-large-binary-streaming-varbinary.md), [ISSUE-038](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-038-wave-3-mail-chatter-core.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i mail --test-tags=test_attachment
  ```

### Epic 9: Wave 4 Certification (Cluster 4: Leaf Business Apps - 366 modules)

#### [ISSUE-041] Certify Fleet, Survey & Event Management Verticals
* **Issue File**: [.github/issues/ISSUE-041-wave-4-fleet-survey-event.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-041-wave-4-fleet-survey-event.md)
* **Labels**: `wave-4`, `cluster-4`, `leaf-apps`, `qa`, `priority:high`
* **Target Codebase Files**: [odoo/addons/fleet](file:///Users/agarwalsh/git/odoo/odoo/addons/fleet), [odoo/addons/survey](file:///Users/agarwalsh/git/odoo/odoo/addons/survey), [odoo/addons/event](file:///Users/agarwalsh/git/odoo/odoo/addons/event)
* **User Story**:
  > As a Business Applications Team, I need fleet (vehicle management), survey (feedback/certifications), and event (ticketing/registration) certified green on SQL Server 2022.
* **Detailed Implementation Steps**:
  1. Execute unit test suites for `fleet`, `survey`, and `event`.
  2. Validate survey question logic and event ticket registration flows.
* **Acceptance Criteria**:
  - [ ] 100% test pass rate across `fleet`, `survey`, and `event`.
* **Dependencies / Blockers**: [ISSUE-038](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-038-wave-3-mail-chatter-core.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i fleet,survey,event
  ```

#### [ISSUE-042] Certify HR & Expense Verticals: hr, hr_expense, hr_holidays, hr_contract
* **Issue File**: [.github/issues/ISSUE-042-wave-4-hr-expense-verticals.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-042-wave-4-hr-expense-verticals.md)
* **Labels**: `wave-4`, `cluster-4`, `leaf-apps`, `qa`, `priority:high`
* **Target Codebase Files**: [odoo/addons/hr](file:///Users/agarwalsh/git/odoo/odoo/addons/hr), [odoo/addons/hr_expense](file:///Users/agarwalsh/git/odoo/odoo/addons/hr_expense), [odoo/addons/hr_holidays](file:///Users/agarwalsh/git/odoo/odoo/addons/hr_holidays), [odoo/addons/hr_contract](file:///Users/agarwalsh/git/odoo/odoo/addons/hr_contract)
* **User Story**:
  > As an HR Applications Team, I need hr (employee directory), hr_expense (expense reports), hr_holidays (time off), and hr_contract certified green on MSSQL.
* **Detailed Implementation Steps**:
  1. Execute test suites for employee lifecycle, leave allocation, and expense submission workflows.
* **Acceptance Criteria**:
  - [ ] 100% test pass rate across `hr`, `hr_expense`, `hr_holidays`, and `hr_contract`.
* **Dependencies / Blockers**: [ISSUE-041](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-041-wave-4-fleet-survey-event.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i hr,hr_expense,hr_holidays,hr_contract
  ```

#### [ISSUE-043] Certify Project & Task Management Verticals: project, project_todo
* **Issue File**: [.github/issues/ISSUE-043-wave-4-project-task-management.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-043-wave-4-project-task-management.md)
* **Labels**: `wave-4`, `cluster-4`, `leaf-apps`, `qa`, `priority:high`
* **Target Codebase Files**: [odoo/addons/project](file:///Users/agarwalsh/git/odoo/odoo/addons/project), [odoo/addons/project_todo](file:///Users/agarwalsh/git/odoo/odoo/addons/project_todo)
* **User Story**:
  > As a Project Management Team, I need project and project_todo certified on MSSQL so that kanban stages, task dependencies, burndown charts, and timesheets operate seamlessly.
* **Detailed Implementation Steps**:
  1. Execute test suites for `project` task creation, stage transitions, and subtask trees.
* **Acceptance Criteria**:
  - [ ] 100% test pass rate across `project` and `project_todo`.
* **Dependencies / Blockers**: [ISSUE-042](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-042-wave-4-hr-expense-verticals.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i project,project_todo
  ```

#### [ISSUE-044] Batch Certification Harness for Remaining 350+ Leaf Addons
* **Issue File**: [.github/issues/ISSUE-044-wave-4-batch-leaf-addons.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-044-wave-4-batch-leaf-addons.md)
* **Labels**: `wave-4`, `cluster-4`, `leaf-apps`, `qa`, `priority:high`
* **Target Codebase Files**: [addons](file:///Users/agarwalsh/git/odoo/addons)
* **User Story**:
  > As Lead TPM & QA Lead, I need an automated parallelized batch test harness executing across all remaining 350+ leaf business addons to guarantee zero regressions across the broader ecosystem.
* **Detailed Implementation Steps**:
  1. Partition 350+ leaf addons into 8 parallel CI matrix test runners.
  2. Execute automated test runs against Podman SQL Server 2022 containers.
  3. Aggregate results and triage any isolated failures.
* **Acceptance Criteria**:
  - [ ] 100% green test execution across all 366 Cluster 4 leaf modules.
* **Dependencies / Blockers**: [ISSUE-041](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-041-wave-4-fleet-survey-event.md), [ISSUE-042](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-042-wave-4-hr-expense-verticals.md), [ISSUE-043](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-043-wave-4-project-task-management.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i fleet,survey,event,hr,project
  ```

### Epic 10: Wave 5 Certification (Cluster 5: Enterprise Transactional Suite - 25 modules)

#### [ISSUE-045] Certify Financial & Invoicing Suite: account, account_payment, account_edi
* **Issue File**: [.github/issues/ISSUE-045-wave-5-financial-accounting-suite.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-045-wave-5-financial-accounting-suite.md)
* **Labels**: `wave-5`, `cluster-5`, `accounting`, `qa`, `priority:critical`
* **Target Codebase Files**: [odoo/addons/account](file:///Users/agarwalsh/git/odoo/odoo/addons/account), [odoo/addons/account_payment](file:///Users/agarwalsh/git/odoo/odoo/addons/account_payment), [odoo/addons/account_edi](file:///Users/agarwalsh/git/odoo/odoo/addons/account_edi)
* **User Story**:
  > As a Financial Engineering Team, I need account (General Ledger, Invoicing, Journal Entries), account_payment (payment reconciliation), and account_edi (electronic invoicing) certified on MSSQL with 100% balance consistency and exact decimal rounding.
* **Detailed Implementation Steps**:
  1. Execute comprehensive accounting test suite: journal posting, tax computations, multi-currency valuation, credit notes, and bank reconciliation.
  2. Validate that `account_move_line` queries with balance aggregations compute accurately.
* **Acceptance Criteria**:
  - [ ] 100% test pass rate across `account`, `account_payment`, `account_edi`.
  - [ ] Balanced debit/credit enforcement verified with zero rounding divergence.
* **Dependencies / Blockers**: [ISSUE-044](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-044-wave-4-batch-leaf-addons.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i account,account_payment,account_edi
  ```

#### [ISSUE-046] Certify Sales & Purchase Order Pipeline: sale, purchase, sale_management, purchase_stock
* **Issue File**: [.github/issues/ISSUE-046-wave-5-sales-purchase-pipeline.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-046-wave-5-sales-purchase-pipeline.md)
* **Labels**: `wave-5`, `cluster-5`, `sales-purchase`, `qa`, `priority:critical`
* **Target Codebase Files**: [odoo/addons/sale](file:///Users/agarwalsh/git/odoo/odoo/addons/sale), [odoo/addons/purchase](file:///Users/agarwalsh/git/odoo/odoo/addons/purchase), [odoo/addons/sale_management](file:///Users/agarwalsh/git/odoo/odoo/addons/sale_management), [odoo/addons/purchase_stock](file:///Users/agarwalsh/git/odoo/odoo/addons/purchase_stock)
* **User Story**:
  > As a Sales & Procurement Team, I need sale and purchase certified on MSSQL so that quotation lifecycles, RFQs, purchase orders, dropshipping, and automated invoice creation function seamlessly.
* **Detailed Implementation Steps**:
  1. Test end-to-end sales flow: Quotation -> Sale Order -> Delivery -> Invoice -> Payment.
  2. Test purchase flow: RFQ -> PO -> Receipt -> Vendor Bill.
* **Acceptance Criteria**:
  - [ ] 100% test pass rate across `sale`, `purchase`, `sale_management`, and `purchase_stock`.
* **Dependencies / Blockers**: [ISSUE-045](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-045-wave-5-financial-accounting-suite.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i sale,purchase,sale_management,purchase_stock
  ```

#### [ISSUE-047] Certify Inventory & Quant Concurrency: stock, stock_account, stock_delivery
* **Issue File**: [.github/issues/ISSUE-047-wave-5-inventory-quant-concurrency.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-047-wave-5-inventory-quant-concurrency.md)
* **Labels**: `wave-5`, `cluster-5`, `inventory`, `concurrency`, `priority:critical`
* **Target Codebase Files**: [odoo/addons/stock](file:///Users/agarwalsh/git/odoo/odoo/addons/stock), [odoo/addons/stock_account](file:///Users/agarwalsh/git/odoo/odoo/addons/stock_account), [odoo/addons/stock_delivery](file:///Users/agarwalsh/git/odoo/odoo/addons/stock_delivery)
* **User Story**:
  > As an Inventory Architecture Team, I need stock quant reservations (WITH (UPDLOCK, ROWLOCK, READPAST)), FIFO/AVCO inventory valuation, and multi-warehouse transfers certified under concurrent worker load without deadlocks or stock overselling.
* **Detailed Implementation Steps**:
  1. Execute `stock` test suite: picking validation, scrap moves, wave pickings, lot/serial tracking.
  2. Verify that concurrent stock reservations execute via `READPAST` table hints without contention.
* **Acceptance Criteria**:
  - [ ] 100% test pass rate across `stock`, `stock_account`, and `stock_delivery`.
  - [ ] Real-time inventory valuation journal entries posted with exact financial precision.
* **Dependencies / Blockers**: [ISSUE-010](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-010-table-lock-hint-injection.md), [ISSUE-046](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-046-wave-5-sales-purchase-pipeline.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i stock,stock_account,stock_delivery
  ```

#### [ISSUE-048] Certify Manufacturing & Bill of Materials: mrp, mrp_account, mrp_subcontracting
* **Issue File**: [.github/issues/ISSUE-048-wave-5-manufacturing-bom.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-048-wave-5-manufacturing-bom.md)
* **Labels**: `wave-5`, `cluster-5`, `manufacturing`, `qa`, `priority:critical`
* **Target Codebase Files**: [odoo/addons/mrp](file:///Users/agarwalsh/git/odoo/odoo/addons/mrp), [odoo/addons/mrp_account](file:///Users/agarwalsh/git/odoo/odoo/addons/mrp_account), [odoo/addons/mrp_subcontracting](file:///Users/agarwalsh/git/odoo/odoo/addons/mrp_subcontracting)
* **User Story**:
  > As a Manufacturing Applications Team, I need mrp, mrp_account, and mrp_subcontracting certified on MSSQL so that multi-level Bills of Materials (BOM), work orders, routing operations, and manufacturing cost absorption execute cleanly.
* **Detailed Implementation Steps**:
  1. Execute test suites for production order creation, component consumption, work center tracking, and unbuild orders.
* **Acceptance Criteria**:
  - [ ] 100% test pass rate across `mrp`, `mrp_account`, and `mrp_subcontracting`.
* **Dependencies / Blockers**: [ISSUE-047](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-047-wave-5-inventory-quant-concurrency.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i mrp,mrp_account,mrp_subcontracting
  ```

#### [ISSUE-049] Certify Point of Sale & Real-Time Ticket Concurrency: point_of_sale, pos_sale, pos_discount
* **Issue File**: [.github/issues/ISSUE-049-wave-5-pos-concurrency.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-049-wave-5-pos-concurrency.md)
* **Labels**: `wave-5`, `cluster-5`, `pos`, `concurrency`, `priority:critical`
* **Target Codebase Files**: [odoo/addons/point_of_sale](file:///Users/agarwalsh/git/odoo/odoo/addons/point_of_sale), [odoo/addons/pos_sale](file:///Users/agarwalsh/git/odoo/odoo/addons/pos_sale), [odoo/addons/pos_discount](file:///Users/agarwalsh/git/odoo/odoo/addons/pos_discount)
* **User Story**:
  > As a Retail & POS Platform Team, I need point_of_sale, pos_sale, and pos_discount certified on MSSQL so that high-frequency POS session cash control, offline order synchronization, customer invoice creation, and payment closing operate reliably.
* **Detailed Implementation Steps**:
  1. Execute POS unit tests and integration tests for session openings, order syncing, and payment settlements.
* **Acceptance Criteria**:
  - [ ] 100% test pass rate across `point_of_sale`, `pos_sale`, and `pos_discount`.
* **Dependencies / Blockers**: [ISSUE-045](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-045-wave-5-financial-accounting-suite.md), [ISSUE-047](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-047-wave-5-inventory-quant-concurrency.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql -i point_of_sale,pos_sale,pos_discount
  ```

#### [ISSUE-050] Wave 5 Multi-Worker Concurrency Load Test & Deadlock-Free Sign-Off
* **Issue File**: [.github/issues/ISSUE-050-wave-5-multiworker-load-test.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-050-wave-5-multiworker-load-test.md)
* **Labels**: `wave-5`, `cluster-5`, `concurrency`, `load-testing`, `priority:critical`
* **Target Codebase Files**: [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py), [odoo/addons/account](file:///Users/agarwalsh/git/odoo/odoo/addons/account), [odoo/addons/stock](file:///Users/agarwalsh/git/odoo/odoo/addons/stock)
* **User Story**:
  > As Lead Technical Program Manager & Lead Architect, I need a simulated high-concurrency multi-worker load test (100 simultaneous workers executing sales, invoice posting, stock picking, and POS checkout) to certify zero deadlocks, zero lock timeouts, and zero lost updates on SQL Server 2022.
* **Detailed Implementation Steps**:
  1. Deploy 16 Odoo prefork worker processes against SQL Server 2022 on Podman.
  2. Run Locust/JMeter concurrency script firing 50,000 mixed transactional operations over 30 minutes.
  3. Monitor TempDB version store, lock escalation events (`sys.dm_tran_locks`), and error logs.
* **Acceptance Criteria**:
  - [ ] Zero deadlocks (MSSQL Error 1205) or lock timeouts (MSSQL Error 1222).
  - [ ] 100% data consistency verified across General Ledger and Stock Quants.
  - [ ] Formal sign-off on Wave 5 Enterprise Transactional Suite.
* **Dependencies / Blockers**: [ISSUE-045](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-045-wave-5-financial-accounting-suite.md), [ISSUE-046](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-046-wave-5-sales-purchase-pipeline.md), [ISSUE-047](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-047-wave-5-inventory-quant-concurrency.md), [ISSUE-048](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-048-wave-5-manufacturing-bom.md), [ISSUE-049](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-049-wave-5-pos-concurrency.md)
* **Verification / Test Command**:
  ```bash
  python3 odoo-bin --workers=8 --db_backend=mssql -i account,sale,stock,mrp,point_of_sale
  ```

### Epic 11: Enterprise Security, Podman CI Pipeline & High Availability

#### [ISSUE-051] Podman Container Infrastructure & Compose Configuration
* **Issue File**: [.github/issues/ISSUE-051-podman-container-infrastructure.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-051-podman-container-infrastructure.md)
* **Labels**: `infrastructure`, `podman`, `devops`, `ci-cd`, `priority:critical`
* **Target Codebase Files**: `podman-compose.yml`, `setup/podman_mssql.sh`
* **User Story**:
  > As a DevOps Engineer / Developer, I need Podman container scripts and podman-compose.yml running mcr.microsoft.com/mssql/server:2022-latest with automatic RCSI initialization so that every developer and CI runner can spin up an identical test environment with a single command.
* **Detailed Implementation Steps**:
  1. Create `podman-compose.yml` declaring `mssql` service with port 1433, SA password, and persistent volume.
  2. Create startup helper script `setup/podman_mssql.sh` checking container health and executing RCSI enablement script via `sqlcmd`.
* **Acceptance Criteria**:
  - [ ] Running `podman-compose up -d` brings up healthy SQL Server 2022 instance within 15 seconds.
  - [ ] Database `test_odoo_mssql` is provisioned with RCSI and Snapshot Isolation enabled.
* **Dependencies / Blockers**: None
* **Verification / Test Command**:
  ```bash
  podman run -d --name odoo-mssql-2022 -e "ACCEPT_EULA=Y" -e "MSSQL_SA_PASSWORD=StrongPassword!123" -p 1433:1433 mcr.microsoft.com/mssql/server:2022-latest
  ```

#### [ISSUE-052] Containerized CI Workflow Definition for Wave-Based Matrix Execution
* **Issue File**: [.github/issues/ISSUE-052-containerized-ci-workflow-matrix.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-052-containerized-ci-workflow-matrix.md)
* **Labels**: `ci-cd`, `github-actions`, `devops`, `priority:critical`
* **Target Codebase Files**: `.github/workflows/mssql_wave_ci.yml`
* **User Story**:
  > As a Release Engineer, I need GitHub Actions / GitLab CI workflows configured to spin up SQL Server 2022 via Podman and execute the 5 migration waves in parallel matrix stages so that PRs are gated against test regressions.
* **Detailed Implementation Steps**:
  1. Create workflow `.github/workflows/mssql_wave_ci.yml`.
  2. Define matrix jobs: `wave-1-kernel`, `wave-2-foundation`, `wave-3-messaging`, `wave-4-verticals`, `wave-5-enterprise`.
  3. Cache Python virtual environment and ODBC driver libraries.
* **Acceptance Criteria**:
  - [ ] Automated CI pipeline executes and passes all 5 wave stages on every pull request.
  - [ ] Test failure in any module blocks PR merge.
* **Dependencies / Blockers**: [ISSUE-051](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-051-podman-container-infrastructure.md)
* **Verification / Test Command**:
  ```bash
  gh workflow run mssql_wave_ci.yml
  ```

#### [ISSUE-053] Read Replica Connection Pool & AG Routing
* **Issue File**: [.github/issues/ISSUE-053-read-replica-pool-ag-routing.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-053-read-replica-pool-ag-routing.md)
* **Labels**: `high-availability`, `read-replica`, `scaling`, `priority:high`
* **Target Codebase Files**: [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py), [odoo/tools/config.py](file:///Users/agarwalsh/git/odoo/odoo/tools/config.py)
* **User Story**:
  > As an Enterprise Scaling Architect, I need read-only queries (cr.readonly == True) routed to secondary Always On Availability Group replicas via ApplicationIntent=ReadOnly connection pools so that enterprise reporting workloads do not impact OLTP write throughput.
* **Detailed Implementation Steps**:
  1. In `odoo/sql_db.py`, create `_Pool_readonly` instance configured with `ApplicationIntent=ReadOnly` and `MultiSubnetFailover=Yes`.
  2. In `odoo/http.py` and ORM query dispatcher, borrow read-only cursor for pure read requests.
* **Acceptance Criteria**:
  - [ ] Read-only cursors connect successfully to secondary replica listener endpoints.
  - [ ] Write attempts on read-only cursors raise descriptive `ReadOnlyError`.
* **Dependencies / Blockers**: [ISSUE-002](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-002-mssql-connection-pool-pyodbc.md)
* **Verification / Test Command**:
  ```bash
  python3 -c "import odoo; odoo.tools.config['db_backend']='mssql'; cr=odoo.sql_db.db_connect('test_odoo_mssql', readonly=True).cursor(); print('Read-only Cursor Connected')"
  ```

#### [ISSUE-054] Enterprise Authentication: Microsoft Entra ID & Kerberos Integration
* **Issue File**: [.github/issues/ISSUE-054-enterprise-auth-entra-id-kerberos.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-054-enterprise-auth-entra-id-kerberos.md)
* **Labels**: `security`, `enterprise-auth`, `azure-ad`, `kerberos`, `priority:high`
* **Target Codebase Files**: [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py), [odoo/tools/config.py](file:///Users/agarwalsh/git/odoo/odoo/tools/config.py)
* **User Story**:
  > As an Enterprise Security Officer, I need Odoo to authenticate to SQL Server / Azure SQL via Microsoft Entra ID (Managed Identity / Service Principal) and Windows Integrated Kerberos (GSSAPI) without hardcoded database passwords.
* **Detailed Implementation Steps**:
  1. In `build_mssql_connection_string()` in `odoo/sql_db.py`:
  2.   - Add support for `mssql_auth_mode = 'azure_msi'` (`Authentication=ActiveDirectoryMsi`).
  3.   - Add support for `mssql_auth_mode = 'azure_service_principal'` (`Authentication=ActiveDirectoryServicePrincipal`).
  4.   - Add support for `mssql_auth_mode = 'integrated'` (`Trusted_Connection=Yes`).
* **Acceptance Criteria**:
  - [ ] Passwordless authentication succeeds in Azure VM / AKS environments using Managed Identity.
  - [ ] TLS 1.3 encryption is strictly enforced.
* **Dependencies / Blockers**: [ISSUE-002](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-002-mssql-connection-pool-pyodbc.md)
* **Verification / Test Command**:
  ```bash
  python3 -c "import odoo; odoo.tools.config['mssql_auth_mode']='sql'; print('Auth Mode Configured')"
  ```

#### [ISSUE-055] Performance Benchmark Suite & P95 OLTP Latency Sign-Off
* **Issue File**: [.github/issues/ISSUE-055-performance-benchmark-sla.md](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-055-performance-benchmark-sla.md)
* **Labels**: `performance`, `benchmarks`, `sla`, `sign-off`, `priority:critical`
* **Target Codebase Files**: `setup/benchmark_oltp.py`
* **User Story**:
  > As Lead Technical Program Manager & Principal Architect, I need comprehensive OLTP transaction benchmarks executed against PostgreSQL 16 and SQL Server 2022 under identical hardware to certify that P95 transaction latency on MSSQL is within <= 5% variance.
* **Detailed Implementation Steps**:
  1. Author automated benchmark suite `setup/benchmark_oltp.py` measuring P50, P90, P95, P99 latencies for:
  2.   - 10,000 Sales Order Confirmations (`sale.order.action_confirm()`)
  3.   - 10,000 Customer Invoice Postings (`account.move.action_post()`)
  4.   - 10,000 Inventory Quant Transfers (`stock.picking.button_validate()`)
  5.   - 50,000 POS Ticket Checkouts (`pos.order.create()`)
  6. Compute variance between PostgreSQL 16 and SQL Server 2022.
  7. Produce formal Performance Certification Sign-Off document.
* **Acceptance Criteria**:
  - [ ] P95 latency variance between MSSQL 2022 and PG 16 <= 5.0%.
  - [ ] Sustained throughput >= 1,200 req/s per 16-core app server node.
  - [ ] Formal PRD Acceptance Sign-Off completed.
* **Dependencies / Blockers**: [ISSUE-050](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-050-wave-5-multiworker-load-test.md), [ISSUE-052](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-052-containerized-ci-workflow-matrix.md)
* **Verification / Test Command**:
  ```bash
  python3 setup/benchmark_oltp.py --db_backend=mssql --iterations=10000
  ```

---

## 4. Dependency Matrix & Critical Path Analysis

The following Mermaid dependency graph illustrates the critical path across all 11 Epics and 55 Granular User Stories:

```mermaid
graph TD
    classDef driver fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    classDef ast fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px;
    classDef types fill:#e8f5e9,stroke:#388e3c,stroke-width:2px;
    classDef ddl fill:#fff3e0,stroke:#f57c00,stroke-width:2px;
    classDef lifecycle fill:#ede7f6,stroke:#512da8,stroke-width:2px;
    classDef wave1 fill:#e0f2f1,stroke:#00796b,stroke-width:2px;
    classDef wave2 fill:#f1f8e9,stroke:#689f38,stroke-width:2px;
    classDef wave3 fill:#e0f7fa,stroke:#0097a7,stroke-width:2px;
    classDef wave4 fill:#fff8e1,stroke:#ffa000,stroke-width:2px;
    classDef wave5 fill:#ffebee,stroke:#d32f2f,stroke-width:2px;
    classDef infra fill:#eceff1,stroke:#455a64,stroke-width:2px;

    %% Epic 1 & Infra Prereqs
    I051["ISSUE-051: Podman Compose Setup"]:::infra --> I001["ISSUE-001: BaseCursor & BasePool"]:::driver
    I001 --> I002["ISSUE-002: MSSQLConnectionPool & DSN"]:::driver
    I002 --> I003["ISSUE-003: MSSQLCursor & Params"]:::driver
    I003 --> I004["ISSUE-004: Savepoint & Transactions"]:::driver
    I003 --> I005["ISSUE-005: Normalized Diagnostics"]:::driver
    I003 --> I006["ISSUE-006: cr.now() & Isolation"]:::driver
    I002 --> I053["ISSUE-053: Read Replica Pool"]:::infra
    I002 --> I054["ISSUE-054: Entra ID Auth"]:::infra

    %% Epic 2: AST Compiler
    I001 --> I007["ISSUE-007: Pluggable DialectCompiler"]:::ast
    I007 --> I008["ISSUE-008: Pagination OFFSET FETCH"]:::ast
    I007 --> I009["ISSUE-009: ID Ordering OPENJSON"]:::ast
    I007 --> I010["ISSUE-010: Table Lock Hint Injection"]:::ast
    I007 --> I011["ISSUE-011: Upsert MERGE WITH HOLDLOCK"]:::ast
    I007 --> I012["ISSUE-012: DML Returning OUTPUT"]:::ast
    I007 --> I013["ISSUE-013: Domain AST Collation LIKE"]:::ast

    %% Epic 3: Data Types
    I001 --> I014["ISSUE-014: DataType Mapping Matrix"]:::types
    I014 --> I015["ISSUE-015: JSON Translation Subsystem"]:::types
    I003 --> I016["ISSUE-016: Varbinary Streaming"]:::types
    I013 --> I017["ISSUE-017: Collation & unaccent()"]:::types
    I014 --> I018["ISSUE-018: Datetime2(6) UTC"]:::types

    %% Epic 4: DDL
    I001 --> I019["ISSUE-019: Catalog Reflection SPI"]:::ddl
    I019 --> I020["ISSUE-020: Table & Column DDL"]:::ddl
    I020 --> I021["ISSUE-021: Index & Filtered DDL"]:::ddl
    I020 --> I022["ISSUE-022: Sequence Object DDL"]:::ddl
    I022 --> I023["ISSUE-023: base_data.sql Refactor"]:::ddl
    I020 --> I024["ISSUE-024: Disable Lock Escalation"]:::ddl

    %% Epic 5: Database Lifecycle
    I002 --> I025["ISSUE-025: DB Create with RCSI"]:::lifecycle
    I025 --> I026["ISSUE-026: Single User & Drop"]:::lifecycle
    I025 --> I027["ISSUE-027: DB Cloning Engine"]:::lifecycle
    I025 --> I028["ISSUE-028: Native .bak Backup/Restore"]:::lifecycle
    I025 --> I029["ISSUE-029: DB Introspection Probe"]:::lifecycle

    %% Wave 1 Certification
    I004 & I005 & I006 & I008 & I009 & I011 & I012 & I014 & I015 & I016 & I018 & I020 & I021 & I022 & I023 & I025 --> I030["ISSUE-030: Wave 1 Kernel Convert/Group"]:::wave1
    I030 --> I031["ISSUE-031: Wave 1 Access/Inherits"]:::wave1
    I031 --> I032["ISSUE-032: Wave 1 Search/Translations"]:::wave1
    I030 & I031 & I032 --> I033["ISSUE-033: Wave 1 Quality Gate Sign-Off"]:::wave1

    %% Wave 2 Certification
    I033 --> I034["ISSUE-034: Wave 2 base & web"]:::wave2
    I034 --> I035["ISSUE-035: Wave 2 uom/barcodes/bus"]:::wave2
    I035 --> I036["ISSUE-036: Wave 2 Import & 2FA"]:::wave2
    I034 & I035 & I036 --> I037["ISSUE-037: Wave 2 Milestone Sign-Off"]:::wave2

    %% Wave 3 Certification
    I037 --> I038["ISSUE-038: Wave 3 Mail & Chatter"]:::wave3
    I038 --> I039["ISSUE-039: Wave 3 SMS/Channels"]:::wave3
    I016 & I038 --> I040["ISSUE-040: Wave 3 Varbinary Stress"]:::wave3

    %% Wave 4 Certification
    I038 --> I041["ISSUE-041: Wave 4 Fleet/Survey/Event"]:::wave4
    I041 --> I042["ISSUE-042: Wave 4 HR & Expense"]:::wave4
    I042 --> I043["ISSUE-043: Wave 4 Project & Tasks"]:::wave4
    I041 & I042 & I043 --> I044["ISSUE-044: Wave 4 350+ Leaf Addons"]:::wave4

    %% Wave 5 Certification
    I044 --> I045["ISSUE-045: Wave 5 Accounting Suite"]:::wave5
    I045 --> I046["ISSUE-046: Wave 5 Sales & Purchase"]:::wave5
    I010 & I024 & I046 --> I047["ISSUE-047: Wave 5 Stock & Quants"]:::wave5
    I047 --> I048["ISSUE-048: Wave 5 MRP & Production"]:::wave5
    I045 & I047 --> I049["ISSUE-049: Wave 5 Point of Sale"]:::wave5
    I045 & I046 & I047 & I048 & I049 --> I050["ISSUE-050: Wave 5 Multi-Worker Load Sign-Off"]:::wave5

    %% Epic 11 & Milestone 6
    I051 --> I052["ISSUE-052: CI/CD Workflow Matrix"]:::infra
    I050 & I052 & I053 & I054 --> I055["ISSUE-055: Performance Benchmark & GA Sign-Off"]:::infra
```

---

## 5. Risk Management & Mitigation Register

| Risk ID | Risk Description | Severity | Likelihood | Impact Area | Mitigation Strategy & Safeguards | Owner |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **RSK-01** | **Shared Read Lock Contention on Default SQL Server READ COMMITTED**<br>MSSQL acquires `S` locks on read operations, causing catastrophic deadlocks with concurrent writers. | **CRITICAL** | High | ORM Concurrency / Throughput | **Mandate RCSI & Snapshot Isolation**: Database creation scripts and health checks strictly verify `is_read_committed_snapshot_on = 1` and `snapshot_isolation_state = 1`. Readers read from TempDB version store without blocking writers. | Lead Architect |
| **RSK-02** | **Trigger Conflict with DML OUTPUT Clause (MSSQL Error 334)**<br>Tables with audit/custom triggers fail when direct `OUTPUT` is invoked without `INTO`. | **HIGH** | Medium | ORM CRUD Layer (`models.py`) | **Table Variable Buffering**: AST compiler detects active table triggers from catalog and automatically formats output via `OUTPUT inserted.id INTO @temp_keys`. | Backend Lead |
| **RSK-03** | **Large Binary Streaming Truncation (>8KB Attachments)**<br>`pyodbc` truncates raw byte parameters exceeding 8,000 bytes unless explicitly wrapped. | **HIGH** | High | Media & Attachment System | **Mandatory pyodbc.Binary Wrapping**: `fields_binary.py` wraps all binary data in `pyodbc.Binary()`. Connection `maxwrite` buffer set to 1GB. | Backend Developer |
| **RSK-04** | **ANSI SQL Offset Pagination Missing Deterministic ORDER BY**<br>T-SQL `OFFSET...FETCH` throws syntax errors if `ORDER BY` is omitted. | **HIGH** | Medium | Search & Pagination (`query.py`) | **Deterministic Order Injection**: `MSSQLDialectCompiler` injects `ORDER BY [main_table].[id] ASC` or `ORDER BY (SELECT NULL)` whenever pagination is requested without `_order`. | Query Engine Lead |
| **RSK-05** | **Lock Escalation from Row Locks to Table Locks under High Concurrency**<br>MSSQL escalates to table lock when $>5,000$ row locks accumulate on a single table. | **HIGH** | Medium | Inventory & Accounting (`stock`, `account`) | **Explicit Lock Escalation Disabling**: Execute `ALTER TABLE <tbl> SET (LOCK_ESCALATION = DISABLE)` on high-volume tables (`stock_quant`, `account_move_line`, `mail_message`). | Lead DBA / Performance |
| **RSK-06** | **Case/Accent Sensitivity Divergence across Custom Collations**<br>Databases created with case-sensitive collations break domain `ilike` and unaccent assumptions. | **MEDIUM** | Medium | Text Search & Domains | **Standardized CI_AI Collation**: Standardize database provisioning on `Latin1_General_100_CI_AI_SC_UTF8`. Enforce check in `registry.py` with runtime warnings. | Lead DBA |
| **RSK-07** | **TempDB Allocation Bottleneck under Heavy Snapshot Isolation Workloads**<br>Heavy transactional writes generate significant row versions in TempDB. | **MEDIUM** | Medium | Database Performance / Storage | **TempDB Multi-File Configuration**: Document and script production sizing recommendations: 1 data file per CPU core, fast NVMe allocation, and aggressive autogrowth. | Lead DBA |
| **RSK-08** | **Driver Version Incompatibility on Alpine/ARM Container Environments**<br>ODBC Driver 18 proprietary binaries unavailable on some edge architectures. | **LOW** | Low | Developer Experience | **Secondary pymssql Driver Fallback**: Maintain `pymssql` driver adapter as secondary fallback for lightweight local developer environments while standardizing CI/Production on `pyodbc`. | DevOps Lead |

---

## 6. Program Quality Gates & Governance Checkpoints

```
[Quality Gate 1: Driver & AST Core] -> [Quality Gate 2: Wave 1 Kernel 100% Green] -> [Quality Gate 3: Wave 2 Foundation 100% Green]
                                                                                                    │
                                                                                                    ▼
[Quality Gate 6: GA & Latency SLA Parity] <- [Quality Gate 5: Wave 5 Concurrency Load] <- [Quality Gate 4: Wave 3 & 4 Verticals 100% Green]
```

1. **Gate 1 (Milestone 1 Exit)**: Core driver, AST query compiler, DDL introspection, and database lifecycle APIs unit-tested with 100% pass rate.
2. **Gate 2 (Wave 1 Exit)**: All 17 Cluster 1 kernel test modules execute 100% green against SQL Server 2022 on Podman.
3. **Gate 3 (Wave 2 Exit)**: All 25 Cluster 2 foundation modules (`base`, `web`, `uom`, `bus`) execute 100% green.
4. **Gate 4 (Wave 3 & 4 Exit)**: Communication suite (`mail`) and all 366 leaf business applications execute 100% green.
5. **Gate 5 (Wave 5 Exit)**: Enterprise suite (`account`, `sale`, `purchase`, `stock`, `mrp`, `point_of_sale`) certified under 100-worker concurrency without deadlocks.
6. **Gate 6 (Program Sign-Off)**: P95 transaction latency $\le 5\%$ variance relative to PostgreSQL 16 baseline; security audit and Entra ID integration approved.
