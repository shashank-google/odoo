# Product Requirements Document (PRD)
## Multi-Engine Database Support: PostgreSQL to Microsoft SQL Server (MSSQL) Migration for Odoo

| Metadata | Value |
| :--- | :--- |
| **Document Version** | 1.0.0-PROD |
| **Status** | Approved / Ready for Architectural Design |
| **Target Product** | Odoo Core Framework & Enterprise Ecosystem |
| **Author** | Principal Technical Product Manager |
| **Target Completion** | Q4 2026 / Release 20.0-MSSQL |
| **Associated Repositories** | [odoo](file:///Users/agarwalsh/git/odoo) |

---

## 1. Executive Summary & Strategic Objectives

### 1.1 Executive Summary
Odoo's foundational persistence layer has historically been tightly coupled with PostgreSQL. While PostgreSQL has provided an exceptionally rich feature set (JSONB, Table Inheritance, Trigram indexes, functional indexes, MVCC via `REPEATABLE READ`), enterprise adoption within Fortune 500, defense, government, and Microsoft-centric enterprise IT environments frequently mandates native compatibility with **Microsoft SQL Server (MSSQL)** and **Azure SQL Database / Managed Instance**.

This initiative defines the technical requirements to engineer a first-class, high-performance database dialect and abstraction layer within Odoo, enabling Odoo to run seamlessly against **Microsoft SQL Server (2019, 2022, and Azure SQL)** with zero degradation in business logic integrity, 100% public API compatibility, and query latency parity with PostgreSQL.

```
+-------------------------------------------------------------------------+
|                        Odoo Application Layer                           |
|       (Models, Views, Controllers, RPC API, Business Logic)           |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
|                        Odoo ORM Core Layer                              |
|   (odoo.orm.models, odoo.orm.fields, odoo.orm.domains, odoo.tools.query)|
+-------------------------------------------------------------------------+
                                    |
            +-----------------------+-----------------------+
            |                                               |
            v                                               v
+-----------------------+                       +-----------------------+
|  PostgreSQL Dialect   |                       |   SQL Server Dialect  |
|  - psycopg2 / psycopg3|                       |  - pyodbc / pymssql   |
|  - JSONB / RETURNING  |                       |  - JSON / OUTPUT      |
|  - FOR UPDATE SKIP LCK|                       |  - WITH (UPDLOCK,...) |
|  - C/pg_trgm collation|                       |  - SQL CI Collations  |
+-----------------------+                       +-----------------------+
            |                                               |
            v                                               v
+-----------------------+                       +-----------------------+
|      PostgreSQL       |                       |  Microsoft SQL Server |
|   (14, 15, 16, 17)    |                       | (2019, 2022, Azure SQL|
+-----------------------+                       +-----------------------+
```

### 1.2 Business & Market Drivers
1. **Enterprise Procurement Compliance**: Unlocking enterprise deals where IT policies strictly prohibit open-source database engines or require unified Microsoft Azure stack compliance.
2. **Azure Sovereign Cloud & FedRAMP Compliance**: Meeting strict federal and sovereign hosting requirements requiring Azure SQL Hyperscale with Transparent Data Encryption (TDE) and Microsoft Entra ID integration.
3. **Total Cost of Ownership (TCO) Consolidation**: Allowing existing Microsoft enterprise license agreements (EA) to absorb Odoo workloads without spinning up separate PostgreSQL database clusters.

### 1.3 Technical Drivers & Strategic Vision
1. **Dialect Abstraction without Overhead**: Decouple the low-level SQL generation in [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py), [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py), [odoo/orm/models.py](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py), and [odoo/orm/fields.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields.py) into pluggable database engines.
2. **Strict Semantic Preservation**: Guarantee identical transactional behavior, savepoint mechanics, row locking, and unaccented case-insensitive text searches.
3. **Single Codebase Maintainability**: Prevent branching of business modules; all standard and third-party modules (`base`, `account`, `sale`, `stock`, etc.) must execute unchanged against both engines.

### 1.4 High-Level Success Metrics & OKRs
* **OKR 1 (API & Test Compatibility)**: 100% pass rate across Odoo core test suite (`base`, `account`, `sale`, `purchase`, `stock`, `mrp`, `point_of_sale`) on SQL Server 2022.
* **OKR 2 (Performance Parity)**: P95 query execution time on standard transactional workloads (e.g., SO confirmation, invoice posting) on MSSQL within $\le 5\%$ variance relative to PostgreSQL 16.
* **OKR 3 (Zero Upstream Divergence)**: 0 alterations to public `@api.model`, `@api.depends`, `create()`, `write()`, `search()`, or `browse()` method signatures.

---

## 2. Scope & System Boundaries

### 2.1 In-Scope Components & Features
* **Database Driver & Pool**: Abstraction of [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) supporting `pyodbc` (ODBC Driver 18 for SQL Server) and `pymssql`, connection pooling, DSN parsing, and health check probes.
* **ORM Query Compilation**: Modernization of [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py) and [odoo/orm/domains.py](file:///Users/agarwalsh/git/odoo/odoo/orm/domains.py) to generate engine-specific SQL syntax for pagination, joins, and locking.
* **Schema DDL & Reflection Engine**: Refactoring [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py) and [odoo/orm/table_objects.py](file:///Users/agarwalsh/git/odoo/odoo/orm/table_objects.py) to target SQL Server system catalogs (`sys.tables`, `sys.columns`, `sys.indexes`, `sys.foreign_keys`).
* **Data Type Translation**: Dynamic mapping for `JSONB`, `BYTEA`, `BOOLEAN`, `TIMESTAMPTZ`, `VARCHAR`, and primary key sequences (`IDENTITY` / `SEQUENCE`).
* **Database Lifecycle Management**: Refactoring [odoo/service/db.py](file:///Users/agarwalsh/git/odoo/odoo/service/db.py) to manage database creation, duplication, dropping, backup (native `.bak` / BACPAC / zip), and restore.
* **Exception & Diagnostics Translation**: Normalization of MSSQL error numbers (e.g., 2627/2601 for unique violation, 547 for FK violation, 515 for NOT NULL violation) into standard Odoo exceptions (`ValidationError`, `UserError`, `LockError`).

### 2.2 Out-of-Scope Elements
* **Distributed Polyglot Multi-Database Configurations**: Splitting single Odoo instances across PG and MSSQL simultaneously (see Section 4 for detailed feasibility analysis).
* **Legacy SQL Server Support**: SQL Server 2016 and older versions are explicitly unsupported. Target baseline is SQL Server 2019 CU18+, SQL Server 2022, and Azure SQL.
* **Non-Relational Storage Backends**: No support for NoSQL or document engines (MongoDB, DynamoDB).

---

## 3. Key Constraints & Compatibility Requirements

### 3.1 100% Preservation of Public APIs, ORM Signatures & Business Logic
The public contract of Odoo's ORM must remain immutable:
1. **Recordset Operations**: All public methods on [odoo/orm/models.py](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py) (`search`, `search_read`, `read_group`, `create`, `write`, `unlink`, `flush_recordset`, `invalidate_recordset`, `lock`) must maintain signature and behavior parity.
2. **Field Definitions**: [odoo/orm/fields.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields.py) classes (`Char`, `Text`, `Integer`, `Float`, `Monetary`, `Boolean`, `Date`, `Datetime`, `Binary`, `Selection`, `Many2one`, `One2many`, `Many2many`, `Properties`) must retain all attributes (`compute`, `inverse`, `store`, `translate`, `company_dependent`).
3. **Domain Operators**: All domain leaves in [odoo/orm/domains.py](file:///Users/agarwalsh/git/odoo/odoo/orm/domains.py) and [odoo/osv/expression.py](file:///Users/agarwalsh/git/odoo/odoo/osv/expression.py) (`=`, `!=`, `in`, `not in`, `like`, `ilike`, `=like`, `=ilike`, `>`, `<`, `>=`, `<=`, `child_of`, `parent_of`, `any`) must execute with identical filtering logic.

---

### 3.2 Transaction Management, Isolation & Locking Semantics

#### 3.2.1 Isolation Levels & MVCC Parity
* **PostgreSQL Architecture**: Odoo configures cursors to use `REPEATABLE READ` (or `READ COMMITTED` with PostgreSQL's built-in Multi-Version Concurrency Control - MVCC), where readers do not block writers and writers do not block readers ([odoo/sql_db.py:L373](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py#L373)).
* **MSSQL Default Problem**: By default, SQL Server's `READ COMMITTED` uses shared read locks (`S` locks), causing read queries to block on concurrent writes, resulting in deadlocks and severe throughput collapse under Odoo's high-frequency concurrency model.
* **Mandatory Requirement**: All Odoo database instances on SQL Server must have **Read Committed Snapshot Isolation (RCSI)** and **Snapshot Isolation** enabled at the database level:
  ```sql
  ALTER DATABASE [odoo_db] SET READ_COMMITTED_SNAPSHOT ON WITH ROLLBACK IMMEDIATE;
  ALTER DATABASE [odoo_db] SET ALLOW_SNAPSHOT_ISOLATION ON;
  ```
* **Cursor Isolation Setting**: When borrowing connections from the pool in [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py), cursors must execute in `SNAPSHOT` isolation level (or `READ COMMITTED` under RCSI), providing point-in-time statement/transaction consistency matching PostgreSQL MVCC.

#### 3.2.2 Locking Semantics & Row Hints
Odoo uses explicit row locking in [odoo/orm/models.py:L5580-5620](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py#L5580-L5620) and [odoo/tools/sql.py:L676-709](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py#L676-L709) for sequence generation, stock reservations, and concurrency controls.

| PostgreSQL Syntax | MSSQL Equivalent Syntax | Context & Usage |
| :--- | :--- | :--- |
| `SELECT ... FOR UPDATE` | `SELECT ... FROM table WITH (UPDLOCK, ROWLOCK)` | Exclusive row lock on targeted records |
| `SELECT ... FOR UPDATE NOWAIT` | `SELECT ... FROM table WITH (UPDLOCK, ROWLOCK, NOWAIT)` | Immediate lock acquisition; raises lock timeout if busy |
| `SELECT ... FOR UPDATE SKIP LOCKED` | `SELECT ... FROM table WITH (UPDLOCK, ROWLOCK, READPAST)` | High-throughput queue / job consumption |
| `SELECT ... FOR NO KEY UPDATE SKIP LOCKED` | `SELECT ... FROM table WITH (UPDLOCK, ROWLOCK, READPAST)` | Foreign key referenced row updates |

> [!IMPORTANT]
> In PostgreSQL, lock directives are trailing query clauses (`FOR UPDATE SKIP LOCKED`). In SQL Server, lock directives are **table hints** applied directly to table references in the `FROM` / `JOIN` clause (`WITH (UPDLOCK, ROWLOCK, READPAST)`).
> The query generator in [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py) must support AST-level placement of table hints rather than string appending.

#### 3.2.3 Nested Transactions & Savepoint Semantics
* PostgreSQL provides native SQL `SAVEPOINT "<name>"`, `ROLLBACK TO SAVEPOINT "<name>"`, and `RELEASE SAVEPOINT "<name>"` ([odoo/sql_db.py:L87-131](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py#L87-L131)).
* MSSQL supports `SAVE TRANSACTION <savepoint_name>` and `ROLLBACK TRANSACTION <savepoint_name>`.
* **Caveat**: MSSQL does not have a `RELEASE SAVEPOINT` command. In SQL Server, savepoints are automatically released when the outer transaction commits. The dialect savepoint manager in [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) must treat `RELEASE SAVEPOINT` as a no-op on MSSQL.

---

### 3.3 PostgreSQL vs Microsoft SQL Server Data Type Mapping Matrix

#### 3.3.1 Exhaustive Type Mapping Table

| Odoo Field Type | PostgreSQL Physical Type | SQL Server Physical Type | Indexing & Constraints Strategy |
| :--- | :--- | :--- | :--- |
| `fields.Id` / PK | `SERIAL` (`INT4` + Sequence) | `INT IDENTITY(1,1)` or `INT` with `SEQUENCE` | `PRIMARY KEY CLUSTERED (id)` |
| `fields.Char` | `VARCHAR(size)` or `VARCHAR` | `NVARCHAR(size)` or `NVARCHAR(MAX)` | Standard B-Tree / Collation-aware |
| `fields.Text` / `Html` | `TEXT` | `NVARCHAR(MAX)` | Collation-aware / Full-Text Index |
| `fields.Integer` | `INT4` | `INT` | Standard B-Tree |
| `fields.Float` | `FLOAT8` / `DOUBLE PRECISION` | `FLOAT(53)` | Standard B-Tree |
| `fields.Monetary` | `NUMERIC(16, 2)` | `DECIMAL(19, 4)` / `DECIMAL(precision, scale)` | Standard B-Tree |
| `fields.Boolean` | `BOOLEAN` (`true`/`false`) | `BIT` (`1`/`0`) | Filtered Index (`WHERE active = 1`) |
| `fields.Date` | `DATE` | `DATE` | Standard B-Tree |
| `fields.Datetime` | `TIMESTAMP WITHOUT TIME ZONE` (UTC) | `DATETIME2(6)` | Standard B-Tree (Normalized to UTC) |
| `fields.Binary` | `BYTEA` | `VARBINARY(MAX)` | Out-of-row storage / Filestore |
| `fields.Selection` | `VARCHAR` | `NVARCHAR(size)` | Standard B-Tree |
| `fields.Json` / `Properties` | `JSONB` | `NVARCHAR(MAX)` (JSON-formatted) / Native `JSON` | Computed columns + B-Tree indexes |
| `fields.Many2one` | `INT4 REFERENCES target(id)` | `INT REFERENCES target(id)` | Foreign Key with `ON DELETE` clause |
| `fields.Reference` | `VARCHAR` | `NVARCHAR(256)` | Composite index (`model, res_id`) |

#### 3.3.2 Deep-Dive: JSON Handling (`JSONB` vs `NVARCHAR(MAX)` / Native `JSON`)
In Odoo, translated fields, dynamic properties, and company-dependent fields are serialized as JSON documents ([odoo/orm/fields.py:L1218-1238](file:///Users/agarwalsh/git/odoo/odoo/orm/fields.py#L1218-L1238)).

* **PostgreSQL Syntax**:
  ```sql
  -- Field extraction
  SELECT name->>'en_US' FROM res_partner;
  -- Company dependent fallback
  COALESCE(column->'1', to_jsonb(fallback::column_type))
  ```
* **SQL Server Transformation**:
  ```sql
  -- Field extraction
  SELECT JSON_VALUE(name, '$.en_US') FROM res_partner;
  -- Nested JSON Query
  SELECT JSON_QUERY(properties, '$.custom_group') FROM res_partner;
  -- Modification
  UPDATE res_partner SET properties = JSON_MODIFY(properties, '$.priority', 'high');
  ```
* **Translational Indexing**: For translatable and property field searches, MSSQL can index dynamic JSON properties via computed columns:
  ```sql
  ALTER TABLE res_partner ADD name_en_US AS JSON_VALUE(name, '$.en_US') PERSISTED;
  CREATE INDEX res_partner_name_en_idx ON res_partner (name_en_US);
  ```

#### 3.3.3 Deep-Dive: Binary Data (`BYTEA` vs `VARBINARY(MAX)`)
* PostgreSQL returns `memoryview` or `bytes` for `bytea` columns through `psycopg2`.
* SQL Server returns `bytes` for `VARBINARY(MAX)` through `pyodbc`.
* The ORM's `convert_to_column` and `convert_to_cache` methods in `fields_binary.py` must handle `pyodbc.Binary` wrapping to avoid parameter truncation when streaming attachments exceeding 8KB.

#### 3.3.4 Deep-Dive: Auto-Increment Sequences vs `IDENTITY` / `SEQUENCE`
* **PostgreSQL**: Relies on independent sequences (`res_currency_id_seq`) with `currval()`, `nextval()`, and `setval()` ([odoo/addons/base/data/base_data.sql:L124](file:///Users/agarwalsh/git/odoo/odoo/addons/base/data/base_data.sql#L124)).
* **MSSQL Strategy**:
  1. Primary keys on model tables use SQL Server `SEQUENCE` objects or `IDENTITY(1,1)` columns.
  2. For `base_data.sql` and manual ID assignments, explicit identity insertion requires `SET IDENTITY_INSERT <table> ON/OFF`, or standardizing on SQL Server native `SEQUENCE` objects (`CREATE SEQUENCE <table_name>_id_seq START WITH 1 INCREMENT BY 1`) matching PostgreSQL sequence behavior.

#### 3.3.5 Deep-Dive: Temporal & Timezone Standardization
* PostgreSQL timestamps in Odoo are stored as `timestamp without time zone` representing naive UTC ([odoo/sql_db.py:L271-278](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py#L271-L278)).
* In SQL Server, `DATETIME2(6)` will store UTC values. The database clock retrieval in `cr.now()` must transform:
  * PostgreSQL: `SELECT (now() AT TIME ZONE 'UTC')`
  * MSSQL: `SELECT SYSUTCDATETIME()`

---

### 3.4 SQL Dialect, AST & Syntax Transformations

#### 3.4.1 String Matching, Collations & `ILIKE` vs `LIKE`
* **PostgreSQL**: Case-sensitive by default, requiring `ILIKE` and `unaccent()` functions from the `unaccent` extension for accent-insensitive search ([odoo/orm/fields.py:L1325-1328](file:///Users/agarwalsh/git/odoo/odoo/orm/fields.py#L1325-L1328)).
* **SQL Server Architectural Advantage**: MSSQL handles case-insensitivity and accent-insensitivity natively through database and column collations (e.g., `Latin1_General_100_CI_AI_SC_UTF8` or `SQL_Latin1_General_CP1_CI_AI`).
* **Transformation Rule**:
  * For MSSQL with a `_CI_AI` collation, `('name', 'ilike', 'val')` compiles to standard SQL `[name] LIKE '%val%'`.
  * The redundant and performance-penalizing `unaccent()` wrapper is omitted on MSSQL.

```
PostgreSQL Dialect:
  WHERE unaccent("name") ILIKE unaccent('%John%')

SQL Server Dialect (with CI_AI Collation):
  WHERE [name] LIKE N'%John%'
```

#### 3.4.2 Pagination: `LIMIT...OFFSET` vs `OFFSET...FETCH NEXT`
* **PostgreSQL**: `SELECT ... LIMIT %s OFFSET %s` ([odoo/tools/query.py:L192-193](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py#L192-L193)).
* **SQL Server**:
  ```sql
  ORDER BY [id] ASC
  OFFSET %s ROWS
  FETCH NEXT %s ROWS ONLY
  ```
* **Constraint**: In ANSI SQL / MSSQL, `OFFSET...FETCH` requires an explicit `ORDER BY` clause. If an Odoo query specifies `limit` or `offset` without an explicit `_order`, the query engine must inject a deterministic default `ORDER BY (SELECT NULL)` or `ORDER BY [table].[id] ASC`.

#### 3.4.3 Data Manipulation Returning Clauses: `RETURNING` vs `OUTPUT`
Odoo heavily leverages `RETURNING` to capture inserted IDs and updated fields in a single roundtrip ([odoo/orm/models.py:L4888](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py#L4888), [odoo/orm/models.py:L4974](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py#L4974), [odoo/orm/models.py:L5040](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py#L5040)).

```diff
- INSERT INTO res_partner (name, active) VALUES ('Acme', true) RETURNING id;
+ INSERT INTO res_partner (name, active) OUTPUT inserted.id VALUES (N'Acme', 1);
```

```diff
- UPDATE res_partner SET parent_path = '1/' WHERE id = 1 RETURNING id, parent_path;
+ UPDATE res_partner SET parent_path = '1/' OUTPUT inserted.id, inserted.parent_path WHERE id = 1;
```

> [!CAUTION]
> **Trigger Constraint with `OUTPUT` in SQL Server**:
> If a target table has active triggers (common in enterprise audit setups), direct `OUTPUT` without an `INTO` clause raises MSSQL Error 334.
> The dialect engine must support capturing output via table variables:
> `INSERT INTO table (...) OUTPUT inserted.id INTO @inserted_ids VALUES (...)` when triggers are present.

#### 3.4.4 Upsert Operations: `ON CONFLICT DO UPDATE/NOTHING` vs `MERGE`
In [odoo/orm/fields_relational.py:L1519](file:///Users/agarwalsh/git/odoo/odoo/orm/fields_relational.py#L1519) and relational table creations:
* **PostgreSQL**: `INSERT INTO rel_table (col1, col2) VALUES (%s, %s) ON CONFLICT DO NOTHING;`
* **SQL Server Transformation**:
  ```sql
  MERGE INTO [rel_table] WITH (HOLDLOCK) AS target
  USING (VALUES (%s, %s)) AS source (col1, col2)
  ON target.[col1] = source.[col1] AND target.[col2] = source.[col2]
  WHEN NOT MATCHED THEN
      INSERT ([col1], [col2]) VALUES (source.[col1], source.[col2]);
  ```

#### 3.4.5 Regular Expression Matching: `~` / `!~`
* PostgreSQL provides POSIX regular expression operators (`~`, `~*`, `!~`).
* SQL Server provides pattern matching via `LIKE '[A-Z]%'` or requires SQL Server CLR integration (`dbo.RegexMatch()`) or OLE Automation.
* **Resolution**: Provide native SQL pattern emulation for standard wildcard domains, and deploy an optimized .NET CLR assembly for full POSIX regex evaluation when complex regexes are executed.

#### 3.4.6 Array Operations & Ordered Set Unnesting (`unnest() WITH ORDINALITY`)
In [odoo/tools/query.py:L245-253](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py#L245-L253), Odoo preserves recordset ID sequence ordering via `unnest(%s) WITH ORDINALITY`:
* **PostgreSQL**:
  ```sql
  SELECT "stuff".id
  FROM "stuff"
  JOIN (SELECT * FROM unnest(%s) WITH ORDINALITY) AS "stuff__ids"
      ON ("stuff"."id" = "stuff__ids"."unnest")
  ORDER BY "stuff__ids"."ordinality"
  ```
* **SQL Server Equivalent** (using `OPENJSON` with automatic ordinal key):
  ```sql
  SELECT stuff.id
  FROM stuff
  JOIN (
      SELECT CAST(value AS INT) AS id, CAST([key] AS INT) AS ordinality
      FROM OPENJSON(? )
  ) AS stuff__ids ON stuff.id = stuff__ids.id
  ORDER BY stuff__ids.ordinality
  ```

#### 3.4.7 Full-Text Search (FTS) & Trigram Indexing
* **PostgreSQL**: Employs `pg_trgm` GIN indexes (`gin (name gin_trgm_ops)`) and `to_tsvector`/`to_tsquery`.
* **SQL Server**: Employs native Full-Text Search (FTS) Catalogs with `CONTAINS()` and `FREETEXT()`, alongside n-gram substring indexes.

#### 3.4.8 System Catalogs & Schema Reflection
All introspection queries in [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py) must be transformed:

| Operation | PostgreSQL Catalog | SQL Server Catalog |
| :--- | :--- | :--- |
| Check Table Exists | `SELECT 1 FROM pg_class WHERE relname = ...` | `SELECT 1 FROM sys.tables WHERE name = ...` |
| Column Metadata | `information_schema.columns` / `pg_attribute` | `sys.columns c JOIN sys.types t ON c.user_type_id = t.user_type_id` |
| Constraint Introspection | `pg_constraint`, `pg_depend` | `sys.foreign_keys`, `sys.check_constraints`, `sys.key_constraints` |
| Index Introspection | `pg_indexes`, `pg_class` | `sys.indexes i JOIN sys.index_columns ic ON i.object_id = ic.object_id` |
| Terminate Connections | `pg_terminate_backend(pid)` | `ALTER DATABASE [db] SET SINGLE_USER WITH ROLLBACK IMMEDIATE` |

---

### 3.5 Database Driver Layer, Connection Pooling & Exception Hierarchy

#### 3.5.1 Driver Evaluation (`pyodbc` vs `pymssql`)
* **Decision**: **`pyodbc`** with Microsoft ODBC Driver 18 for SQL Server is selected as the primary enterprise driver.
* **Rationale**:
  1. Official Microsoft support and active performance tuning.
  2. Full support for Azure Active Directory / Entra ID, Managed Identities, and Always Encrypted.
  3. Superior memory management with large binary and string streaming.
* **Secondary Driver**: `pymssql` (FreeTDS-based) maintained for lightweight developer environments and Alpine-based containerized deployments.

#### 3.5.2 Connection Pooling & Lifecycle Management
Refactor [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) to extract an abstract `BaseConnectionPool` and `BaseCursor`:
```
+-------------------------------------------------------------------+
|                     odoo.sql_db.BaseCursor                        |
|   (savepoint, flush, commit, rollback, execute, dictfetchall)     |
+-------------------------------------------------------------------+
                                  ^
                                  |
            +---------------------+---------------------+
            |                                           |
+-----------------------+                   +-----------------------+
|  PostgreSQLCursor     |                   |    MSSQLCursor        |
|  - psycopg2 cursor    |                   |  - pyodbc cursor      |
|  - mogrify() via pg   |                   |  - parameter formatting|
+-----------------------+                   +-----------------------+
```
* **Connection Attributes for MSSQL**:
  * `autocommit = False`
  * `MARS_Connection = Yes` (Multiple Active Result Sets enabled)
  * `Encrypt = yes; TrustServerCertificate = no` (Enforce TLS 1.3)
  * `ApplicationIntent = ReadOnly` for read-replica pools (`_Pool_readonly`).

#### 3.5.3 Exception Mapping & Diagnostics Subsystem
In [odoo/orm/models.py:L3270-3340](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py#L3270-L3340), `psycopg2.Error` violations are parsed to produce user-friendly error messages. The SQL Server dialect engine will map SQL Server native error numbers to normalized error classes:

```python
MSSQL_ERROR_MAP = {
    2627: UniqueViolation,       # Violation of PRIMARY KEY / UNIQUE constraint
    2601: UniqueViolation,       # Cannot insert duplicate key in unique index
    547:  ForeignKeyViolation,   # Foreign key / Check constraint violation
    515:  NotNullViolation,      # Cannot insert NULL value
    1205: DeadlockDetected,      # Transaction was deadlocked on lock resources
    1222: LockNotAvailable,      # Lock request time out period exceeded
}
```

---

## 4. Module-by-Module Feasibility & Strategy Analysis

### 4.1 Hybrid Multi-Database Polyglot Persistence Evaluation

An architectural option considered was a **hybrid multi-database configuration**, wherein core models (`base`, `res.partner`, `res.users`, `ir.*`) remain on PostgreSQL, while specific operational or high-volume business modules (e.g., `account`, `sale`, `stock`) are routed to SQL Server, or vice versa.

A rigorous evaluation of Odoo's internals reveals that a physical polyglot multi-database architecture is **technically infeasible and architecturally invalid** for the following reasons:

#### 4.1.1 Cross-Module Foreign Keys & Referential Integrity
Odoo's data model is an interconnected web of relational foreign keys spanning across module boundaries:
* `sale.order` (Sales) has a direct foreign key to `res.partner` (Base) and `res.company` (Base).
* `account.move` (Invoicing/Accounting) has foreign keys to `res.partner`, `res.company`, and `res.currency`.
* `stock.move` (Inventory) has foreign keys to `product.product`, which references `product.template`, which references `uom.uom`.

If `sale` were on MSSQL and `base` on PostgreSQL:
1. Physical database-level foreign key constraints (`ALTER TABLE sale_order ADD CONSTRAINT ... REFERENCES res_partner(id)`) cannot exist across heterogeneous DBMS boundaries.
2. Relational integrity would have to be simulated entirely in application software, creating severe risks of orphan records, data corruption during crashes, and non-atomic cascading deletes.

#### 4.1.2 Cross-Module ORM Multi-Table JOINs & CTEs
The Odoo ORM compiles domains into single, highly optimized SQL queries with multi-table JOINs across modules ([odoo/tools/query.py:L112-142](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py#L112-L142)).
For example, searching sales orders filtered by customer country and account tag generates:
```sql
SELECT "sale_order"."id"
FROM "sale_order"
JOIN "res_partner" ON "sale_order"."partner_id" = "res_partner"."id"
JOIN "res_country" ON "res_partner"."country_id" = "res_country"."id"
WHERE "res_country"."code" = 'US';
```
In a hybrid polyglot setup:
* Executing this query would require cross-database queries via Linked Servers or Foreign Data Wrappers (`postgres_fdw`), causing catastrophic query performance degradation ($>100\times$ slowdown due to full table scans, loss of index pushdown, and massive cross-network data serialization).
* In-memory application-level joins in Python would shatter pagination (`LIMIT`/`OFFSET`), ordering, and aggregation performance.

#### 4.1.3 Distributed Transactions (2PC / XA) & Cursor Scope
Odoo executes each HTTP request or background job within a single, unified database cursor (`env.cr`) bound to one atomic transaction ([odoo/sql_db.py:L156-246](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py#L156-L246)).
A business transaction (e.g., confirming a Sales Order) updates `sale_order`, creates `stock_picking` records, writes tracking messages to `mail_message`, and logs audit trails in `ir_logging`.
* In a multi-database setup, this requires Two-Phase Commit (2PC) / MSDTC across PostgreSQL and SQL Server.
* 2PC introduces distributed deadlock vulnerability, high latency, transaction log pinning, and savepoint incompatibility.

#### 4.1.4 Centralized Schema & Metadata Registry
Odoo relies on centralized database metadata tables (`ir.model`, `ir.model.fields`, `ir.module.module`, `ir.model.data`) managed by [odoo/orm/registry.py](file:///Users/agarwalsh/git/odoo/odoo/orm/registry.py). The registry loads and caches the complete schema in memory from a single database. Splitting tables across disparate engines would require synchronizing multiple metadata registries and DDL migration pipelines.

---

### 4.2 Architectural Decision & Definitive Recommendation

```
+-------------------------------------------------------------------------------+
|                       RECOMMENDED ARCHITECTURE:                               |
|              Unified Single-Database Dialect Abstraction Layer                 |
|                                                                               |
|  +-------------------------------------------------------------------------+  |
|  |                 Odoo Business Addons (100% Unmodified)                  |  |
|  |   base | web | mail | account | sale | purchase | stock | mrp | pos ... |  |
|  +-------------------------------------------------------------------------+  |
|                                       |                                       |
|                                       v                                       |
|  +-------------------------------------------------------------------------+  |
|  |                   Pluggable ORM Dialect Engine                          |  |
|  |      - SQL AST Compiler          - Schema DDL Manager                   |  |
|  |      - Cursor / Connection Pool  - Type Conversion Matrix               |  |
|  +-------------------------------------------------------------------------+  |
|                         /                           \                         |
|                        v                             v                        |
|  +---------------------------+             +-------------------------------+  |
|  |  PostgreSQL Database      |             |  SQL Server / Azure SQL DB    |  |
|  |  (All tables in single DB)|             |  (All tables in single DB)    |  |
|  +---------------------------+             +-------------------------------+  |
+-------------------------------------------------------------------------------+
```

> [!IMPORTANT]
> **Definitive Architectural Recommendation**:
> 1. **Reject Physical Polyglot Persistence**: Under no circumstances should a single Odoo tenant attempt to run across heterogeneous database engines simultaneously.
> 2. **Adopt a Unified Single-Database Dialect Abstraction Layer**: Build a robust, dialect-agnostic database layer where an entire Odoo database instance resides either **100% on PostgreSQL** or **100% on Microsoft SQL Server**.
> 3. **Incremental Module-by-Module Certification**: Implementation and automated testing certification proceeds in progressive module waves:
>    * **Wave 1 (Cluster 1)**: Standalone ORM & Kernel Test Modules (17 modules)
>    * **Wave 2 (Cluster 2)**: Foundation & Technical Utility Addons (25 modules)
>    * **Wave 3 (Cluster 3)**: Communication & Messaging Subsystem (~15 modules)
>    * **Wave 4**: Standalone Leaf Business Verticals (366 modules: `fleet`, `survey`, `event`, `hr`, etc.)
>    * **Wave 5**: Enterprise Transactional Suite (`account`, `sale`, `purchase`, `stock`, `mrp`, `point_of_sale`)

---

## 5. Non-Functional Requirements (NFRs)

### 5.1 Performance Parity & Latency SLA
* **P95 Transaction Latency**: Standard OLTP workflows (e.g., POS ticket submission, Invoice validation, SO creation) must exhibit P95 latency within $\le 5\%$ of PostgreSQL baseline under identical hardware specifications (CPU/RAM/NVMe IOPS).
* **Throughput Capacity**: Achieve a minimum of 1,200 requests/second per 16-core Odoo app server node against SQL Server 2022.
* **Bulk Insertion Performance**: Bulk ORM `create()` operations utilizing table parameters or bulk insert staging must match `execute_values` throughput on PostgreSQL.

### 5.2 Scalability, Connection Sizing & Memory Footprint
* **Connection Pool Efficiency**: Support up to 256 concurrent connections per worker node using non-blocking connection pools.
* **Read Scale-Out**: Seamlessly route read-only queries (`cr.readonly == True`) to SQL Server Always On Availability Group Secondary Replicas.
* **Memory Footprint**: Average worker process memory overhead for query parsing and parameter binding must not increase by more than $8\text{ MB}$ per process.

### 5.3 Enterprise Security, Encryption & Authentication Modes
* **Authentication Mechanisms**:
  1. **Standard SQL Authentication**: Username and password.
  2. **Active Directory / Kerberos / Windows Integrated Authentication**: NTLM/Kerberos via GSSAPI.
  3. **Microsoft Entra ID (Azure AD)**: Managed Identity (MSI), Service Principal (Client ID & Secret), and Azure AD Access Tokens.
* **Data Encryption**:
  1. **In-Transit**: Mandatory TLS 1.3 / TLS 1.2 enforcement with custom certificate validation.
  2. **At-Rest**: Full support for Transparent Data Encryption (TDE) and Azure Storage Service Encryption.
  3. **Column-Level**: Support for Always Encrypted for sensitive fields (e.g., credit card tokens, bank account IBANs).

### 5.4 High Availability (HA) & Disaster Recovery (DR)
* **Always On Availability Groups (AG)**: Support multi-subnet AG listeners with automatic failover and `MultiSubnetFailover=Yes` connection string configuration.
* **Backup & Restore Parity**:
  * Implement native database backup (`.bak`) and point-in-time recovery (PITR) support in [odoo/service/db.py](file:///Users/agarwalsh/git/odoo/odoo/service/db.py).
  * Provide automated database export to compressed `.zip` packages containing `.bak` dump, filestore, and `manifest.json`.

---

## 6. Quality Assurance, Test Strategy & Verification Matrix

### 6.1 Test Strategy & Methodology
The migration strategy employs a five-wave automated testing pyramid:
1. **Wave 1 (Cluster 1: ORM Kernel Tests)**: Verifying SQL AST generation for every domain operator, field type, type conversion, and inheritance join with minimal failure surface.
2. **Wave 2 (Cluster 2: Foundation & Utilities)**: Validating base model registries, web controllers, units of measure, barcodes, and bus subscriptions.
3. **Wave 3 (Cluster 3: Communication Subsystem)**: Validating message threads, binary attachment storage (`VARBINARY`), and activity tracking.
4. **Wave 4 (Leaf Business Apps)**: Validating independent business modules (`fleet`, `survey`, `event`, `hr`) with zero downstream blast radius.
5. **Wave 5 (Enterprise Transactional Suite)**: Full business cycle and concurrency testing (`sale` $\rightarrow$ `stock` $\rightarrow$ `account` $\rightarrow$ `reconciliation`).

### 6.2 Module-by-Module Test Execution Matrix

| Wave | Cluster / Target Modules | Key Technical Verification Areas | Critical Test Suites / Modules |
| :--- | :--- | :--- | :--- |
| **Wave 1** | **Cluster 1: Standalone ORM & Kernel Test Modules** (17 modules) | SQL AST compilation, parameter binding, `_inherits` table joins, `GROUP BY` aggregations, access rights, translation JSONB, data loading (XML/CSV) | [`test_convert`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_convert), [`test_converter`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_converter), [`test_read_group`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_read_group), [`test_access_rights`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_access_rights), [`test_inherits`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_inherits), [`test_inherits_depends`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_inherits_depends), [`test_search_panel`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_search_panel), [`test_action_bindings`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_action_bindings), [`test_mimetypes`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_mimetypes), [`test_translation_import`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_translation_import), [`test_data_module`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_data_module), [`test_lint`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_lint) |
| **Wave 2** | **Cluster 2: Foundation & Technical Utility Addons** (25 modules) | Core registry startup, DDL schema generation, JSON-RPC controllers, sessions, unit conversion math, barcode parsing, bus polling | [`base`](file:///Users/agarwalsh/git/odoo/odoo/addons/base), [`web`](file:///Users/agarwalsh/git/odoo/addons/web), [`uom`](file:///Users/agarwalsh/git/odoo/addons/uom), [`barcodes`](file:///Users/agarwalsh/git/odoo/addons/barcodes), [`bus`](file:///Users/agarwalsh/git/odoo/addons/bus), [`utm`](file:///Users/agarwalsh/git/odoo/addons/utm), [`resource`](file:///Users/agarwalsh/git/odoo/addons/resource), [`base_import`](file:///Users/agarwalsh/git/odoo/addons/base_import), [`auth_totp`](file:///Users/agarwalsh/git/odoo/addons/auth_totp), [`base_sparse_field`](file:///Users/agarwalsh/git/odoo/addons/base_sparse_field), [`attachment_indexation`](file:///Users/agarwalsh/git/odoo/addons/attachment_indexation), [`social_media`](file:///Users/agarwalsh/git/odoo/addons/social_media), [`web_tour`](file:///Users/agarwalsh/git/odoo/addons/web_tour), [`http_routing`](file:///Users/agarwalsh/git/odoo/addons/http_routing), [`rpc`](file:///Users/agarwalsh/git/odoo/addons/rpc) |
| **Wave 3** | **Cluster 3: Communication & Messaging Subsystem** (~15 modules) | Thread followers, message subtype tracking, email formatting, binary attachment streaming (`VARBINARY(MAX)`), activity reminders, digest dispatching | [`mail`](file:///Users/agarwalsh/git/odoo/addons/mail), [`mail_bot`](file:///Users/agarwalsh/git/odoo/addons/mail_bot), [`mail_plugin`](file:///Users/agarwalsh/git/odoo/addons/mail_plugin), [`sms`](file:///Users/agarwalsh/git/odoo/addons/sms), [`snailmail`](file:///Users/agarwalsh/git/odoo/addons/snailmail), [`fetchmail`](file:///Users/agarwalsh/git/odoo/addons/fetchmail), [`digest`](file:///Users/agarwalsh/git/odoo/addons/digest), [`partner_autocomplete`](file:///Users/agarwalsh/git/odoo/addons/partner_autocomplete), [`phone_validation`](file:///Users/agarwalsh/git/odoo/addons/phone_validation) |
| **Wave 4** | **Cluster 4: Standalone Leaf Business Verticals** (366 modules) | Self-contained business workflows with zero downstream reverse dependencies (zero blast radius) | [`fleet`](file:///Users/agarwalsh/git/odoo/addons/fleet), [`survey`](file:///Users/agarwalsh/git/odoo/addons/survey), [`event`](file:///Users/agarwalsh/git/odoo/addons/event), [`hr_expense`](file:///Users/agarwalsh/git/odoo/addons/hr_expense), [`hr_holidays`](file:///Users/agarwalsh/git/odoo/addons/hr_holidays), [`project`](file:///Users/agarwalsh/git/odoo/addons/project) |
| **Wave 5** | **Cluster 5: Enterprise Transactional Suite** (~25 modules) | Journal posting, row locking hints (`WITH UPDLOCK`), stock quant reservation (`READPAST`), FIFO/AVCO valuation, multi-currency, payment reconciliation | [`account`](file:///Users/agarwalsh/git/odoo/addons/account), [`sale`](file:///Users/agarwalsh/git/odoo/addons/sale), [`purchase`](file:///Users/agarwalsh/git/odoo/addons/purchase), [`stock`](file:///Users/agarwalsh/git/odoo/addons/stock), [`mrp`](file:///Users/agarwalsh/git/odoo/addons/mrp), [`point_of_sale`](file:///Users/agarwalsh/git/odoo/addons/point_of_sale) |

### 6.3 Automated CI/CD Infrastructure & Containerized Test Pipeline
* **Containerized Test Matrix**: GitHub Actions / GitLab CI pipeline spinning up:
  * `mcr.microsoft.com/mssql/server:2022-latest` (SQL Server 2022 on Linux)
  * `mcr.microsoft.com/mssql/server:2019-latest` (SQL Server 2019 on Linux)
* **Wave-Specific CI Execution Commands**:
  * **Wave 1 (Cluster 1)**:
    ```bash
    python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql \
      -i test_convert,test_converter,test_read_group,test_access_rights,test_inherits,test_search_panel
    ```
  * **Wave 2 (Cluster 2)**:
    ```bash
    python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql \
      -i base,web,uom,barcodes,bus,utm,resource,base_import,auth_totp
    ```
  * **Wave 3 (Cluster 3)**:
    ```bash
    python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql \
      -i mail,mail_bot,sms,snailmail,digest
    ```

---

## 7. Milestones, Phased Roadmap & Team Responsibilities

```
+------------------------------------------------------------------------------------------------------------------------+
|                                              PROJECT ROADMAP TIMELINE                                                  |
+------------------------------------------------------------------------------------------------------------------------+
| Milestone 1: Architectural Foundation & Dialect Engine (architect_agent)                              [Months 1-2]     |
| ├── Connection Layer Abstraction (odoo/sql_db.py)                                                                      |
| ├── SQL AST Dialect System (odoo/tools/sql.py, odoo/tools/query.py)                                                   |
| └── Data Type & Exception Mapping Framework                                                                            |
+------------------------------------------------------------------------------------------------------------------------+
| Milestone 2: Task Breakdown & Issue Creation (tpm_agent)                                               [Month 2]       |
| ├── Granular Work Breakdown Structure for Migration Waves 1 to 5                                                      |
| └── Risk Register, Dependency Tracking & CI/CD Spec                                                                    |
+------------------------------------------------------------------------------------------------------------------------+
| Milestone 3: Wave 1 & 2 Migration & Driver Integration (developer_agent)                              [Months 3-4]     |
| ├── DDL & Reflection Implementation for MSSQL                                                                         |
| ├── Wave 1 (Cluster 1: ORM Kernel Tests) - 100% Green                                                                  |
| └── Wave 2 (Cluster 2: Foundation & Utilities) - 100% Green                                                            |
+------------------------------------------------------------------------------------------------------------------------+
| Milestone 4: Wave 3 & 4 Migration (Communication & Leaf Verticals) (developer_agent)                   [Months 5-6]     |
| ├── Wave 3 (Cluster 3: Mail & Messaging Subsystem) - 100% Green                                                        |
| └── Wave 4 (Cluster 4: Leaf Business Verticals - fleet, survey, event, hr) - 100% Green                                |
+------------------------------------------------------------------------------------------------------------------------+
| Milestone 5: Wave 5 Core Enterprise Suite Certification (developer_agent + QA)                        [Months 7-8]     |
| ├── Account, Sale, Purchase Certification                                                                              |
| └── Stock, MRP, POS Concurrency Certification (UPDLOCK / READPAST)                                                     |
+------------------------------------------------------------------------------------------------------------------------+
| Milestone 6: Performance Benchmarking, Security & GA Sign-off                                          [Months 9-10]    |
| ├── High-Concurrency Load Testing (1,200 req/s)                                                                        |
| ├── Active Directory / Azure Managed Identity Security Audit                                                           |
| └── Production Migration Toolkit & Formal PRD Acceptance Sign-off                                                      |
+------------------------------------------------------------------------------------------------------------------------+
```

### 7.1 Agent Roles & Responsibilities Matrix

| Milestone & Phase | Primary Agent | Key Responsibilities & Deliverables |
| :--- | :--- | :--- |
| **Milestone 1: Architecture** | `architect_agent` | Design pluggable DB architecture, author Technical Architecture Document (TAD), define AST compiler abstractions for `query.py` and `sql.py`, draft connection pool interfaces. |
| **Milestone 2: TPM & WBS** | `tpm_agent` | Convert PRD/TAD into granular Epic/Story/Task hierarchy, define sprint schedules, establish QA metrics, monitor velocity, and manage blocker resolution. |
| **Milestone 3: Implementation** | `developer_agent` | Implement MSSQL cursor, connection pooling, dialect classes, DDL generators, JSON translation wrappers, error mapping, and CI pipeline setup. |
| **Milestone 4: Certification** | `developer_agent` | Debug failing test cases across business modules, optimize SQL Server execution plans, fine-tune indexing, certify module test matrix. |
| **Milestone 5: Hardening & GA** | All Agents | Execute P95 latency benchmarks, conduct security and penetration testing, sign off on PRD acceptance criteria. |

---

### 7.2 Detailed Milestone Definitions

#### Milestone 1: Architectural Foundation & Dialect Engine (`architect_agent`)
* **Deliverable 1.1**: Architecture specification detailing abstract class hierarchies for `BaseCursor`, `BaseConnectionPool`, and `DialectCompiler`.
* **Deliverable 1.2**: Formal specification for dynamic SQL AST rewriting (replacing hardcoded PostgreSQL string interpolations with tokenized AST representations).
* **Deliverable 1.3**: Memory, collation, and MVCC concurrency blueprint.

#### Milestone 2: Task Breakdown & Issue Creation (`tpm_agent`)
* **Deliverable 2.1**: Complete Work Breakdown Structure (WBS) with 60+ prioritized, actionable issues.
* **Deliverable 2.2**: Cross-functional dependency map (ORM team, Frontend team, CI Infrastructure team).
* **Deliverable 2.3**: Automated test metrics dashboard tracking daily pass/fail trends against SQL Server instances.

#### Milestone 3: Core Implementation & Driver Integration (`developer_agent`)
* **Deliverable 3.1**: Functional `MSSQLCursor` and `pyodbc` pool implementation in `odoo/sql_db.py`.
* **Deliverable 3.2**: Schema generator and reflection support in `odoo/tools/sql.py`.
* **Deliverable 3.3**: Green CI test status for `base` and `web` test suites.

#### Milestone 4: Business Suite Certification (`developer_agent`)
* **Deliverable 4.1**: Certification of financial engine (`account`) including journal posting and currency valuation.
* **Deliverable 4.2**: Certification of logistics engine (`stock`, `mrp`) under heavy row-level lock concurrency.
* **Deliverable 4.3**: Clean execution of standard demo data loading and database backup/restore workflows.

#### Milestone 5: Performance Benchmarking & Hardening (`developer_agent` + `tpm_agent`)
* **Deliverable 5.1**: Comprehensive performance report validating P95 latency variance $\le 5\%$ vs PostgreSQL 16.
* **Deliverable 5.2**: Security compliance audit covering Azure Managed Identity and TLS 1.3 encryption.
* **Deliverable 5.3**: Production migration toolkit for converting existing PostgreSQL databases to SQL Server.

---

### 7.3 Formal PRD Sign-off & Acceptance Criteria

| Criteria ID | Category | Requirement | Validation Method |
| :--- | :--- | :--- | :--- |
| **AC-01** | **API Integrity** | 100% backward compatibility of all ORM public APIs; 0 breaking signature changes. | Automated public API AST inspection tool. |
| **AC-02** | **Test Pass Rate** | Zero test failures across core modules (`base`, `web`, `mail`, `account`, `sale`, `purchase`, `stock`, `mrp`, `point_of_sale`). | CI/CD automated test runner against MSSQL 2022. |
| **AC-03** | **Concurrency & Locking**| No lost updates or deadlocks during concurrent stock reservation and invoice sequence numbering. | Locust concurrent load test (100 parallel workers). |
| **AC-04** | **Data Integrity** | Perfect roundtrip data conversion for `JSON`, `BINARY`, `DATETIME2`, and `BIT` types. | Bidirectional data migration verification suite. |
| **AC-05** | **Performance** | P95 latency within $\le 5\%$ of PostgreSQL 16 across standard benchmark suite. | Automated JMeter / Locust benchmark comparison. |
| **AC-06** | **Security** | Successful connection and operation via Azure Active Directory / Entra Managed Identity. | Cloud integration verification test in Azure environment. |

---

## 8. Codebase References & Architecture Links

The specifications in this PRD are directly grounded in the following core Odoo codebase files:
* Database connectivity & cursor management: [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py)
* ORM Core & Model operations: [odoo/orm/models.py](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py)
* Field definitions & SQL converters: [odoo/orm/fields.py](file:///Users/agarwalsh/git/odoo/odoo/orm/fields.py)
* Query compilation & Join builder: [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py)
* Low-level SQL helpers & DDL generation: [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py)
* Domain expression compilation: [odoo/orm/domains.py](file:///Users/agarwalsh/git/odoo/odoo/orm/domains.py) and [odoo/osv/expression.py](file:///Users/agarwalsh/git/odoo/odoo/osv/expression.py)
* Database administration & lifecycle service: [odoo/service/db.py](file:///Users/agarwalsh/git/odoo/odoo/service/db.py)
* Registry & Schema reflection: [odoo/orm/registry.py](file:///Users/agarwalsh/git/odoo/odoo/orm/registry.py)
* Initialization SQL & base schema: [odoo/addons/base/data/base_data.sql](file:///Users/agarwalsh/git/odoo/odoo/addons/base/data/base_data.sql) and [odoo/modules/db.py](file:///Users/agarwalsh/git/odoo/odoo/modules/db.py)
