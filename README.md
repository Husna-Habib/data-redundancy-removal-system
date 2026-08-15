# Data Redundancy Removal System

A production-grade, cloud-ready web application built with **Python 3.12+ (Flask, SQLAlchemy)** and **Vanilla HTML5/CSS3/JS**. This system detects data redundancy, validates incoming records, classifies records as **`UNIQUE`**, **`REDUNDANT`**, or **`POSSIBLE_DUPLICATE`** (False Positive Candidate), prevents duplicate entries, and stores only verified unique data in the database.

Developed for a **Cloud Computing Internship Project**, this codebase demonstrates cloud software architecture best practices: Application Factory pattern, RESTful API design, ORM database abstraction, input normalization, fuzzy similarity matching, persistent transactional audit logging, Flask-Migrate/Alembic schema migrations, production health monitoring, and a comprehensive automated testing suite.

---

## Architecture Overview

```
Client (Browser Dashboard / API Consumer)
  │
  ▼
Flask REST API Blueprint (/api/*)
  │
  ▼
Service Layer (Input Normalization, Validation Engine, Multi-Signal Redundancy Engine)
  │
  ▼
SQLAlchemy ORM (Data Access Layer & Atomic Transaction Boundaries)
  │
  ▼
Database Abstraction Layer
  ├── SQLite (Lightweight Local Development / In-Memory Testing)
  └── PostgreSQL (Production / Cloud Enterprise Deployment)
        ▲
        │
  Flask-Migrate / Alembic (Version-Controlled Schema Evolution)
```

---

## Table of Contents
1. [Project Overview](#project-overview)
2. [Objectives](#objectives)
3. [Problem Statement](#problem-statement)
4. [Technology Stack](#technology-stack)
5. [Folder Structure](#folder-structure)
6. [Database Layer & Migration Architecture](#database-layer--migration-architecture)
7. [Multi-Signal Explainable Redundancy Detection Engine](#multi-signal-explainable-redundancy-detection-engine)
8. [Atomic Transactional Audit Logging](#atomic-transactional-audit-logging)
9. [Production Health Monitoring (`GET /api/health`)](#production-health-monitoring-get-apihealth)
10. [Installation & Setup Guide](#installation--setup-guide)
11. [How to Run](#how-to-run)
12. [Database Migration Workflow](#database-migration-workflow)
13. [REST API Documentation](#rest-api-documentation)
14. [Automated Testing Guide](#automated-testing-guide)
15. [Environment Configuration & Separation](#environment-configuration--separation)
16. [License](#license)

---

## Project Overview

In cloud enterprise data pipelines, redundant data degrades system performance, increases storage costs, and corrupts analytics accuracy. The **Data Redundancy Removal System** acts as a data validation and redundancy gatekeeper. Before any entity record enters the system database, it passes through input normalization, rule-based field validation, and multi-signal similarity scoring algorithms.

---

## Objectives

- **Input Validation**: Rejects malformed names, invalid RFC 5322 email syntax, and empty required fields prior to database operations.
- **Redundancy Detection**: Rejects exact duplicates automatically to enforce database integrity.
- **False Positive Handling**: Identifies near-duplicates (matching emails with name variations, matching names with email variations, or high string similarity scores) and flags them as `POSSIBLE_DUPLICATE` for manual user confirmation ("Save Anyway" or "Cancel").
- **Dynamic Metrics & Audit Logging**: Records every insertion, update, deletion, rejection, and confirmation into a persistent `ActivityLog` audit table and `logs/application.log` file.
- **Production Database Abstraction**: Supports both SQLite (local development) and PostgreSQL (cloud production) seamlessly via SQLAlchemy ORM and Flask-Migrate.

---

## Problem Statement

Traditional single-field `UNIQUE` constraints (e.g. `email UNIQUE`) fail to catch complex enterprise data anomalies such as:
1. Slight spelling variations across user entries (e.g., `Sara Ahmed` vs `Sara A.` under `sara@gmail.com`).
2. Typos in email addresses for identical people (e.g., `ali@gmail.com` vs `ali123@gmail.com` for `Ali` in `IT`).
3. Accidental duplicate form submissions.

This system resolves these challenges by combining a composite `UniqueConstraint('name', 'email', 'department')` with a multi-signal explainable similarity classification engine.

---

## Technology Stack

### Backend
- **Python 3.12+**
- **Flask**: Web framework & Application Factory pattern.
- **Flask-SQLAlchemy**: ORM database abstraction layer.
- **Flask-Migrate / Alembic**: Database schema version control and migrations.
- **psycopg / psycopg2-binary**: PostgreSQL database drivers.
- **Flask-CORS**: Cross-Origin Resource Sharing.
- **email-validator**: RFC 5322 email syntax validation.
- **python-dotenv**: Environment configuration manager.
- **gunicorn**: WSGI HTTP server.

### Database
- **SQLite**: Local development and in-memory testing (`sqlite:///:memory:`).
- **PostgreSQL**: Production cloud database (`postgresql+psycopg://user:password@host:5432/db`).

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
├── extensions.py              # Unbound Flask Extensions (SQLAlchemy, CORS, Migrate)
├── requirements.txt           # Python Package Dependencies
├── .env.example               # Environment Configuration Template
├── .env                       # Active Environment File
├── README.md                  # Comprehensive Technical Documentation
├── database.db                # Auto-generated SQLite Database File (Local Dev)
│
├── instance/
│     └── database.db          # Flask Instance SQLite DB
│
├── logs/
│     └── application.log      # Application Event & Error Log Output
│
├── migrations/                # Flask-Migrate / Alembic Migration Repository
│     ├── alembic.ini
│     ├── env.py
│     └── versions/
│            └── 06d2c42d560d_initial_schema_with_record_and_.py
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
│     └── redundancy_checker.py# Multi-Signal Redundancy Classification Engine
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
      ├── test_config.py       # Configuration & Migration Tests
      ├── test_database.py     # ORM & Composite Constraint Tests
      ├── test_health.py       # Health Check Endpoint Tests
      ├── test_redundancy.py   # Multi-Signal Classification Tests
      ├── test_routes.py       # REST API Integration Tests
      ├── test_transactions.py # Atomic Transactional Logging Tests
      └── test_validation.py   # Validation Engine Unit Tests
```

---

## Database Layer & Migration Architecture

### 1. SQLite vs. PostgreSQL Strategy
- **SQLite for Development & Testing**: Zero setup required, lightweight file-based execution for local iteration, and lightning-fast in-memory test isolation (`sqlite:///:memory:`) for pytest.
- **PostgreSQL for Cloud Production**: Enterprise-grade concurrency, row-level locking, robust connection pooling, multi-user scalability, and cloud platform integration (e.g. AWS RDS, Azure Database for PostgreSQL, Heroku Postgres).

### 2. Role of SQLAlchemy ORM
SQLAlchemy provides a complete database abstraction layer. Application code, business logic, models, and routes do not contain raw engine-specific SQL strings. Switching from SQLite to PostgreSQL requires only updating `SQLALCHEMY_DATABASE_URI` in `.env`.

### 3. Role of Flask-Migrate & Alembic
Production application startup does **not** rely on `db.create_all()` for schema evolution. `Flask-Migrate` (built on Alembic) tracks schema modifications version-by-version inside the `migrations/` directory.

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

---

## Atomic Transactional Audit Logging

Every state-modifying business operation (`INSERT`, `UPDATE`, `DELETE`, `OVERRIDE`) and its corresponding `ActivityLog` audit record are persisted within the **same single SQLAlchemy database transaction**.

### Transaction Boundaries
- **Record Insertion (`INSERT`)**: Stages `Record` creation and `ActivityLog` (`INSERT` or `POSSIBLE_DUPLICATE_OVERRIDDEN`), committing atomically via `db.session.commit()`.
- **Record Update (`UPDATE`)**: Modifies `Record` fields and stages `UPDATE` `ActivityLog`, committing atomically.
- **Record Deletion (`DELETE`)**: Deletes `Record` and stages `DELETE` `ActivityLog`, committing atomically.
- **Failure Safety**: If any database failure occurs during mutation, `db.session.rollback()` is executed, ensuring zero orphan records or orphan log entries.

---

## Production Health Monitoring (`GET /api/health`)

The application exposes a dedicated, lightweight health check endpoint at `GET /api/health`.

- **Connectivity Verification**: Executes an actual SQL query (`SELECT 1`) against the active database connection.
- **Response `200 OK` (Healthy)**:
  ```json
  {
    "status": "healthy",
    "database": "connected"
  }
  ```
- **Response `503 Service Unavailable` (Database Disconnected)**:
  ```json
  {
    "status": "unhealthy",
    "database": "disconnected",
    "error": "Database Connection Timeout"
  }
  ```

---

## Installation & Setup Guide

### Prerequisites
- Python 3.10+ (Python 3.12 recommended)
- `pip` package manager

### Steps
1. **Navigate to project directory**:
   ```bash
   cd DataRedundancyRemovalSystem
   ```

2. **Create and activate virtual environment**:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize Environment File**:
   ```bash
   cp .env.example .env
   ```

---

## How to Run

### 1. Run Development Server
```bash
python app.py
```
The application will launch on `http://127.0.0.1:5000/`.

### 2. Run Production Server (Gunicorn)
```bash
gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"
```

---

## Database Migration Workflow

When deploying or modifying database models, use Flask-Migrate commands:

```bash
# 1. Initialize migration environment (already done)
flask db init

# 2. Generate migration script from ORM models
flask db migrate -m "Add new column or table"

# 3. Apply migration to the active database (SQLite or PostgreSQL)
flask db upgrade

# 4. Rollback migration if needed
flask db downgrade
```

---

## REST API Documentation

All API endpoints reside under the `/api` prefix:

### 1. `GET /api/health`
- **Description**: Verifies database connectivity. Returns `200 OK` (Healthy) or `503 Service Unavailable`.

### 2. `GET /api/records`
- **Description**: Returns paginated list of verified unique records (supports `q`, `name`, `email`, `department`, `page`, `per_page`).

### 3. `POST /api/records`
- **Description**: Validates, classifies, and conditionally inserts a new record atomically.

### 4. `PUT /api/records/<id>`
- **Description**: Validates and updates an existing record atomically.

### 5. `DELETE /api/records/<id>`
- **Description**: Deletes a record by ID atomically.

### 6. `GET /api/stats`
- **Description**: Returns dynamic dashboard metrics computed from database tables.

### 7. `GET /api/logs`
- **Description**: Returns paginated audit trail logs.

---

## Automated Testing Guide

Run the complete pytest suite:
```bash
python -m pytest -v
```

The test suite contains **36 automated tests**:
- `test_config.py`: Environment configuration and migration directory checks.
- `test_health.py`: Health endpoint healthy (200) and unhealthy (503) states.
- `test_validation.py`: Name length, email syntax validation, and whitespace normalization.
- `test_redundancy.py`: Multi-signal scoring, explainable reasons, exact match rejection, and same name/dept distinct email uniqueness.
- `test_transactions.py`: Atomic insertion, update, deletion, override, and rollback safety.
- `test_routes.py`: REST status codes (200, 201, 400, 409, 500) and CRUD endpoints.
- `test_database.py`: ORM persistence, UTC timestamps, and composite uniqueness.

---

## Environment Configuration & Separation

| Parameter | Development | Testing | Production |
| :--- | :--- | :--- | :--- |
| **Config Class** | `DevelopmentConfig` | `TestingConfig` | `ProductionConfig` |
| **`DEBUG`** | `True` | `False` | `False` |
| **`TESTING`** | `False` | `True` | `False` |
| **Database URI** | `sqlite:///database.db` | `sqlite:///:memory:` | `postgresql+psycopg://user:pass@host:5432/db` |
| **`SECRET_KEY`** | Default dev key | Default dev key | Required via `.env` |

---

## License

This project is open-source and available under the MIT License.
