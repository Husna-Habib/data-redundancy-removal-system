"""
Database ORM Persistence and Audit Logging Unit Tests.
"""

import pytest
from sqlalchemy.exc import IntegrityError
from models.record import Record, ActivityLog
from extensions import db


def test_record_orm_persistence(app):
    with app.app_context():
        record = Record(name='Jane Doe', email='jane@gmail.com', department='QA')
        db.session.add(record)
        db.session.commit()
        
        fetched = Record.query.filter_by(email='jane@gmail.com').first()
        assert fetched is not None
        assert fetched.id == record.id
        assert fetched.created_at is not None


def test_shared_email_different_fields_allowed(app):
    """
    Verifies that multiple records sharing the same email address but differing in name/dept
    can coexist in the database due to the composite UniqueConstraint (name, email, department).
    """
    with app.app_context():
        r1 = Record(name='Sara Ahmed', email='sara@gmail.com', department='HR')
        r2 = Record(name='Sara A.', email='sara@gmail.com', department='HR')
        db.session.add(r1)
        db.session.add(r2)
        db.session.commit()
        
        records = Record.query.filter_by(email='sara@gmail.com').all()
        assert len(records) == 2


def test_composite_unique_constraint_enforcement(app):
    """
    Verifies that the database raises IntegrityError when an exact duplicate (name, email, department)
    is inserted into the database.
    """
    with app.app_context():
        r1 = Record(name='Ali Khan', email='ali@gmail.com', department='IT')
        r2 = Record(name='Ali Khan', email='ali@gmail.com', department='IT')
        db.session.add(r1)
        db.session.commit()
        
        db.session.add(r2)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_activity_log_creation(app):
    with app.app_context():
        log = ActivityLog(event_type='INSERT', description='Test audit record insertion', record_id=1)
        db.session.add(log)
        db.session.commit()
        
        fetched = ActivityLog.query.filter_by(event_type='INSERT').first()
        assert fetched is not None
        assert fetched.description == 'Test audit record insertion'
