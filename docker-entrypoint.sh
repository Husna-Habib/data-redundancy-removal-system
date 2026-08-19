#!/bin/sh
set -e

echo "=== Data Redundancy Removal System Container Startup ==="
echo "Applying database migrations (flask db upgrade)..."

# Apply version-controlled Alembic migrations to the target database instance
python -m flask db upgrade

echo "Database migrations applied successfully."
echo "Launching Gunicorn WSGI server on 0.0.0.0:5000..."

# Exec replaces current process with Gunicorn
exec gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"
