# Data Redundancy Removal System

A production-grade, enterprise web application built with **Python 3.12+ (Flask, SQLAlchemy)** and **Vanilla HTML5/CSS3/JS**. This system detects data redundancy, validates incoming records, classifies records as **`UNIQUE`**, **`REDUNDANT`**, or **`POSSIBLE_DUPLICATE`** (False Positive Candidate), prevents duplicate entries, and stores only verified unique data in the database.

Developed for a **Cloud Computing Internship Project**, this codebase demonstrates cloud software architecture best practices: Application Factory pattern, RESTful API design, ORM database abstraction, input normalization, fuzzy similarity matching, persistent audit logging, and comprehensive automated testing.

---

## Table of Contents
1. [Project Overview](#project-overview)
2. [Objectives](#objectives)
3. [Problem Statement](#problem-statement)
4. [Technology Stack](#technology-stack)
5. [Folder Structure](#folder-structure)
6. [Data Redundancy Classification Engine](#data-redundancy-classification-engine)
7. [Installation & Setup Guide](#installation--setup-guide)
8. [How to Run](#how-to-run)
9. [REST API Documentation](#rest-api-documentation)
10. [Automated Testing Guide](#automated-testing-guide)
11. [Database Engine Migration (SQLite to MySQL/PostgreSQL)](#database-engine-migration-sqlite-to-mysqlpostgresql)
12. [Future Improvements & Roadmap](#future-improvements--roadmap)
13. [License](#license)

---

## Project Overview

In cloud enterprise data pipelines, redundant data degrades system performance, increases storage costs, and corrupts analytics accuracy. The **Data Redundancy Removal System** acts as a data validation and redundancy gatekeeper. Before any entity record enters the system database, it passes through input normalization, rule-based field validation, and similarity detection algorithms.

---

## Objectives

- **Input Validation**: Rejects malformed names, invalid RFC 5322 email syntax, and empty required fields prior to database operations.
- **Redundancy Detection**: Rejects exact duplicates automatically to enforce database integrity.
- **False Positive Handling**: Identifies near-duplicates (matching emails with name variations, matching names with email variations, or high string similarity scores) and flags them as `POSSIBLE_DUPLICATE` for manual user confirmation ("Save Anyway" or "Cancel").
- **Dynamic Metrics & Audit Logging**: Records every insertion, update, deletion, rejection, and confirmation into a persistent `ActivityLog` audit table and `logs/application.log` file.

---

## Problem Statement

Traditional single-field `UNIQUE` constraints (e.g. `email UNIQUE`) fail to catch complex enterprise data anomalies such as:
1. Slight spelling variations across user entries (e.g., `Sara Ahmed` vs `Sara A.` under `sara@gmail.com`).
2. Typos in email addresses for identical people (e.g., `ali@gmail.com` vs `ali123@gmail.com` for `Ali` in `IT`).
3. Accidental duplicate form submissions.

This system resolves these challenges by combining database constraints with a sequence matching classification engine (`difflib.SequenceMatcher`).

---

## Technology Stack

### Backend
- **Python 3.12+**
- **Flask**: Web framework & Application Factory pattern.
- **Flask-SQLAlchemy**: ORM database abstraction layer.
- **Flask-CORS**: Cross-Origin Resource Sharing.
- **email-validator**: RFC 5322 email syntax validation.
- **python-dotenv**: Environment configuration manager.
- **gunicorn**: WSGI HTTP server.

### Database
- **SQLite**: Local development database.
- **SQLAlchemy ORM Abstraction**: Enables migration to MySQL or PostgreSQL without code modifications.

### Frontend
- **HTML5**: Semantic dashboard markup with ARIA accessibility.
- **CSS3**: Custom design system using CSS custom properties, HSL dark glassmorphism, responsive flex/grid layouts, status chips, and toast alerts.
- **Vanilla JavaScript (ES6+)**: Modular API client using `fetch`, debounced input validation, dynamic pagination, and modal dialogs.

---

## Folder Structure

```
DataRedundancyRemovalSystem/
│
├── app.py                     # Application Factory (create_app) & Server Entry Point
├── config.py                  # Centralized Configuration (Development, Testing, Production)
├── extensions.py              # Unbound Flask Extensions (SQLAlchemy, CORS)
├── requirements.txt           # Python Package Dependencies
├── .env.example               # Environment Configuration Template
├── .env                       # Active Environment File
├── README.md                  # Comprehensive Documentation
├── database.db                # Auto-generated SQLite Database File
│
├── logs/
│     └── application.log      # Application Event & Error Log Output
│
├── models/
│     ├── __init__.py          # Package Export Initializer
│     └── record.py            # Record & ActivityLog ORM Models
│
├── routes/
│     ├── __init__.py          # Blueprint Package Initializer
│     └── record_routes.py     # REST API & Page Blueprint Controller
│
├── services/
│     ├── __init__.py          # Services Package Initializer
│     ├── validator.py         # Input Normalization & Validation Engine
│     └── redundancy_checker.py# Data Redundancy Classification Engine
│
├── templates/
│     └── index.html           # Single-Page Dashboard View
│
├── static/
│     ├── css/
│     │      style.css         # Custom Styling & Glassmorphic CSS System
│     └── js/
│            app.js            # Frontend JavaScript Application Controller
│
└── tests/
      ├── __init__.py          # Pytest Package Initializer
      ├── conftest.py          # Test Fixtures & In-Memory SQLite Setup
      ├── test_validation.py   # Validation Engine Unit Tests
      ├── test_redundancy.py   # Redundancy Engine Unit Tests
      ├── test_routes.py       # REST API Integration Tests
      └── test_database.py     # ORM & Audit Logging Tests
```

---

## Database Schema & Composite Constraints

The `Record` model uses SQLAlchemy ORM to define table structures and database-level constraints:

```python
class Record(db.Model):
    __tablename__ = 'records'
    __table_args__ = (
        db.UniqueConstraint('name', 'email', 'department', name='uix_record_name_email_dept'),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, index=True)
    department = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
```

### Why Composite Uniqueness?
Instead of an individual `email UNIQUE` constraint, the system enforces a composite database-level `UniqueConstraint('name', 'email', 'department')`. This guarantees:
1. **Protection against Exact Redundancies**: Database level prevents saving exact duplicate records `(Name, Email, Department)`.
2. **False Positive Manual Confirmations**: Records sharing an email address but differing in Name or Department (e.g. `Sara Ahmed` vs `Sara A.` under `sara@gmail.com`) can be confirmed and saved via "Save Anyway" without database constraint errors.

```
Input Submission
       │
       ▼
Input Normalization (Trim whitespace, lowercase email, title-case name/dept)
       │
       ▼
Input Validation (Name length >= 3, RFC Email syntax, non-empty Dept)
       │
       ├── Invalid ──► [400 Bad Request] Return validation errors
       │
       ▼ Valid
Redundancy Classification Engine
       │
       ├── Exact Match (Name + Email + Dept) ──► [REDUNDANT] ──► Reject Insertion (409 Conflict)
       │
       ├── Email Match / Name+Dept Match / Similarity >= 0.80 ──► [POSSIBLE_DUPLICATE] ──► Require Manual Confirmation
       │                                                                  │
       │                                                                  ├── Override ──► Insert DB (201 Created)
       │                                                                  └── Cancel   ──► Abort
       │
       └── No Match ──► [UNIQUE] ──► Insert DB Automatically (201 Created)
```

---

## Multi-Signal Explainable Redundancy Detection Engine

The system uses a deterministic, explainable multi-signal similarity scoring algorithm (`services/redundancy_checker.py`). Rather than flagging records based on isolated rules, it calculates individual field similarity signals for **email**, **name**, and **department**, combining them into a weighted confidence score.

### 1. Configurable Signal Weights & Thresholds
Weights and thresholds are configured via environment variables (`.env`) / `config.py`:
- `WEIGHT_EMAIL` (default: `0.50`): Email similarity weight.
- `WEIGHT_NAME` (default: `0.35`): Full name similarity weight.
- `WEIGHT_DEPARTMENT` (default: `0.15`): Department similarity weight.
- `POSSIBLE_DUPLICATE_THRESHOLD` (default: `0.75`): Composite confidence score required to flag a candidate as `POSSIBLE_DUPLICATE`.

### 2. Multi-Signal Classification Rules
$$\text{Confidence} = (\text{Sim}_{\text{Email}} \times W_{\text{Email}}) + (\text{Sim}_{\text{Name}} \times W_{\text{Name}}) + (\text{Sim}_{\text{Dept}} \times W_{\text{Dept}})$$

1. **`REDUNDANT`**: Exact match on normalized `(Name + Email + Department)`. Confidence = `1.0`. Automatically rejected (`409 Conflict`).
2. **`POSSIBLE_DUPLICATE`**: Composite $\text{Confidence} \ge \text{Threshold}$ (default `0.75`). Requires human confirmation ("Save Anyway" or "Cancel").
3. **`UNIQUE`**: Composite $\text{Confidence} < \text{Threshold}$. Automatically saved to the database.

> [!NOTE]
> Two distinct individuals sharing a name and department (e.g. `John Smith` in `Sales` with `john.smith1@company.com` vs `jsmith99@yahoo.com`) are correctly classified as **`UNIQUE`** because the low email similarity signal keeps the composite confidence below threshold.

### 3. Explainable Response JSON Structure
```json
{
    "classification": "POSSIBLE_DUPLICATE",
    "confidence": 0.87,
    "matched_record_id": 12,
    "matched_record": {
        "id": 12,
        "name": "Sara Ahmed",
        "email": "sara@gmail.com",
        "department": "HR"
    },
    "similarity": {
        "name": 0.82,
        "email": 1.0,
        "department": 1.0
    },
    "reasons": [
        "Email matches exactly",
        "Full name is highly similar",
        "Department matches exactly"
    ],
    "requires_override": true,
    "can_insert": false
}
```

---

## Atomic Transactional Audit Logging

Every state-modifying business operation (`INSERT`, `UPDATE`, `DELETE`, `OVERRIDE`) and its corresponding `ActivityLog` audit record are persisted within the **same single SQLAlchemy database transaction**.

### Transaction Boundaries
- **Record Insertion (`INSERT`)**: Stages `Record` creation and `ActivityLog` (`INSERT` or `POSSIBLE_DUPLICATE_OVERRIDDEN`), committing atomically via `db.session.commit()`.
- **Record Update (`UPDATE`)**: Modifies `Record` fields and stages `UPDATE` `ActivityLog`, committing atomically.
- **Record Deletion (`DELETE`)**: Deletes `Record` and stages `DELETE` `ActivityLog`, committing atomically.
- **Failure Safety**: If any database failure occurs during mutation, `db.session.rollback()` is executed, ensuring zero orphan records or orphan log entries.

---

## Installation & Setup Guide

### Prerequisites
- Python 3.10+ (Python 3.12 recommended)
- `pip` package manager

### Steps
1. **Clone or navigate to the repository directory**:
   ```bash
   cd DataRedundancyRemovalSystem
   ```

2. **Create and activate a Python virtual environment (optional but recommended)**:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize Environment Variables**:
   Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```

---

## How to Run

### 1. Run Development Server
```bash
python app.py
```
The server will start on `http://127.0.0.1:5000/`.

### 2. Run Production Server (Gunicorn)
```bash
gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"
```

---

## REST API Documentation

All API endpoints reside under the `/api` prefix:

### 1. `GET /api/records`
- **Description**: Returns paginated list of verified unique records.
- **Query Parameters**:
  - `q`: Search string matching across name, email, or department.
  - `page`: Page number (default `1`).
  - `per_page`: Records per page (default `10`).
- **Response `200 OK`**:
  ```json
  {
    "status": "success",
    "data": [
      {
        "id": 1,
        "name": "Sara Ahmed",
        "email": "sara@gmail.com",
        "department": "HR",
        "created_at": "2026-08-05T13:30:00+00:00"
      }
    ],
    "pagination": {
      "total_records": 1,
      "page": 1,
      "per_page": 10,
      "total_pages": 1,
      "has_next": false,
      "has_prev": false
    }
  }
  ```

### 2. `POST /api/records`
- **Description**: Validates, classifies, and inserts a new record.
- **Payload**:
  ```json
  {
    "name": "Ali Khan",
    "email": "ali@gmail.com",
    "department": "IT",
    "force": false
  }
  ```
- **Response `201 Created`** (Unique or Forced Override):
  ```json
  {
    "status": "success",
    "message": "Record saved successfully.",
    "data": { "id": 2, "name": "Ali Khan", "email": "ali@gmail.com", "department": "IT" }
  }
  ```
- **Response `409 Conflict`** (Redundant Exact Match):
  ```json
  {
    "status": "redundant",
    "message": "Duplicate Record Detected. Insertion rejected."
  }
  ```
- **Response `200 OK`** (Possible Duplicate Warning):
  ```json
  {
    "status": "possible_duplicate",
    "message": "Possible duplicate record detected. Manual user confirmation required.",
    "requires_override": true
  }
  ```

### 3. `PUT /api/records/<id>`
- **Description**: Validates and updates an existing record while excluding the current record ID from self-redundancy checks.

### 4. `DELETE /api/records/<id>`
- **Description**: Deletes a record by ID and records a `DELETE` activity log.

### 5. `GET /api/stats`
- **Description**: Returns dynamic dashboard metrics computed from database tables.

### 6. `GET /api/logs`
- **Description**: Returns paginated audit trail logs.

---

## Automated Testing Guide

Run the full pytest suite:
```bash
python -m pytest -v
```

The test suite includes:
- `test_validation.py`: Verifies name length, email syntax validation, and whitespace normalization.
- `test_redundancy.py`: Verifies exact duplicate rejection (`REDUNDANT`), near-duplicate detection (`POSSIBLE_DUPLICATE`), and unique insertion (`UNIQUE`).
- `test_routes.py`: Verifies REST status codes (200, 201, 400, 404, 409, 500) and API responses.
- `test_database.py`: Tests ORM persistence, UTC timestamps, and `ActivityLog` creation.

---

## Database Engine Migration (SQLite to MySQL/PostgreSQL)

Because the application uses **SQLAlchemy ORM**, migrating from SQLite to enterprise databases requires zero code changes:

### Migrating to PostgreSQL
1. Install driver: `pip install psycopg2-binary`
2. Update `SQLALCHEMY_DATABASE_URI` in `.env`:
   ```env
   SQLALCHEMY_DATABASE_URI=postgresql://username:password@localhost:5432/redundancy_db
   ```
3. Restart the server. Tables will be created automatically.

### Migrating to MySQL
1. Install driver: `pip install pymysql`
2. Update `SQLALCHEMY_DATABASE_URI` in `.env`:
   ```env
   SQLALCHEMY_DATABASE_URI=mysql+pymysql://username:password@localhost:3306/redundancy_db
   ```

---

## Future Improvements & Roadmap

- **Database Migrations**: Integrate `Flask-Migrate` (Alembic) for schema version control.
- **Containerization**: Add `Dockerfile` and `docker-compose.yml` for cloud container deployment (AWS ECS, Kubernetes, Azure App Service).
- **OpenAPI Documentation**: Generate Swagger UI using `flasgger` or `apispec`.
- **Automated Backups**: Scheduled background DB snapshots.

---

## License

This project is open-source and available under the MIT License.
