"""
Automated Unit Tests for Environment Configuration and Migration Infrastructure.
"""

import os
from config import Config, DevelopmentConfig, TestingConfig, ProductionConfig
from app import create_app


def test_development_config():
    app = create_app(DevelopmentConfig)
    assert app.config['DEBUG'] is True
    assert app.config['TESTING'] is False
    assert 'sqlite' in app.config['SQLALCHEMY_DATABASE_URI']


def test_testing_config():
    app = create_app(TestingConfig)
    assert app.config['DEBUG'] is False
    assert app.config['TESTING'] is True
    assert app.config['SQLALCHEMY_DATABASE_URI'] == 'sqlite:///:memory:'


def test_production_config():
    app = create_app(ProductionConfig)
    assert app.config['DEBUG'] is False
    assert app.config['TESTING'] is False


def test_migration_directory_exists():
    """
    Verifies that Flask-Migrate / Alembic migration infrastructure is initialized properly.
    """
    migrations_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'migrations')
    assert os.path.exists(migrations_dir)
    assert os.path.exists(os.path.join(migrations_dir, 'alembic.ini'))
    assert os.path.exists(os.path.join(migrations_dir, 'versions'))
