"""
Pytest Configuration and Test Fixtures.

Provides an isolated in-memory SQLite application context and client for unit and integration testing.
"""

import pytest
from app import create_app
from config import TestingConfig
from extensions import db
from models.record import Record, ActivityLog


@pytest.fixture
def app():
    """
    Creates and configures a new Flask application instance for testing.
    """
    app = create_app(TestingConfig)
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """
    Test client for sending HTTP requests to the application endpoints.
    """
    return app.test_client()


@pytest.fixture
def runner(app):
    """
    Test CLI runner.
    """
    return app.test_cli_runner()
