# Technical Architecture Document (TAD)
## Multi-Engine Database Architecture: Microsoft SQL Server (MSSQL) Engine for Odoo

| Document Metadata | Specification |
| :--- | :--- |
| **Document Version** | 1.0.0-PROD |
| **Architectural Status** | Approved / Baseline Architecture |
| **Target Platform** | Odoo Core Framework & Enterprise Ecosystem |
| **Supported DBMS Engines** | PostgreSQL (14, 15, 16, 17), Microsoft SQL Server (2019 CU18+, 2022), Azure SQL Database / Managed Instance |
| **Primary Codebase Target** | [odoo](file:///Users/agarwalsh/git/odoo) |
| **Author** | Principal Software Architect |

---

## 1. System Architecture & Component Model

### 1.1 Architectural Vision & Non-Breaking Core Principles
The primary objective of the multi-engine database architecture is to enable Odoo to execute natively on **Microsoft SQL Server (MSSQL)** and **Azure SQL Database / Managed Instance** while maintaining strict 100% backward compatibility with existing PostgreSQL deployments, standard business logic, and public ORM APIs.

```
+----------------------------------------------------------------------------------------------------+
|                                    Odoo Application Layer                                          |
|            Models (res.partner, account.move, stock.picking, sale.order, purchase.order)           |
|                          Controllers, Views, XML-RPC / JSON-RPC APIs                               |
+----------------------------------------------------------------------------------------------------+
                                                  │
                                                  ▼
+----------------------------------------------------------------------------------------------------+
|                                     Odoo ORM Core Layer                                            |
|   odoo.orm.models (CRUD, Cache, Locks)               odoo.orm.fields (Field Types, Descriptors)    |
|   odoo.orm.domains (Domain Expressions)              odoo.orm.registry (Schema & Metadata Registry)|
+----------------------------------------------------------------------------------------------------+
                                                  │
                                                  ▼
+----------------------------------------------------------------------------------------------------+
|                               Dialect Abstraction & SPI Layer                                      |
|   odoo.tools.query.Query                             odoo.tools.sql (DDL & Schema Introspection)   |
|   odoo.sql_db.BaseCursor                             odoo.sql_db.BaseConnectionPool                |
+----------------------------------------------------------------------------------------------------+
                        │                                                   │
                        ▼                                                   ▼
+-----------------------------------------------+   +-----------------------------------------------+
|             PostgreSQL Dialect                |   |              SQL Server Dialect               |
|  - Driver: psycopg2 / psycopg3                |   |  - Driver: pyodbc (ODBC Driver 18) / pymssql  |
|  - Cursor: PostgreSQLCursor                   |   |  - Cursor: MSSQLCursor                        |
|  - Pool: PostgreSQLConnectionPool             |   |  - Pool: MSSQLConnectionPool                  |
|  - JSON: jsonb_path / ->> / to_jsonb          |   |  - JSON: JSON_VALUE / JSON_QUERY / JSON_MODIFY|
|  - Isolation: REPEATABLE READ / MVCC          |   |  - Isolation: SNAPSHOT / RCSI                 |
|  - Locking: FOR UPDATE [NOWAIT|SKIP LOCKED]   |   |  - Locking: WITH (UPDLOCK, ROWLOCK [, ...])   |
|  - Collations: unaccent() / pg_trgm           |   |  - Collations: Latin1_General_100_CI_AI_SC_UTF8|
+-----------------------------------------------+   +-----------------------------------------------+
                        │                                                   │
                        ▼                                                   ▼
+-----------------------------------------------+   +-----------------------------------------------+
|         PostgreSQL Database Engine            |   |         Microsoft SQL Server 2022             |
|       (PostgreSQL 14, 15, 16, 17)             |   |      (mcr.microsoft.com/mssql/server:2022)    |
|                                               |   |       [Hosted on Podman Container / Cloud]    |
+-----------------------------------------------+   +-----------------------------------------------+
```

The architecture adheres to four non-negotiable principles:
1. **Zero Upstream Divergence in Business Modules**: Business addons ([odoo/addons/base](file:///Users/agarwalsh/git/odoo/odoo/addons/base), `account`, `sale`, `purchase`, `stock`, `mrp`, `point_of_sale`) must remain completely unaware of the underlying database engine. All dialect differences must be absorbed at the ORM, Query Compiler, and Driver levels.
2. **Deterministic Semantic Parity**: Row-level locking (`cr.execute(..., lock=...)`), savepoint rollbacks, isolation guarantees, and case/accent-insensitive text searches must exhibit mathematically identical semantics across PostgreSQL and MSSQL.
3. **Zero In-Memory Polyglot Overhead**: No distributed query overhead, no two-phase commits (2PC), and no cross-engine joining. An Odoo tenant database is 100% PostgreSQL or 100% SQL Server.
4. **Performance Parity**: Latency overhead for standard OLTP transactions on MSSQL must stay within $\le 5\%$ variance relative to PostgreSQL 16 on equivalent hardware.

---

### 1.2 Target Component Hierarchy & Module Layering

The database subsystem is refactored into a clear layered architecture:

```mermaid
graph TD
    subgraph AppLayer [Application & ORM Layer]
        ORM_Models["odoo/orm/models.py<br>(BaseModel, Environment)"]
        ORM_Fields["odoo/orm/fields.py<br>(Char, Many2one, Json, Binary, ...)"]
        ORM_Domains["odoo/orm/domains.py<br>(Domain AST Compiler)"]
        ORM_Registry["odoo/orm/registry.py<br>(Model Registry & Cache)"]
    end

    subgraph AbstractionLayer [Dialect Abstraction & SPI Layer]
        SQL_Obj["odoo/tools/sql.py: SQL<br>(Composable Parameterized SQL)"]
        Query_AST["odoo/tools/query.py: Query<br>(Dialect-Aware Join & Query AST)"]
        DDL_Manager["odoo/tools/sql.py: DDL & Schema Manager<br>(Table, Column, Index, Constraint SPI)"]
        Base_Cursor["odoo/sql_db.py: BaseCursor<br>(Transaction, Hooks, Savepoints, Execution)"]
        Base_Pool["odoo/sql_db.py: BaseConnectionPool<br>(Borrow, Return, Health Check)"]
    end

    subgraph DialectLayer [Dialect Engine Implementations]
        PG_Dialect["PostgreSQL Dialect Engine<br>(PostgreSQLCursor, PostgreSQLPool, PGSqlDialect)"]
        MSSQL_Dialect["MSSQL Dialect Engine<br>(MSSQLCursor, MSSQLPool, MSSQLDialect)"]
    end

    subgraph DriverLayer [Driver & Physical Connection Layer]
        Psycopg_Driver["psycopg2 / psycopg3<br>(libpq Driver)"]
        Pyodbc_Driver["pyodbc<br>(ODBC Driver 18 for SQL Server)"]
    end

    ORM_Models --> Query_AST
    ORM_Models --> Base_Cursor
    ORM_Fields --> DDL_Manager
    ORM_Domains --> Query_AST
    Query_AST --> SQL_Obj
    SQL_Obj --> Base_Cursor
    Base_Cursor --> Base_Pool
    Base_Pool --> PG_Dialect
    Base_Pool --> MSSQL_Dialect
    PG_Dialect --> Psycopg_Driver
    MSSQL_Dialect --> Pyodbc_Driver
```

---

### 1.3 Pluggable Backend Architecture & Factory Pattern

Backend selection is configured globally via the `db_backend` configuration parameter (`config['db_backend']` in [odoo/tools/config.py](file:///Users/agarwalsh/git/odoo/odoo/tools/config.py)), defaulting to `'postgresql'`.

The connection factory in [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) initializes the appropriate connection pool singleton based on `db_backend`:

```python
# odoo/sql_db.py
_BACKENDS: dict[str, type[BaseConnectionPool]] = {}

def register_backend(name: str):
    def decorator(cls: type[BaseConnectionPool]):
        _BACKENDS[name] = cls
        return cls
    return decorator

def get_backend_name() -> str:
    return tools.config.get('db_backend', 'postgresql')

def db_connect(to: str, readonly: bool = False, backend: str | None = None) -> Connection:
    backend_name = backend or get_backend_name()
    pool_class = _BACKENDS.get(backend_name)
    if pool_class is None:
        raise ValueError(f"Unsupported database backend: {backend_name}")
    return pool_class.get_instance(readonly=readonly).get_connection(to)
```

---

### 1.4 Architectural Decision Records (ADRs)

#### ADR-01: Single-Tenant Single-Engine Persistence vs Polyglot Persistence
* **Context**: Feasibility of routing base tables to PostgreSQL while routing business tables (`account`, `sale`, `stock`) to MSSQL.
* **Decision**: **Rejected Polyglot Persistence**. Adopt **Unified Single-Database Dialect Abstraction**.
* **Rationale**: Cross-module foreign key constraints, cross-module relational joins (CTEs/subqueries), distributed two-phase commits (2PC), and metadata cache invalidation make polyglot persistence impractical and slow. A tenant database must reside entirely on PostgreSQL or entirely on MSSQL.

#### ADR-02: Driver Selection (`pyodbc` + ODBC Driver 18 vs `pymssql`)
* **Context**: Selecting the primary Python DBAPI driver for SQL Server connectivity.
* **Decision**: Standardize on **`pyodbc` with Microsoft ODBC Driver 18 for SQL Server** as primary enterprise driver; support `pymssql` as optional secondary fallback for lightweight developer environments.
* **Rationale**: `pyodbc` is the official Microsoft-supported driver, supporting Multiple Active Result Sets (MARS), Microsoft Entra ID (Azure AD Managed Identity), Always On Availability Groups (`MultiSubnetFailover=Yes`), and high-performance binary streaming.

#### ADR-03: Dialect Compilation Strategy (AST-Driven vs String Interception)
* **Context**: Translating queries (`LIMIT/OFFSET`, `FOR UPDATE`, `unnest()`) from PostgreSQL to SQL Server.
* **Decision**: **AST-Driven Query Compilation** inside [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py) and [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py).
* **Rationale**: Regex-based string rewriting of raw SQL is fragile, error-prone with subqueries, and introduces runtime performance overhead. AST-level generation allows emitting native clauses directly (e.g. `WITH (UPDLOCK, ROWLOCK)` on `FROM` table nodes rather than stripping trailing `FOR UPDATE`).

#### ADR-04: Isolation Level & MVCC Parity (RCSI + Snapshot Isolation)
* **Context**: PostgreSQL provides Multi-Version Concurrency Control (MVCC) where readers never block writers and writers never block readers. MSSQL's default `READ COMMITTED` uses shared read locks (`S` locks), causing blocking and deadlocks.
* **Decision**: Enforce **Read Committed Snapshot Isolation (RCSI)** and **Snapshot Isolation** on all MSSQL databases created or connected by Odoo.
* **Rationale**: Eliminates shared read locks in SQL Server, matching PostgreSQL MVCC behavior and ensuring high-concurrency throughput without locking conflicts.

---

## 2. Pluggable Database Driver & Cursor Layer (`odoo/sql_db.py`)

### 2.1 Class Hierarchy: `BaseConnectionPool` and `BaseCursor` Abstraction

The monolithic [odoo/sql_db.py](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py) is refactored into abstract base interfaces and concrete dialect implementations:

```
                                  +---------------------------------------+
                                  |        odoo.sql_db.BaseCursor         |
                                  |---------------------------------------|
                                  | + execute(query, params)              |
                                  | + commit() / rollback()               |
                                  | + savepoint(flush=True)               |
                                  | + dictfetchone() / dictfetchall()     |
                                  | + now() -> datetime                   |
                                  | + mogrify(query, params) -> bytes     |
                                  +---------------------------------------+
                                                     ▲
                                                     │
                       ┌─────────────────────────────┴─────────────────────────────┐
                       │                                                           │
        +-----------------------------+                             +-----------------------------+
        |      PostgreSQLCursor       |                             |         MSSQLCursor         |
        |-----------------------------|                             |-----------------------------|
        | - _cnx: PsycoConnection     |                             | - _cnx: PyodbcConnection    |
        | - _obj: psycopg2.cursor     |                             | - _obj: pyodbc.Cursor       |
        | + mogrify() via libpq       |                             | + mogrify() via parameter   |
        | + set_isolation_level()     |                             |   formatting engine         |
        +-----------------------------+                             | + _translate_params()       |
                                                                    +-----------------------------+

                                  +---------------------------------------+
                                  |     odoo.sql_db.BaseConnectionPool    |
                                  |---------------------------------------|
                                  | + borrow(connection_info)             |
                                  | + give_back(connection, keep_in_pool) |
                                  | + close_all(dsn)                      |
                                  +---------------------------------------+
                                                     ▲
                                                     │
                       ┌─────────────────────────────┴─────────────────────────────┐
                       │                                                           │
        +-----------------------------+                             +-----------------------------+
        |   PostgreSQLConnectionPool  |                             |     MSSQLConnectionPool     |
        |-----------------------------|                             |-----------------------------|
        | - _connections: list[Psyco] |                             | - _connections: list[Pyodbc]|
        | + _dsn_equals()             |                             | + _build_connection_string()|
        +-----------------------------+                             +-----------------------------+
```

### 2.2 `PostgreSQLCursor` vs `MSSQLCursor` Implementations

#### BaseCursor Contract Definition
```python
# odoo/sql_db.py (Core Abstract Interface)
class BaseCursor:
    IN_MAX = 1000

    def __init__(self) -> None:
        self.precommit = Callbacks()
        self.postcommit = Callbacks()
        self.prerollback = Callbacks()
        self.postrollback = Callbacks()
        self._now: datetime | None = None
        self.cache: dict[typing.Any, typing.Any] = {}
        self.transaction: Transaction | None = None
        self._closed: bool = True

    def execute(self, query: str | SQL, params: tuple | list | dict | None = None, log_exceptions: bool = True) -> None:
        raise NotImplementedError

    def commit(self) -> None:
        raise NotImplementedError

    def rollback(self) -> None:
        raise NotImplementedError

    def savepoint(self, flush: bool = True) -> Savepoint:
        if flush:
            return _FlushingSavepoint(self)
        return Savepoint(self)

    def dictfetchone(self) -> dict[str, typing.Any] | None:
        raise NotImplementedError

    def dictfetchall(self) -> list[dict[str, typing.Any]]:
        res = []
        while (row := self.dictfetchone()) is not None:
            res.append(row)
        return res

    def now(self) -> datetime:
        raise NotImplementedError

    def mogrify(self, query: str | SQL, params: tuple | list | dict | None = None) -> bytes:
        raise NotImplementedError
```

#### `MSSQLCursor` Implementation Blueprint
```python
# odoo/sql_db.py (MSSQL Cursor Implementation)
class MSSQLCursor(BaseCursor):
    def __init__(self, pool: MSSQLConnectionPool, dbname: str, dsn: dict):
        super().__init__()
        self.__pool = pool
        self.dbname = dbname
        self._cnx: PyodbcConnection = pool.borrow(dsn)
        self._obj: pyodbc.Cursor = self._cnx.cursor()
        self._closed = False
        self._statement_timeout = int(tools.config.get('limit_time_real', 120))

    def __build_dict(self, row: pyodbc.Row) -> dict[str, typing.Any]:
        description = self._obj.description
        assert description, "Query does not have results"
        return {column[0]: row[index] for index, column in enumerate(description)}

    def dictfetchone(self) -> dict[str, typing.Any] | None:
        try:
            row = self._obj.fetchone()
            return self.__build_dict(row) if row else None
        except pyodbc.Error as e:
            if "No results.  Previous SQL was not a query." in str(e):
                return None
            raise

    def dictfetchall(self) -> list[dict[str, typing.Any]]:
        try:
            rows = self._obj.fetchall()
            return [self.__build_dict(row) for row in rows]
        except pyodbc.Error as e:
            if "No results.  Previous SQL was not a query." in str(e):
                return []
            raise

    def now(self) -> datetime:
        if self._now is None:
            self.execute("SELECT SYSUTCDATETIME()")
            row = self._obj.fetchone()
            assert row
            self._now = row[0]
        return self._now

    def execute(self, query: str | SQL, params: tuple | list | dict | None = None, log_exceptions: bool = True) -> None:
        global sql_counter
        sql_counter += 1

        if isinstance(query, SQL):
            assert params is None, "Unexpected parameters for SQL query object"
            query_code, params = query.code, query.params
        else:
            query_code = query

        # Convert PostgreSQL parameter placeholders (%s) to ODBC positional markers (?)
        prepared_query, prepared_params = self._prepare_query_and_params(query_code, params)

        start = real_time()
        try:
            if prepared_params:
                self._obj.execute(prepared_query, prepared_params)
            else:
                self._obj.execute(prepared_query)
        except pyodbc.Error as e:
            translated_exc = translate_mssql_exception(e, self)
            if log_exceptions:
                _logger.error("bad query: %s\nPARAMS: %r\nERROR: %s", prepared_query, prepared_params, translated_exc)
            raise translated_exc from e
        finally:
            delay = real_time() - start
            if _logger.isEnabledFor(logging.DEBUG):
                _logger.debug("[%.3f ms] query: %s | params: %r", 1000 * delay, prepared_query, prepared_params)

    def _prepare_query_and_params(self, query: str, params: tuple | list | dict | None) -> tuple[str, list]:
        """ Translates %s placeholders to ? while preserving escaped %% and adapting types. """
        if not params:
            return query.replace('%%', '%'), []

        if isinstance(params, dict):
            # Convert named %(name)s to positional ? markers
            param_order = []
            def replace_named(match):
                name = match.group(1)
                param_order.append(params[name])
                return '?'
            converted_query = re.sub(r'%\(([^)]+)\)s', replace_named, query)
            adapted_params = [self._adapt_param_value(p) for p in param_order]
            return converted_query.replace('%%', '%'), adapted_params

        # Positional %s conversion
        converted_query = query.replace('%s', '?').replace('%%', '%')
        adapted_params = [self._adapt_param_value(p) for p in params]
        return converted_query, adapted_params

    def _adapt_param_value(self, val: typing.Any) -> typing.Any:
        if isinstance(val, (bytes, bytearray, memoryview)):
            return pyodbc.Binary(bytes(val))
        if isinstance(val, bool):
            return 1 if val else 0
        if isinstance(val, (dict, list)) and not isinstance(val, tuple):
            return json.dumps(val)
        return val

    def commit(self) -> None:
        self.flush()
        self._cnx.commit()
        self.clear()
        self._now = None
        self.prerollback.clear()
        self.postrollback.clear()
        self.postcommit.run()

    def rollback(self) -> None:
        self.clear()
        self.postcommit.clear()
        self.prerollback.run()
        self._cnx.rollback()
        self._now = None
        self.postrollback.run()

    def close(self, leak: bool = False) -> None:
        if self._closed:
            return
        self._closed = True
        self.__pool.give_back(self._cnx, keep_in_pool=not leak)
```

---

### 2.3 `pyodbc` Enterprise Driver Configuration & Lifecycle

#### Connection String & DSN Parser
```python
# odoo/sql_db.py (MSSQL Connection String Construction)
def build_mssql_connection_string(dsn: dict) -> str:
    server = dsn.get('host', 'localhost')
    port = dsn.get('port', 1433)
    database = dsn.get('dbname', 'master')
    user = dsn.get('user')
    password = dsn.get('password')
    driver = tools.config.get('mssql_driver', 'ODBC Driver 18 for SQL Server')

    conn_parts = [
        f"DRIVER={{{driver}}}",
        f"SERVER={server},{port}",
        f"DATABASE={database}",
        "MARS_Connection=Yes",
        "Encrypt=yes",
        "TrustServerCertificate=" + ("no" if tools.config.get('db_ssl_verify', True) else "yes"),
        "Connection Timeout=30",
    ]

    auth_mode = tools.config.get('mssql_auth_mode', 'sql')
    if auth_mode == 'sql':
        conn_parts.append(f"UID={user}")
        conn_parts.append(f"PWD={password}")
    elif auth_mode == 'integrated':
        conn_parts.append("Trusted_Connection=Yes")
    elif auth_mode == 'azure_msi':
        conn_parts.append("Authentication=ActiveDirectoryMsi")
    elif auth_mode == 'azure_service_principal':
        conn_parts.append("Authentication=ActiveDirectoryServicePrincipal")
        conn_parts.append(f"UID={tools.config['azure_client_id']}")
        conn_parts.append(f"PWD={tools.config['azure_client_secret']}")

    if tools.config.get('mssql_multisubnet_failover'):
        conn_parts.append("MultiSubnetFailover=Yes")

    return ";".join(conn_parts) + ";"
```

---

### 2.4 Diagnostic & Exception Normalization Subsystem

Odoo's ORM parses database exceptions in [odoo/orm/models.py:L3270-3340](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py#L3270-L3340) using PostgreSQL `psycopg2.Error.diag` attributes (`table_name`, `constraint_name`, `message_detail`).

To ensure zero breakage in business exception handling, `MSSQLCursor` extracts SQL Server native error numbers and populates a normalized diagnostic descriptor:

```python
# odoo/sql_db.py (Exception Translation Framework)
class NormalizedDiagnostics:
    def __init__(self, table_name: str | None = None, constraint_name: str | None = None,
                 message_detail: str | None = None, column_name: str | None = None):
        self.table_name = table_name
        self.constraint_name = constraint_name
        self.message_detail = message_detail
        self.column_name = column_name

class OdooDBError(Exception):
    def __init__(self, message: str, diag: NormalizedDiagnostics, native_code: int | None = None):
        super().__init__(message)
        self.diag = diag
        self.native_code = native_code

class UniqueViolation(OdooDBError): pass
class ForeignKeyViolation(OdooDBError): pass
class NotNullViolation(OdooDBError): pass
class DeadlockDetected(OdooDBError): pass
class LockNotAvailable(OdooDBError): pass
class CheckViolation(OdooDBError): pass

RE_UNIQUE_CONSTRAINT = re.compile(r"Violation of (?:UNIQUE KEY|PRIMARY KEY) constraint '([^']+)'.*Cannot insert duplicate key in object 'dbo\.([^']+)'\. The duplicate key value is \(([^)]+)\)", re.DOTALL)
RE_UNIQUE_INDEX = re.compile(r"Cannot insert duplicate key row in object 'dbo\.([^']+)' with unique index '([^']+)'.*The duplicate key value is \(([^)]+)\)", re.DOTALL)
RE_FK_CONSTRAINT = re.compile(r"The (?:INSERT|UPDATE|DELETE) statement conflicted with the (?:FOREIGN KEY|CHECK) constraint \"([^\"]+)\"\. The conflict occurred in database \"[^\"]+\", table \"dbo\.([^\"]+)\"(?:, column '([^']+)')?", re.DOTALL)
RE_NOT_NULL = re.compile(r"Cannot insert the value NULL into column '([^']+)', table '([^']+)'; column does not allow nulls\.", re.DOTALL)

def translate_mssql_exception(exc: pyodbc.Error, cr: BaseCursor) -> Exception:
    sqlstate = exc.args[0] if exc.args else ""
    error_msg = exc.args[1] if len(exc.args) > 1 else str(exc)

    # Extract SQL Server native error code
    native_code_match = re.search(r'\[SQL Server\](\d+)', error_msg)
    native_code = int(native_code_match.group(1)) if native_code_match else None

    diag = NormalizedDiagnostics()

    if native_code in (2627, 2601):  # Unique Violation
        m = RE_UNIQUE_CONSTRAINT.search(error_msg) or RE_UNIQUE_INDEX.search(error_msg)
        if m:
            diag.constraint_name = m.group(1) if native_code == 2627 else m.group(2)
            diag.table_name = m.group(2) if native_code == 2627 else m.group(1)
            diag.message_detail = f"Key ({m.group(3)}) already exists."
        return UniqueViolation(error_msg, diag, native_code)

    elif native_code == 547:  # Foreign Key / Check Violation
        m = RE_FK_CONSTRAINT.search(error_msg)
        if m:
            diag.constraint_name = m.group(1)
            diag.table_name = m.group(2)
            diag.column_name = m.group(3) if m.lastindex >= 3 else None
        return ForeignKeyViolation(error_msg, diag, native_code)

    elif native_code == 515:  # Not Null Violation
        m = RE_NOT_NULL.search(error_msg)
        if m:
            diag.column_name = m.group(1)
            diag.table_name = m.group(2).split('.')[-1].replace('[', '').replace(']', '')
        return NotNullViolation(error_msg, diag, native_code)

    elif native_code == 1205:  # Deadlock
        return DeadlockDetected(error_msg, diag, native_code)

    elif native_code == 1222:  # Lock timeout / Nowait failure
        return LockNotAvailable(error_msg, diag, native_code)

    return exc
```

---

### 2.5 Transaction & Savepoint Semantics

In PostgreSQL, nested transaction management relies on `SAVEPOINT`, `ROLLBACK TO SAVEPOINT`, and `RELEASE SAVEPOINT` ([odoo/sql_db.py:L87-131](file:///Users/agarwalsh/git/odoo/odoo/sql_db.py#L87-L131)).

In Microsoft SQL Server:
* `SAVE TRANSACTION <savepoint_name>` establishes a savepoint.
* `ROLLBACK TRANSACTION <savepoint_name>` rolls back to the savepoint.
* **Critical Difference**: T-SQL has **no `RELEASE SAVEPOINT` command**. In SQL Server, savepoints do not consume active resource locks and are automatically released upon outer transaction commit.

```python
# odoo/sql_db.py (Savepoint Implementation for MSSQL)
class MSSQLSavepoint(Savepoint):
    def __init__(self, cr: BaseCursor):
        # Generate safe T-SQL identifier (max 32 chars for savepoint name)
        self.name = "sp_" + uuid.uuid4().hex[:28]
        self._cr = cr
        self.closed: bool = False
        cr.execute(f"SAVE TRANSACTION {self.name}")

    def rollback(self):
        self._cr.execute(f"ROLLBACK TRANSACTION {self.name}")

    def _close(self, rollback: bool):
        if rollback:
            self.rollback()
        # RELEASE SAVEPOINT is a NO-OP in Microsoft SQL Server
        self.closed = True
```

---

## 3. SQL AST & Query Compiler Architecture (`odoo/tools/query.py`)

### 3.1 Refactoring `Query` for Dialect-Aware Compilation

In Odoo, [odoo/tools/query.py](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py) builds the relational join tree and generates SQL queries. We refactor `Query` to delegate syntax rendering to an abstract `DialectCompiler`:

```mermaid
classDiagram
    class Query {
        -env: Environment
        -_tables: dict[str, SQL]
        -_joins: dict[str, tuple]
        -_where_clauses: list[SQL]
        +groupby: SQL
        +having: SQL
        +_order: SQL
        +limit: int
        +offset: int
        +lock_mode: str
        +select(*args) SQL
        +subselect(*args) SQL
    }

    class DialectCompiler {
        <<abstract>>
        +render_select(query, args) SQL*
        +render_from_table(alias, table, lock_mode) SQL*
        +render_pagination(order, limit, offset) SQL*
        +render_ordered_unnest(alias, ids) SQL*
    }

    class PostgresDialectCompiler {
        +render_select(query, args) SQL
        +render_from_table(alias, table, lock_mode) SQL
        +render_pagination(order, limit, offset) SQL
        +render_ordered_unnest(alias, ids) SQL
    }

    class MSSQLDialectCompiler {
        +render_select(query, args) SQL
        +render_from_table(alias, table, lock_mode) SQL
        +render_pagination(order, limit, offset) SQL
        +render_ordered_unnest(alias, ids) SQL
    }

    Query --> DialectCompiler
    DialectCompiler <|-- PostgresDialectCompiler
    DialectCompiler <|-- MSSQLDialectCompiler
```

---

### 3.2 Pagination Transformation: `LIMIT/OFFSET` to `OFFSET...FETCH NEXT`

* **PostgreSQL**: `SELECT ... ORDER BY "id" LIMIT %s OFFSET %s`
* **SQL Server**:
  ```sql
  SELECT ...
  ORDER BY [id] ASC
  OFFSET %s ROWS
  FETCH NEXT %s ROWS ONLY
  ```
* **ANSI SQL / T-SQL Requirement**: `OFFSET...FETCH` requires an explicit `ORDER BY` clause. If `query._order` is empty, `MSSQLDialectCompiler` injects a deterministic fallback `ORDER BY (SELECT NULL)` or `ORDER BY [table].[id] ASC`.

```python
# odoo/tools/query.py (MSSQL Pagination Compiler)
def _compile_mssql_pagination(order: SQL | None, limit: int | None, offset: int | None, main_table: str) -> SQL:
    if not limit and not offset:
        return SQL(" ORDER BY %s", order) if order else SQL()

    effective_order = order or SQL.identifier(main_table, "id")
    offset_val = offset or 0
    
    if limit is not None:
        return SQL(
            " ORDER BY %s OFFSET %s ROWS FETCH NEXT %s ROWS ONLY",
            effective_order, offset_val, limit
        )
    return SQL(" ORDER BY %s OFFSET %s ROWS", effective_order, offset_val)
```

---

### 3.3 Set Unnesting & ID Ordering: `unnest() WITH ORDINALITY` to `OPENJSON()`

In [odoo/tools/query.py:L245-253](file:///Users/agarwalsh/git/odoo/odoo/tools/query.py#L245-L253), Odoo preserves recordset ID sequence ordering via `unnest(%s) WITH ORDINALITY`.

* **PostgreSQL Implementation**:
  ```sql
  SELECT "stuff".id
  FROM "stuff"
  JOIN (SELECT * FROM unnest(%s) WITH ORDINALITY) AS "stuff__ids"
      ON ("stuff"."id" = "stuff__ids"."unnest")
  ORDER BY "stuff__ids"."ordinality"
  ```

* **SQL Server Implementation (via `OPENJSON`)**:
  `OPENJSON` returns a table with `[key]` (string index 0, 1, 2...) and `[value]`.
  ```sql
  SELECT [stuff].[id]
  FROM [stuff]
  JOIN (
      SELECT CAST(value AS INT) AS [id], CAST([key] AS INT) AS [ordinality]
      FROM OPENJSON(?)
  ) AS [stuff__ids] ON [stuff].[id] = [stuff__ids].[id]
  ORDER BY [stuff__ids].[ordinality] ASC
  ```

```python
# odoo/tools/query.py (Dialect-Specific set_result_ids)
def set_result_ids(self, ids: Iterable[int], ordered: bool = True) -> None:
    assert not (self._joins or self._where_clauses or self.limit or self.offset)
    ids = tuple(ids)
    if not ids:
        self.add_where("1 = 0")
    elif ordered:
        backend = tools.config.get('db_backend', 'postgresql')
        if backend == 'mssql':
            # Format IDs as JSON array string for OPENJSON
            json_ids = json.dumps(list(ids))
            alias = self.join(
                self.table, 'id',
                SQL('(SELECT CAST(value AS INT) AS id, CAST([key] AS INT) AS ordinality FROM OPENJSON(%s))', json_ids),
                'id', 'ids',
            )
            self.order = SQL.identifier(alias, 'ordinality')
        else:
            alias = self.join(
                self.table, 'id',
                SQL('(SELECT * FROM unnest(%s) WITH ORDINALITY)', list(ids)), 'unnest',
                'ids',
            )
            self.order = SQL.identifier(alias, 'ordinality')
    else:
        self.add_where(SQL("%s IN %s", SQL.identifier(self.table, 'id'), ids))
    self._ids = ids
```

---

### 3.4 Table Lock Hint Injection: Trailing `FOR UPDATE` to Table Hints `WITH (...)`

In PostgreSQL, row locking is appended at the end of the query: `SELECT ... FOR UPDATE SKIP LOCKED` ([odoo/orm/models.py:L5580-5620](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py#L5580-L5620)).

In SQL Server, locking hints **must be applied directly to table declarations** in the `FROM` and `JOIN` clauses. Trailing locking clauses are invalid.

| PostgreSQL Locking Clause | MSSQL Table Hint Equivalent | Semantics |
| :--- | :--- | :--- |
| `FOR UPDATE` | `WITH (UPDLOCK, ROWLOCK)` | Exclusive row-level update lock |
| `FOR UPDATE NOWAIT` | `WITH (UPDLOCK, ROWLOCK, NOWAIT)` | Immediate lock acquisition; raises error 1222 on contention |
| `FOR UPDATE SKIP LOCKED` | `WITH (UPDLOCK, ROWLOCK, READPAST)` | Skip locked rows (job queue consumption / stock quants) |
| `FOR NO KEY UPDATE SKIP LOCKED` | `WITH (UPDLOCK, ROWLOCK, READPAST)` | Foreign key referenced row updates |

```python
# odoo/tools/query.py (From-Clause Table Hint Injection)
def _sql_from_table_mssql(alias: str, table: SQL, lock_hint: str | None = None) -> SQL:
    alias_identifier = SQL.identifier(alias)
    table_sql = table if alias_identifier == table else SQL("%s AS %s", table, alias_identifier)
    if lock_hint:
        return SQL("%s WITH (%s)", table_sql, SQL(lock_hint))
    return table_sql
```

---

### 3.5 Upsert & Merge Semantics: `ON CONFLICT` to `MERGE ... WITH (HOLDLOCK)`

* **PostgreSQL Syntax**:
  ```sql
  INSERT INTO ir_attachment (name, res_model, res_id)
  VALUES ('doc.pdf', 'res.partner', 1)
  ON CONFLICT (res_model, res_id) DO UPDATE SET name = EXCLUDED.name;
  ```

* **SQL Server Transformation**:
  ```sql
  MERGE INTO [ir_attachment] WITH (HOLDLOCK) AS target
  USING (VALUES (N'doc.pdf', N'res.partner', 1)) AS source (name, res_model, res_id)
  ON target.[res_model] = source.[res_model] AND target.[res_id] = source.[res_id]
  WHEN MATCHED THEN
      UPDATE SET target.[name] = source.[name]
  WHEN NOT MATCHED THEN
      INSERT ([name], [res_model], [res_id])
      VALUES (source.[name], source.[res_model], source.[res_id]);
  ```

---

### 3.6 DML Returning Clauses: `RETURNING` to `OUTPUT`

In [odoo/orm/models.py:L4888](file:///Users/agarwalsh/git/odoo/odoo/orm/models.py#L4888), `create()` captures generated IDs via `INSERT ... RETURNING id`.

```diff
- INSERT INTO res_partner (name, active) VALUES ('Acme Corp', true) RETURNING id;
+ INSERT INTO [res_partner] ([name], [active]) OUTPUT inserted.[id] VALUES (N'Acme Corp', 1);
```

#### Trigger Handling with `OUTPUT INTO`
When tables contain active DML triggers, direct `OUTPUT` without `INTO` causes SQL Server Error 334. The dialect engine automatically buffers results via a table variable when triggers exist:

```sql
DECLARE @inserted_keys TABLE (id INT);
INSERT INTO [res_partner] ([name], [active])
OUTPUT inserted.[id] INTO @inserted_keys
VALUES (N'Acme Corp', 1);
SELECT id FROM @inserted_keys;
```

---

## 4. Data Types, Field Converters & Collation Subsystem (`odoo/orm/fields*.py`)

### 4.1 Exhaustive PostgreSQL to MSSQL Type Matrix

| Odoo Field Class | PostgreSQL Type | SQL Server Type | Storage & Constraints |
| :--- | :--- | :--- | :--- |
| `fields.Id` | `SERIAL` (`INT4`) | `INT IDENTITY(1,1)` or `INT` + `SEQUENCE` | `PRIMARY KEY CLUSTERED ([id])` |
| `fields.Char` | `VARCHAR(size)` | `NVARCHAR(size)` | Collation-aware (`Latin1_General_100_CI_AI_SC_UTF8`) |
| `fields.Text` / `Html` | `TEXT` | `NVARCHAR(MAX)` | Out-of-row storage when $>8\text{ KB}$ |
| `fields.Integer` | `INT4` | `INT` | 4-byte signed integer |
| `fields.Float` | `FLOAT8` | `FLOAT(53)` | IEEE 754 double precision |
| `fields.Monetary` | `NUMERIC(16,2)` | `DECIMAL(19,4)` | Exact numeric representation |
| `fields.Boolean` | `BOOLEAN` | `BIT` | Stored as `1` (True) or `0` (False) |
| `fields.Date` | `DATE` | `DATE` | `YYYY-MM-DD` |
| `fields.Datetime` | `TIMESTAMP WITHOUT TIME ZONE` | `DATETIME2(6)` | High precision UTC timestamp |
| `fields.Binary` | `BYTEA` | `VARBINARY(MAX)` | Streamed chunked binary |
| `fields.Selection` | `VARCHAR` | `NVARCHAR(size)` | Clustered/Non-clustered B-Tree index |
| `fields.Json` / `Properties`| `JSONB` | `NVARCHAR(MAX)` (JSON) | Indexed via Persisted Computed Columns |
| `fields.Many2one` | `INT4 REFERENCES target(id)` | `INT REFERENCES target(id)` | Foreign Key with `ON DELETE` clause |
| `fields.Reference` | `VARCHAR` | `NVARCHAR(256)` | Composite index `(model, res_id)` |

---

### 4.2 JSON Translation Subsystem: `JSON_VALUE`, `JSON_QUERY`, `JSON_MODIFY`

In Odoo, translated fields and dynamic properties are serialized as JSON documents ([odoo/orm/fields.py:L1218-1238](file:///Users/agarwalsh/git/odoo/odoo/orm/fields.py#L1218-L1238)).

#### 1. Translatable & Company-Dependent Value Extraction
* **PostgreSQL**: `SELECT name->>'en_US' FROM res_partner;`
* **SQL Server**: `SELECT JSON_VALUE(name, '$.en_US') FROM res_partner;`

#### 2. Company Dependent Fallback Function
* **PostgreSQL**: `COALESCE(column->'1', to_jsonb(fallback::column_type))`
* **SQL Server**: `COALESCE(JSON_QUERY(column, '$.1'), JSON_QUERY(fallback))`

#### 3. Dynamic Property Mutation
* **PostgreSQL**: `UPDATE res_partner SET properties = jsonb_set(properties, '{priority}', '"high"');`
* **SQL Server**: `UPDATE res_partner SET properties = JSON_MODIFY(properties, '$.priority', 'high');`

#### 4. JSON Property Indexing via Persisted Computed Columns
To match PostgreSQL's expression indexes (`CREATE INDEX ON res_partner USING btree ((name->>'en_US'))`), SQL Server uses **Persisted Computed Columns**:

```sql
ALTER TABLE res_partner
ADD name_en_US AS JSON_VALUE(name, '$.en_US') PERSISTED;

CREATE NONCLUSTERED INDEX res_partner_name_en_idx
ON res_partner (name_en_US);
```

---

### 4.3 Large Binary Object Streaming: `VARBINARY(MAX)` with `pyodbc.Binary`

When saving binary documents (e.g. PDF invoices, product images) in [odoo/addons/base/models/ir_attachment.py](file:///Users/agarwalsh/git/odoo/odoo/addons/base/models/ir_attachment.py):
* `pyodbc` requires binary streams exceeding $8\text{ KB}$ to be wrapped in `pyodbc.Binary(raw_bytes)`.
* For reading `VARBINARY(MAX)` streams, `MSSQLCursor` configures `connection.maxwrite = 1024 * 1024 * 1024` (1GB buffer) to prevent memory truncation.

---

### 4.4 Collation-Driven Case/Accent Insensitivity (`Latin1_General_100_CI_AI_SC_UTF8`)

* **PostgreSQL Limitation**: Requires PostgreSQL `unaccent` extension and wraps columns in `unaccent(lower(name))`, which prevents regular B-Tree index seeks unless dedicated expression indexes are maintained.
* **SQL Server Architectural Solution**: Databases and text columns are provisioned with `Latin1_General_100_CI_AI_SC_UTF8` (Case-Insensitive, Accent-Insensitive, Supplementary-Characters, UTF-8 encoded).
* **ORM Optimization**: On MSSQL, `registry.unaccent` is set to `lambda x: x` (no-op). A domain search `('name', 'ilike', 'val')` compiles directly to `[name] LIKE N'%val%'`, enabling direct B-Tree index scans and seeks with zero CPU overhead.

---

## 5. Concurrency, MVCC & Transaction Isolation Architecture

### 5.1 Read Committed Snapshot Isolation (RCSI) & Snapshot Isolation

To guarantee identical Multi-Version Concurrency Control (MVCC) without blocking readers or writers, every Odoo database on SQL Server is provisioned with RCSI and Snapshot Isolation enabled:

```sql
-- Executed during database creation in odoo/service/db.py
ALTER DATABASE [odoo_prod] SET READ_COMMITTED_SNAPSHOT ON WITH ROLLBACK IMMEDIATE;
ALTER DATABASE [odoo_prod] SET ALLOW_SNAPSHOT_ISOLATION ON;
```

```mermaid
sequenceDiagram
    autonumber
    participant App1 as Odoo Worker 1 (Writer)
    participant DB as SQL Server (TempDB Version Store)
    participant App2 as Odoo Worker 2 (Reader)

    App1->>DB: BEGIN TRANSACTION (Write SO-001)
    App1->>DB: UPDATE sale_order SET state = 'sale' WHERE id = 100
    Note over DB: Current row locked with (X) lock.<br/>Original row state copied to TempDB Version Store.
    App2->>DB: BEGIN TRANSACTION (Read SO-001 under RCSI)
    App2->>DB: SELECT state FROM sale_order WHERE id = 100
    Note over DB: Reader is NOT blocked by Writer.<br/>Reads committed snapshot from TempDB Version Store.
    DB-->>App2: Returns state = 'draft' (Snapshot view)
    App1->>DB: COMMIT TRANSACTION
    Note over DB: Row updated in data page. (X) lock released.
    App2->>DB: SELECT state FROM sale_order WHERE id = 100
    DB-->>App2: Returns state = 'sale' (Latest committed)
```

---

### 5.2 Multi-Worker Concurrency Model & Lock Escalation Prevention

Under high worker concurrency (e.g. 16 Odoo Gevent/Prefork workers):
1. **Lock Escalation Disabling**: Odoo's fine-grained row locking could trigger table-level locks if more than 5,000 row locks accumulate. Lock escalation is disabled on high-volume transactional tables:
   ```sql
   ALTER TABLE stock_quant SET (LOCK_ESCALATION = DISABLE);
   ALTER TABLE account_move_line SET (LOCK_ESCALATION = DISABLE);
   ALTER TABLE mail_message SET (LOCK_ESCALATION = DISABLE);
   ```
2. **Explicit Table Hints**: Inventory reservations and sequence generation strictly specify `WITH (UPDLOCK, ROWLOCK, READPAST)`.

---

## 6. Schema Introspection & DDL Migration Subsystem (`odoo/tools/sql.py`)

### 6.1 Catalog Reflection Engine

All introspection queries in [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py) are decoupled into dialect-specific catalog queries:

```python
# odoo/tools/sql.py (MSSQL Catalog Introspection SPI)
def table_exists_mssql(cr: BaseCursor, tablename: str) -> bool:
    cr.execute("SELECT 1 FROM sys.tables WHERE name = %s AND schema_id = SCHEMA_ID('dbo')", (tablename,))
    return bool(cr.rowcount)

def table_columns_mssql(cr: BaseCursor, tablename: str) -> dict[str, dict]:
    query = """
        SELECT 
            c.name AS column_name,
            t.name AS udt_name,
            c.max_length AS character_maximum_length,
            c.is_nullable AS is_nullable
        FROM sys.columns c
        JOIN sys.types t ON c.user_type_id = t.user_type_id
        WHERE c.object_id = OBJECT_ID(%s)
    """
    cr.execute(query, (f"dbo.{tablename}",))
    return {row['column_name']: row for row in cr.dictfetchall()}

def get_foreign_keys_mssql(cr: BaseCursor, tablename1: str, columnname1: str,
                           tablename2: str, columnname2: str, ondelete: str) -> list[str]:
    query = """
        SELECT fk.name
        FROM sys.foreign_keys fk
        JOIN sys.foreign_key_columns fkc ON fk.object_id = fkc.constraint_object_id
        JOIN sys.tables t1 ON fk.parent_object_id = t1.object_id
        JOIN sys.columns c1 ON fkc.parent_object_id = c1.object_id AND fkc.parent_column_id = c1.column_id
        JOIN sys.tables t2 ON fk.referenced_object_id = t2.object_id
        JOIN sys.columns c2 ON fkc.referenced_object_id = c2.object_id AND fkc.referenced_column_id = c2.column_id
        WHERE t1.name = %s AND c1.name = %s
          AND t2.name = %s AND c2.name = %s
          AND fk.delete_referential_action_desc = %s
    """
    del_action = {
        'RESTRICT': 'NO_ACTION',
        'NO ACTION': 'NO_ACTION',
        'CASCADE': 'CASCADE',
        'SET NULL': 'SET_NULL',
        'SET DEFAULT': 'SET_DEFAULT'
    }[ondelete.upper()]
    cr.execute(query, (tablename1, columnname1, tablename2, columnname2, del_action))
    return [r[0] for r in cr.fetchall()]
```

---

### 6.2 Sequence Management: Native `SEQUENCE` Objects vs `IDENTITY`

In PostgreSQL, Odoo initializes sequences like `res_currency_id_seq` with `currval()`, `nextval()`, and `setval()` ([odoo/addons/base/data/base_data.sql:L124](file:///Users/agarwalsh/git/odoo/odoo/addons/base/data/base_data.sql#L124)).

In SQL Server, primary key generation standardizes on **T-SQL `SEQUENCE` objects**:
```sql
CREATE SEQUENCE [res_currency_id_seq] START WITH 1 INCREMENT BY 1;
CREATE TABLE [res_currency] (
    [id] INT NOT NULL DEFAULT (NEXT VALUE FOR [res_currency_id_seq]),
    [name] NVARCHAR(64) NOT NULL,
    [symbol] NVARCHAR(10) NOT NULL,
    CONSTRAINT [res_currency_pk] PRIMARY KEY CLUSTERED ([id])
);
```

---

### 6.3 Handling PostgreSQL Table Inheritance (`base_data.sql`)

In PostgreSQL, [odoo/addons/base/data/base_data.sql:L9-13](file:///Users/agarwalsh/git/odoo/odoo/addons/base/data/base_data.sql#L9-L13) uses `INHERITS (ir_actions)` for window/server/report action models.

In SQL Server, which does not support physical table inheritance:
1. `ir_actions` is created as a standalone base table with an explicit sequence.
2. Child action tables (`ir_act_window`, `ir_act_server`, `ir_act_report_xml`, `ir_act_url`, `ir_act_client`) are created with a foreign key referencing `ir_actions(id)`:
   ```sql
   CREATE TABLE [ir_act_window] (
       [id] INT NOT NULL,
       CONSTRAINT [ir_act_window_pk] PRIMARY KEY CLUSTERED ([id]),
       CONSTRAINT [ir_act_window_fk_ir_actions] FOREIGN KEY ([id]) REFERENCES [ir_actions]([id]) ON DELETE CASCADE
   );
   ```

---

## 7. Database Lifecycle & Backup/Restore Management (`odoo/service/db.py`)

### 7.1 Database Creation, Cloning, and Connection Termination

In [odoo/service/db.py:L213-254](file:///Users/agarwalsh/git/odoo/odoo/service/db.py#L213-L254), database dropping and cloning require terminating active client connections.

```python
# odoo/service/db.py (MSSQL Database Lifecycle Implementation)
def _drop_conn_mssql(cr: BaseCursor, db_name: str) -> None:
    """ Forcefully terminates all active connections to the target database. """
    cr.execute(f"ALTER DATABASE [{db_name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE")

def exp_drop_mssql(db_name: str) -> bool:
    Registry.delete(db_name)
    sql_db.close_db(db_name)

    db = sql_db.db_connect('master')
    with closing(db.cursor()) as cr:
        cr._cnx.autocommit = True
        _drop_conn_mssql(cr, db_name)
        cr.execute(f"DROP DATABASE [{db_name}]")

    fs = tools.config.filestore(db_name)
    if os.path.exists(fs):
        shutil.rmtree(fs)
    return True
```

---

### 7.2 Native Backup (`.bak`) & Azure BACPAC Integration

In [odoo/service/db.py:L278-300](file:///Users/agarwalsh/git/odoo/odoo/service/db.py#L278-L300), `dump_db()` is refactored to support SQL Server `.bak` native dumps and `.bacpac` cloud exports:

```python
# odoo/service/db.py (MSSQL Backup Routine)
def dump_db_mssql(db_name: str, stream, backup_format: str = 'zip', with_filestore: bool = True):
    with tempfile.TemporaryDirectory() as dump_dir:
        bak_file_path = os.path.join(dump_dir, 'database.bak')

        db = sql_db.db_connect('master')
        with closing(db.cursor()) as cr:
            cr._cnx.autocommit = True
            cr.execute(f"""
                BACKUP DATABASE [{db_name}]
                TO DISK = %s
                WITH FORMAT, INIT, COMPRESSION, CHECKSUM
            """, (bak_file_path,))

        if backup_format == 'zip':
            if with_filestore:
                filestore = tools.config.filestore(db_name)
                if os.path.exists(filestore):
                    shutil.copytree(filestore, os.path.join(dump_dir, 'filestore'))
            with open(os.path.join(dump_dir, 'manifest.json'), 'w') as fh:
                with sql_db.db_connect(db_name).cursor() as cr:
                    json.dump(dump_db_manifest(cr), fh, indent=4)

            osutil.zip_dir(dump_dir, stream, include_dir=False)
```

---

## 8. Wave-by-Wave Technical Execution Plan

The execution strategy divides the migration into five progressive waves:

```mermaid
gantt
    title Odoo MSSQL 5-Wave Migration Roadmap
    dateFormat  YYYY-MM-DD
    section Wave 1: Kernel
    Wave 1 (Cluster 1: ORM Kernel Tests - 17 modules)       :w1, 2026-09-01, 30d
    section Wave 2: Foundation
    Wave 2 (Cluster 2: Foundation & Utilities - 25 modules) :w2, after w1, 30d
    section Wave 3: Messaging
    Wave 3 (Cluster 3: Mail & Communication - 15 modules)   :w3, after w2, 30d
    section Wave 4: Verticals
    Wave 4 (Cluster 4: Leaf Business Apps - 366 modules)    :w4, after w3, 45d
    section Wave 5: Enterprise
    Wave 5 (Cluster 5: Enterprise Transactional Suite)      :w5, after w4, 45d
```

### 8.1 Wave 1: Cluster 1 (Standalone ORM & Kernel Test Modules - 17 modules)
* **Goal**: Validate fundamental SQL AST compilation, parameter binding, field descriptors, inheritance joins, aggregations, and XML/CSV data loading.
* **Target Modules**: [`test_convert`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_convert), [`test_converter`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_converter), [`test_read_group`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_read_group), [`test_access_rights`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_access_rights), [`test_inherits`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_inherits), [`test_inherits_depends`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_inherits_depends), [`test_search_panel`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_search_panel), [`test_action_bindings`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_action_bindings), [`test_mimetypes`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_mimetypes), [`test_translation_import`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_translation_import), [`test_data_module`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_data_module), [`test_lint`](file:///Users/agarwalsh/git/odoo/odoo/addons/test_lint).
* **Automated CI Validation Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql \
    -i test_convert,test_converter,test_read_group,test_access_rights,test_inherits,test_search_panel
  ```

### 8.2 Wave 2: Cluster 2 (Foundation & Technical Utilities - 25 modules)
* **Goal**: Validate core registry startup, base schema generation, HTTP routing, JSON-RPC controllers, sessions, unit of measure conversions, and longpolling bus.
* **Target Modules**: [`base`](file:///Users/agarwalsh/git/odoo/odoo/addons/base), [`web`](file:///Users/agarwalsh/git/odoo/addons/web), [`uom`](file:///Users/agarwalsh/git/odoo/addons/uom), [`barcodes`](file:///Users/agarwalsh/git/odoo/addons/barcodes), [`bus`](file:///Users/agarwalsh/git/odoo/addons/bus), [`utm`](file:///Users/agarwalsh/git/odoo/addons/utm), [`resource`](file:///Users/agarwalsh/git/odoo/addons/resource), [`base_import`](file:///Users/agarwalsh/git/odoo/addons/base_import), [`auth_totp`](file:///Users/agarwalsh/git/odoo/addons/auth_totp), [`base_sparse_field`](file:///Users/agarwalsh/git/odoo/addons/base_sparse_field), [`attachment_indexation`](file:///Users/agarwalsh/git/odoo/addons/attachment_indexation), [`social_media`](file:///Users/agarwalsh/git/odoo/addons/social_media), [`web_tour`](file:///Users/agarwalsh/git/odoo/addons/web_tour), [`http_routing`](file:///Users/agarwalsh/git/odoo/addons/http_routing).
* **Automated CI Validation Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql \
    -i base,web,uom,barcodes,bus,utm,resource,base_import,auth_totp
  ```

### 8.3 Wave 3: Cluster 3 (Communication & Messaging Subsystem - ~15 modules)
* **Goal**: Validate message chatter, thread followers, email composition, binary attachment streaming (`VARBINARY(MAX)`), activity reminders, and digest dispatches.
* **Target Modules**: [`mail`](file:///Users/agarwalsh/git/odoo/odoo/addons/mail), [`mail_bot`](file:///Users/agarwalsh/git/odoo/addons/mail_bot), [`mail_plugin`](file:///Users/agarwalsh/git/odoo/addons/mail_plugin), [`sms`](file:///Users/agarwalsh/git/odoo/addons/sms), [`snailmail`](file:///Users/agarwalsh/git/odoo/addons/snailmail), [`fetchmail`](file:///Users/agarwalsh/git/odoo/addons/fetchmail), [`digest`](file:///Users/agarwalsh/git/odoo/addons/digest), [`partner_autocomplete`](file:///Users/agarwalsh/git/odoo/addons/partner_autocomplete), [`phone_validation`](file:///Users/agarwalsh/git/odoo/addons/phone_validation).
* **Automated CI Validation Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql \
    -i mail,mail_bot,sms,snailmail,digest
  ```

### 8.4 Wave 4: Cluster 4 (Standalone Leaf Business Verticals - 366 modules)
* **Goal**: Validate independent business applications with zero downstream reverse dependencies (zero blast radius).
* **Target Modules**: [`fleet`](file:///Users/agarwalsh/git/odoo/addons/fleet), [`survey`](file:///Users/agarwalsh/git/odoo/addons/survey), [`event`](file:///Users/agarwalsh/git/odoo/addons/event), [`hr_expense`](file:///Users/agarwalsh/git/odoo/addons/hr_expense), [`hr_holidays`](file:///Users/agarwalsh/git/odoo/addons/hr_holidays), [`project`](file:///Users/agarwalsh/git/odoo/addons/project).
* **Automated CI Validation Command**:
  ```bash
  python3 odoo-bin --test-enable --stop-after-init --db_backend=mssql \
    -i fleet,survey,event,hr_expense,hr_holidays,project
  ```

### 8.5 Wave 5: Cluster 5 (Enterprise Transactional Suite - 25 modules)
* **Goal**: Full business cycle verification under heavy concurrency (`sale` -> `stock` -> `account` -> `reconciliation`), row locking hints (`WITH (UPDLOCK, ROWLOCK)`), quant reservation (`READPAST`), FIFO/AVCO inventory valuation, and multi-currency exchange.
* **Target Modules**: [`account`](file:///Users/agarwalsh/git/odoo/addons/account), [`sale`](file:///Users/agarwalsh/git/odoo/addons/sale), [`purchase`](file:///Users/agarwalsh/git/odoo/addons/purchase), [`stock`](file:///Users/agarwalsh/git/odoo/addons/stock), [`mrp`](file:///Users/agarwalsh/git/odoo/addons/mrp), [`point_of_sale`](file:///Users/agarwalsh/git/odoo/addons/point_of_sale).
* **Automated CI Validation Command**:
### 8.6 Podman Container Setup for Local Testing & CI/CD Pipeline

To ensure reproducible testing across developer environments (Linux, macOS) and automated CI runners, the official standard container runtime is **Podman** running the official Microsoft SQL Server 2022 container image:
* **Container Image**: `mcr.microsoft.com/mssql/server:2022-latest`
* **Container Engine**: **Podman** (rootless or system-level)

#### 8.6.1 Podman Local Launch Command
```bash
# Start SQL Server 2022 on Podman
podman run -d \
  --name odoo-mssql-2022 \
  -e "ACCEPT_EULA=Y" \
  -e "MSSQL_SA_PASSWORD=StrongPassword!123" \
  -p 1433:1433 \
  mcr.microsoft.com/mssql/server:2022-latest
```

#### 8.6.2 Podman Compose Configuration (`docker-compose.yml` / `podman-compose.yml`)
```yaml
version: '3.8'

services:
  mssql:
    image: mcr.microsoft.com/mssql/server:2022-latest
    container_name: odoo_mssql_podman
    environment:
      - ACCEPT_EULA=Y
      - MSSQL_SA_PASSWORD=StrongPassword!123
    ports:
      - "1433:1433"
    volumes:
      - mssql_data:/var/opt/mssql/data

volumes:
  mssql_data:
```

#### 8.6.3 Database Snapshot Isolation Initialization
```bash
# Initialize test database with Read Committed Snapshot Isolation (RCSI)
podman exec -i odoo-mssql-2022 /opt/mssql-tools18/bin/sqlcmd \
  -S localhost -U sa -P "StrongPassword!123" -C -Q "
    IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'test_odoo_mssql')
    BEGIN
      CREATE DATABASE [test_odoo_mssql] COLLATE Latin1_General_100_CI_AI_SC_UTF8;
      ALTER DATABASE [test_odoo_mssql] SET READ_COMMITTED_SNAPSHOT ON WITH ROLLBACK IMMEDIATE;
      ALTER DATABASE [test_odoo_mssql] SET ALLOW_SNAPSHOT_ISOLATION ON;
    END
"
```

---

## 9. High Availability, Security & Performance Architecture

### 9.1 Always On Availability Groups & Read Replica Routing

To support enterprise read scale-out, Odoo routes read-only operations (`cr.readonly == True`) to secondary AG replicas:

```
+-----------------------------------------------------------------------------------+
|                              Odoo Application Server                              |
|         Write Transactions (env.cr)            Read-Only Queries (cr.readonly)    |
+-----------------------------------------------------------------------------------+
                       │                                       │
                       ▼                                       ▼
+---------------------------------------------+ +-----------------------------------+
|        Primary Connection Pool              | |     Secondary Read-Only Pool      |
|  - DSN: ApplicationIntent=ReadWrite         | |  - DSN: ApplicationIntent=ReadOnly|
|  - Target: AG Listener Endpoint             | |  - Target: AG Listener Endpoint   |
+---------------------------------------------+ +-----------------------------------+
                       │                                       │
                       ▼                                       ▼
+---------------------------------------------+ +-----------------------------------+
|      SQL Server Primary AG Replica          | |   SQL Server Secondary Replicas   |
|            (Read/Write Node)                | |     (Read-Only Scale-out Nodes)   |
+---------------------------------------------+ +-----------------------------------+
```

Connection configuration:
* `ApplicationIntent=ReadOnly`
* `MultiSubnetFailover=Yes`

---

### 9.2 Enterprise Authentication: Microsoft Entra ID & Kerberos

The architecture supports three enterprise authentication tiers:
1. **Microsoft Entra ID (Azure AD Managed Identity)**: Passwordless authentication for Azure VMs, Azure Container Apps, and AKS.
2. **Microsoft Entra ID Service Principal**: Token-based authentication using Azure Client ID and Client Secret.
3. **Windows Integrated / Kerberos Authentication**: Enterprise on-premises Active Directory single sign-on.

---

### 9.3 Query Optimizer & Execution Plan Tuning

1. **Parameter Sniffing Mitigation**: For complex search queries generated by user filters, queries with high variance in selectivity can append `OPTION (RECOMPILE)` or `OPTION (OPTIMIZE FOR UNKNOWN)` when executed via `MSSQLCursor`.
2. **Filtered Indexes**: In [odoo/tools/sql.py](file:///Users/agarwalsh/git/odoo/odoo/tools/sql.py), index creation with `WHERE active = true` translates directly to SQL Server Filtered Indexes:
   ```sql
   CREATE NONCLUSTERED INDEX res_partner_active_name_idx
   ON res_partner (name)
   WHERE active = 1;
   ```
3. **Statistics & Maintenance**: Auto-create statistics (`AUTO_CREATE_STATISTICS ON`) and auto-update statistics asynchronously (`AUTO_UPDATE_STATISTICS_ASYNC ON`) are mandated on all Odoo databases.

---

## 10. Architectural Verification & Quality Gates

| Quality Gate ID | Area | Verification Standard | Automated Check Tool / Metric |
| :--- | :--- | :--- | :--- |
| **QG-01** | **API Compatibility** | 0 signature modifications on BaseModel, Field, Domain, Query | AST public symbol inspection script |
| **QG-02** | **Test Pass Rate** | 100% green tests across Waves 1 to 5 | Podman / Containerized CI pipeline |
| **QG-03** | **Concurrency Safety** | Zero deadlocks / zero lost updates during 100 concurrent checkout workers | Locust load test suite |
| **QG-04** | **Data Roundtrip** | 100% byte fidelity for JSON, Datetime2, Bit, Varbinary | Bidirectional migration test suite |
| **QG-05** | **Latency Parity** | P95 transaction latency $\le 5\%$ variance relative to PostgreSQL 16 | JMeter benchmark reporting |
