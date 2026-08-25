# Part of Odoo. See LICENSE file for full copyright and licensing details.
from __future__ import annotations

import abc
import itertools
import json
from collections.abc import Iterable, Iterator
from typing import TYPE_CHECKING

from .config import config
from .sql import SQL, make_identifier

if TYPE_CHECKING:
    from odoo.orm.environments import Environment


def _sql_from_table(alias: str, table: SQL, lock_mode: str | None = None) -> SQL:
    """ Return a FROM clause element from ``alias`` and ``table`` using active dialect compiler. """
    compiler = get_dialect_compiler()
    return compiler.render_from_table(alias, table, lock_mode)


def _sql_from_join(kind: SQL, alias: str, table: SQL, condition: SQL, lock_mode: str | None = None) -> SQL:
    """ Return a FROM clause element for a JOIN using active dialect compiler. """
    compiler = get_dialect_compiler()
    return compiler.render_from_join(kind, alias, table, condition, lock_mode)


_SQL_JOINS = {
    "JOIN": SQL("JOIN"),
    "LEFT JOIN": SQL("LEFT JOIN"),
}


def _generate_table_alias(src_table_alias: str, link: str) -> str:
    """ Generate a standard table alias name. """
    return make_identifier(f"{src_table_alias}__{link}")


# -------------------------------------------------------------------------
# Dialect Compiler SPI & Implementations
# -------------------------------------------------------------------------

MSSQL_LOCK_HINTS = {
    'UPDATE': 'UPDLOCK, ROWLOCK',
    'UPDATE NOWAIT': 'UPDLOCK, ROWLOCK, NOWAIT',
    'UPDATE SKIP LOCKED': 'UPDLOCK, ROWLOCK, READPAST',
    'NO KEY UPDATE SKIP LOCKED': 'UPDLOCK, ROWLOCK, READPAST',
    'FOR UPDATE': 'UPDLOCK, ROWLOCK',
    'FOR UPDATE NOWAIT': 'UPDLOCK, ROWLOCK, NOWAIT',
    'FOR UPDATE SKIP LOCKED': 'UPDLOCK, ROWLOCK, READPAST',
    'FOR NO KEY UPDATE SKIP LOCKED': 'UPDLOCK, ROWLOCK, READPAST',
    'SKIP LOCKED': 'UPDLOCK, ROWLOCK, READPAST',
    'NOWAIT': 'UPDLOCK, ROWLOCK, NOWAIT',
}


class DialectCompiler(abc.ABC):
    """ Abstract Strategy / SPI interface for compiling Query AST into dialect-specific SQL. """

    @abc.abstractmethod
    def render_from_table(self, alias: str, table: SQL, lock_mode: str | None = None) -> SQL:
        pass

    @abc.abstractmethod
    def render_from_join(self, kind: SQL, alias: str, table: SQL, condition: SQL, lock_mode: str | None = None) -> SQL:
        pass

    @abc.abstractmethod
    def render_pagination(self, order: SQL | None, limit: int | None, offset: int | None, main_table: str) -> SQL:
        pass

    @abc.abstractmethod
    def render_select(self, query: Query, args: tuple[str | SQL, ...]) -> SQL:
        pass

    @abc.abstractmethod
    def render_subselect(self, query: Query, args: tuple[str | SQL, ...]) -> SQL:
        pass

    @abc.abstractmethod
    def render_ordered_unnest(self, query: Query, ids: tuple[int, ...]) -> tuple[SQL, str, str]:
        """ Returns (subquery_table, join_column, order_column) for set_result_ids. """
        pass


class PostgresDialectCompiler(DialectCompiler):
    """ PostgreSQL SQL Dialect Compiler. """

    def render_from_table(self, alias: str, table: SQL, lock_mode: str | None = None) -> SQL:
        if (alias_identifier := SQL.identifier(alias)) == table:
            return table
        return SQL("%s AS %s", table, alias_identifier)

    def render_from_join(self, kind: SQL, alias: str, table: SQL, condition: SQL, lock_mode: str | None = None) -> SQL:
        return SQL("%s %s ON (%s)", kind, self.render_from_table(alias, table, lock_mode), condition)

    def render_pagination(self, order: SQL | None, limit: int | None, offset: int | None, main_table: str) -> SQL:
        return SQL(
            "%s%s%s",
            SQL(" ORDER BY %s", order) if order else SQL(),
            SQL(" LIMIT %s", limit) if limit else SQL(),
            SQL(" OFFSET %s", offset) if offset else SQL(),
        )

    def render_select(self, query: Query, args: tuple[str | SQL, ...]) -> SQL:
        sql_args = map(SQL, args) if args else [SQL.identifier(query.table, 'id')]
        pagination = self.render_pagination(query._order, query.limit, query.offset, query.table)
        lock_sql = SQL()
        if query.lock_mode and not query._joins:
            # Trailing lock clause for PostgreSQL if set
            normalized_lock = query.lock_mode.strip()
            if not normalized_lock.upper().startswith("FOR "):
                normalized_lock = f"FOR {normalized_lock}"
            lock_sql = SQL(" %s", SQL(normalized_lock))

        return SQL(
            "%s%s%s%s%s%s%s",
            SQL("SELECT %s", SQL(", ").join(sql_args)),
            SQL(" FROM %s", query.from_clause),
            SQL(" WHERE %s", query.where_clause) if query._where_clauses else SQL(),
            SQL(" GROUP BY %s", query.groupby) if query.groupby else SQL(),
            SQL(" HAVING %s", query.having) if query.having else SQL(),
            pagination,
            lock_sql,
        )

    def render_subselect(self, query: Query, args: tuple[str | SQL, ...]) -> SQL:
        if query._ids is not None and not args:
            if not query._ids:
                return SQL("(SELECT 1 WHERE FALSE)")
            return SQL("%s", query._ids)

        if query.limit or query.offset:
            return SQL("(%s)", query.select(*args))

        sql_args = map(SQL, args) if args else [SQL.identifier(query.table, 'id')]
        return SQL(
            "(%s%s%s)",
            SQL("SELECT %s", SQL(", ").join(sql_args)),
            SQL(" FROM %s", query.from_clause),
            SQL(" WHERE %s", query.where_clause) if query._where_clauses else SQL(),
        )

    def render_ordered_unnest(self, query: Query, ids: tuple[int, ...]) -> tuple[SQL, str, str]:
        subquery = SQL('(SELECT * FROM unnest(%s) WITH ORDINALITY)', list(ids))
        return subquery, 'unnest', 'ordinality'


class MSSQLDialectCompiler(DialectCompiler):
    """ Microsoft SQL Server Dialect Compiler. """

    def render_from_table(self, alias: str, table: SQL, lock_mode: str | None = None) -> SQL:
        alias_identifier = SQL.identifier(alias)
        table_sql = table if alias_identifier == table else SQL("%s AS %s", table, alias_identifier)
        if lock_mode:
            hint = MSSQL_LOCK_HINTS.get(lock_mode.strip().upper(), lock_mode)
            return SQL("%s WITH (%s)", table_sql, SQL(hint))
        return table_sql

    def render_from_join(self, kind: SQL, alias: str, table: SQL, condition: SQL, lock_mode: str | None = None) -> SQL:
        return SQL("%s %s ON (%s)", kind, self.render_from_table(alias, table, lock_mode), condition)

    def render_pagination(self, order: SQL | None, limit: int | None, offset: int | None, main_table: str) -> SQL:
        if not limit and not offset:
            return SQL(" ORDER BY %s", order) if order else SQL()

        effective_order = order or SQL.identifier(main_table, 'id')
        offset_val = offset or 0

        if limit is not None:
            return SQL(
                " ORDER BY %s OFFSET %s ROWS FETCH NEXT %s ROWS ONLY",
                effective_order, offset_val, limit,
            )
        return SQL(" ORDER BY %s OFFSET %s ROWS", effective_order, offset_val)

    def render_select(self, query: Query, args: tuple[str | SQL, ...]) -> SQL:
        sql_args = map(SQL, args) if args else [SQL.identifier(query.table, 'id')]
        pagination = self.render_pagination(query._order, query.limit, query.offset, query.table)

        return SQL(
            "%s%s%s%s%s%s",
            SQL("SELECT %s", SQL(", ").join(sql_args)),
            SQL(" FROM %s", query.from_clause),
            SQL(" WHERE %s", query.where_clause) if query._where_clauses else SQL(),
            SQL(" GROUP BY %s", query.groupby) if query.groupby else SQL(),
            SQL(" HAVING %s", query.having) if query.having else SQL(),
            pagination,
        )

    def render_subselect(self, query: Query, args: tuple[str | SQL, ...]) -> SQL:
        if query._ids is not None and not args:
            if not query._ids:
                return SQL("(SELECT 1 WHERE 1 = 0)")
            return SQL("%s", query._ids)

        if query.limit or query.offset:
            return SQL("(%s)", query.select(*args))

        sql_args = map(SQL, args) if args else [SQL.identifier(query.table, 'id')]
        return SQL(
            "(%s%s%s)",
            SQL("SELECT %s", SQL(", ").join(sql_args)),
            SQL(" FROM %s", query.from_clause),
            SQL(" WHERE %s", query.where_clause) if query._where_clauses else SQL(),
        )

    def render_ordered_unnest(self, query: Query, ids: tuple[int, ...]) -> tuple[SQL, str, str]:
        json_ids = json.dumps(list(ids))
        subquery = SQL('(SELECT CAST(value AS INT) AS id, CAST([key] AS INT) AS ordinality FROM OPENJSON(%s))', json_ids)
        return subquery, 'id', 'ordinality'


_COMPILERS: dict[str, DialectCompiler] = {}


def get_dialect_compiler(backend: str | None = None) -> DialectCompiler:
    """ Returns the DialectCompiler singleton corresponding to the database backend. """
    backend_name = backend or config.get('db_backend', 'postgresql')
    if backend_name not in _COMPILERS:
        if backend_name == 'mssql':
            _COMPILERS[backend_name] = MSSQLDialectCompiler()
        else:
            _COMPILERS[backend_name] = PostgresDialectCompiler()
    return _COMPILERS[backend_name]


def compile_upsert_query(
    table: str | SQL,
    conflict_cols: list[str],
    update_cols: list[str],
    values_list: list[tuple],
    backend: str | None = None,
) -> SQL:
    """ Generates a dialect-specific upsert query (ON CONFLICT DO UPDATE on PostgreSQL,
    MERGE INTO ... WITH (HOLDLOCK) on MSSQL).
    """
    backend_name = backend or config.get('db_backend', 'postgresql')
    table_sql = SQL.identifier(table) if isinstance(table, str) else table

    if backend_name == 'mssql':
        all_cols = list(conflict_cols) + [c for c in update_cols if c not in conflict_cols]
        match_conditions = SQL(" AND ").join(
            SQL("target.%s = source.%s", SQL.identifier(col), SQL.identifier(col))
            for col in conflict_cols
        )
        source_cols = SQL(", ").join(map(SQL.identifier, all_cols))
        values_rows = SQL(", ").join(
            SQL("(%s)", SQL(", ").join(SQL("%s", v) for v in row))
            for row in values_list
        )
        insert_cols = SQL(", ").join(map(SQL.identifier, all_cols))
        insert_vals = SQL(", ").join(SQL("source.%s", SQL.identifier(col)) for col in all_cols)

        if update_cols:
            update_clauses = SQL(", ").join(
                SQL("target.%s = source.%s", SQL.identifier(col), SQL.identifier(col))
                for col in update_cols
            )
            return SQL(
                """MERGE INTO %s WITH (HOLDLOCK) AS target
                   USING (VALUES %s) AS source (%s)
                   ON %s
                   WHEN MATCHED THEN
                       UPDATE SET %s
                   WHEN NOT MATCHED THEN
                       INSERT (%s) VALUES (%s);""",
                table_sql, values_rows, source_cols, match_conditions, update_clauses, insert_cols, insert_vals,
            )
        else:
            return SQL(
                """MERGE INTO %s WITH (HOLDLOCK) AS target
                   USING (VALUES %s) AS source (%s)
                   ON %s
                   WHEN NOT MATCHED THEN
                       INSERT (%s) VALUES (%s);""",
                table_sql, values_rows, source_cols, match_conditions, insert_cols, insert_vals,
            )
    else:
        all_cols = list(conflict_cols) + [c for c in update_cols if c not in conflict_cols]
        insert_cols = SQL(", ").join(map(SQL.identifier, all_cols))
        values_rows = SQL(", ").join(
            SQL("(%s)", SQL(", ").join(SQL("%s", v) for v in row))
            for row in values_list
        )
        conflict_target = SQL(", ").join(map(SQL.identifier, conflict_cols))
        if update_cols:
            update_clauses = SQL(", ").join(
                SQL("%s = EXCLUDED.%s", SQL.identifier(col), SQL.identifier(col))
                for col in update_cols
            )
            return SQL(
                "INSERT INTO %s (%s) VALUES %s ON CONFLICT (%s) DO UPDATE SET %s",
                table_sql, insert_cols, values_rows, conflict_target, update_clauses,
            )
        else:
            return SQL(
                "INSERT INTO %s (%s) VALUES %s ON CONFLICT (%s) DO NOTHING",
                table_sql, insert_cols, values_rows, conflict_target,
            )


# -------------------------------------------------------------------------
# Query AST
# -------------------------------------------------------------------------

class Query:
    """ Simple implementation of a query object, managing tables with aliases,
    join clauses (with aliases, condition and parameters), where clauses (with
    parameters), order, limit, offset, and row locking hints.

    :param env: model environment (for lazy evaluation)
    :param alias: name or alias of the table
    :param table: a table expression (``str`` or ``SQL`` object), optional
    """

    def __init__(self, env, alias: str, table: (SQL | None) = None):
        self._env = env

        self._tables: dict[str, SQL] = {
            alias: table if table is not None else SQL.identifier(alias),
        }

        # joins {alias: (kind(SQL), table(SQL), condition(SQL))}
        self._joins: dict[str, tuple[SQL, SQL, SQL]] = {}

        # holds the list of WHERE conditions (to be joined with 'AND')
        self._where_clauses: list[SQL] = []

        # groupby, having, order, limit, offset, lock_mode
        self.groupby: SQL | None = None
        self._order_groupby: list[SQL] = []
        self.having: SQL | None = None
        self._order: SQL | None = None
        self.limit: int | None = None
        self.offset: int | None = None
        self.lock_mode: str | None = None

        # memoized result
        self._ids: tuple[int, ...] | None = None

    @staticmethod
    def make_alias(alias: str, link: str) -> str:
        """ Return an alias based on ``alias`` and ``link``. """
        return _generate_table_alias(alias, link)

    def add_table(self, alias: str, table: (SQL | None) = None):
        """ Add a table with a given alias to the from clause. """
        assert alias not in self._tables and alias not in self._joins, f"Alias {alias!r} already in {self}"
        self._tables[alias] = table if table is not None else SQL.identifier(alias)
        self._ids = self._ids and None

    def add_join(self, kind: str, alias: str, table: str | SQL | None, condition: SQL):
        """ Add a join clause with the given alias, table and condition. """
        sql_kind = _SQL_JOINS.get(kind.upper())
        assert sql_kind is not None, f"Invalid JOIN type {kind!r}"
        assert alias not in self._tables, f"Alias {alias!r} already used"
        table = table or alias
        if isinstance(table, str):
            table = SQL.identifier(table)

        if alias in self._joins:
            assert self._joins[alias] == (sql_kind, table, condition)
        else:
            self._joins[alias] = (sql_kind, table, condition)
            self._ids = self._ids and None

    def add_where(self, where_clause: str | SQL, where_params=()):
        """ Add a condition to the where clause. """
        self._where_clauses.append(SQL(where_clause, *where_params))  # pylint: disable = sql-injection
        self._ids = self._ids and None

    def join(self, lhs_alias: str, lhs_column: str, rhs_table: str | SQL, rhs_column: str, link: str) -> str:
        assert lhs_alias in self._tables or lhs_alias in self._joins, "Alias %r not in %s" % (lhs_alias, str(self))
        rhs_alias = self.make_alias(lhs_alias, link)
        condition = SQL("%s = %s", SQL.identifier(lhs_alias, lhs_column), SQL.identifier(rhs_alias, rhs_column))
        self.add_join('JOIN', rhs_alias, rhs_table, condition)
        return rhs_alias

    def left_join(self, lhs_alias: str, lhs_column: str, rhs_table: str, rhs_column: str, link: str) -> str:
        assert lhs_alias in self._tables or lhs_alias in self._joins, "Alias %r not in %s" % (lhs_alias, str(self))
        rhs_alias = self.make_alias(lhs_alias, link)
        condition = SQL("%s = %s", SQL.identifier(lhs_alias, lhs_column), SQL.identifier(rhs_alias, rhs_column))
        self.add_join('LEFT JOIN', rhs_alias, rhs_table, condition)
        return rhs_alias

    @property
    def order(self) -> SQL | None:
        return self._order

    @order.setter
    def order(self, value: SQL | str | None):
        self._order = SQL(value) if value is not None else None  # pylint: disable = sql-injection

    @property
    def table(self) -> str:
        """ Return the query's main table, i.e., the first one in the FROM clause. """
        return next(iter(self._tables))

    @property
    def from_clause(self) -> SQL:
        """ Return the FROM clause of ``self``, without the FROM keyword. """
        compiler = get_dialect_compiler()
        tables = SQL(", ").join(
            compiler.render_from_table(alias, table, self.lock_mode)
            for alias, table in self._tables.items()
        )
        if not self._joins:
            return tables
        items = (
            tables,
            *(
                compiler.render_from_join(kind, alias, table, condition, self.lock_mode)
                for alias, (kind, table, condition) in self._joins.items()
            ),
        )
        return SQL(" ").join(items)

    @property
    def where_clause(self) -> SQL:
        """ Return the WHERE condition of ``self``, without the WHERE keyword. """
        return SQL(" AND ").join(self._where_clauses)

    def is_empty(self) -> bool:
        """ Return whether the query is known to return nothing. """
        return self._ids == ()

    def select(self, *args: str | SQL) -> SQL:
        """ Return the SELECT query as an ``SQL`` object using active dialect compiler. """
        compiler = get_dialect_compiler()
        return compiler.render_select(self, args)

    def subselect(self, *args: str | SQL) -> SQL:
        """ Similar to :meth:`.select`, but for sub-queries. """
        compiler = get_dialect_compiler()
        return compiler.render_subselect(self, args)

    def get_result_ids(self) -> tuple[int, ...]:
        """ Return the result of ``self.select()`` as a tuple of ids. """
        if self._ids is None:
            self._ids = tuple(id_ for id_, in self._env.execute_query(self.select()))
        return self._ids

    def set_result_ids(self, ids: Iterable[int], ordered: bool = True) -> None:
        """ Set up the query to return the lines given by ``ids``. """
        assert not (self._joins or self._where_clauses or self.limit or self.offset), \
            "Method set_result_ids() can only be called on a virgin Query"
        ids = tuple(ids)
        if not ids:
            backend = config.get('db_backend', 'postgresql')
            self.add_where("1 = 0" if backend == 'mssql' else "FALSE")
        elif ordered:
            compiler = get_dialect_compiler()
            subquery, join_col, order_col = compiler.render_ordered_unnest(self, ids)
            alias = self.join(
                self.table, 'id',
                subquery, join_col,
                'ids',
            )
            self.order = SQL.identifier(alias, order_col)
        else:
            self.add_where(SQL("%s IN %s", SQL.identifier(self.table, 'id'), ids))
        self._ids = ids

    def __str__(self) -> str:
        sql = self.select()
        return f"<Query: {sql.code!r} with params: {sql.params!r}>"

    def __bool__(self):
        return bool(self.get_result_ids())

    def __len__(self) -> int:
        if self._ids is None:
            if self.limit or self.offset:
                sql = SQL("SELECT COUNT(*) FROM (%s) t", self.select(""))
            else:
                sql = self.select('COUNT(*)')
            return self._env.execute_query(sql)[0][0]
        return len(self.get_result_ids())

    def __iter__(self) -> Iterator[int]:
        return iter(self.get_result_ids())
