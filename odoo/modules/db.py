# Part of Odoo. See LICENSE file for full copyright and licensing details.
""" Initialize the database for module management and Odoo installation. """
from __future__ import annotations

import json
import logging
import typing
from enum import IntEnum

from psycopg2.extras import Json

import odoo.modules
import odoo.tools

if typing.TYPE_CHECKING:
    from odoo.sql_db import BaseCursor, Cursor

_logger = logging.getLogger(__name__)


def is_initialized(cr: Cursor) -> bool:
    """ Check if a database has been initialized for the ORM.

    The database can be initialized with the 'initialize' function below.

    """
    return odoo.tools.sql.table_exists(cr, 'ir_module_module')


def _initialize_mssql(cr: BaseCursor) -> None:
    """ Executes base table and sequence creation for Microsoft SQL Server. """
    for seq_name in [
        'ir_actions_id_seq', 'res_users_id_seq', 'res_groups_id_seq',
        'ir_module_category_id_seq', 'ir_module_module_id_seq',
        'ir_module_module_dependency_id_seq', 'ir_model_data_id_seq',
        'res_currency_id_seq', 'res_company_id_seq', 'res_partner_id_seq',
    ]:
        odoo.tools.sql.create_sequence_mssql(cr, seq_name)

    cr.execute("""
        IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'ir_actions' AND schema_id = SCHEMA_ID('dbo'))
        BEGIN
            CREATE TABLE ir_actions (
                id INT NOT NULL DEFAULT (NEXT VALUE FOR ir_actions_id_seq),
                CONSTRAINT ir_actions_pk PRIMARY KEY CLUSTERED (id)
            );
        END;
        IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'ir_act_window' AND schema_id = SCHEMA_ID('dbo'))
        BEGIN
            CREATE TABLE ir_act_window (
                id INT NOT NULL,
                CONSTRAINT ir_act_window_pk PRIMARY KEY CLUSTERED (id),
                CONSTRAINT ir_act_window_fk_ir_actions FOREIGN KEY (id) REFERENCES ir_actions(id) ON DELETE CASCADE
            );
        END;
        IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'ir_act_report_xml' AND schema_id = SCHEMA_ID('dbo'))
        BEGIN
            CREATE TABLE ir_act_report_xml (
                id INT NOT NULL,
                CONSTRAINT ir_act_report_xml_pk PRIMARY KEY CLUSTERED (id),
                CONSTRAINT ir_act_report_xml_fk_ir_actions FOREIGN KEY (id) REFERENCES ir_actions(id) ON DELETE CASCADE
            );
        END;
        IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'ir_act_url' AND schema_id = SCHEMA_ID('dbo'))
        BEGIN
            CREATE TABLE ir_act_url (
                id INT NOT NULL,
                CONSTRAINT ir_act_url_pk PRIMARY KEY CLUSTERED (id),
                CONSTRAINT ir_act_url_fk_ir_actions FOREIGN KEY (id) REFERENCES ir_actions(id) ON DELETE CASCADE
            );
        END;
        IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'ir_act_server' AND schema_id = SCHEMA_ID('dbo'))
        BEGIN
            CREATE TABLE ir_act_server (
                id INT NOT NULL,
                CONSTRAINT ir_act_server_pk PRIMARY KEY CLUSTERED (id),
                CONSTRAINT ir_act_server_fk_ir_actions FOREIGN KEY (id) REFERENCES ir_actions(id) ON DELETE CASCADE
            );
        END;
        IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'ir_act_client' AND schema_id = SCHEMA_ID('dbo'))
        BEGIN
            CREATE TABLE ir_act_client (
                id INT NOT NULL,
                CONSTRAINT ir_act_client_pk PRIMARY KEY CLUSTERED (id),
                CONSTRAINT ir_act_client_fk_ir_actions FOREIGN KEY (id) REFERENCES ir_actions(id) ON DELETE CASCADE
            );
        END;
        IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'res_users' AND schema_id = SCHEMA_ID('dbo'))
        BEGIN
            CREATE TABLE res_users (
                id INT NOT NULL DEFAULT (NEXT VALUE FOR res_users_id_seq),
                company_id INT,
                partner_id INT,
                active BIT DEFAULT 1,
                create_date DATETIME2(6),
                login NVARCHAR(64) NOT NULL UNIQUE,
                password NVARCHAR(MAX) DEFAULT NULL,
                CONSTRAINT res_users_pk PRIMARY KEY CLUSTERED (id)
            );
        END;
        IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'res_groups' AND schema_id = SCHEMA_ID('dbo'))
        BEGIN
            CREATE TABLE res_groups (
                id INT NOT NULL DEFAULT (NEXT VALUE FOR res_groups_id_seq),
                name NVARCHAR(MAX) NOT NULL,
                CONSTRAINT res_groups_pk PRIMARY KEY CLUSTERED (id)
            );
        END;
        IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'ir_module_category' AND schema_id = SCHEMA_ID('dbo'))
        BEGIN
            CREATE TABLE ir_module_category (
                id INT NOT NULL DEFAULT (NEXT VALUE FOR ir_module_category_id_seq),
                create_uid INT,
                create_date DATETIME2(6),
                write_date DATETIME2(6),
                write_uid INT,
                parent_id INT,
                name NVARCHAR(MAX) NOT NULL,
                CONSTRAINT ir_module_category_pk PRIMARY KEY CLUSTERED (id),
                CONSTRAINT ir_module_category_parent_fk FOREIGN KEY (parent_id) REFERENCES ir_module_category(id) ON DELETE NO ACTION
            );
        END;
        IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'ir_module_module' AND schema_id = SCHEMA_ID('dbo'))
        BEGIN
            CREATE TABLE ir_module_module (
                id INT NOT NULL DEFAULT (NEXT VALUE FOR ir_module_module_id_seq),
                create_uid INT,
                create_date DATETIME2(6),
                write_date DATETIME2(6),
                write_uid INT,
                website NVARCHAR(MAX),
                summary NVARCHAR(MAX),
                name NVARCHAR(256) NOT NULL,
                author NVARCHAR(MAX),
                icon NVARCHAR(MAX),
                state NVARCHAR(16),
                latest_version NVARCHAR(MAX),
                shortdesc NVARCHAR(MAX),
                category_id INT,
                description NVARCHAR(MAX),
                application BIT DEFAULT 0,
                demo BIT DEFAULT 0,
                web BIT DEFAULT 0,
                license NVARCHAR(32),
                sequence INT DEFAULT 100,
                auto_install BIT DEFAULT 0,
                to_buy BIT DEFAULT 0,
                CONSTRAINT ir_module_module_pk PRIMARY KEY CLUSTERED (id),
                CONSTRAINT ir_module_module_category_fk FOREIGN KEY (category_id) REFERENCES ir_module_category(id) ON DELETE SET NULL
            );
        END;
        IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'ir_module_module_dependency' AND schema_id = SCHEMA_ID('dbo'))
        BEGIN
            CREATE TABLE ir_module_module_dependency (
                id INT NOT NULL DEFAULT (NEXT VALUE FOR ir_module_module_dependency_id_seq),
                name NVARCHAR(MAX),
                module_id INT,
                auto_install_required BIT DEFAULT 1,
                CONSTRAINT ir_module_module_dependency_pk PRIMARY KEY CLUSTERED (id),
                CONSTRAINT ir_module_module_dep_mod_fk FOREIGN KEY (module_id) REFERENCES ir_module_module(id) ON DELETE CASCADE
            );
        END;
        IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'ir_model_data' AND schema_id = SCHEMA_ID('dbo'))
        BEGIN
            CREATE TABLE ir_model_data (
                id INT NOT NULL DEFAULT (NEXT VALUE FOR ir_model_data_id_seq),
                create_uid INT,
                create_date DATETIME2(6) DEFAULT (SYSUTCDATETIME()),
                write_date DATETIME2(6) DEFAULT (SYSUTCDATETIME()),
                write_uid INT,
                res_id INT,
                noupdate BIT DEFAULT 0,
                name NVARCHAR(256) NOT NULL,
                module NVARCHAR(256) NOT NULL,
                model NVARCHAR(256) NOT NULL,
                CONSTRAINT ir_model_data_pk PRIMARY KEY CLUSTERED (id)
            );
        END;
        IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'res_currency' AND schema_id = SCHEMA_ID('dbo'))
        BEGIN
            CREATE TABLE res_currency (
                id INT NOT NULL DEFAULT (NEXT VALUE FOR res_currency_id_seq),
                name NVARCHAR(256) NOT NULL,
                symbol NVARCHAR(256) NOT NULL,
                CONSTRAINT res_currency_pk PRIMARY KEY CLUSTERED (id)
            );
        END;
        IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'res_company' AND schema_id = SCHEMA_ID('dbo'))
        BEGIN
            CREATE TABLE res_company (
                id INT NOT NULL DEFAULT (NEXT VALUE FOR res_company_id_seq),
                name NVARCHAR(256) NOT NULL,
                partner_id INT,
                currency_id INT,
                sequence INT,
                create_date DATETIME2(6),
                CONSTRAINT res_company_pk PRIMARY KEY CLUSTERED (id)
            );
        END;
        IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'res_partner' AND schema_id = SCHEMA_ID('dbo'))
        BEGIN
            CREATE TABLE res_partner (
                id INT NOT NULL DEFAULT (NEXT VALUE FOR res_partner_id_seq),
                company_id INT,
                create_date DATETIME2(6),
                name NVARCHAR(MAX),
                CONSTRAINT res_partner_pk PRIMARY KEY CLUSTERED (id)
            );
        END;
    """)

    cr.execute("INSERT INTO res_currency (id, name, symbol) VALUES (1, 'USD', '$')")
    cr.execute("INSERT INTO ir_model_data (name, module, model, noupdate, res_id) VALUES ('USD', 'base', 'res.currency', 1, 1)")
    odoo.tools.sql.set_sequence_value_mssql(cr, 'res_currency_id_seq', 2)

    cr.execute("INSERT INTO res_company (id, name, partner_id, currency_id, create_date) VALUES (1, 'My Company', 1, 1, SYSUTCDATETIME())")
    cr.execute("INSERT INTO ir_model_data (name, module, model, noupdate, res_id) VALUES ('main_company', 'base', 'res.company', 1, 1)")
    odoo.tools.sql.set_sequence_value_mssql(cr, 'res_company_id_seq', 2)

    cr.execute("INSERT INTO res_partner (id, name, company_id, create_date) VALUES (1, 'My Company', 1, SYSUTCDATETIME())")
    cr.execute("INSERT INTO ir_model_data (name, module, model, noupdate, res_id) VALUES ('main_partner', 'base', 'res.partner', 1, 1)")
    odoo.tools.sql.set_sequence_value_mssql(cr, 'res_partner_id_seq', 2)

    cr.execute("INSERT INTO res_users (id, login, password, active, partner_id, company_id, create_date) VALUES (1, '__system__', NULL, 0, 1, 1, SYSUTCDATETIME())")
    cr.execute("INSERT INTO ir_model_data (name, module, model, noupdate, res_id) VALUES ('user_root', 'base', 'res.users', 1, 1)")
    odoo.tools.sql.set_sequence_value_mssql(cr, 'res_users_id_seq', 2)

    cr.execute("INSERT INTO res_groups (id, name) VALUES (1, '{\"en_US\": \"Employee\"}')")
    cr.execute("INSERT INTO ir_model_data (name, module, model, noupdate, res_id) VALUES ('group_user', 'base', 'res.groups', 1, 1)")
    odoo.tools.sql.set_sequence_value_mssql(cr, 'res_groups_id_seq', 2)


def initialize(cr: Cursor) -> None:
    """ Initialize a database with for the ORM.

    This executes base/data/base_data.sql, creates the ir_module_categories
    (taken from each module descriptor file), and creates the ir_module_module
    and ir_model_data entries.

    """
    backend = getattr(cr, '_backend_name', 'postgresql') or odoo.tools.config.get('db_backend', 'postgresql')
    if backend == 'mssql':
        _initialize_mssql(cr)
    else:
        try:
            f = odoo.tools.misc.file_path('base/data/base_data.sql')
        except FileNotFoundError:
            m = "File not found: 'base.sql' (provided by module 'base')."
            _logger.critical(m)
            raise OSError(m)

        with odoo.tools.misc.file_open(f) as base_sql_file:
            cr.execute(base_sql_file.read())  # pylint: disable=sql-injection

    for info in odoo.modules.Manifest.all_addon_manifests():
        module_name = info.name
        categories = info['category'].split('/')
        category_id = create_categories(cr, categories)

        if info['installable']:
            state = 'uninstalled'
        else:
            state = 'uninstallable'

        if backend == 'mssql':
            cr.execute('INSERT INTO ir_module_module \
                    (author, website, name, shortdesc, description, \
                        category_id, auto_install, state, web, license, application, icon, sequence, summary) \
                    OUTPUT inserted.id \
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)', (
                info['author'],
                info['website'], module_name, json.dumps({'en_US': info['name']}),
                json.dumps({'en_US': info['description']}), category_id,
                1 if info['auto_install'] is not False else 0, state,
                info['web'],
                info['license'],
                info['application'], info['icon'],
                info['sequence'], json.dumps({'en_US': info['summary']})))
        else:
            cr.execute('INSERT INTO ir_module_module \
                    (author, website, name, shortdesc, description, \
                        category_id, auto_install, state, web, license, application, icon, sequence, summary) \
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id', (
                info['author'],
                info['website'], module_name, Json({'en_US': info['name']}),
                Json({'en_US': info['description']}), category_id,
                info['auto_install'] is not False, state,
                info['web'],
                info['license'],
                info['application'], info['icon'],
                info['sequence'], Json({'en_US': info['summary']})))
        row = cr.fetchone()
        assert row is not None  # for typing
        module_id = row[0]
        cr.execute(
            'INSERT INTO ir_model_data'
            '(name,model,module, res_id, noupdate) VALUES (%s,%s,%s,%s,%s)',
            ('module_' + module_name, 'ir.module.module', 'base', module_id, True),
        )
        dependencies = info['depends']
        for d in dependencies:
            cr.execute(
                'INSERT INTO ir_module_module_dependency (module_id, name, auto_install_required)'
                ' VALUES (%s, %s, %s)',
                (module_id, d, d in (info['auto_install'] or ()))
            )

    from odoo.tools import config  # noqa: PLC0415
    if config.get('skip_auto_install'):
        # even if skip_auto_install is enabled we still want to have base
        cr.execute("""UPDATE ir_module_module SET state='to install' WHERE name = 'base'""")
        return

    # Install recursively all auto-installing modules
    while True:
        # this selects all the auto_install modules whose auto_install_required
        # deps are marked as to install
        cr.execute("""
        SELECT m.name FROM ir_module_module m
        WHERE m.auto_install
        AND state not in ('to install', 'uninstallable')
        AND NOT EXISTS (
            SELECT 1 FROM ir_module_module_dependency d
            LEFT JOIN ir_module_module mdep ON (d.name = mdep.name)
            WHERE d.module_id = m.id
              AND (
                  mdep.id IS NULL
                  OR (d.auto_install_required AND mdep.state != 'to install')
              )
        )""")
        to_auto_install = [x[0] for x in cr.fetchall()]
        # however if the module has non-required deps we need to install
        # those, so merge-in the modules which have a dependen*t* which is
        # *either* to_install or in to_auto_install and merge it in?
        cr.execute("""
        SELECT d.name FROM ir_module_module_dependency d
        JOIN ir_module_module m ON (d.module_id = m.id)
        JOIN ir_module_module mdep ON (d.name = mdep.name)
        WHERE (m.state = 'to install' OR m.name = any(%s))
            -- don't re-mark marked modules
        AND NOT (mdep.state = 'to install' OR mdep.name = any(%s))
        """, [to_auto_install, to_auto_install])
        to_auto_install.extend(x[0] for x in cr.fetchall())

        if not to_auto_install:
            break
        cr.execute("""UPDATE ir_module_module SET state='to install' WHERE name in %s""", (tuple(to_auto_install),))


def create_categories(cr: Cursor, categories: list[str]) -> int | None:
    """ Create the ir_module_category entries for some categories.

    categories is a list of strings forming a single category with its
    parent categories, like ['Grand Parent', 'Parent', 'Child'].

    Return the database id of the (last) category.

    """
    p_id = None
    category = []
    while categories:
        category.append(categories[0])
        xml_id = 'module_category_' + ('_'.join(x.lower() for x in category)).replace('&', 'and').replace(' ', '_')
        # search via xml_id (because some categories are renamed)
        cr.execute("SELECT res_id FROM ir_model_data WHERE name=%s AND module=%s AND model=%s",
                   (xml_id, "base", "ir.module.category"))

        row = cr.fetchone()
        if not row:
            cr.execute('INSERT INTO ir_module_category \
                    (name, parent_id) \
                    VALUES (%s, %s) RETURNING id', (Json({'en_US': categories[0]}), p_id))
            row = cr.fetchone()
            assert row is not None  # for typing
            p_id = row[0]
            cr.execute('INSERT INTO ir_model_data (module, name, res_id, model, noupdate) \
                       VALUES (%s, %s, %s, %s, %s)', ('base', xml_id, p_id, 'ir.module.category', True))
        else:
            p_id = row[0]
        assert isinstance(p_id, int)
        categories = categories[1:]
    return p_id


class FunctionStatus(IntEnum):
    MISSING = 0  # function is not present (falsy)
    PRESENT = 1  # function is present but not indexable (not immutable)
    INDEXABLE = 2  # function is present and indexable (immutable)


def has_unaccent(cr: BaseCursor) -> FunctionStatus:
    """ Test whether the database has function 'unaccent' and return its status.

    The unaccent is supposed to be provided by the PostgreSQL unaccent contrib
    module but any similar function will be picked by OpenERP.

    :rtype: FunctionStatus
    """
    if getattr(cr, '_backend_name', 'postgresql') == 'mssql' or odoo.tools.config.get('db_backend') == 'mssql':
        return FunctionStatus.INDEXABLE
    cr.execute("""
        SELECT p.provolatile
        FROM pg_proc p
        WHERE p.proname = 'unaccent'
              AND p.pronamespace = current_schema::regnamespace
              AND p.pronargs = 1
    """)
    result = cr.fetchone()
    if not result:
        return FunctionStatus.MISSING
    # The `provolatile` of unaccent allows to know whether the unaccent function
    # can be used to create index (it should be 'i' - means immutable), see
    # https://www.postgresql.org/docs/current/catalog-pg-proc.html.
    return FunctionStatus.INDEXABLE if result[0] == 'i' else FunctionStatus.PRESENT


def has_trigram(cr: BaseCursor) -> bool:
    """ Test if the database has the a word_similarity function.

    The word_similarity is supposed to be provided by the PostgreSQL built-in
    pg_trgm module but any similar function will be picked by Odoo.

    """
    if getattr(cr, '_backend_name', 'postgresql') == 'mssql' or odoo.tools.config.get('db_backend') == 'mssql':
        return False
    cr.execute("SELECT proname FROM pg_proc WHERE proname='word_similarity'")
    return len(cr.fetchall()) > 0
