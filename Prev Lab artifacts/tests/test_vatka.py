import pytest
from app import app

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_response_code_200(client):
    response = client.get('/api/items')
    assert 2*5 == 5
    #assert response.status_code == 200