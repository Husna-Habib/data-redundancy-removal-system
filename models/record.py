"""
Data Models Module - Record and ActivityLog Definitions.

This file defines the database schema using SQLAlchemy ORM for record storage and enterprise audit logging.

Why it exists:
Encapsulates data structures, database constraints, relationships, and serialization helpers.
"""

from datetime import datetime, timezone
from extensions import db


class Record(db.Model):
    """
    Record Model representing verified unique data entries.
    
    Fields:
        id: Primary key auto-incrementing integer.
        name: Full name of the user/entity (required).
        email: Unique email address (required, indexed).
        department: Department name (required).
        created_at: Timezone-aware UTC timestamp generated automatically on insertion.
    """
    __tablename__ = 'records'
    __table_args__ = (
        db.UniqueConstraint('name', 'email', 'department', name='uix_record_name_email_dept'),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, index=True)
    department = db.Column(db.String(100), nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True), 
        nullable=False, 
        default=lambda: datetime.now(timezone.utc)
    )

    def to_dict(self) -> dict:
        """
        Serializes the Record instance into a JSON-compatible dictionary.
        
        Outputs:
            dict containing formatted field values.
        """
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'department': self.department,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self) -> str:
        return f"<Record id={self.id} name='{self.name}' email='{self.email}' dept='{self.department}'>"


class ActivityLog(db.Model):
    """
    ActivityLog Model for enterprise audit tracking and dynamic metric computation.
    
    Fields:
        id: Primary key integer.
        event_type: Classification/operation category:
                    - 'INSERT': Unique record saved.
                    - 'UPDATE': Record updated.
                    - 'DELETE': Record deleted.
                    - 'REDUNDANT_REJECTED': Exact duplicate blocked.
                    - 'POSSIBLE_DUPLICATE_FLAGGED': Near duplicate warned.
                    - 'POSSIBLE_DUPLICATE_OVERRIDDEN': User manually confirmed save anyway.
                    - 'VALIDATION_FAILED': Validation error rejected.
        description: Detailed human-readable log message.
        record_id: Associated Record ID (if applicable, nullable).
        timestamp: Timezone-aware UTC timestamp.
    """
    __tablename__ = 'activity_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    event_type = db.Column(db.String(50), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    record_id = db.Column(db.Integer, nullable=True)
    timestamp = db.Column(
        db.DateTime(timezone=True), 
        nullable=False, 
        default=lambda: datetime.now(timezone.utc)
    )

    def to_dict(self) -> dict:
        """
        Serializes the ActivityLog instance into a dictionary.
        """
        return {
            'id': self.id,
            'event_type': self.event_type,
            'description': self.description,
            'record_id': self.record_id,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }

    def __repr__(self) -> str:
        return f"<ActivityLog id={self.id} type='{self.event_type}' time='{self.timestamp}'>"
