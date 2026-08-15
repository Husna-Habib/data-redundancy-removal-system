"""
Data Redundancy Removal System - Main Application Entry Point.

This module implements the Flask Application Factory pattern (`create_app`), configures structured
file and console logging, registers API blueprints and error handlers, binds Flask-Migrate, and handles database setup.

Why it exists:
Serves as the root orchestrator connecting configuration, extensions, routes, and error handling.
"""

import os
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask, jsonify, render_template

from config import Config, DevelopmentConfig, config_by_name
from extensions import db, cors, migrate


def configure_logging(app: Flask) -> None:
    """
    Sets up structured logging to stdout and application.log file.
    
    Inputs:
        app: Flask application instance.
    Outputs:
        Configures app.logger with RotatingFileHandler and StreamHandler.
    """
    log_dir = app.config.get('LOG_DIR', Config.LOG_DIR)
    os.makedirs(log_dir, exist_ok=True)
    
    log_file = app.config.get('LOG_FILE', Config.LOG_FILE)
    log_level = getattr(logging, app.config.get('LOG_LEVEL', 'INFO').upper(), logging.INFO)
    
    # Formatter for structured logs
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s: %(message)s'
    )
    
    # File Handler (10MB max size per log file, retaining 5 backups)
    file_handler = RotatingFileHandler(
        log_file, maxBytes=10 * 1024 * 1024, backupCount=5, encoding='utf-8'
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(log_level)
    
    # Console Stream Handler
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    stream_handler.setLevel(log_level)
    
    # Reset existing handlers to prevent duplicate logs in reloads
    app.logger.handlers.clear()
    app.logger.addHandler(file_handler)
    app.logger.addHandler(stream_handler)
    app.logger.setLevel(log_level)
    
    app.logger.info("Application logging initialized successfully.")


def register_error_handlers(app: Flask) -> None:
    """
    Registers custom JSON error handlers for standardized API response structures.
    
    Inputs:
        app: Flask application instance.
    """
    @app.errorhandler(400)
    def bad_request_error(error):
        return jsonify({
            'status': 'error',
            'error_code': 400,
            'message': getattr(error, 'description', 'Bad Request: Invalid client payload.')
        }), 400

    @app.errorhandler(404)
    def not_found_error(error):
        return jsonify({
            'status': 'error',
            'error_code': 404,
            'message': 'Resource not found.'
        }), 404

    @app.errorhandler(409)
    def conflict_error(error):
        return jsonify({
            'status': 'error',
            'error_code': 409,
            'message': getattr(error, 'description', 'Conflict: Redundant data detected.')
        }), 409

    @app.errorhandler(500)
    def internal_server_error(error):
        app.logger.error(f"Internal Server Error: {str(error)}")
        return jsonify({
            'status': 'error',
            'error_code': 500,
            'message': 'Internal Server Error. Please check application logs.'
        }), 500


def create_app(config_class=DevelopmentConfig) -> Flask:
    """
    Flask Application Factory Function.
    
    Inputs:
        config_class: Configuration class object or string lookup key.
    Outputs:
        Fully configured Flask application instance.
    """
    app = Flask(__name__, template_folder='templates', static_folder='static')
    
    # Handle string key configuration loading if passed
    if isinstance(config_class, str):
        config_class = config_by_name.get(config_class.lower(), DevelopmentConfig)
        
    app.config.from_object(config_class)
    
    # Initialize logging
    configure_logging(app)
    
    # Bind extensions
    db.init_app(app)
    cors.init_app(app)
    migrate.init_app(app, db)
    
    # Register REST API Blueprints
    from routes.record_routes import record_bp
    app.register_blueprint(record_bp)
    
    # Register Error Handlers
    register_error_handlers(app)
    
    # Context initialization
    with app.app_context():
        from models.record import Record, ActivityLog # noqa
        
        # In testing mode (e.g. in-memory SQLite), create tables automatically for pytest isolation.
        # In development/production, Flask-Migrate / Alembic handles schema evolution.
        if app.config.get('TESTING'):
            db.create_all()
        else:
            # Create local tables if not existing for convenience in local dev
            db.create_all()
            
        app.logger.info("Database extensions and models registered successfully.")
        
    return app


# Main Entry Point for Development Execution
if __name__ == '__main__':
    env_name = os.getenv('FLASK_ENV', 'development')
    app_config = config_by_name.get(env_name, DevelopmentConfig)
    app = create_app(app_config)
    app.logger.info(f"Starting Data Redundancy Removal System server in [{env_name}] mode...")
    app.run(host='0.0.0.0', port=5000, debug=app.config.get('DEBUG', True))
