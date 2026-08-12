"""
Unit Tests for Validation and Normalization Engine.
"""

from services.validator import normalize_input, validate_record_data


def test_input_normalization():
    raw_data = {
        'name': '  sara   ahmed  ',
        'email': '  SARA@Gmail.COM  ',
        'department': '  information technology  '
    }
    normalized = normalize_input(raw_data)
    
    assert normalized['name'] == 'Sara Ahmed'
    assert normalized['email'] == 'sara@gmail.com'
    assert normalized['department'] == 'Information Technology'


def test_valid_record_data():
    data = {'name': 'Sara Ahmed', 'email': 'sara@gmail.com', 'department': 'HR'}
    is_valid, errors, normalized = validate_record_data(data)
    
    assert is_valid is True
    assert len(errors) == 0
    assert normalized['name'] == 'Sara Ahmed'
    assert normalized['email'] == 'sara@gmail.com'


def test_invalid_name_too_short():
    data = {'name': 'Al', 'email': 'al@gmail.com', 'department': 'IT'}
    is_valid, errors, _ = validate_record_data(data)
    
    assert is_valid is False
    assert 'name' in errors
    assert 'at least 3 characters' in errors['name']


def test_invalid_email_format():
    data = {'name': 'Ali Khan', 'email': 'not-an-email', 'department': 'IT'}
    is_valid, errors, _ = validate_record_data(data)
    
    assert is_valid is False
    assert 'email' in errors


def test_empty_fields():
    data = {'name': '', 'email': '', 'department': ''}
    is_valid, errors, _ = validate_record_data(data)
    
    assert is_valid is False
    assert 'name' in errors
    assert 'email' in errors
    assert 'department' in errors
