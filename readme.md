# Payment Webhook Processor

A production-oriented payment webhook intake service built with **FastAPI**, **PostgreSQL**, **SQLAlchemy 2.0**, and **Alembic**. Designed to safely verify, ingest, and deduplicate incoming payment provider webhooks.

## Key Features & Architecture

* **Raw-Body HMAC-SHA256 Verification:** Validates incoming `X-Signature` headers against the exact untouched raw request bytes (`await request.body()`) using `hmac.compare_digest` to prevent spoofing, payload tampering, and timing attacks.
* **Atomic Idempotency:** Enforces a database-level `UNIQUE` constraint on `event_id` and handles `IntegrityError` with an explicit session rollback, preventing duplicate records during concurrent webhook retries without race conditions.
* **Webhook Inbox Pattern:** Persists verified events into a decoupled `webhook_events` table first, ensuring payment notifications are never rejected due to missing downstream relationships.
* **Schema Version Control:** Uses **Alembic** migrations for safe, repeatable database schema evolution.
* **Automated Testing:** Uses **pytest** and FastAPI's `TestClient` to verify endpoint behavior and security guards.

## Tech Stack

* **Framework:** FastAPI (Starlette + Pydantic v2)
* **Database:** PostgreSQL
* **ORM & Migrations:** SQLAlchemy 2.0, `psycopg2`, Alembic
* **Testing:** `pytest`, `httpx`

## Project Structure

```text
payment-webhook-processor/
├── alembic/                 # Database migrations
├── app/
│   ├── main.py              # FastAPI routes and webhook handler
│   ├── database.py          # Engine, SessionLocal, and get_db dependency
│   ├── models.py            # SQLAlchemy 2.0 ORM models
│   ├── schemas.py           # Pydantic v2 request/response schemas
│   └── security.py          # HMAC-SHA256 signature verification dependency
├── test/
│   └── test_webhooks.py     # Automated API tests
├── alembic.ini
├── .env.example             # Environment variable template
└── README.md
```

## Local Setup

### 1. Clone & Create Virtual Environment
```bash
git clone <https://github.com/purecoderz/payment-webhook-processor.git>
cd payment-webhook-processor
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Create a `.env` file in the project root:
```env
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/your_db_name
WEBHOOK_SECRET=your_super_secret_key
```

### 3. Run Database Migrations
```bash
alembic upgrade head
```

### 4. Start the Server
```bash
uvicorn app.main:app --reload
```
Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

## Testing the Webhook Endpoint

### Example Signed Request
Generate an HMAC-SHA256 signature of the exact JSON payload using your `WEBHOOK_SECRET`, then send it in the `X-Signature` header:

```bash
curl -i -X POST http://127.0.0.1:8000/webhooks \
  -H "Content-Type: application/json" \
  -H "X-Signature: <your-computed-hmac-sha256-hex>" \
  -d '{"event_id":"evt_999","customer_email":"test@example.com","amount":5000}'
```

* **Valid signature (new event):** Returns `201 Created`
* **Valid signature (duplicate `event_id`):** Returns the existing record cleanly without duplicating data
* **Missing or invalid signature:** Returns `401 Unauthorized`

### Run Automated Tests
```bash
python -m pytest -v
```