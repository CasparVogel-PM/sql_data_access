# Campaign Manager

A production-ready FastAPI service for managing campaigns, budgets, status workflows, and audit trails. Uses OAuth 2.0 Client Credentials (A2A) with RS256-signed JWTs.

## Architecture

| Layer | Path | Purpose |
|---|---|---|
| Config | app/config.py | Env-var settings via pydantic-settings |
| DB layer | app/database.py, app/database_models.py | SQLAlchemy ORM + connection pool |
| Schemas | app/models/campaign.py | Pydantic v2 request/response models |
| Services | app/services/campaign_service.py | Business logic, audit recording |
| Routes | app/routes/campaigns.py | FastAPI endpoints + Bearer auth |
| Auth | app/auth/oauth.py | Client-credentials token flow |
| Middleware | app/middleware/error_handler.py | Global error shaping |

## Quick start

### 1. Prerequisites

- Python 3.11+
- PostgreSQL 14+

### 2. Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Generate RSA keys

```bash
mkdir -p keys
openssl genrsa -out keys/private.pem 2048
openssl rsa -in keys/private.pem -pubout -out keys/public.pem
```

### 4. Configure environment

```bash
cp .env.example .env
# edit .env: set DATABASE_URL to your PostgreSQL connection string
```

### 5. Apply database migrations

```bash
psql "$DATABASE_URL" -f migrations/0001_create_tables.sql
```

### 6. Start the server

```bash
uvicorn app.main:app --reload --port 8000
```

Docs: http://localhost:8000/docs

---

## API walkthrough (curl examples)

### Register an AI agent

```bash
curl -s -X POST http://localhost:8000/api/auth/register-agent \
  -H "Content-Type: application/json" \
  -d '{"name":"my-agent","scopes":["read","write"]}' | jq .
# => {"client_id": "...", "client_secret": "..."}
```

### Obtain an access token

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"client_id":"<client_id>","client_secret":"<client_secret>"}' \
  | jq -r .access_token)
```

### Refresh the access token

```bash
curl -s -X POST http://localhost:8000/api/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<refresh_token>"}' | jq .
```

### Create a campaign

```bash
CAMPAIGN=$(curl -s -X POST http://localhost:8000/api/campaigns \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Q3 2024","start_date":"2024-07-01","end_date":"2024-09-30"}')
echo $CAMPAIGN | jq .
CAMPAIGN_ID=$(echo $CAMPAIGN | jq -r .id)
```

### List campaigns

```bash
curl -s http://localhost:8000/api/campaigns \
  -H "Authorization: Bearer $TOKEN" | jq .
```

### Add a budget value

```bash
VALUE=$(curl -s -X POST "http://localhost:8000/api/campaigns/$CAMPAIGN_ID/values" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"value_type":"budget_1","value":50000}')
echo $VALUE | jq .
VALUE_ID=$(echo $VALUE | jq -r .id)
```

### Update a value

```bash
curl -s -X PUT "http://localhost:8000/api/campaigns/$CAMPAIGN_ID/values/$VALUE_ID" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"value":60000}' | jq .
```

### Advance status (draft → ready → in_approval → approved)

```bash
curl -s -X PUT "http://localhost:8000/api/campaigns/$CAMPAIGN_ID/values/$VALUE_ID/status" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status":"ready"}' | jq .
```

### Lock a value (prevents future edits)

```bash
curl -s -X PUT "http://localhost:8000/api/campaigns/$CAMPAIGN_ID/values/$VALUE_ID/lock" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"is_locked":true}' | jq .
```

### View change history

```bash
curl -s "http://localhost:8000/api/campaigns/$CAMPAIGN_ID/history" \
  -H "Authorization: Bearer $TOKEN" | jq .
```

---

## Status workflow

Values follow a one-way progression:

```
draft → ready → in_approval → approved
```

Attempting an invalid transition (e.g. draft → approved) returns HTTP 400.

## Lock protection

Once `is_locked: true`, any PUT to `/values/{id}` returns HTTP 400. Use the `/lock` endpoint to unlock.

## Running tests

```bash
pytest -v
```

## Database schema

See `migrations/0001_create_tables.sql`.
