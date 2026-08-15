"""
Extensions Module.

Instantiates Flask extensions in an unbound state. They will be bound to the Flask
application instance inside create_app() in app.py.

Why it exists:
Prevents circular import dependencies across models, routes, services, and app factory.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_migrate import Migrate

# Unbound SQLAlchemy ORM instance
db = SQLAlchemy()

# Unbound Cross-Origin Resource Sharing (CORS) instance
cors = CORS()

# Unbound Flask-Migrate schema migration manager
migrate = Migrate()
