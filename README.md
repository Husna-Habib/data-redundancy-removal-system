# Data Redundancy Removal System

A production-grade, cloud-ready web application built with **Python 3.12+ (Flask, SQLAlchemy)** and **Vanilla HTML5/CSS3/JS**. This system detects data redundancy, validates incoming records, classifies records as **`UNIQUE`**, **`REDUNDANT`**, or **`POSSIBLE_DUPLICATE`** (False Positive Candidate), prevents duplicate entries, and stores only verified unique data in the database.

Developed for a **Cloud Computing Internship Project**, this codebase demonstrates cloud software architecture best practices: Application Factory pattern, RESTful API design, ORM database abstraction, input normalization, fuzzy similarity matching, persistent transactional audit logging, Flask-Migrate/Alembic schema migrations, production health monitoring, Docker containerization, and a comprehensive automated testing suite.

---

## Containerized Cloud Architecture

```
Browser / Client Consumer
   │
   ▼
Flask / Gunicorn Container (web) [Port 5000]
   │
   ▼
SQLAlchemy ORM (Data Layer & Atomic Transactions)
   │
   ▼
PostgreSQL Database Container (db) [Port 5432]
   │
   ▼
Persistent Docker Volume (postgres_data)

--------------------------------------------------
Schema Migration Strategy:
Flask-Migrate / Alembic (flask db upgrade on entrypoint)
   │
   ▼
PostgreSQL Schema (records & activity_logs)

Health Monitoring Strategy:
GET /api/health
   │
   ▼
PostgreSQL Connectivity (SELECT 1 query -> 200 OK / 503 Unavailable)
```

---

## Table of Contents
1. [Project Overview](#project-overview)
2. [Objectives](#objectives)
3. [Problem Statement](#problem-statement)
4. [Technology Stack](#technology-stack)
5. [Folder Structure](#folder-structure)
6. [Containerized Deployment with Docker Compose](#containerized-deployment-with-docker-compose)
7. [Database Layer & Migration Architecture](#database-layer--migration-architecture)
8. [Multi-Signal Explainable Redundancy Detection Engine](#multi-signal-explainable-redundancy-detection-engine)
9. [Atomic Transactional Audit Logging](#atomic-transactional-audit-logging)
10. [Production Health Monitoring (`GET /api/health`)](#production-health-monitoring-get-apihealth)
11. [Installation & Setup Guide](#installation--setup-guide)
12. [How to Run (Local vs. Docker)](#how-to-run-local-vs-docker)
13. [Database Migration Workflow](#database-migration-workflow)
14. [REST API Documentation](#rest-api-documentation)
15. [Automated Testing Guide](#automated-testing-guide)
16. [Environment Configuration & Separation](#environment-configuration--separation)
17. [License](#license)

---

## Project Overview

In cloud enterprise data pipelines, redundant data degrades system performance, increases storage costs, and corrupts analytics accuracy. The **Data Redundancy Removal System** acts as a data validation and redundancy gatekeeper. Before any entity record enters the system database, it passes through input normalization, rule-based field validation, and multi-signal similarity scoring algorithms.

---

## Objectives

- **Input Validation**: Rejects malformed names, invalid RFC 5322 email syntax, and empty required fields prior to database operations.
- **Redundancy Detection**: Rejects exact duplicates automatically to enforce database integrity.
- **False Positive Handling**: Identifies near-duplicates (matching emails with name variations, matching names with email variations, or high string similarity scores) and flags them as `POSSIBLE_DUPLICATE` for manual user confirmation ("Save Anyway" or "Cancel").
- **Dynamic Metrics & Audit Logging**: Records every insertion, update, deletion, rejection, and confirmation into a persistent `ActivityLog` audit table and `logs/application.log` file.
- **Production Database Abstraction**: Supports both SQLite (local development) and PostgreSQL (cloud production) seamlessly via SQLAlchemy ORM, Flask-Migrate, and Docker Compose.

---

## Problem Statement

Traditional single-field `UNIQUE` constraints (e.g. `email UNIQUE`) fail to catch complex enterprise data anomalies such as:
1. Slight spelling variations across user entries (e.g., `Sara Ahmed` vs `Sara A.` under `sara@gmail.com`).
2. Typos in email addresses for identical people (e.g., `ali@gmail.com` vs `ali123@gmail.com` for `Ali` in `IT`).
3. Accidental duplicate form submissions.

This system resolves these challenges by combining a composite `UniqueConstraint('name', 'email', 'department')` with a multi-signal explainable similarity classification engine.

---

## Technology Stack

### Backend & Infrastructure
- **Python 3.12+**
- **Flask**: Web framework & Application Factory pattern.
- **Flask-SQLAlchemy**: ORM database abstraction layer.
- **Flask-Migrate / Alembic**: Database schema version control and migrations.
- **psycopg / psycopg2-binary**: PostgreSQL database drivers.
- **gunicorn**: WSGI HTTP production server.
- **Docker & Docker Compose**: Containerization & multi-container orchestration.

### Database
- **SQLite**: Local development and in-memory testing (`sqlite:///:memory:`).
- **PostgreSQL 16**:Docker development/production-style database container

### Frontend
- **HTML5**: Semantic dashboard markup with ARIA accessibility.
- **CSS3**: Custom design system using CSS custom properties, HSL dark glassmorphism, responsive flex/grid layouts, status chips, and toast alerts.
- **Vanilla JavaScript (ES6+)**: Modular API client using `fetch`, debounced input validation, dynamic pagination, and modal dialogs.

---

## Containerized Deployment with Docker Compose

The application includes a complete production-oriented Docker configuration:

### 1. Docker Services Overview
- **`web`**: Flask application running Gunicorn WSGI server on port `5000`. Runs entrypoint script `docker-entrypoint.sh` which executes `flask db upgrade` on startup.
- **`db`**: PostgreSQL 16 Alpine database container with `pg_isready` healthcheck running on port `5432`.

### 2. Docker Commands Quick Reference

```bash
# Build the application image
docker compose build

# Start the full stack in background (detached mode)
docker compose up -d

# Build and start in a single command
docker compose up --build

# View container status and health
docker compose ps

# View real-time application logs
docker compose logs -f

# View web container logs only
docker compose logs web

# View PostgreSQL container logs only
docker compose logs db

# Stop containers (preserves database volume)
docker compose down

# Stop containers AND delete database volume (resets DB)
docker compose down -v
```

### 3. Database Persistence & Reset
- **Data Persistence**: Executing `docker compose down` stops the containers but leaves the named volume `postgres_data` intact. When you run `docker compose up` again, all stored records, activity logs, and metric counters persist.
- **Intentional Database Reset**: To wipe the database completely and start fresh with a clean schema, run `docker compose down -v`.

### 4. Container Startup & Readiness Pipeline
```
PostgreSQL Container Starts
         ↓
PostgreSQL Healthcheck (pg_isready passes)
         ↓
Flask Web Container Starts
         ↓
docker-entrypoint.sh executes 'flask db upgrade'
         ↓
Gunicorn WSGI Server Starts on 0.0.0.0:5000
         ↓
Application Available & Healthy (GET /api/health -> 200 OK)
```

### 5. End-to-End Docker Verification Workflow

When running in an environment with Docker Desktop installed:

```bash
# 1. Build container images
docker compose build

# 2. Launch container stack in detached mode
docker compose up -d

# 3. Verify running services and health status
docker compose ps

# 4. Test production healthcheck endpoint against containerized PostgreSQL
curl http://localhost:5000/api/health
# Expected JSON Output: {"database":"connected","status":"healthy"}

# 5. Verify PostgreSQL Data Persistence Across Container Restarts
# Create a test record via POST /api/records, then restart:
docker compose down
docker compose up -d
# Query GET /api/records -> Record persists cleanly because 'postgres_data' volume is retained.
```

---

## Folder Structure

```
DataRedundancyRemovalSystem/
│
├── app.py                     # Application Factory (create_app) & Server Entry Point
├── config.py                  # Centralized Configuration (Development, Testing, Production)
├── extensions.py              # Unbound Flask Extensions (SQLAlchemy, CORS, Migrate)
├── requirements.txt           # Python Package Dependencies
├── Dockerfile                 # Production Multi-Stage Python Container Build Script
├── docker-compose.yml         # Container Orchestration (web + db services)
├── docker-entrypoint.sh       # Container Migration & Server Startup Entrypoint
├── .dockerignore              # Excludes local databases, caches, logs, & secrets
├── .env.example               # Environment Configuration Template
├── .env                       # Active Environment File
├── README.md                  # Technical & Deployment Documentation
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
      ├── test_postgres_config.py # PostgreSQL Driver & URI Tests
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

## How to Run (Local vs. Docker)

### Option A: Run Locally (SQLite)
```bash
python app.py
```
Access dashboard at `http://127.0.0.1:5000/`.

### Option B: Run via Docker Compose (PostgreSQL)
```bash
docker compose up --build
```
Access dashboard at `http://localhost:5000/`.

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

The test suite contains **39 automated tests**:
- `test_config.py`: Environment configuration and migration directory checks.
- `test_health.py`: Health endpoint healthy (200) and unhealthy (503) states.
- `test_postgres_config.py`: PostgreSQL driver imports (`psycopg` v3 and `psycopg2`) and URI parsing.
- `test_validation.py`: Name length, email syntax validation, and whitespace normalization.
- `test_redundancy.py`: Multi-signal scoring, explainability reasons, exact match rejection, and same name/dept distinct email uniqueness.
- `test_transactions.py`: Atomic insertion, update, deletion, override, and rollback safety.
- `test_routes.py`: REST status codes (200, 201, 400, 409, 500) and CRUD endpoints.
- `test_database.py`: ORM persistence, UTC timestamps, and composite uniqueness.

---

## Environment Configuration & Separation

| Parameter | Development | Testing | Docker / Production-style  |
| :--- | :--- | :--- | :--- |
| **Config Class** | `DevelopmentConfig` | `TestingConfig` | `ProductionConfig` |
| **`DEBUG`** | `True` | `False` | `False` |
| **`TESTING`** | `False` | `True` | `False` |
| **Database URI** | `sqlite:///database.db` | `sqlite:///:memory:` | `postgresql+psycopg://postgres:postgres@db:5432/redundancy_db` |
| **`SECRET_KEY`** | Default dev key | Default dev key | Enforced via `.env` |

---

## License

This project is open-source and available under the MIT License.
