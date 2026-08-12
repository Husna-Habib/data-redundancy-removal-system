"""
Configuration Management Module.

This file defines centralized configuration classes for the application across different
environments (Development, Testing, Production). It reads values from environment variables
loaded via python-dotenv, ensuring sensitive settings are kept out of source code.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Base directory of the application
BASE_DIR = Path(__file__).resolve().parent

# Load environment variables from .env file if present
load_dotenv(BASE_DIR / '.env')


class Config:
    """
    Base configuration class with default settings and environment fallbacks.
    
    Why it exists:
    Provides shared configuration parameters inherited by environment-specific classes.
    """
    # Security
    SECRET_KEY = os.getenv('SECRET_KEY', 'default-dev-secret-key-change-me')
    
    # Database
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'SQLALCHEMY_DATABASE_URI', 
        f'sqlite:///{BASE_DIR / "database.db"}'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Redundancy Engine Multi-Signal Settings & Weights
    REDUNDANCY_SIMILARITY_THRESHOLD = float(
        os.getenv('POSSIBLE_DUPLICATE_THRESHOLD', os.getenv('REDUNDANCY_SIMILARITY_THRESHOLD', 0.75))
    )
    POSSIBLE_DUPLICATE_THRESHOLD = REDUNDANCY_SIMILARITY_THRESHOLD
    WEIGHT_EMAIL = float(os.getenv('WEIGHT_EMAIL', 0.50))
    WEIGHT_NAME = float(os.getenv('WEIGHT_NAME', 0.35))
    WEIGHT_DEPARTMENT = float(os.getenv('WEIGHT_DEPARTMENT', 0.15))
    
    # Logging Settings
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_DIR = BASE_DIR / 'logs'
    LOG_FILE = LOG_DIR / 'application.log'
    
    # Pagination Defaults
    DEFAULT_PAGE = 1
    DEFAULT_PER_PAGE = 10
    MAX_PER_PAGE = 100


class DevelopmentConfig(Config):
    """
    Development configuration settings.
    Enables debug mode and relaxed CORS policies for local dev iteration.
    """
    DEBUG = True
    TESTING = False


class TestingConfig(Config):
    """
    Testing configuration settings.
    Uses in-memory SQLite database to ensure fast, isolated test execution.
    """
    DEBUG = False
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    # Enable fast test execution without overhead
    WTF_CSRF_ENABLED = False


class ProductionConfig(Config):
    """
    Production configuration settings.
    Disables debug mode and enforces strict environment variables.
    """
    DEBUG = False
    TESTING = False
    # In production, SECRET_KEY should be set explicitly in the environment
    SECRET_KEY = os.getenv('SECRET_KEY')


# Configuration dictionary lookup helper
config_by_name = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
