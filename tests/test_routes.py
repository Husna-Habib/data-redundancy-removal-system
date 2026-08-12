"""
Integration Tests for REST API Endpoints.
"""

def test_get_home_page(client):
    response = client.get('/')
    assert response.status_code == 200
    assert b'Data Redundancy Removal System' in response.data


def test_add_unique_record(client):
    payload = {'name': 'Sara Ahmed', 'email': 'sara@gmail.com', 'department': 'HR'}
    response = client.post('/api/records', json=payload)
    
    assert response.status_code == 201
    data = response.get_json()
    assert data['status'] == 'success'
    assert data['data']['name'] == 'Sara Ahmed'


def test_add_exact_redundant_record(client):
    payload = {'name': 'Sara Ahmed', 'email': 'sara@gmail.com', 'department': 'HR'}
    # First insertion
    client.post('/api/records', json=payload)
    
    # Second duplicate insertion
    response = client.post('/api/records', json=payload)
    assert response.status_code == 409
    data = response.get_json()
    assert data['status'] == 'redundant'


def test_add_possible_duplicate_record_without_force(client):
    client.post('/api/records', json={'name': 'Ali Khan', 'email': 'ali@gmail.com', 'department': 'IT'})
    
    # Near duplicate
    response = client.post('/api/records', json={'name': 'Ali Khan', 'email': 'ali123@gmail.com', 'department': 'IT'})
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'possible_duplicate'
    assert data['requires_override'] is True


def test_add_possible_duplicate_record_with_force(client):
    client.post('/api/records', json={'name': 'Ali Khan', 'email': 'ali@gmail.com', 'department': 'IT'})
    
    # Force override save anyway
    response = client.post('/api/records', json={
        'name': 'Ali Khan', 'email': 'ali123@gmail.com', 'department': 'IT', 'force': True
    })
    assert response.status_code == 201
    data = response.get_json()
    assert data['status'] == 'success'


def test_add_possible_duplicate_same_email_different_name_with_force(client):
    """
    Verifies that a possible duplicate record sharing an email address (e.g. sara@gmail.com)
    can be saved when forced ('Save Anyway'), enabled by the composite UniqueConstraint (name, email, department).
    """
    client.post('/api/records', json={'name': 'Sara Ahmed', 'email': 'sara@gmail.com', 'department': 'HR'})
    
    response = client.post('/api/records', json={
        'name': 'Sara A.', 'email': 'sara@gmail.com', 'department': 'HR', 'force': True
    })
    assert response.status_code == 201
    data = response.get_json()
    assert data['status'] == 'success'
    assert data['data']['name'] == 'Sara A.'
    assert data['data']['email'] == 'sara@gmail.com'


def test_update_record(client):
    res = client.post('/api/records', json={'name': 'Initial Name', 'email': 'initial@gmail.com', 'department': 'Dev'})
    rec_id = res.get_json()['data']['id']
    
    update_res = client.put(f'/api/records/{rec_id}', json={'name': 'Updated Name', 'email': 'initial@gmail.com', 'department': 'Dev'})
    assert update_res.status_code == 200
    assert update_res.get_json()['data']['name'] == 'Updated Name'


def test_delete_record(client):
    res = client.post('/api/records', json={'name': 'To Delete', 'email': 'delete@gmail.com', 'department': 'Dev'})
    rec_id = res.get_json()['data']['id']
    
    del_res = client.delete(f'/api/records/{rec_id}')
    assert del_res.status_code == 200
    
    get_res = client.get('/api/records')
    assert len(get_res.get_json()['data']) == 0


def test_get_dashboard_stats(client):
    client.post('/api/records', json={'name': 'Sara Ahmed', 'email': 'sara@gmail.com', 'department': 'HR'})
    response = client.get('/api/stats')
    
    assert response.status_code == 200
    data = response.get_json()['data']
    assert data['total_records'] == 1
    assert data['unique_records'] == 1
