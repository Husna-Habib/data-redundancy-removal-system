"""
Automated Unit Tests for PostgreSQL Driver Compatibility and Configuration.

Verifies that SQLAlchemy ORM parses PostgreSQL connection URIs correctly using the installed
`psycopg` (v3) and `psycopg2` drivers without requiring an active PostgreSQL database engine during local unit test runs.
"""

import pytest
import psycopg
import psycopg2
from sqlalchemy import create_engine
from config import Config
from app import create_app


def test_postgresql_driver_imports():
    """
    Verifies that both psycopg (v3) and psycopg2 Python packages are installed and importable.
    """
    assert psycopg.__version__ is not None
    assert psycopg2.__version__ is not None


def test_postgresql_connection_uri_parsing():
    """
    Verifies that SQLAlchemy dialect engines can be instantiated for both postgresql+psycopg and postgresql+psycopg2.
    """
    uri_psycopg3 = "postgresql+psycopg://postgres:postgres@localhost:5432/test_db"
    uri_psycopg2 = "postgresql+psycopg2://postgres:postgres@localhost:5432/test_db"
    
    engine3 = create_engine(uri_psycopg3)
    engine2 = create_engine(uri_psycopg2)
    
    assert engine3.dialect.name == "postgresql"
    assert engine2.dialect.name == "postgresql"
    assert engine3.driver == "psycopg"
    assert engine2.driver == "psycopg2"


def test_flask_app_with_postgres_config_object():
    """
    Verifies that Flask Application Factory accepts a PostgreSQL database URI in app context.
    """
    class PostgresTestConfig(Config):
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "postgresql+psycopg://postgres:postgres@localhost:5432/test_db"

    app = create_app(PostgresTestConfig)
    assert app.config['SQLALCHEMY_DATABASE_URI'] == "postgresql+psycopg://postgres:postgres@localhost:5432/test_db"
