from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)

def test_missing_signature_returns_401():
    response = client.post("/webhooks", json={"event_id":"evt_999","customer_email":"test@example.com","amount":50000})
    assert response.status_code == 401
    