# AI SQL Optimizer API

Production-ready FastAPI backend scaffold for an AI SQL Optimizer SaaS application.

## Structure

```text
app/
  ai/          AI provider integrations
  core/        Configuration and shared application settings
  models/      Pydantic request and response schemas
  routes/      FastAPI route modules
  services/    Business logic and orchestration
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Update `.env` with your environment-specific values.

## Run

```bash
uvicorn app.main:app --reload
```

API docs are available at:

- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:8000/redoc`

## Frontend

The Next.js 15 dashboard lives in `frontend/`.

```bash
cd frontend
npm install
copy .env.local.example .env.local
npm run dev
```

The dashboard runs at `http://localhost:3000` and calls the FastAPI backend through `NEXT_PUBLIC_API_BASE_URL`.

## Endpoints

### Health

```http
GET /api/v1/health
```

### Analyze Query

```http
POST /api/v1/queries/analyze
Content-Type: application/json

{
  "sql": "SELECT * FROM users WHERE email = 'a@example.com';",
  "dialect": "sqlserver",
  "schema_context": "users(id primary key, email text); index on users.email"
}
```

Include `execution_plan_xml` to merge SQL Server execution plan findings into the same analysis response.

Response:

```json
{
  "summary": "The query can use the email index, but SELECT * may add unnecessary I/O.",
  "performance_score": 82,
  "optimized_sql": "SELECT id, email FROM users WHERE email = 'a@example.com';",
  "issues": [
    {
      "issue_type": "select_star",
      "severity": "medium",
      "confidence_score": 0.95,
      "message": "SELECT * returns every column and can increase reads, memory grants, and network cost.",
      "recommendation": "Project only the columns required by the caller."
    }
  ],
  "estimated_impact": "Moderate improvement on wide tables or high-throughput endpoints.",
  "estimated_gain_percent": 15.0
}
```

## OpenAI Integration

The OpenAI boundary is intentionally isolated in `app/ai/openai_client.py`.
Set `OPENAI_API_KEY` in `.env` to enable real SQL Server optimization through the OpenAI Python SDK using `gpt-4.1-mini`.

## Rule Engine

Deterministic MSSQL tuning rules live in `app/rules/` and run before OpenAI analysis. Rule findings are merged with AI insights, deduplicated by issue type, and returned as the same structured `issues` objects used by the frontend.

## Execution Plans

Upload SQL Server `.sqlplan` files for deterministic showplan XML analysis:

```http
POST /api/v1/execution-plans/analyze
Content-Type: multipart/form-data
```

The parser detects table scans, index scans, key lookups, missing indexes, sort warnings, hash match overuse, spool operators, parallelism concerns, and tempdb spills. Files are capped at 5 MB for safe processing.
