"""
Services Package Initializer.

Exports business logic modules (`validator`, `redundancy_checker`) for decoupled architecture.
"""

from services.validator import normalize_input, validate_record_data
from services.redundancy_checker import classify_record

__all__ = ['normalize_input', 'validate_record_data', 'classify_record']
