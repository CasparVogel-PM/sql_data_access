# Campaign Manager

This FastAPI application manages campaigns, budget values, and audit logs. It implements OAuth 2.0 Client Credentials (A2A) using RS256-signed JWTs and includes validation, lock protection, rate limiting stubs, and audit trails.

Quick start

1. Create a Python virtualenv and install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Populate `.env` from `.env.example` and provide RSA keys.

3. Run the app:

```bash
uvicorn app.main:app --reload --port 8000
```

Example curl commands

- Register an agent:

```bash
curl -X POST http://localhost:8000/api/auth/register-agent -H "Content-Type: application/json" -d '{"name":"my-agent","scopes":["read","write"]}'
```

- Exchange client credentials for token:

```bash
curl -X POST http://localhost:8000/api/auth/token -H "Content-Type: application/json" -d '{"client_id":"...","client_secret":"..."}'
```

- Create a campaign (add Authorization: Bearer <token> header in real use):

```bash
curl -X POST http://localhost:8000/api/campaigns -H "Content-Type: application/json" -d '{"name":"Q3","start_date":"2024-07-01","end_date":"2024-09-30"}'
```

See the `migrations/0001_create_tables.sql` for DB schema.
