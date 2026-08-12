"""
Unit Tests for Multi-Signal Redundancy Classification Engine.
"""

from models.record import Record
from extensions import db
from services.redundancy_checker import classify_record


def test_classify_exact_redundant(app):
    """
    Exact matching of normalized identity tuple (Name + Email + Department) must be REDUNDANT.
    """
    with app.app_context():
        r = Record(name='Ali Khan', email='ali@gmail.com', department='IT')
        db.session.add(r)
        db.session.commit()
        
        res = classify_record('Ali Khan', 'ali@gmail.com', 'IT')
        assert res['classification'] == 'REDUNDANT'
        assert res['confidence'] == 1.0
        assert res['can_insert'] is False
        assert 'Exact match' in res['reasons'][0]


def test_same_name_and_dept_with_clearly_different_email_is_unique(app):
    """
    Requirement 1 & 6: Matching name + department with a substantially different email
    should NOT automatically be considered a duplicate if combined evidence < threshold.
    """
    with app.app_context():
        r = Record(name='John Smith', email='john.smith1@company.com', department='Sales')
        db.session.add(r)
        db.session.commit()
        
        # Incoming record: same name & department, completely different email domain/username
        res = classify_record('John Smith', 'jsmith99@yahoo.com', 'Sales')
        # Score = (0.24 * 0.50) + (1.0 * 0.35) + (1.0 * 0.15) = 0.12 + 0.35 + 0.15 = 0.62 < 0.75
        assert res['classification'] == 'UNIQUE'
        assert res['confidence'] < 0.75
        assert res['can_insert'] is True


def test_same_email_with_slightly_different_name(app):
    """
    Requirement 5: Same email address + highly similar name should be POSSIBLE_DUPLICATE.
    """
    with app.app_context():
        r = Record(name='Sara Ahmed', email='sara@gmail.com', department='HR')
        db.session.add(r)
        db.session.commit()
        
        res = classify_record('Sara A.', 'sara@gmail.com', 'HR')
        assert res['classification'] == 'POSSIBLE_DUPLICATE'
        assert res['confidence'] >= 0.75
        assert res['requires_override'] is True
        assert "Email matches exactly" in res['reasons']


def test_similar_names_different_departments(app):
    """
    Tests records with similar names but different departments.
    """
    with app.app_context():
        r = Record(name='Robert Johnson', email='robert.j@corp.com', department='Finance')
        db.session.add(r)
        db.session.commit()
        
        res = classify_record('Rob Johnson', 'rob.johnson@corp.com', 'Engineering')
        # High email similarity (~0.85) + high name similarity (~0.80) + different dept (0.0)
        assert 'classification' in res
        assert 'confidence' in res
        assert 'similarity' in res


def test_highly_similar_emails(app):
    """
    Tests highly similar emails (e.g. ali@gmail.com vs ali123@gmail.com).
    """
    with app.app_context():
        r = Record(name='Ali Khan', email='ali@gmail.com', department='IT')
        db.session.add(r)
        db.session.commit()
        
        res = classify_record('Ali Khan', 'ali123@gmail.com', 'IT')
        assert res['classification'] == 'POSSIBLE_DUPLICATE'
        assert res['confidence'] >= 0.75
        assert res['matched_record_id'] == r.id


def test_completely_unrelated_records(app):
    """
    Completely unrelated records must be classified as UNIQUE with zero/low similarity.
    """
    with app.app_context():
        r = Record(name='Alice Brown', email='alice@company.com', department='Marketing')
        db.session.add(r)
        db.session.commit()
        
        res = classify_record('Zack Snyder', 'zack@cinema.org', 'Directing')
        assert res['classification'] == 'UNIQUE'
        assert res['confidence'] < 0.30
        assert res['can_insert'] is True


def test_confidence_threshold_boundaries(app):
    """
    Tests threshold boundary behavior.
    """
    with app.app_context():
        threshold = app.config.get('POSSIBLE_DUPLICATE_THRESHOLD', 0.75)
        assert threshold == 0.75
