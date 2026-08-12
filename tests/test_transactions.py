"""
Automated Unit and Integration Tests for Atomic Transactional Audit Logging.

Verifies that business operations (INSERT, UPDATE, DELETE, OVERRIDE) and their corresponding
ActivityLog entries are persisted atomically within the same database transaction, and that failure
during mutation properly rolls back the entire transaction without leaving orphaned state.
"""

import pytest
from unittest.mock import patch
from models.record import Record, ActivityLog
from extensions import db


def test_transactional_insert_success(client, app):
    """
    1. Successful record insertion creates both Record and ActivityLog atomically in the same transaction.
    """
    payload = {'name': 'Transactional User', 'email': 'tx.user@gmail.com', 'department': 'DevOps'}
    response = client.post('/api/records', json=payload)
    
    assert response.status_code == 201
    
    with app.app_context():
        # Verify Record created
        rec = Record.query.filter_by(email='tx.user@gmail.com').first()
        assert rec is not None
        assert rec.name == 'Transactional User'
        
        # Verify corresponding ActivityLog created with record_id
        log = ActivityLog.query.filter_by(record_id=rec.id, event_type='INSERT').first()
        assert log is not None
        assert f"Inserted record ID #{rec.id}" in log.description


def test_transactional_update_success(client, app):
    """
    2. Successful update creates both the updated Record and UPDATE ActivityLog atomically.
    """
    res = client.post('/api/records', json={'name': 'Original Name', 'email': 'orig@gmail.com', 'department': 'IT'})
    rec_id = res.get_json()['data']['id']
    
    update_res = client.put(f'/api/records/{rec_id}', json={'name': 'New Name', 'email': 'orig@gmail.com', 'department': 'IT'})
    assert update_res.status_code == 200
    
    with app.app_context():
        rec = db.session.get(Record, rec_id)
        assert rec.name == 'New Name'
        
        log = ActivityLog.query.filter_by(record_id=rec_id, event_type='UPDATE').first()
        assert log is not None
        assert "Updated record ID" in log.description


def test_transactional_delete_success(client, app):
    """
    3. Successful delete creates the DELETE ActivityLog and deletes Record atomically.
    """
    res = client.post('/api/records', json={'name': 'Delete Target', 'email': 'del.target@gmail.com', 'department': 'QA'})
    rec_id = res.get_json()['data']['id']
    
    del_res = client.delete(f'/api/records/{rec_id}')
    assert del_res.status_code == 200
    
    with app.app_context():
        rec = db.session.get(Record, rec_id)
        assert rec is None
        
        log = ActivityLog.query.filter_by(record_id=rec_id, event_type='DELETE').first()
        assert log is not None
        assert f"Deleted record ID #{rec_id}" in log.description


def test_transactional_possible_duplicate_override_atomic(client, app):
    """
    6. POSSIBLE_DUPLICATE override creates the Record and corresponding POSSIBLE_DUPLICATE_OVERRIDDEN
    audit event atomically in the same transaction.
    """
    # Create initial candidate
    client.post('/api/records', json={'name': 'Sara Ahmed', 'email': 'sara@gmail.com', 'department': 'HR'})
    
    # Forced override payload
    response = client.post('/api/records', json={
        'name': 'Sara A.', 'email': 'sara@gmail.com', 'department': 'HR', 'force': True
    })
    assert response.status_code == 201
    rec_id = response.get_json()['data']['id']
    
    with app.app_context():
        rec = db.session.get(Record, rec_id)
        assert rec is not None
        assert rec.name == 'Sara A.'
        
        log = ActivityLog.query.filter_by(record_id=rec_id, event_type='POSSIBLE_DUPLICATE_OVERRIDDEN').first()
        assert log is not None
        assert "POSSIBLE_DUPLICATE" in log.description


def test_simulated_db_commit_failure_rolls_back_record_and_log(client, app):
    """
    4 & 5. Simulated database commit failure causes both Record and ActivityLog mutations to roll back.
    No orphaned record or orphaned log entry is left in the database.
    """
    payload = {'name': 'Rollback User', 'email': 'rollback@gmail.com', 'department': 'Security'}
    
    # Mock db.session.commit to raise a database Exception during POST /api/records
    with patch.object(db.session, 'commit', side_effect=RuntimeError("Simulated Database Error")):
        response = client.post('/api/records', json=payload)
        assert response.status_code == 500
        
    with app.app_context():
        # Verify no orphan Record exists
        rec = Record.query.filter_by(email='rollback@gmail.com').first()
        assert rec is None
        
        # Verify no orphan ActivityLog exists
        log = ActivityLog.query.filter(ActivityLog.description.like('%Rollback User%')).first()
        assert log is None
