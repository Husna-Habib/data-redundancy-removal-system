"""
Multi-Signal Data Redundancy Classification Engine.

This service classifies incoming record requests using a multi-signal, explainable
similarity scoring system based on weighted similarity metrics across Name, Email, and Department.

Classifications:
1. UNIQUE: Multi-signal similarity confidence score is below the configured threshold -> Safe to insert.
2. REDUNDANT: Exact match on normalized (Name + Email + Department) identity tuple -> Always rejected.
3. POSSIBLE_DUPLICATE: Multi-signal composite confidence score meets or exceeds the threshold
   -> Flagged with human-readable explanation and individual field similarity signals, requiring manual override.

Why it exists:
Protects database integrity while preventing false positives (e.g. two legitimate different people
sharing a name & department with distinct emails).
"""

from difflib import SequenceMatcher
from typing import Dict, Any, List, Optional, Tuple
from flask import current_app
from models.record import Record


def calculate_similarity_ratio(str1: str, str2: str) -> float:
    """
    Calculates normalized string similarity ratio between two strings using difflib.SequenceMatcher.
    """
    if not str1 or not str2:
        return 0.0
    return SequenceMatcher(None, str1.lower().strip(), str2.lower().strip()).ratio()


def calculate_email_similarity(email1: str, email2: str) -> float:
    """
    Calculates email similarity score by comparing username and domain components.
    Penalizes email similarity if domain names differ.
    """
    e1 = email1.lower().strip()
    e2 = email2.lower().strip()
    if not e1 or not e2:
        return 0.0
    if e1 == e2:
        return 1.0
        
    parts1 = e1.split('@', 1)
    parts2 = e2.split('@', 1)
    
    if len(parts1) == 2 and len(parts2) == 2:
        u1, d1 = parts1
        u2, d2 = parts2
        u_sim = SequenceMatcher(None, u1, u2).ratio()
        d_sim = SequenceMatcher(None, d1, d2).ratio()
        
        if d1 != d2:
            # Different email domains -> reduce domain impact
            return round(((u_sim * 0.7) + (d_sim * 0.3)) * 0.5, 4)
        return round((u_sim * 0.7) + (d_sim * 0.3), 4)
        
    return round(SequenceMatcher(None, e1, e2).ratio(), 4)


def calculate_name_similarity(name1: str, name2: str) -> float:
    """
    Calculates full name similarity score with token-level intersection check.
    """
    n1 = name1.lower().strip()
    n2 = name2.lower().strip()
    if not n1 or not n2:
        return 0.0
    if n1 == n2:
        return 1.0
        
    words1 = set(n1.split())
    words2 = set(n2.split())
    
    raw_sim = SequenceMatcher(None, n1, n2).ratio()
    if not words1.intersection(words2):
        return round(raw_sim * 0.5, 4)
        
    return round(raw_sim, 4)


def calculate_dept_similarity(dept1: str, dept2: str) -> float:
    """
    Calculates department similarity score.
    """
    d1 = dept1.lower().strip()
    d2 = dept2.lower().strip()
    if not d1 or not d2:
        return 0.0
    if d1 == d2:
        return 1.0
        
    words1 = set(d1.split())
    words2 = set(d2.split())
    
    raw_sim = SequenceMatcher(None, d1, d2).ratio()
    if not words1.intersection(words2):
        return round(raw_sim * 0.5, 4)
        
    return round(raw_sim, 4)


def calculate_field_similarities(
    name1: str, email1: str, dept1: str,
    name2: str, email2: str, dept2: str
) -> Tuple[float, float, float]:
    """
    Computes individual field similarity scores for email, name, and department.
    
    Outputs:
        Tuple of (email_sim, name_sim, dept_sim) floats between 0.0 and 1.0.
    """
    email_sim = calculate_email_similarity(email1, email2)
    name_sim = calculate_name_similarity(name1, name2)
    dept_sim = calculate_dept_similarity(dept1, dept2)
    return email_sim, name_sim, dept_sim


def generate_explainable_reasons(email_sim: float, name_sim: float, dept_sim: float) -> List[str]:
    """
    Generates human-readable explanation messages based on individual field similarity signals.
    """
    reasons = []
    
    # Email signal explanations
    if email_sim == 1.0:
        reasons.append("Email matches exactly")
    elif email_sim >= 0.70:
        reasons.append("Email address is highly similar")
    elif email_sim >= 0.40:
        reasons.append("Email address is moderately similar")

    # Name signal explanations
    if name_sim == 1.0:
        reasons.append("Full name matches exactly")
    elif name_sim >= 0.70:
        reasons.append("Full name is highly similar")
    elif name_sim >= 0.40:
        reasons.append("Full name is moderately similar")

    # Department signal explanations
    if dept_sim == 1.0:
        reasons.append("Department matches exactly")
    elif dept_sim >= 0.60:
        reasons.append("Department name is similar")

    return reasons


def classify_record(
    name: str, 
    email: str, 
    department: str, 
    current_id: Optional[int] = None
) -> Dict[str, Any]:
    """
    Classifies input record against existing database records using multi-signal scoring.
    
    Inputs:
        name: Normalized full name.
        email: Normalized email address.
        department: Normalized department name.
        current_id: Optional record ID to exclude during update operations.
        
    Outputs:
        Dict containing classification, confidence, matched_record_id, matched_record,
        similarity dictionary, reasons list, requires_override, and can_insert flags.
    """
    # Fetch configurable weights and threshold from app config / environment
    w_email = current_app.config.get('WEIGHT_EMAIL', 0.50)
    w_name = current_app.config.get('WEIGHT_NAME', 0.35)
    w_dept = current_app.config.get('WEIGHT_DEPARTMENT', 0.15)
    threshold = current_app.config.get('POSSIBLE_DUPLICATE_THRESHOLD', 0.75)
    
    # Query existing records (excluding current_id during update operations)
    query = Record.query
    if current_id is not None:
        query = query.filter(Record.id != current_id)
        
    existing_records = query.all()
    
    input_name_lower = name.lower().strip()
    input_email_lower = email.lower().strip()
    input_dept_lower = department.lower().strip()
    
    best_candidate: Optional[Record] = None
    best_confidence: float = 0.0
    best_similarity: Dict[str, float] = {"name": 0.0, "email": 0.0, "department": 0.0}
    best_reasons: List[str] = []
    
    for existing in existing_records:
        ext_name_lower = existing.name.lower().strip()
        ext_email_lower = existing.email.lower().strip()
        ext_dept_lower = existing.department.lower().strip()
        
        # Rule 1: Exact REDUNDANT Match (Name + Email + Department ALL match)
        if (input_name_lower == ext_name_lower and 
            input_email_lower == ext_email_lower and 
            input_dept_lower == ext_dept_lower):
            
            return {
                'classification': 'REDUNDANT',
                'confidence': 1.0,
                'status_message': 'Duplicate Record Detected',
                'description': 'An identical record with exact matching Name, Email, and Department already exists.',
                'matched_record_id': existing.id,
                'matched_record': existing.to_dict(),
                'similarity': {'name': 1.0, 'email': 1.0, 'department': 1.0},
                'similarity_score': 1.0,
                'reasons': [
                    'Exact match on Name, Email, and Department'
                ],
                'requires_override': False,
                'can_insert': False
            }

        # Calculate multi-signal field similarities
        email_sim, name_sim, dept_sim = calculate_field_similarities(
            name, email, department,
            existing.name, existing.email, existing.department
        )
        
        # Calculate composite weighted confidence score
        confidence = round(
            (email_sim * w_email) + (name_sim * w_name) + (dept_sim * w_dept), 4
        )
        
        if confidence > best_confidence:
            best_confidence = confidence
            best_candidate = existing
            best_similarity = {
                'name': round(name_sim, 2),
                'email': round(email_sim, 2),
                'department': round(dept_sim, 2)
            }
            best_reasons = generate_explainable_reasons(email_sim, name_sim, dept_sim)

    # Rule 2: Multi-Signal POSSIBLE_DUPLICATE Evaluation
    if best_confidence >= threshold and best_candidate:
        conf_pct = int(best_confidence * 100)
        return {
            'classification': 'POSSIBLE_DUPLICATE',
            'confidence': best_confidence,
            'status_message': 'Possible Duplicate (False Positive Candidate)',
            'description': f"High duplicate confidence score ({conf_pct}%) detected with existing record ID #{best_candidate.id} ('{best_candidate.name}', '{best_candidate.email}').",
            'matched_record_id': best_candidate.id,
            'matched_record': best_candidate.to_dict(),
            'similarity': best_similarity,
            'similarity_score': best_confidence,
            'reasons': best_reasons,
            'requires_override': True,
            'can_insert': False
        }

    # Rule 3: Default UNIQUE Classification
    return {
        'classification': 'UNIQUE',
        'confidence': best_confidence,
        'status_message': 'Unique Record',
        'description': 'No duplicate or similar records were detected. Safe to insert.',
        'matched_record_id': None,
        'matched_record': None,
        'similarity': {'name': 0.0, 'email': 0.0, 'department': 0.0},
        'similarity_score': 0.0,
        'reasons': [],
        'requires_override': False,
        'can_insert': True
    }
