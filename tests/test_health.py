"""
Automated Integration Tests for Production Health Check Endpoint.

Verifies GET /api/health behavior during normal database connectivity and simulated database outages.
"""

from unittest.mock import patch
from extensions import db


def test_health_check_healthy(client):
    """
    Verifies that GET /api/health returns HTTP 200 OK and healthy status when database is connected.
    """
    response = client.get('/api/health')
    assert response.status_code == 200
    
    data = response.get_json()
    assert data['status'] == 'healthy'
    assert data['database'] == 'connected'


def test_health_check_unhealthy(client):
    """
    Verifies that GET /api/health returns HTTP 503 Service Unavailable when database connection fails.
    """
    with patch.object(db.session, 'execute', side_effect=Exception("Database Connection Timeout")):
        response = client.get('/api/health')
        assert response.status_code == 503
        
        data = response.get_json()
        assert data['status'] == 'unhealthy'
        assert data['database'] == 'disconnected'
        assert 'Database Connection Timeout' in data['error']
