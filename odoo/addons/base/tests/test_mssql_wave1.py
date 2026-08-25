# Part of Odoo. See LICENSE file for full copyright and licensing details.
import json
import unittest
from unittest.mock import MagicMock

from odoo.sql_db import (
    MSSQLCursor,
    UniqueViolation,
    ForeignKeyViolation,
    NotNullViolation,
    DeadlockDetected,
    LockNotAvailable,
    translate_mssql_exception,
)
from odoo.tools import config, SQL
from odoo.tools.query import Query, compile_upsert_query, MSSQLDialectCompiler, PostgresDialectCompiler
from odoo.tools.sql import (
    create_model_table,
    table_columns,
    column_exists,
    create_column,
    rename_column,
    set_not_null,
    drop_not_null,
    get_foreign_keys,
    create_index,
    drop_index,
    create_sequence_mssql,
    set_sequence_value_mssql,
    disable_lock_escalation_mssql,
)


class TestMSSQLWave1(unittest.TestCase):
    """ Comprehensive validation suite for Wave 1 Core Engine & MSSQL Multi-Engine support. """

    def setUp(self):
        self.original_backend = config.get('db_backend', 'postgresql')

    def tearDown(self):
        config['db_backend'] = self.original_backend

    # -------------------------------------------------------------------------
    # Epic 1: Driver, Cursor, and Exception Translation Tests
    # -------------------------------------------------------------------------

    def test_01_parameter_conversion_and_adaptation(self):
        """ Test %s -> ? conversion, escaping, and parameter adaptation in MSSQLCursor. """
        class MockRawCursor:
            def __init__(self):
                self.query = None
                self.params = None
                self.description = [('id', 1), ('name', 2)]

            def execute(self, query, params=None):
                self.query = query
                self.params = params

            def fetchall(self):
                return [(1, 'Alpha'), (2, 'Beta')]

        class MockPool:
            readonly = False
            def borrow(self, dsn):
                mock_cnx = MagicMock()
                mock_cnx.closed = False
                mock_cnx.cursor.return_value = MockRawCursor()
                return mock_cnx
            def give_back(self, cnx, keep_in_pool=True):
                pass

        cr = MSSQLCursor(MockPool(), 'test_db', {})
        cr.execute("SELECT * FROM res_partner WHERE name = %s AND active = %s AND discount = %s", ('Acme Corp', True, 15.5))

        if cr._uses_qmark_params:
            self.assertEqual(cr._obj.query, "SELECT * FROM res_partner WHERE name = ? AND active = ? AND discount = ?")
        else:
            self.assertEqual(cr._obj.query, "SELECT * FROM res_partner WHERE name = %s AND active = %s AND discount = %s")
        self.assertEqual(cr._obj.params, ['Acme Corp', 1, 15.5])

        # Test dict fetching
        records = cr.dictfetchall()
        self.assertEqual(records, [{'id': 1, 'name': 'Alpha'}, {'id': 2, 'name': 'Beta'}])

    def test_02_exception_translation(self):
        """ Test SQL Server error code mapping to normalized OdooDBError exceptions. """
        mock_cr = MagicMock()

        # 2627: Unique Key Violation
        err_2627 = Exception("[Microsoft][ODBC Driver 18 for SQL Server][SQL Server]2627: Violation of UNIQUE KEY constraint 'res_partner_name_uniq'. Cannot insert duplicate key in object 'dbo.res_partner'. The duplicate key value is (Acme).")
        exc = translate_mssql_exception(err_2627, mock_cr)
        self.assertIsInstance(exc, UniqueViolation)
        self.assertEqual(exc.diag.constraint_name, 'res_partner_name_uniq')
        self.assertEqual(exc.diag.table_name, 'res_partner')

        # 547: Foreign Key Violation
        err_547 = Exception("[Microsoft][ODBC Driver 18 for SQL Server][SQL Server]547: The DELETE statement conflicted with the REFERENCE constraint 'res_users_company_id_fkey'. The conflict occurred in database 'odoo', table 'dbo.res_users', column 'company_id'.")
        exc = translate_mssql_exception(err_547, mock_cr)
        self.assertIsInstance(exc, ForeignKeyViolation)
        self.assertEqual(exc.diag.constraint_name, 'res_users_company_id_fkey')
        self.assertEqual(exc.diag.table_name, 'res_users')

        # 515: Not Null Violation
        err_515 = Exception("[Microsoft][ODBC Driver 18 for SQL Server][SQL Server]515: Cannot insert the value NULL into column 'login', table 'odoo.dbo.res_users'; column does not allow nulls. INSERT fails.")
        exc = translate_mssql_exception(err_515, mock_cr)
        self.assertIsInstance(exc, NotNullViolation)
        self.assertEqual(exc.diag.column_name, 'login')
        self.assertEqual(exc.diag.table_name, 'res_users')

        # 1205: Deadlock
        err_1205 = Exception("[Microsoft][ODBC Driver 18 for SQL Server][SQL Server]1205: Transaction (Process ID 52) was deadlocked on lock resources with another process and has been chosen as the deadlock victim. Rerun the transaction.")
        exc = translate_mssql_exception(err_1205, mock_cr)
        self.assertIsInstance(exc, DeadlockDetected)

        # 1222: Lock Not Available
        err_1222 = Exception("[Microsoft][ODBC Driver 18 for SQL Server][SQL Server]1222: Lock request time out period exceeded.")
        exc = translate_mssql_exception(err_1222, mock_cr)
        self.assertIsInstance(exc, LockNotAvailable)

    # -------------------------------------------------------------------------
    # Epic 2: SQL AST & Query Compiler Tests
    # -------------------------------------------------------------------------

    def test_03_query_pagination_compilation(self):
        """ Test dialect pagination compilation for Postgres (LIMIT/OFFSET) and MSSQL (OFFSET...FETCH NEXT). """
        class DummyEnv:
            def execute_query(self, sql): return []

        # PostgreSQL compilation
        config['db_backend'] = 'postgresql'
        q_pg = Query(DummyEnv(), 'res_partner')
        q_pg.limit = 25
        q_pg.offset = 50
        sql_pg = q_pg.select()
        self.assertIn("LIMIT %s OFFSET %s", sql_pg.code)
        self.assertEqual(sql_pg.params, [25, 50])

        # MSSQL compilation
        config['db_backend'] = 'mssql'
        q_ms = Query(DummyEnv(), 'res_partner')
        q_ms.limit = 25
        q_ms.offset = 50
        sql_ms = q_ms.select()
        self.assertIn('ORDER BY "res_partner"."id" OFFSET %s ROWS FETCH NEXT %s ROWS ONLY', sql_ms.code)
        self.assertEqual(sql_ms.params, [50, 25])

    def test_04_query_lock_hints_compilation(self):
        """ Test table-level lock hints (UPDLOCK, ROWLOCK, READPAST) for MSSQL. """
        class DummyEnv:
            def execute_query(self, sql): return []

        config['db_backend'] = 'mssql'
        q = Query(DummyEnv(), 'res_partner')
        q.lock_mode = 'UPDATE SKIP LOCKED'
        sql = q.select()

        self.assertIn('"res_partner" WITH (UPDLOCK, ROWLOCK, READPAST)', sql.code)
        self.assertNotIn("FOR UPDATE", sql.code)

    def test_05_ordered_recordset_openjson(self):
        """ Test Query.set_result_ids using OPENJSON on MSSQL. """
        class DummyEnv:
            def execute_query(self, sql): return []

        config['db_backend'] = 'mssql'
        q = Query(DummyEnv(), 'res_partner')
        q.set_result_ids([10, 20, 30], ordered=True)
        sql = q.select()

        self.assertIn('OPENJSON(%s)', sql.code)
        self.assertIn('ORDER BY "res_partner__ids"."ordinality"', sql.code)
        self.assertEqual(sql.params, ['[10, 20, 30]'])

    def test_06_upsert_merge_compilation(self):
        """ Test compile_upsert_query on Postgres (ON CONFLICT) and MSSQL (MERGE INTO ... WITH HOLDLOCK). """
        # PostgreSQL
        upsert_pg = compile_upsert_query(
            table='ir_attachment',
            conflict_cols=['res_model', 'res_id'],
            update_cols=['name'],
            values_list=[('res.partner', 1, 'file.pdf')],
            backend='postgresql',
        )
        self.assertIn('INSERT INTO "ir_attachment"', upsert_pg.code)
        self.assertIn('ON CONFLICT ("res_model", "res_id") DO UPDATE SET "name" = EXCLUDED."name"', upsert_pg.code)

        # MSSQL
        upsert_ms = compile_upsert_query(
            table='ir_attachment',
            conflict_cols=['res_model', 'res_id'],
            update_cols=['name'],
            values_list=[('res.partner', 1, 'file.pdf')],
            backend='mssql',
        )
        self.assertIn('MERGE INTO "ir_attachment" WITH (HOLDLOCK) AS target', upsert_ms.code)
        self.assertIn('USING (VALUES (%s, %s, %s)) AS source ("res_model", "res_id", "name")', upsert_ms.code)
        self.assertIn('WHEN MATCHED THEN', upsert_ms.code)
        self.assertIn('WHEN NOT MATCHED THEN', upsert_ms.code)

    # -------------------------------------------------------------------------
    # Epic 3: Data Types & JSON Expressions Tests
    # -------------------------------------------------------------------------

    def test_07_mssql_column_types(self):
        """ Test MSSQL physical column mappings in ORM fields. """
        from odoo import fields

        config['db_backend'] = 'mssql'
        bool_f = fields.Boolean()
        int_f = fields.Integer()
        char_f = fields.Char()
        char_bounded = fields.Char(size=256)
        text_f = fields.Text()
        date_f = fields.Date()
        datetime_f = fields.Datetime()
        binary_col = fields.Binary(attachment=False)
        binary_att = fields.Binary(attachment=True)

        self.assertEqual(bool_f.column_type, ('bit', 'BIT'))
        self.assertEqual(int_f.column_type, ('int', 'INT'))
        self.assertEqual(char_f.column_type, ('nvarchar', 'NVARCHAR(MAX)'))
        self.assertEqual(char_bounded.column_type, ('nvarchar', 'NVARCHAR(256)'))
        self.assertEqual(text_f.column_type, ('nvarchar', 'NVARCHAR(MAX)'))
        self.assertEqual(date_f.column_type, ('date', 'DATE'))
        self.assertEqual(datetime_f.column_type, ('datetime2', 'DATETIME2(6)'))
        self.assertEqual(binary_col.column_type, ('varbinary', 'VARBINARY(MAX)'))
        self.assertIsNone(binary_att.column_type)

    # -------------------------------------------------------------------------
    # Epic 4: Schema DDL & Reflection Tests
    # -------------------------------------------------------------------------

    def test_08_schema_ddl_mssql_statements(self):
        """ Test MSSQL schema DDL functions execution. """
        class MockCr:
            def __init__(self):
                self._backend_name = 'mssql'
                self.executed = []
                self.rowcount = 1

            def execute(self, query, params=None, log_exceptions=True):
                self.executed.append((query.code if hasattr(query, 'code') else str(query), params))

            def dictfetchall(self):
                return [{'column_name': 'name', 'udt_name': 'nvarchar', 'character_maximum_length': 512, 'is_nullable': 'YES'}]

            def fetchall(self):
                return [('fk_test',)]

        mock_cr = MockCr()

        # Sequence creation
        create_sequence_mssql(mock_cr, 'test_table_id_seq')
        self.assertTrue(any('CREATE SEQUENCE "test_table_id_seq"' in q[0] for q in mock_cr.executed))

        # Model table creation
        create_model_table(mock_cr, 'test_table', columns=[('name', 'NVARCHAR(256)', 'Comment')])
        self.assertTrue(any('CREATE TABLE "test_table"' in q[0] for q in mock_cr.executed))
        self.assertTrue(any('DEFAULT (NEXT VALUE FOR "test_table_id_seq")' in q[0] for q in mock_cr.executed))

        # Column operations
        create_column(mock_cr, 'test_table', 'active', 'BIT')
        self.assertTrue(any('ALTER TABLE "test_table" ADD "active" BIT DEFAULT 0' in q[0] for q in mock_cr.executed))

        rename_column(mock_cr, 'test_table', 'old_name', 'new_name')
        self.assertTrue(any("EXEC sp_rename" in q[0] for q in mock_cr.executed))

        set_not_null(mock_cr, 'test_table', 'name')
        self.assertTrue(any('ALTER TABLE "test_table" ALTER COLUMN "name" nvarchar(256) NOT NULL' in q[0] for q in mock_cr.executed))

        # Lock escalation disabling
        disable_lock_escalation_mssql(mock_cr, 'test_table')
        self.assertTrue(any('ALTER TABLE "test_table" SET (LOCK_ESCALATION = DISABLE)' in q[0] for q in mock_cr.executed))

    # -------------------------------------------------------------------------
    # Epic 5: Live Container Integration (SQL Server 2022 on Podman)
    # -------------------------------------------------------------------------

    def test_09_live_sql_server_container_on_podman(self):
        """ Test live connectivity, sequence generation, DDL, DML, savepoints, and pagination on SQL Server 2022. """
        from odoo.sql_db import db_connect
        config['db_backend'] = 'mssql'
        config['db_host'] = 'localhost'
        config['db_port'] = 1433
        config['db_user'] = 'sa'
        config['db_password'] = 'StrongPassword!123'
        try:
            conn = db_connect('test_odoo_mssql', backend='mssql')
            cr = conn.cursor()
        except Exception as e:
            self.skipTest(f"SQL Server 2022 container not reachable: {e}")

        try:
            # 1. Sequence & Table DDL
            cr.execute('DROP TABLE IF EXISTS test_wave1_live; DROP SEQUENCE IF EXISTS test_wave1_live_id_seq;')
            cr.execute('CREATE SEQUENCE test_wave1_live_id_seq START WITH 1 INCREMENT BY 1;')
            cr.execute('''
                CREATE TABLE test_wave1_live (
                    id INT DEFAULT (NEXT VALUE FOR test_wave1_live_id_seq) PRIMARY KEY,
                    name NVARCHAR(256) NOT NULL,
                    active BIT DEFAULT 1,
                    credit DECIMAL(19,4) DEFAULT 0.0,
                    create_date DATETIME2(6) DEFAULT SYSUTCDATETIME()
                )
            ''')
            cr.commit()

            # 2. Insert & Fetch
            cr.execute('INSERT INTO test_wave1_live (name, active, credit) VALUES (%s, %s, %s)', ('Alpha Corp', True, 100.50))
            cr.execute('INSERT INTO test_wave1_live (name, active, credit) VALUES (%s, %s, %s)', ('Beta LLC', False, 200.75))
            cr.commit()

            cr.execute('SELECT id, name, active, credit FROM test_wave1_live ORDER BY id')
            rows = cr.dictfetchall()
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]['name'], 'Alpha Corp')
            self.assertEqual(rows[1]['name'], 'Beta LLC')

            # 3. T-SQL Savepoints
            with cr.savepoint():
                cr.execute('INSERT INTO test_wave1_live (name, active) VALUES (%s, %s)', ('Savepoint Temp', True))
                cr.execute('SELECT COUNT(*) FROM test_wave1_live')
                self.assertEqual(cr.fetchone()[0], 3)

            # Rollback savepoint
            try:
                with cr.savepoint():
                    cr.execute('INSERT INTO test_wave1_live (name, active) VALUES (%s, %s)', ('Failing Row', True))
                    raise ValueError("Trigger rollback")
            except ValueError:
                pass

            cr.execute('SELECT COUNT(*) FROM test_wave1_live')
            self.assertEqual(cr.fetchone()[0], 3)

            # 4. AST Pagination
            class DummyEnv:
                def execute_query(self, sql): return []

            config['db_backend'] = 'mssql'
            q = Query(DummyEnv(), 'test_wave1_live')
            q.limit = 1
            q.offset = 1
            sql = q.select()
            cr.execute(sql.code, sql.params)
            paged = cr.dictfetchall()
            self.assertEqual(len(paged), 1)
            self.assertEqual(paged[0]['id'], 2)
        finally:
            cr.close()


if __name__ == '__main__':
    unittest.main()
