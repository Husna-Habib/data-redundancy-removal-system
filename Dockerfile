# Production-ready Dockerfile for Data Redundancy Removal System
FROM python:3.12-slim

# Prevent Python from writing bytecode files and enable unbuffered logging
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_ENV=production \
    PORT=5000

# Set container working directory
WORKDIR /app

# Install minimal system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements manifest first to leverage Docker layer caching
COPY requirements.txt .

# Install Python runtime dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files and directories
COPY app.py config.py extensions.py ./
COPY models/ ./models/
COPY routes/ ./routes/
COPY services/ ./services/
COPY templates/ ./templates/
COPY static/ ./static/
COPY migrations/ ./migrations/
COPY docker-entrypoint.sh ./

# Make entrypoint script executable
RUN chmod +x docker-entrypoint.sh

# Create non-root user for security best practices
RUN useradd -m -u 1000 appuser && \
    mkdir -p logs instance && \
    chown -R appuser:appuser /app

USER appuser

# Expose application port
EXPOSE 5000

# Container entrypoint script
ENTRYPOINT ["/app/docker-entrypoint.sh"]
