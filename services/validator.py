"""
Validation Engine Module.

This file provides input data normalization and validation functions according to system rules.

Validation Rules:
- Name: cannot be empty, minimum 3 characters.
- Email: valid email format via email-validator (or RFC regex fallback), cannot be empty.
- Department: cannot be empty.

Why it exists:
Guarantees clean, sanitized, and valid data enters the system before redundancy checks.
"""

import re
from typing import Dict, Tuple, Any

try:
    from email_validator import validate_email as validate_email_lib, EmailNotValidError
    HAS_EMAIL_VALIDATOR = True
except ImportError:
    HAS_EMAIL_VALIDATOR = False

# Fallback RFC 5322 Compliant Regex for Email Validation
EMAIL_REGEX = re.compile(
    r"^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+$"
)


def normalize_input(data: Dict[str, Any]) -> Dict[str, str]:
    """
    Normalizes raw user input fields.
    
    Operations:
        - Trims leading/trailing whitespace.
        - Collapses multiple internal spaces into a single space.
        - Converts email to lowercase.
        - Capitalizes/title-cases name and department.
        
    Inputs:
        data: Raw input dictionary containing 'name', 'email', 'department'.
    Outputs:
        Dict with normalized string values.
    """
    normalized = {}
    
    # Process Name
    raw_name = str(data.get('name', '') or '').strip()
    normalized['name'] = ' '.join(raw_name.split()).title()
    
    # Process Email
    raw_email = str(data.get('email', '') or '').strip()
    normalized['email'] = raw_email.lower()
    
    # Process Department
    raw_dept = str(data.get('department', '') or '').strip()
    normalized['department'] = ' '.join(raw_dept.split()).title()
    
    return normalized


def validate_record_data(data: Dict[str, Any]) -> Tuple[bool, Dict[str, str], Dict[str, str]]:
    """
    Validates record fields against business rules.
    
    Inputs:
        data: Raw or normalized dictionary containing 'name', 'email', 'department'.
    Outputs:
        Tuple of (is_valid: bool, errors: Dict[str, str], normalized_data: Dict[str, str])
    """
    normalized = normalize_input(data)
    errors = {}
    
    # 1. Validate Name
    name = normalized.get('name', '')
    if not name:
        errors['name'] = 'Name is required and cannot be empty.'
    elif len(name) < 3:
        errors['name'] = f'Name must be at least 3 characters long (provided: {len(name)}).'

    # 2. Validate Email
    email = normalized.get('email', '')
    if not email:
        errors['email'] = 'Email is required and cannot be empty.'
    else:
        if HAS_EMAIL_VALIDATOR:
            try:
                # Check email syntax and normalization using email-validator library
                valid_info = validate_email_lib(email, check_deliverability=False)
                normalized['email'] = valid_info.normalized.lower()
            except EmailNotValidError as e:
                errors['email'] = f'Invalid email address format: {str(e)}'
        else:
            # Fallback regex validation if library not loaded
            if not EMAIL_REGEX.match(email):
                errors['email'] = 'Invalid email address format.'

    # 3. Validate Department
    department = normalized.get('department', '')
    if not department:
        errors['department'] = 'Department is required and cannot be empty.'

    is_valid = len(errors) == 0
    return is_valid, errors, normalized
