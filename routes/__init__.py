"""
Routes Package Initializer.

Exports Flask Blueprints (`record_bp`) for API and UI rendering routes.
"""

from routes.record_routes import record_bp

__all__ = ['record_bp']
