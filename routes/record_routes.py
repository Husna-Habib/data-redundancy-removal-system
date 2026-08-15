"""
Record Routes & REST API Blueprint Controller Module.

Implements RESTful API endpoints and page routing for the Data Redundancy Removal System,
featuring atomic transactional audit logging and multi-signal explainable classification.

Endpoints:
- GET  /                     : Serves single-page web dashboard (index.html).
- GET  /api/records          : Returns paginated list of records (supports search query params).
- POST /api/records          : Validates, classifies, and conditionally inserts new record atomically.
- PUT  /api/records/<id>     : Validates, classifies, and updates an existing record atomically.
- DELETE /api/records/<id>   : Deletes a record by ID atomically.
- GET  /api/stats            : Calculates and returns dynamic dashboard metrics.
- POST /api/check-redundancy : Dry-run preview endpoint for form classification.
- GET  /api/logs             : Returns paginated activity audit logs.

Why it exists:
Serves as the Controller layer, managing HTTP requests, transactional boundaries, services, and JSON responses.
"""

from math import ceil
from typing import Optional
import sqlalchemy as sa
from flask import Blueprint, render_template, request, jsonify, current_app
from extensions import db
from models.record import Record, ActivityLog
from services.validator import validate_record_data
from services.redundancy_checker import classify_record

record_bp = Blueprint('record_bp', __name__)


def log_activity(
    event_type: str, 
    description: str, 
    record_id: Optional[int] = None, 
    auto_commit: bool = False
) -> ActivityLog:
    """
    Helper function to stage an event entry in the ActivityLog database table and application logger.
    
    Inputs:
        event_type: Category code (e.g. 'INSERT', 'UPDATE', 'DELETE', 'REDUNDANT_REJECTED').
        description: Human-readable log details.
        record_id: Associated Record ID if applicable.
        auto_commit: If True, commits the activity log immediately (used for non-mutation events).
                     If False (default), the activity log is staged into the current transaction and
                     committed atomically alongside the primary business mutation.
    """
    activity = ActivityLog(
        event_type=event_type,
        description=description,
        record_id=record_id
    )
    db.session.add(activity)
    
    if auto_commit:
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Failed to record activity log: {str(e)}")
            
    current_app.logger.info(f"AUDIT LOG [{event_type}]: {description} (Record ID: {record_id})")
    return activity


@record_bp.route('/', methods=['GET'])
def index():
    """
    GET / - Home Page Dashboard.
    Renders the main single-page web dashboard.
    """
    return render_template('index.html')


@record_bp.route('/api/records', methods=['GET'])
def get_records():
    """
    GET /api/records - Retrieve all records (with pagination and multi-field search).
    """
    query = Record.query
    
    # Apply Multi-field / General Search Filters
    q = request.args.get('q', '').strip()
    name_q = request.args.get('name', '').strip()
    email_q = request.args.get('email', '').strip()
    dept_q = request.args.get('department', '').strip()
    
    if q:
        search_fmt = f"%{q}%"
        query = query.filter(
            (Record.name.ilike(search_fmt)) |
            (Record.email.ilike(search_fmt)) |
            (Record.department.ilike(search_fmt))
        )
    if name_q:
        query = query.filter(Record.name.ilike(f"%{name_q}%"))
    if email_q:
        query = query.filter(Record.email.ilike(f"%{email_q}%"))
    if dept_q:
        query = query.filter(Record.department.ilike(f"%{dept_q}%"))
        
    query = query.order_by(Record.created_at.desc(), Record.id.desc())
    
    try:
        page = int(request.args.get('page', current_app.config.get('DEFAULT_PAGE', 1)))
        per_page = int(request.args.get('per_page', current_app.config.get('DEFAULT_PER_PAGE', 10)))
    except ValueError:
        page = 1
        per_page = 10
        
    page = max(1, page)
    per_page = min(max(1, per_page), current_app.config.get('MAX_PER_PAGE', 100))
    
    total_count = query.count()
    total_pages = ceil(total_count / per_page) if total_count > 0 else 1
    offset = (page - 1) * per_page
    
    records = query.offset(offset).limit(per_page).all()
    
    return jsonify({
        'status': 'success',
        'data': [r.to_dict() for r in records],
        'pagination': {
            'total_records': total_count,
            'page': page,
            'per_page': per_page,
            'total_pages': total_pages,
            'has_next': page < total_pages,
            'has_prev': page > 1
        }
    }), 200


@record_bp.route('/api/check-redundancy', methods=['POST'])
def check_redundancy_preview():
    """
    POST /api/check-redundancy - Dry-run preview endpoint.
    Performs validation and multi-signal redundancy classification without modifying database state.
    """
    payload = request.get_json() or {}
    
    is_valid, errors, normalized = validate_record_data(payload)
    if not is_valid:
        return jsonify({
            'status': 'validation_failed',
            'errors': errors,
            'can_proceed': False
        }), 400

    classification_res = classify_record(
        normalized['name'], normalized['email'], normalized['department'],
        current_id=payload.get('current_id')
    )
    
    return jsonify({
        'status': 'success',
        'validation': {'is_valid': True, 'normalized': normalized},
        'classification': classification_res
    }), 200


@record_bp.route('/api/records', methods=['POST'])
def add_record():
    """
    POST /api/records - Add new record using atomic transactional audit logging.
    
    Workflow:
    1. Validate input -> If invalid, log VALIDATION_FAILED and return 400.
    2. Classify input (UNIQUE, REDUNDANT, POSSIBLE_DUPLICATE).
    3. If REDUNDANT -> Log REDUNDANT_REJECTED and reject insertion (409 Conflict).
    4. If POSSIBLE_DUPLICATE:
       - If force=False -> Log POSSIBLE_DUPLICATE_FLAGGED and return 200 warning.
       - If force=True ("Save Anyway") -> Proceed to atomic transaction.
    5. Save Record + ActivityLog in the SAME single database transaction:
       - db.session.add(new_record)
       - db.session.flush()
       - log_activity(event_type, ..., auto_commit=False)
       - db.session.commit()
    """
    payload = request.get_json() or {}
    force_save = bool(payload.get('force', False))
    
    # Step 1: Validate Input
    is_valid, errors, normalized = validate_record_data(payload)
    if not is_valid:
        log_activity(
            'VALIDATION_FAILED', 
            f"Failed validation for payload: {payload}. Errors: {errors}",
            auto_commit=True
        )
        return jsonify({
            'status': 'error',
            'message': 'Input validation failed. Please correct input fields.',
            'errors': errors
        }), 400

    name = normalized['name']
    email = normalized['email']
    dept = normalized['department']

    # Step 2: Multi-signal Redundancy Classification
    classification_res = classify_record(name, email, dept)
    status_code = classification_res['classification']

    # Step 3: Handle REDUNDANT Rejection
    if status_code == 'REDUNDANT':
        log_activity(
            'REDUNDANT_REJECTED',
            f"Blocked exact duplicate insertion for '{name}' ({email}, Dept: {dept}). Matched record ID #{classification_res['matched_record_id']}.",
            auto_commit=True
        )
        return jsonify({
            'status': 'redundant',
            'message': 'Duplicate Record Detected. Insertion rejected.',
            'classification': classification_res
        }), 409

    # Step 4: Handle POSSIBLE_DUPLICATE Flagging (without force)
    if status_code == 'POSSIBLE_DUPLICATE' and not force_save:
        log_activity(
            'POSSIBLE_DUPLICATE_FLAGGED',
            f"Flagged possible duplicate for '{name}' ({email}, Dept: {dept}) with confidence {classification_res['confidence']}. Matched record ID #{classification_res['matched_record_id']}.",
            auto_commit=True
        )
        return jsonify({
            'status': 'possible_duplicate',
            'message': 'Possible duplicate record detected. Manual user confirmation required.',
            'classification': classification_res,
            'requires_override': True
        }), 200

    # Step 5: Atomic Transactional Mutation (Record + ActivityLog in same transaction)
    try:
        new_record = Record(name=name, email=email, department=dept)
        db.session.add(new_record)
        # Flush to assign autoincrement ID to new_record before adding ActivityLog
        db.session.flush()
        
        event_type = 'POSSIBLE_DUPLICATE_OVERRIDDEN' if (status_code == 'POSSIBLE_DUPLICATE' and force_save) else 'INSERT'
        log_activity(
            event_type,
            f"Inserted record ID #{new_record.id} for '{name}' ({email}, Dept: {dept}). Classification: {status_code}.",
            record_id=new_record.id,
            auto_commit=False
        )
        
        # Single atomic commit for both Record and ActivityLog
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Record saved successfully.',
            'data': new_record.to_dict(),
            'classification': classification_res
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Database transaction error while saving record: {str(e)}")
        if 'UNIQUE constraint failed' in str(e) or 'duplicate key' in str(e).lower():
            return jsonify({
                'status': 'redundant',
                'message': 'Duplicate Record Detected (Composite unique constraint failed).',
                'classification': {
                    'classification': 'REDUNDANT',
                    'status_message': 'Duplicate Record Detected',
                    'can_insert': False
                }
            }), 409
        return jsonify({'status': 'error', 'message': 'Failed to save record to database.'}), 500


@record_bp.route('/api/records/<int:record_id>', methods=['PUT'])
def update_record(record_id: int):
    """
    PUT /api/records/<id> - Update existing record atomically.
    Executes Record update and ActivityLog creation within the SAME transaction.
    """
    record = db.session.get(Record, record_id)
    if not record:
        return jsonify({'status': 'error', 'message': f'Record ID #{record_id} not found.'}), 404
        
    payload = request.get_json() or {}
    force_save = bool(payload.get('force', False))
    
    # 1. Validate Input
    is_valid, errors, normalized = validate_record_data(payload)
    if not is_valid:
        log_activity(
            'VALIDATION_FAILED', 
            f"Failed validation during update on ID #{record_id}. Errors: {errors}",
            auto_commit=True
        )
        return jsonify({
            'status': 'error',
            'message': 'Input validation failed.',
            'errors': errors
        }), 400

    name = normalized['name']
    email = normalized['email']
    dept = normalized['department']

    # 2. Classify Record (excluding current record ID)
    classification_res = classify_record(name, email, dept, current_id=record_id)
    status_code = classification_res['classification']

    # 3. Handle REDUNDANT
    if status_code == 'REDUNDANT':
        log_activity(
            'REDUNDANT_REJECTED',
            f"Blocked redundant update for ID #{record_id} ('{name}', {email}). Matches ID #{classification_res['matched_record_id']}.",
            auto_commit=True
        )
        return jsonify({
            'status': 'redundant',
            'message': 'Duplicate Record Detected. Update rejected.',
            'classification': classification_res
        }), 409

    # 4. Handle POSSIBLE_DUPLICATE
    if status_code == 'POSSIBLE_DUPLICATE' and not force_save:
        log_activity(
            'POSSIBLE_DUPLICATE_FLAGGED',
            f"Flagged possible duplicate on update for ID #{record_id} ('{name}', {email}).",
            auto_commit=True
        )
        return jsonify({
            'status': 'possible_duplicate',
            'message': 'Possible duplicate record detected during update. Manual user confirmation required.',
            'classification': classification_res,
            'requires_override': True
        }), 200

    # 5. Atomic Transactional Update (Record modification + ActivityLog in same transaction)
    try:
        old_desc = f"'{record.name}' ({record.email}, Dept: {record.department})"
        record.name = name
        record.email = email
        record.department = dept
        
        log_activity(
            'UPDATE',
            f"Updated record ID #{record_id} from {old_desc} to '{name}' ({email}, Dept: {dept}).",
            record_id=record_id,
            auto_commit=False
        )
        
        # Single atomic commit
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Record updated successfully.',
            'data': record.to_dict(),
            'classification': classification_res
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Database error while updating record #{record_id}: {str(e)}")
        return jsonify({'status': 'error', 'message': 'Failed to update record.'}), 500


@record_bp.route('/api/records/<int:record_id>', methods=['DELETE'])
def delete_record(record_id: int):
    """
    DELETE /api/records/<id> - Delete record by ID atomically.
    Executes Record deletion and ActivityLog creation within the SAME transaction.
    """
    record = db.session.get(Record, record_id)
    if not record:
        return jsonify({'status': 'error', 'message': f'Record ID #{record_id} not found.'}), 404
        
    try:
        record_desc = f"'{record.name}' ({record.email}, Dept: {record.department})"
        db.session.delete(record)
        
        log_activity(
            'DELETE', 
            f"Deleted record ID #{record_id}: {record_desc}.", 
            record_id=record_id,
            auto_commit=False
        )
        
        # Single atomic commit
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': f'Record ID #{record_id} deleted successfully.'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Database error while deleting record #{record_id}: {str(e)}")
        return jsonify({'status': 'error', 'message': 'Failed to delete record.'}), 500


@record_bp.route('/api/stats', methods=['GET'])
def get_dashboard_stats():
    """
    GET /api/stats - Dynamic Dashboard Statistics.
    """
    try:
        total_records = Record.query.count()
        unique_records = total_records
        
        prevented_count = ActivityLog.query.filter_by(event_type='REDUNDANT_REJECTED').count()
        possible_dup_count = ActivityLog.query.filter_by(event_type='POSSIBLE_DUPLICATE_FLAGGED').count()
        
        return jsonify({
            'status': 'success',
            'data': {
                'total_records': total_records,
                'unique_records': unique_records,
                'prevented_duplicates': prevented_count,
                'possible_duplicates_detected': possible_dup_count,
                'database_status': 'Online (SQLite / SQLAlchemy ORM)'
            }
        }), 200
    except Exception as e:
        current_app.logger.error(f"Error fetching dashboard stats: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Failed to fetch dashboard metrics.'
        }), 500


@record_bp.route('/api/logs', methods=['GET'])
def get_activity_logs():
    """
    GET /api/logs - Activity Audit Logs (with pagination).
    """
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 15))
    except ValueError:
        page = 1
        per_page = 15
        
    page = max(1, page)
    per_page = min(max(1, per_page), 100)
    
    query = ActivityLog.query.order_by(ActivityLog.timestamp.desc(), ActivityLog.id.desc())
    total_count = query.count()
    total_pages = ceil(total_count / per_page) if total_count > 0 else 1
    offset = (page - 1) * per_page
    
    logs = query.offset(offset).limit(per_page).all()
    
    return jsonify({
        'status': 'success',
        'data': [l.to_dict() for l in logs],
        'pagination': {
            'total_logs': total_count,
            'page': page,
            'per_page': per_page,
            'total_pages': total_pages
        }
    }), 200


@record_bp.route('/api/health', methods=['GET'])
def health_check():
    """
    GET /api/health - Production Health Check Endpoint.
    
    Verifies actual database connectivity by executing a lightweight query (`SELECT 1`).
    Returns 200 OK if connected, or 503 Service Unavailable if database is unreachable.
    """
    try:
        db.session.execute(sa.text('SELECT 1'))
        return jsonify({
            'status': 'healthy',
            'database': 'connected'
        }), 200
    except Exception as e:
        current_app.logger.error(f"Health check failed: {str(e)}")
        return jsonify({
            'status': 'unhealthy',
            'database': 'disconnected',
            'error': str(e)
        }), 503

