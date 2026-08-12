"""
Models Package Initializer.

Exports ORM database models (`Record`, `ActivityLog`) for clean imports across services and routes.
"""

from models.record import Record, ActivityLog

__all__ = ['Record', 'ActivityLog']
