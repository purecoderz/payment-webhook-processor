import hashlib
import hmac
import json
import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app.models import WebhookEvent

# 1. Isolated in-memory SQLite database for tests
SQLALCHEMY_TEST_DATABASE_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# 2. Fixture: fresh tables + overridden get_db for every test
@pytest.fixture()
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


# 3. Helper: sign raw bytes with your WEBHOOK_SECRET
def sign_payload(payload_bytes: bytes, secret: str | None = None) -> str:
    secret_key = (secret or os.getenv("WEBHOOK_SECRET", "test_secret")).encode("utf-8")
    return hmac.new(secret_key, payload_bytes, hashlib.sha256).hexdigest()


# 4. Sample payload (adjust fields if your Pydantic schema uses different names)
SAMPLE_PAYLOAD = {
    "event_id": "evt_1001",
    "event_type": "charge.success",
    "amount": 5000,
    "currency": "NGN",
    "customer_email": "buyer@example.com",
}


# --- TESTS ---

def test_missing_signature_returns_401(client):
    raw_body = json.dumps(SAMPLE_PAYLOAD).encode("utf-8")
    response = client.post(
        "/webhooks",
        content=raw_body,
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 401


def test_invalid_signature_returns_401(client):
    raw_body = json.dumps(SAMPLE_PAYLOAD).encode("utf-8")
    response = client.post(
        "/webhooks",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Signature": "totally_wrong_signature",
        },
    )
    assert response.status_code == 401


def test_tampered_payload_returns_401(client):
    original_body = json.dumps(SAMPLE_PAYLOAD).encode("utf-8")
    valid_sig = sign_payload(original_body)

    # Attacker alters the amount after the signature was generated
    tampered = {**SAMPLE_PAYLOAD, "amount": 1}
    tampered_body = json.dumps(tampered).encode("utf-8")

    response = client.post(
        "/webhooks",
        content=tampered_body,
        headers={
            "Content-Type": "application/json",
            "X-Signature": valid_sig,
        },
    )
    assert response.status_code == 401


def test_valid_webhook_returns_201(client, db_session):
    raw_body = json.dumps(SAMPLE_PAYLOAD).encode("utf-8")
    signature = sign_payload(raw_body)

    response = client.post(
        "/webhooks",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Signature": signature,
        },
    )

    assert response.status_code == 201
    saved = db_session.query(WebhookEvent).filter_by(event_id="evt_1001").first()
    assert saved is not None


def test_duplicate_webhook_is_idempotent(client, db_session):
    raw_body = json.dumps(SAMPLE_PAYLOAD).encode("utf-8")
    signature = sign_payload(raw_body)
    headers = {
        "Content-Type": "application/json",
        "X-Signature": signature,
    }

    first_response = client.post("/webhooks", content=raw_body, headers=headers)
    second_response = client.post("/webhooks", content=raw_body, headers=headers)

    assert first_response.status_code == 201
    assert second_response.status_code == 200

    # Confirm only 1 row was stored in the database
    count = db_session.query(WebhookEvent).filter_by(event_id="evt_1001").count()
    assert count == 1


def test_invalid_payload_returns_422(client):
    bad_payload = {"event_id": "evt_bad"}  # Missing required fields
    raw_body = json.dumps(bad_payload).encode("utf-8")
    signature = sign_payload(raw_body)

    response = client.post(
        "/webhooks",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Signature": signature,
        },
    )
    assert response.status_code == 422