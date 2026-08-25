# Part of Odoo. See LICENSE file for full copyright and licensing details.

"""
The Database connector layer for Odoo supporting PostgreSQL and Microsoft SQL Server (MSSQL).
Provides abstract BaseCursor & BaseConnectionPool interfaces with concrete PostgreSQLCursor
and MSSQLCursor implementations, transaction management, savepoints, connection pooling,
and normalized database diagnostics.
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
import typing
import uuid
import warnings
from contextlib import contextmanager
from datetime import datetime, timedelta
from inspect import currentframe

import psycopg2
import psycopg2.extensions
import psycopg2.extras
import psycopg2.errors
from psycopg2.extensions import ISOLATION_LEVEL_REPEATABLE_READ
from psycopg2.pool import PoolError
from psycopg2.sql import Composable
from werkzeug import urls

try:
    import pyodbc
except ImportError:
    pyodbc = None  # type: ignore

try:
    import pymssql
except ImportError:
    pymssql = None  # type: ignore

import odoo

from . import tools
from .release import MIN_PG_VERSION
from .tools import config, SQL
from .tools.func import frame_codeinfo, locked
from .tools.misc import Callbacks, real_time

if typing.TYPE_CHECKING:
    from collections.abc import Iterable, Iterator
    from odoo.orm.environments import Transaction

    T = typing.TypeVar('T')

    # when type checking, the BaseCursor exposes methods of the psycopg cursor
    _CursorProtocol = psycopg2.extensions.cursor
else:
    _CursorProtocol = object


def undecimalize(value, cr) -> float | None:
    if value is None:
        return None
    return float(value)


DECIMAL_TO_FLOAT_TYPE = psycopg2.extensions.new_type((1700,), 'float', undecimalize)
psycopg2.extensions.register_type(DECIMAL_TO_FLOAT_TYPE)
psycopg2.extensions.register_type(psycopg2.extensions.new_array_type((1231,), 'float[]', DECIMAL_TO_FLOAT_TYPE))

_logger = logging.getLogger(__name__)
_logger_conn = _logger.getChild("connection")

re_from = re.compile(r'\bfrom\s+"?([a-zA-Z_0-9]+)\b', re.IGNORECASE)
re_into = re.compile(r'\binto\s+"?([a-zA-Z_0-9]+)\b', re.IGNORECASE)


def categorize_query(decoded_query: str) -> tuple[typing.Literal['from', 'into'], str] | tuple[typing.Literal['other'], None]:
    res_into = re_into.search(decoded_query)
    # prioritize `insert` over `select` so `select` subqueries are not
    # considered when inside a `insert`
    if res_into:
        return 'into', res_into.group(1)

    res_from = re_from.search(decoded_query)
    if res_from:
        return 'from', res_from.group(1)

    return 'other', None


sql_counter: int = 0

MAX_IDLE_TIMEOUT = int(os.getenv("ODOO_DB_MAX_IDLE_TIMEOUT", "600"))


# -------------------------------------------------------------------------
# Normalized Diagnostics & Exception Framework
# -------------------------------------------------------------------------

class NormalizedDiagnostics:
    def __init__(self, table_name: str | None = None, constraint_name: str | None = None,
                 message_detail: str | None = None, column_name: str | None = None):
        self.table_name = table_name
        self.constraint_name = constraint_name
        self.message_detail = message_detail
        self.column_name = column_name

    def __repr__(self):
        return f"<NormalizedDiagnostics table={self.table_name!r} constraint={self.constraint_name!r} column={self.column_name!r}>"


class OdooDBError(Exception):
    def __init__(self, message: str = '', diag: NormalizedDiagnostics | None = None, native_code: int | None = None):
        super().__init__(message)
        self._diag = diag or NormalizedDiagnostics()
        self.native_code = native_code

    @property
    def diag(self) -> NormalizedDiagnostics:
        return self._diag


class UniqueViolation(OdooDBError): pass
class ForeignKeyViolation(OdooDBError): pass
class NotNullViolation(OdooDBError): pass
class DeadlockDetected(OdooDBError): pass
class LockNotAvailable(OdooDBError): pass
class CheckViolation(OdooDBError): pass


RE_UNIQUE_CONSTRAINT = re.compile(
    r"Violation of (?:UNIQUE KEY|PRIMARY KEY) constraint '([^']+)'.*?Cannot insert duplicate key in object '(?:dbo\.)?([^']+)'.*?The duplicate key value is \(([^)]+)\)",
    re.DOTALL | re.IGNORECASE,
)
RE_UNIQUE_INDEX = re.compile(
    r"Cannot insert duplicate key row in object '(?:dbo\.)?([^']+)' with unique index '([^']+)'.*?The duplicate key value is \(([^)]+)\)",
    re.DOTALL | re.IGNORECASE,
)
RE_FK_CONSTRAINT = re.compile(
    r"The (?:INSERT|UPDATE|DELETE) statement conflicted with the (?:FOREIGN KEY|CHECK|REFERENCE) constraint ['\"]([^'\"]+)['\"]\.\s*The conflict occurred in database ['\"][^'\"]+['\"], table ['\"](?:dbo\.)?([^'\"]+)['\"](?:,\s*column ['\"]([^'\"]+)['\"])?",
    re.DOTALL | re.IGNORECASE,
)
RE_NOT_NULL = re.compile(
    r"Cannot insert the value NULL into column ['\"]([^'\"]+)['\"], table ['\"](?:[^\.]+\.)?(?:dbo\.)?([^'\"]+)['\"]; column does not allow nulls\.",
    re.DOTALL | re.IGNORECASE,
)


def translate_mssql_exception(exc: Exception, cr: BaseCursor) -> Exception:
    """ Translates a SQL Server / ODBC error into normalized Odoo database exceptions. """
    error_msg = str(exc)
    args = getattr(exc, 'args', ())
    if len(args) > 1 and isinstance(args[1], str):
        error_msg = args[1]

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
            diag.column_name = m.group(3) if m.lastindex and m.lastindex >= 3 else None
        return ForeignKeyViolation(error_msg, diag, native_code)

    elif native_code == 515:  # Not Null Violation
        m = RE_NOT_NULL.search(error_msg)
        if m:
            diag.column_name = m.group(1)
            diag.table_name = m.group(2).split('.')[-1].replace('[', '').replace(']', '')
        return NotNullViolation(error_msg, diag, native_code)

    elif native_code == 1205:  # Deadlock
        return DeadlockDetected(error_msg, diag, native_code)

    elif native_code == 1222:  # Lock timeout / NOWAIT failure
        return LockNotAvailable(error_msg, diag, native_code)

    return exc


# -------------------------------------------------------------------------
# Savepoints
# -------------------------------------------------------------------------

class Savepoint:
    """ Reifies an active breakpoint, allows :meth:`BaseCursor.savepoint` users
    to internally rollback the savepoint (as many times as they want) without
    having to implement their own savepointing, or triggering exceptions.

    Should normally be created using :meth:`BaseCursor.savepoint` rather than
    directly.
    """

    def __init__(self, cr: _CursorProtocol):
        self.name = "sp_" + uuid.uuid4().hex[:28]
        self._cr = cr
        self.closed: bool = False
        if getattr(cr, '_backend_name', 'postgresql') == 'mssql' or isinstance(cr, MSSQLCursor):
            cr.execute(f"SAVE TRANSACTION {self.name}")
        else:
            cr.execute('SAVEPOINT "%s"' % self.name)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close(rollback=exc_type is not None)

    def close(self, *, rollback: bool = True):
        if not self.closed:
            self._close(rollback)

    def rollback(self):
        if getattr(self._cr, '_backend_name', 'postgresql') == 'mssql' or isinstance(self._cr, MSSQLCursor):
            self._cr.execute(f"ROLLBACK TRANSACTION {self.name}")
        else:
            self._cr.execute('ROLLBACK TO SAVEPOINT "%s"' % self.name)

    def _close(self, rollback: bool):
        if rollback:
            self.rollback()
        # In SQL Server (T-SQL), RELEASE SAVEPOINT is a NO-OP and savepoints are auto-released
        if getattr(self._cr, '_backend_name', 'postgresql') != 'mssql' and not isinstance(self._cr, MSSQLCursor):
            self._cr.execute('RELEASE SAVEPOINT "%s"' % self.name)
        self.closed = True


class _FlushingSavepoint(Savepoint):
    def __init__(self, cr: BaseCursor):
        cr.flush()
        super().__init__(cr)

    def rollback(self):
        assert isinstance(self._cr, BaseCursor)
        self._cr.clear()
        super().rollback()

    def _close(self, rollback: bool):
        assert isinstance(self._cr, BaseCursor)
        try:
            if not rollback:
                self._cr.flush()
        except Exception:
            rollback = True
            raise
        finally:
            super()._close(rollback)


# -------------------------------------------------------------------------
# Base Cursor & Dialect Cursor Implementations
# -------------------------------------------------------------------------

class BaseCursor(_CursorProtocol):
    """ Base class for database cursors that manage pre/post commit hooks,
    transaction lifecycle, execution, and dictionary fetching. """
    IN_MAX = 1000   # limit on size of IN queries

    transaction: Transaction | None
    cache: dict[typing.Any, typing.Any]
    dbname: str
    _backend_name: str = 'postgresql'

    def __init__(self) -> None:
        self.precommit = Callbacks()
        self.postcommit = Callbacks()
        self.prerollback = Callbacks()
        self.postrollback = Callbacks()
        self._now: datetime | None = None
        self.cache = {}
        self.transaction = None
        self._closed: bool = True

    def flush(self) -> None:
        """ Flush the current transaction, and run precommit hooks. """
        for _ in range(10):  # limit number of iterations
            if self.transaction is not None:
                self.transaction.flush()
            if not self.precommit:
                break
            self.precommit.run()
        else:
            _logger.warning("Too many iterations for flushing the cursor!")

    def clear(self) -> None:
        """ Clear the current transaction, and clear precommit hooks. """
        if self.transaction is not None:
            self.transaction.clear()
        self.precommit.clear()

    def reset(self) -> None:
        """ Reset the current transaction (this invalidates more that clear()).
            This method should be called only right after commit() or rollback().
        """
        if self.transaction is not None:
            self.transaction.reset()

    def execute(self, query, params=None, log_exceptions: bool = True) -> None:
        """ Execute a query inside the current transaction. """
        raise NotImplementedError

    def commit(self) -> None:
        """ Commit the current transaction. """
        raise NotImplementedError

    def rollback(self) -> None:
        """ Rollback the current transaction. """
        raise NotImplementedError

    def savepoint(self, flush: bool = True) -> Savepoint:
        """ Context manager entering in a new savepoint. """
        if flush:
            return _FlushingSavepoint(self)
        else:
            return Savepoint(self)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            if exc_type is None:
                self.commit()
        finally:
            self.close()

    def dictfetchone(self) -> dict[str, typing.Any] | None:
        """ Return the first row as a dict (column_name -> value) or None if no rows are available. """
        raise NotImplementedError

    def dictfetchmany(self, size: int) -> list[dict[str, typing.Any]]:
        res: list[dict[str, typing.Any]] = []
        while size > 0 and (row := self.dictfetchone()) is not None:
            res.append(row)
            size -= 1
        return res

    def dictfetchall(self) -> list[dict[str, typing.Any]]:
        """ Return all rows as dicts (column_name -> value). """
        res: list[dict[str, typing.Any]] = []
        while (row := self.dictfetchone()) is not None:
            res.append(row)
        return res

    def split_for_in_conditions(self, ids: Iterable[T], size: int = 0) -> Iterator[tuple[T, ...]]:
        warnings.warn("Deprecated since 19.0, use split_every(cr.IN_MAX, ids)", DeprecationWarning)
        return tools.misc.split_every(size or self.IN_MAX, ids)

    def now(self) -> datetime:
        """ Return the transaction's timestamp in UTC. """
        raise NotImplementedError

    def mogrify(self, query, params=None) -> bytes:
        raise NotImplementedError

    def execute_values(self, sql, argslist, template=None, page_size=100, fetch=False):
        """ Execute query using execute_values pattern. """
        raise NotImplementedError

    def close(self) -> None:
        raise NotImplementedError

    @property
    def closed(self) -> bool:
        return self._closed

    @property
    def readonly(self) -> bool:
        return getattr(self, '_readonly', False)

    @readonly.setter
    def readonly(self, value: bool):
        self._readonly = bool(value)


class PostgreSQLCursor(BaseCursor):
    """ Represents an open transaction to the PostgreSQL DB backend,
        acting as a lightweight wrapper around psycopg2's cursor objects.
    """
    _backend_name = 'postgresql'
    sql_from_log: dict[str, tuple[int, float]]
    sql_into_log: dict[str, tuple[int, float]]
    sql_log_count: int

    def __init__(self, pool: BaseConnectionPool, dbname: str, dsn: dict):
        super().__init__()
        self.sql_from_log = {}
        self.sql_into_log = {}
        self.sql_log_count = 0

        self._closed: bool = True
        self.__pool: BaseConnectionPool = pool
        self.dbname = dbname

        self._cnx: PsycoConnection = pool.borrow(dsn)
        self._obj: psycopg2.extensions.cursor = self._cnx.cursor()
        if _logger.isEnabledFor(logging.DEBUG):
            self.__caller = frame_codeinfo(currentframe(), 2)
        else:
            self.__caller = False
        self._closed = False
        self.connection.set_isolation_level(ISOLATION_LEVEL_REPEATABLE_READ)
        self.connection.set_session(readonly=pool.readonly)

        if os.getenv('ODOO_FAKETIME_TEST_MODE') and self.dbname in tools.config['db_name']:
            self.execute("SET search_path = public, pg_catalog;")
            self.commit()

    def __build_dict(self, row: tuple) -> dict[str, typing.Any]:
        description = self._obj.description
        assert description, "Query does not have results"
        return {column.name: row[index] for index, column in enumerate(description)}

    def dictfetchone(self) -> dict[str, typing.Any] | None:
        row = self._obj.fetchone()
        return self.__build_dict(row) if row else None

    def dictfetchmany(self, size: int) -> list[dict[str, typing.Any]]:
        return [self.__build_dict(row) for row in self._obj.fetchmany(size)]

    def dictfetchall(self) -> list[dict[str, typing.Any]]:
        return [self.__build_dict(row) for row in self._obj.fetchall()]

    def now(self) -> datetime:
        if self._now is None:
            self.execute("SELECT (now() AT TIME ZONE 'UTC')")
            row = self.fetchone()
            assert row
            self._now = row[0]
        return self._now

    def __del__(self):
        if not self._closed and not self._cnx.closed:
            msg = "Cursor not closed explicitly\n"
            if self.__caller:
                msg += "Cursor was created at %s:%s" % self.__caller
            else:
                msg += "Please enable sql debugging to trace the caller."
            _logger.warning(msg)
            self._close(True)

    def _format(self, query, params=None) -> str:
        encoding = psycopg2.extensions.encodings[self.connection.encoding]
        return self.mogrify(query, params).decode(encoding, 'replace')

    def mogrify(self, query, params=None) -> bytes:
        if isinstance(query, SQL):
            assert params is None, "Unexpected parameters for SQL query object"
            query, params = query.code, query.params
        return self._obj.mogrify(query, params)

    def execute(self, query, params=None, log_exceptions: bool = True) -> None:
        global sql_counter

        if isinstance(query, SQL):
            assert params is None, "Unexpected parameters for SQL query object"
            query, params = query.code, query.params

        if params and not isinstance(params, (tuple, list, dict)):
            raise ValueError("SQL query parameters should be a tuple, list or dict; got %r" % (params,))

        start = real_time()
        update_query_endtime_functions = []
        current_thread = threading.current_thread()
        for hook in getattr(current_thread, 'query_hooks', ()):
            func = hook(self, query, params, start, 10)
            if func and callable(func):
                update_query_endtime_functions.append(func)

        try:
            self._obj.execute(query, params)
        except Exception as e:
            if log_exceptions:
                _logger.error("bad query: %s\nERROR: %s", self._obj.query or query, e)
            raise
        finally:
            delay = real_time() - start
            if _logger.isEnabledFor(logging.DEBUG):
                _logger.debug("[%.3f ms] query: %s", 1000 * delay, self._format(query, params))

        sql_counter += 1

        if _logger.isEnabledFor(logging.DEBUG):
            self.sql_log_count += 1
            mode, table = categorize_query(self._obj.query.decode('utf-8', 'replace'))
            if mode == 'from':
                stat_count, stat_time = self.sql_from_log.get(table, (0, 0))
                self.sql_from_log[table] = (stat_count + 1, stat_time + delay)
            elif mode == 'into':
                stat_count, stat_time = self.sql_into_log.get(table, (0, 0))
                self.sql_into_log[table] = (stat_count + 1, stat_time + delay)

        for func in update_query_endtime_functions:
            func(delay)

    def print_log(self) -> None:
        if not _logger.isEnabledFor(logging.DEBUG):
            return

        def process(log_type):
            sqllog = self.sql_from_log if log_type == 'from' else self.sql_into_log
            if not sqllog:
                return
            total = 0
            if _logger.isEnabledFor(logging.DEBUG):
                _logger.debug("SQL LOG %s:", log_type)
                for table, (stat_count, stat_time) in sorted(sqllog.items(), key=lambda k: k[1]):
                    delay = timedelta(microseconds=stat_time)
                    _logger.debug("table: %s: %s/%s", table, delay, stat_count)
                    total += stat_time
                sqllog.clear()
            total_delay = timedelta(microseconds=total)
            _logger.debug("SUM %s:%s/%d [%d]", log_type, total_delay, self.sql_log_count, sql_counter)

        process('from')
        process('into')
        self.sql_log_count = 0

    @contextmanager
    def _enable_logging(self):
        level = _logger.level
        _logger.setLevel(logging.DEBUG)
        try:
            yield
        finally:
            _logger.setLevel(level)

    def close(self) -> None:
        if not self.closed:
            return self._close(False)

    def _close(self, leak: bool = False) -> None:
        if not self._obj:
            return

        self.cache.clear()
        self.print_log()
        self._obj.close()
        del self._obj

        self.rollback()
        self._closed = True

        if leak:
            self._cnx.leaked = True  # type: ignore
        else:
            chosen_template = tools.config['db_template']
            keep_in_pool = self.dbname not in ('template0', 'template1', 'postgres', chosen_template)
            self.__pool.give_back(self._cnx, keep_in_pool=keep_in_pool)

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

    def execute_values(self, sql, argslist, template=None, page_size=100, fetch=False):
        sql_str = sql.code if hasattr(sql, 'code') else str(sql)
        return psycopg2.extras.execute_values(self._obj, sql_str, argslist, template=template, page_size=page_size, fetch=fetch)

    def __getattr__(self, name):
        if self._closed and name == '_obj':
            raise psycopg2.InterfaceError("Cursor already closed")
        return getattr(self._obj, name)

    @property
    def closed(self) -> bool:
        return self._closed or bool(self._cnx.closed)

    @property
    def readonly(self) -> bool:
        if hasattr(self, '_readonly'):
            return self._readonly
        return bool(self._cnx.readonly) if hasattr(self, '_cnx') and self._cnx else False

    @readonly.setter
    def readonly(self, value: bool):
        self._readonly = bool(value)


# Backward-compatible alias for PostgreSQL Cursor
Cursor = PostgreSQLCursor


class MSSQLCursor(BaseCursor):
    """ Represents an open transaction to Microsoft SQL Server,
        acting as a lightweight wrapper around pyodbc / pymssql cursor objects.
    """
    _backend_name = 'mssql'

    def __init__(self, pool: BaseConnectionPool, dbname: str, dsn: dict):
        super().__init__()
        self._closed: bool = True
        self.__pool: BaseConnectionPool = pool
        self.dbname = dbname

        self._cnx = pool.borrow(dsn)
        self._obj = self._cnx.cursor()
        if _logger.isEnabledFor(logging.DEBUG):
            self.__caller = frame_codeinfo(currentframe(), 2)
        else:
            self.__caller = False
        self._closed = False
        self._statement_timeout = int(tools.config.get('limit_time_real', 120))

    def __build_dict(self, row: typing.Any) -> dict[str, typing.Any]:
        description = self._obj.description
        assert description, "Query does not have results"
        return {column[0]: row[index] for index, column in enumerate(description)}

    def dictfetchone(self) -> dict[str, typing.Any] | None:
        try:
            row = self._obj.fetchone()
            return self.__build_dict(row) if row else None
        except Exception as e:
            if "No results" in str(e) or "Previous SQL was not a query" in str(e):
                return None
            raise

    def dictfetchmany(self, size: int) -> list[dict[str, typing.Any]]:
        try:
            rows = self._obj.fetchmany(size)
            return [self.__build_dict(row) for row in rows]
        except Exception as e:
            if "No results" in str(e) or "Previous SQL was not a query" in str(e):
                return []
            raise

    def dictfetchall(self) -> list[dict[str, typing.Any]]:
        try:
            rows = self._obj.fetchall()
            return [self.__build_dict(row) for row in rows]
        except Exception as e:
            if "No results" in str(e) or "Previous SQL was not a query" in str(e):
                return []
            raise

    def now(self) -> datetime:
        if self._now is None:
            self.execute("SELECT SYSUTCDATETIME()")
            row = self._obj.fetchone()
            assert row
            self._now = row[0]
        return self._now

    def _adapt_param_value(self, val: typing.Any) -> typing.Any:
        if isinstance(val, bool):
            return 1 if val else 0
        if isinstance(val, (bytes, bytearray, memoryview)):
            if pyodbc is not None:
                return pyodbc.Binary(bytes(val))
            return bytes(val)
        if hasattr(val, 'adapted') and isinstance(val.adapted, (bytes, bytearray)):
            if pyodbc is not None:
                return pyodbc.Binary(bytes(val.adapted))
            return bytes(val.adapted)
        if isinstance(val, (dict, list)) and not isinstance(val, tuple):
            return json.dumps(val)
        return val

    @property
    def _uses_qmark_params(self) -> bool:
        raw_cnx = getattr(self._cnx, '_raw', self._cnx)
        return 'pyodbc' in type(raw_cnx).__module__ if raw_cnx else True

    def _prepare_query_and_params(self, query: str, params: tuple | list | dict | None) -> tuple[str, list | dict]:
        """ Adapts query placeholders (%s -> ? for pyodbc, preserving %s for pymssql) and converts parameter types. """
        if not params:
            return (query.replace('%%', '%') if self._uses_qmark_params else query), []

        use_qmark = self._uses_qmark_params

        if isinstance(params, dict):
            if use_qmark:
                param_order = []
                def replace_named(match):
                    name = match.group(1)
                    param_order.append(params[name])
                    return '?'
                converted_query = re.sub(r'%\(([^)]+)\)s', replace_named, query)
                adapted_params = [self._adapt_param_value(p) for p in param_order]
                return converted_query.replace('%%', '%'), adapted_params
            else:
                adapted_dict = {k: self._adapt_param_value(v) for k, v in params.items()}
                return query, adapted_dict

        # Positional %s conversion
        param_list = list(params)
        adapted_params = [self._adapt_param_value(p) for p in param_list]
        if use_qmark:
            def replace_pos(match):
                m = match.group(0)
                if m == '%%':
                    return '%'
                elif m == '%s':
                    return '?'
                return m
            converted_query = re.sub(r'%%|%s', replace_pos, query)
            return converted_query, adapted_params

        return query, adapted_params

    def mogrify(self, query: str | SQL, params: tuple | list | dict | None = None) -> bytes:
        if isinstance(query, SQL):
            assert params is None, "Unexpected parameters for SQL query object"
            query_code, params = query.code, query.params
        else:
            query_code = query

        prepared_query, prepared_params = self._prepare_query_and_params(query_code, params)
        res = prepared_query
        for p in prepared_params:
            res = res.replace('?', repr(p), 1)
        return res.encode('utf-8', 'replace')

    def execute(self, query: str | SQL, params: tuple | list | dict | None = None, log_exceptions: bool = True) -> None:
        global sql_counter
        sql_counter += 1

        if isinstance(query, SQL):
            assert params is None, "Unexpected parameters for SQL query object"
            query_code, params = query.code, query.params
        else:
            query_code = query

        prepared_query, prepared_params = self._prepare_query_and_params(query_code, params)

        start = real_time()
        update_query_endtime_functions = []
        current_thread = threading.current_thread()
        for hook in getattr(current_thread, 'query_hooks', ()):
            func = hook(self, prepared_query, prepared_params, start, 10)
            if func and callable(func):
                update_query_endtime_functions.append(func)

        try:
            if prepared_params:
                self._obj.execute(prepared_query, prepared_params)
            else:
                self._obj.execute(prepared_query)
        except Exception as e:
            translated_exc = translate_mssql_exception(e, self)
            if log_exceptions:
                _logger.error("bad query: %s\nPARAMS: %r\nERROR: %s", prepared_query, prepared_params, translated_exc)
            raise translated_exc from e
        finally:
            delay = real_time() - start
            if _logger.isEnabledFor(logging.DEBUG):
                _logger.debug("[%.3f ms] query: %s | params: %r", 1000 * delay, prepared_query, prepared_params)

        for func in update_query_endtime_functions:
            func(delay)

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

    def close(self) -> None:
        if not self.closed:
            return self._close(False)

    def _close(self, leak: bool = False) -> None:
        if not self._obj:
            return

        self.cache.clear()
        try:
            self._obj.close()
        except Exception:
            pass
        del self._obj

        self.rollback()
        self._closed = True
        self.__pool.give_back(self._cnx, keep_in_pool=not leak)

    def __del__(self):
        if not self._closed:
            msg = "Cursor not closed explicitly\n"
            if self.__caller:
                msg += "Cursor was created at %s:%s" % self.__caller
            else:
                msg += "Please enable sql debugging to trace the caller."
            _logger.warning(msg)
            self._close(True)

    def execute_values(self, sql, argslist, template=None, page_size=100, fetch=False):
        """ Batch execution for MSSQL. """
        results = []
        sql_str = sql.code if hasattr(sql, 'code') else str(sql)
        for i in range(0, len(argslist), page_size):
            chunk = argslist[i:i + page_size]
            for args in chunk:
                self.execute(sql_str, args)
                if fetch:
                    results.extend(self.fetchall())
        return results if fetch else None

    def __getattr__(self, name):
        if self._closed and name == '_obj':
            raise Exception("Cursor already closed")
        return getattr(self._obj, name)

    @property
    def closed(self) -> bool:
        return self._closed or bool(getattr(self._cnx, 'closed', False))

    @property
    def readonly(self) -> bool:
        if hasattr(self, '_readonly'):
            return self._readonly
        return bool(self.__pool.readonly) if hasattr(self, '_MSSQLCursor__pool') and self.__pool else False

    @readonly.setter
    def readonly(self, value: bool):
        self._readonly = bool(value)


# -------------------------------------------------------------------------
# Connection Classes & Backend Pool Subsystem
# -------------------------------------------------------------------------

class PsycoConnection(psycopg2.extensions.connection):
    _pool_in_use: bool = False
    _pool_last_used: float = 0

    def lobject(*args, **kwargs):
        pass

    if hasattr(psycopg2.extensions, 'ConnectionInfo'):
        @property
        def info(self):
            class PsycoConnectionInfo(psycopg2.extensions.ConnectionInfo):
                @property
                def password(self):
                    pass
            return PsycoConnectionInfo(self)


class BaseConnectionPool:
    """ Abstract base interface for connection pools across database engines. """

    def __init__(self, maxconn: int = 64, readonly: bool = False):
        self._maxconn = max(maxconn, 1)
        self._readonly = readonly
        self._lock = threading.Lock()

    @property
    def readonly(self) -> bool:
        return self._readonly

    def borrow(self, connection_info: dict) -> typing.Any:
        raise NotImplementedError

    def give_back(self, connection: typing.Any, keep_in_pool: bool = True) -> None:
        raise NotImplementedError

    def close_all(self, dsn: dict | str | None = None) -> None:
        raise NotImplementedError


_BACKENDS: dict[str, type[BaseConnectionPool]] = {}


def register_backend(name: str):
    """ Decorator to register a connection pool class for a database backend engine. """
    def decorator(cls: type[BaseConnectionPool]):
        _BACKENDS[name] = cls
        return cls
    return decorator


def get_backend_name() -> str:
    """ Returns the active database backend name from configuration. """
    return tools.config.get('db_backend', 'postgresql')


@register_backend('postgresql')
class PostgreSQLConnectionPool(BaseConnectionPool):
    """ The pool of connections to PostgreSQL databases. """
    _connections: list[PsycoConnection]

    def __init__(self, maxconn: int = 64, readonly: bool = False):
        super().__init__(maxconn=maxconn, readonly=readonly)
        self._connections = []

    def __repr__(self):
        used = sum(1 for c in self._connections if c._pool_in_use)
        count = len(self._connections)
        mode = 'read-only' if self._readonly else 'read/write'
        return f"PostgreSQLConnectionPool({mode};used={used}/count={count}/max={self._maxconn})"

    def _debug(self, msg: str, *args):
        _logger_conn.debug(('%r ' + msg), self, *args)

    @locked
    def borrow(self, connection_info: dict) -> PsycoConnection:
        # free idle, dead and leaked connections
        for i, cnx in tools.reverse_enumerate(self._connections):
            if not cnx._pool_in_use and not cnx.closed and time.time() - cnx._pool_last_used > MAX_IDLE_TIMEOUT:
                self._debug('Close connection at index %d: %r', i, cnx.dsn)
                cnx.close()
            if cnx.closed:
                self._connections.pop(i)
                self._debug('Removing closed connection at index %d: %r', i, cnx.dsn)
                continue
            if getattr(cnx, 'leaked', False):
                delattr(cnx, 'leaked')
                cnx._pool_in_use = False
                _logger.info('%r: Free leaked connection to %r', self, cnx.dsn)

        for i, cnx in enumerate(self._connections):
            if not cnx._pool_in_use and self._dsn_equals(cnx.dsn, connection_info):
                try:
                    cnx.reset()
                except psycopg2.OperationalError:
                    self._debug('Cannot reset connection at index %d: %r', i, cnx.dsn)
                    if not cnx.closed:
                        cnx.close()
                    continue
                cnx._pool_in_use = True
                self._debug('Borrow existing connection to %r at index %d', cnx.dsn, i)
                return cnx

        if len(self._connections) >= self._maxconn:
            for i, cnx in enumerate(self._connections):
                if not cnx._pool_in_use:
                    self._connections.pop(i)
                    if not cnx.closed:
                        cnx.close()
                    self._debug('Removing old connection at index %d: %r', i, cnx.dsn)
                    break
            else:
                raise PoolError('The Connection Pool Is Full')

        try:
            result = psycopg2.connect(
                connection_factory=PsycoConnection,
                **connection_info)
        except psycopg2.Error:
            _logger.info('Connection to the database failed')
            raise
        if result.server_version < MIN_PG_VERSION * 10000:
            warnings.warn(f"Postgres version is {result.server_version}, lower than minimum required {MIN_PG_VERSION * 10000}")
        result._pool_in_use = True
        self._connections.append(result)
        self._debug('Create new connection backend PID %d', result.get_backend_pid())

        return result

    @locked
    def give_back(self, connection: PsycoConnection, keep_in_pool: bool = True):
        self._debug('Give back connection to %r', connection.dsn)
        try:
            index = self._connections.index(connection)
        except ValueError:
            raise PoolError('This connection does not belong to the pool')

        if keep_in_pool:
            connection._pool_in_use = False
            connection._pool_last_used = time.time()
            self._debug('Put connection to %r in pool', connection.dsn)
        else:
            cnx = self._connections.pop(index)
            self._debug('Forgot connection to %r', cnx.dsn)
            cnx.close()

    @locked
    def close_all(self, dsn: dict | str | None = None):
        count = 0
        last = None
        for i, cnx in tools.reverse_enumerate(self._connections):
            if dsn is None or self._dsn_equals(cnx.dsn, dsn):
                cnx.close()
                last = self._connections.pop(i)
                count += 1
        if count:
            _logger.info('%r: Closed %d connections %s', self, count,
                        (dsn and last and 'to %r' % last.dsn) or '')

    def _dsn_equals(self, dsn1: dict | str, dsn2: dict | str) -> bool:
        alias_keys = {'dbname': 'database'}
        ignore_keys = ['password']
        dsn1, dsn2 = ({
            alias_keys.get(key, key): str(value)
            for key, value in (psycopg2.extensions.parse_dsn(dsn) if isinstance(dsn, str) else dsn).items()
            if key not in ignore_keys
        } for dsn in (dsn1, dsn2))
        return dsn1 == dsn2


# Backward-compatible alias for PostgreSQL ConnectionPool
ConnectionPool = PostgreSQLConnectionPool


def build_mssql_connection_string(dsn: dict, readonly: bool = False) -> str:
    """ Builds a standardized ODBC Driver 18 connection string from DSN configuration. """
    server = dsn.get('host') or tools.config.get('db_host') or 'localhost'
    port = dsn.get('port') or tools.config.get('db_port') or 1433
    database = dsn.get('database') or dsn.get('dbname') or 'master'
    user = dsn.get('user') or tools.config.get('db_user')
    password = dsn.get('password') or tools.config.get('db_password')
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
        if user:
            conn_parts.append(f"UID={user}")
        if password:
            conn_parts.append(f"PWD={password}")
    elif auth_mode == 'integrated':
        conn_parts.append("Trusted_Connection=Yes")
    elif auth_mode == 'azure_msi':
        conn_parts.append("Authentication=ActiveDirectoryMsi")
    elif auth_mode == 'azure_service_principal':
        conn_parts.append("Authentication=ActiveDirectoryServicePrincipal")
        if tools.config.get('azure_client_id'):
            conn_parts.append(f"UID={tools.config['azure_client_id']}")
        if tools.config.get('azure_client_secret'):
            conn_parts.append(f"PWD={tools.config['azure_client_secret']}")

    if tools.config.get('mssql_multisubnet_failover'):
        conn_parts.append("MultiSubnetFailover=Yes")

    if readonly:
        conn_parts.append("ApplicationIntent=ReadOnly")

    return ";".join(conn_parts) + ";"


class MSSQLPooledConnection:
    def __init__(self, raw_connection: typing.Any, conn_str: str, dsn: dict):
        self._raw = raw_connection
        self._pool_in_use: bool = True
        self._pool_last_used: float = time.time()
        self._conn_str: str = conn_str
        self.dsn: dict = dsn
        self.leaked: bool = False

    @property
    def closed(self) -> bool:
        return getattr(self._raw, 'closed', False)

    def cursor(self):
        return self._raw.cursor()

    def commit(self):
        return self._raw.commit()

    def rollback(self):
        return self._raw.rollback()

    def close(self):
        return self._raw.close()

    def __getattr__(self, name):
        return getattr(self._raw, name)


@register_backend('mssql')
class MSSQLConnectionPool(BaseConnectionPool):
    """ The pool of connections to Microsoft SQL Server. """

    def __init__(self, maxconn: int = 64, readonly: bool = False):
        super().__init__(maxconn=maxconn, readonly=readonly)
        self._connections: list[MSSQLPooledConnection] = []

    def __repr__(self):
        used = sum(1 for c in self._connections if c._pool_in_use)
        count = len(self._connections)
        mode = 'read-only' if self._readonly else 'read/write'
        return f"MSSQLConnectionPool({mode};used={used}/count={count}/max={self._maxconn})"

    def _debug(self, msg: str, *args):
        _logger_conn.debug(('%r ' + msg), self, *args)

    @locked
    def borrow(self, connection_info: dict) -> MSSQLPooledConnection:
        # free idle, dead and leaked connections
        for i, cnx in tools.reverse_enumerate(self._connections):
            closed = cnx.closed
            in_use = cnx._pool_in_use
            last_used = cnx._pool_last_used
            if not in_use and not closed and time.time() - last_used > MAX_IDLE_TIMEOUT:
                try:
                    cnx.close()
                except Exception:
                    pass
                closed = True
            if closed:
                self._connections.pop(i)
                continue

        conn_str = build_mssql_connection_string(connection_info, readonly=self._readonly)

        for i, cnx in enumerate(self._connections):
            if not cnx._pool_in_use and cnx._conn_str == conn_str:
                cnx._pool_in_use = True
                cnx._pool_last_used = time.time()
                return cnx

        if len(self._connections) >= self._maxconn:
            for i, cnx in enumerate(self._connections):
                if not cnx._pool_in_use:
                    self._connections.pop(i)
                    try:
                        cnx.close()
                    except Exception:
                        pass
                    break
            else:
                raise PoolError('The MSSQL Connection Pool Is Full')

        if pyodbc is not None:
            try:
                cnx = pyodbc.connect(conn_str, autocommit=False)
                cnx.timeout = int(tools.config.get('limit_time_real', 120))
            except Exception as e:
                _logger.info('Connection to MSSQL database failed: %s', e)
                raise
        elif pymssql is not None:
            try:
                server = connection_info.get('host') or tools.config.get('db_host') or 'localhost'
                port = connection_info.get('port') or tools.config.get('db_port') or 1433
                database = connection_info.get('database') or connection_info.get('dbname') or 'master'
                user = connection_info.get('user') or tools.config.get('db_user')
                password = connection_info.get('password') or tools.config.get('db_password')
                cnx = pymssql.connect(server=server, port=int(port), user=user, password=password, database=database, autocommit=False)
            except Exception as e:
                _logger.info('Connection to MSSQL database failed via pymssql: %s', e)
                raise
        else:
            raise RuntimeError("Neither 'pyodbc' nor 'pymssql' driver is installed for MSSQL database backend.")

        pooled_cnx = MSSQLPooledConnection(cnx, conn_str, connection_info)
        self._connections.append(pooled_cnx)
        return pooled_cnx

    @locked
    def give_back(self, connection: MSSQLPooledConnection, keep_in_pool: bool = True):
        try:
            index = self._connections.index(connection)
        except ValueError:
            raise PoolError('This connection does not belong to the pool')
        if not keep_in_pool or connection.closed:
            self._connections.pop(index)
            try:
                connection.close()
            except Exception:
                pass
            return
        connection._pool_in_use = False
        connection._pool_last_used = time.time()

    @locked
    def close_all(self, dsn: dict | str | None = None):
        count = 0
        for i, cnx in tools.reverse_enumerate(self._connections):
            try:
                cnx.close()
            except Exception:
                pass
            self._connections.pop(i)
            count += 1
        if count:
            _logger.info('%r: Closed %d MSSQL connections', self, count)


# -------------------------------------------------------------------------
# Connection Object & Factory
# -------------------------------------------------------------------------

class Connection:
    """ A lightweight instance of a connection to the database. """
    def __init__(self, pool: BaseConnectionPool, dbname: str, dsn: dict, backend: str = 'postgresql'):
        self.__dbname = dbname
        self.__dsn = dsn
        self.__pool = pool
        self.__backend = backend

    @property
    def dsn(self) -> dict:
        dsn = dict(self.__dsn)
        dsn.pop('password', None)
        return dsn

    @property
    def dbname(self) -> str:
        return self.__dbname

    @property
    def backend(self) -> str:
        return self.__backend

    def cursor(self) -> BaseCursor:
        _logger.debug('create cursor to %r', self.dsn)
        if self.__backend == 'mssql':
            return MSSQLCursor(self.__pool, self.__dbname, self.__dsn)
        return PostgreSQLCursor(self.__pool, self.__dbname, self.__dsn)

    def __bool__(self):
        raise NotImplementedError()


def connection_info_for(db_or_uri: str, readonly: bool = False, backend: str | None = None) -> tuple[str, dict]:
    """ Parse the given `db_or_uri` and return a 2-tuple (dbname, connection_params). """
    backend_name = backend or get_backend_name()
    app_name = config['db_app_name']
    if 'ODOO_PGAPPNAME' in os.environ:
        warnings.warn("Since 19.0, use PGAPPNAME instead of ODOO_PGAPPNAME", DeprecationWarning)
        app_name = os.environ['ODOO_PGAPPNAME']
    app_name = app_name.replace('{pid}', str(os.getpid()))[:63]

    if db_or_uri.startswith(('postgresql://', 'postgres://', 'mssql://')):
        us = urls.url_parse(db_or_uri)  # type: ignore
        if len(us.path) > 1:
            db_name = us.path[1:]
        elif us.username:
            db_name = us.username
        else:
            db_name = us.hostname
        return db_name, {'dsn': db_or_uri, 'application_name': app_name}

    if backend_name == 'mssql':
        connection_info = {'database': db_or_uri, 'application_name': app_name}
    else:
        connection_info = {'dbname': db_or_uri, 'application_name': app_name}
    for p in ('host', 'port', 'user', 'password', 'sslmode'):
        cfg = tools.config.get('db_' + p)
        if readonly:
            cfg = tools.config.get('db_replica_' + p) or cfg
        if cfg:
            connection_info[p] = cfg

    return db_or_uri, connection_info


_POOLS: dict[tuple[str, bool], BaseConnectionPool] = {}
_Pool: BaseConnectionPool | None = None
_Pool_readonly: BaseConnectionPool | None = None


def db_connect(to: str, allow_uri: bool = False, readonly: bool = False, backend: str | None = None) -> Connection:
    global _Pool, _Pool_readonly  # noqa: PLW0603 (global-statement)

    backend_name = backend or get_backend_name()
    maxconn = (tools.config['db_maxconn_gevent'] if hasattr(odoo, 'evented') and odoo.evented else 0) or tools.config['db_maxconn']

    key = (backend_name, readonly)
    if key not in _POOLS:
        pool_cls = _BACKENDS.get(backend_name)
        if pool_cls is None:
            raise ValueError(f"Unsupported database backend: {backend_name}")
        _POOLS[key] = pool_cls(int(maxconn), readonly=readonly)

    pool = _POOLS[key]
    if backend_name == 'postgresql':
        if readonly:
            _Pool_readonly = pool
        else:
            _Pool = pool

    db, info = connection_info_for(to, readonly, backend=backend_name)
    if not allow_uri and db != to:
        raise ValueError('URI connections not allowed')
    return Connection(pool, db, info, backend=backend_name)


def close_db(db_name: str, backend: str | None = None) -> None:
    """ Closes connections to a specific database name across active pools. """
    backends = [backend] if backend else list(_BACKENDS.keys())
    for b in backends:
        for readonly in (False, True):
            key = (b, readonly)
            if key in _POOLS:
                info = connection_info_for(db_name, readonly=readonly, backend=b)[1]
                _POOLS[key].close_all(info)


def close_all(backend: str | None = None) -> None:
    """ Closes all open connections across all database connection pools. """
    backends = [backend] if backend else list(_BACKENDS.keys())
    for b in backends:
        for readonly in (False, True):
            key = (b, readonly)
            if key in _POOLS:
                _POOLS[key].close_all()
