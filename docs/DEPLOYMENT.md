# Deployment

## Local development

```bash
# backend (Python 3.12+)
cd backend
python -m venv venv && venv/Scripts/activate   # or source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# frontend (Node 20+)
cd frontend
npm install
npm run dev        # http://localhost:3000
```

Demo login: `demo@talentos.ai` / `demo1234` (admin). Seeded extras:
`manager@`, `recruiter@`, `admin@talentos.ai` (same password).

## Configuration (environment / backend `.env`)

| Variable | Purpose | Default |
|---|---|---|
| `SECRET_KEY` | JWT signing key — **override in production** | dev value |
| `DATABASE_URL` | SQLAlchemy URL | `sqlite:///./talentos.db` |
| `TALENTOS_TIER` | Edition: `lite` / `pro` / `enterprise` | `enterprise` |
| `TALENTOS_FLAGS` | `internal_beta,experimental` channels | empty |
| `AI_PROVIDER` | `openai` / `anthropic` / `gemini` / `azure` / `ollama` / `local` | `openai` |
| `OLLAMA_BASE_URL` / `OLLAMA_MODEL` | Local Ollama (offline AI) | `http://localhost:11434/v1` / `llama3.2:1b` |
| `OPENAI_API_KEY` / `OPENAI_MODEL` | OpenAI | empty / `gpt-4o-mini` |
| `ANTHROPIC_API_KEY` / `ANTHROPIC_MODEL` | Anthropic | empty / `claude-sonnet-5` |
| `GEMINI_API_KEY` / `GEMINI_MODEL` | Google | empty / `gemini-2.0-flash` |
| `AZURE_OPENAI_API_KEY` / `_ENDPOINT` / `_DEPLOYMENT` | Azure OpenAI | empty |
| `LOG_JSON` | JSON structured logs | `false` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access-token TTL | 1440 |

Frontend: `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`).

No AI key at all is valid — the deterministic local engine powers every AI
feature.

## Production

```bash
# backend — no --reload, real workers
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2

# frontend
npm run build && npm run start
```

Put both behind a TLS-terminating reverse proxy (nginx/Caddy/Traefik); route
`/api` to :8000 and everything else to :3000. Startup migrations run
automatically and are idempotent — deploys need no manual migration step.

## Health & monitoring
- `GET /api/health` — liveness + DB readiness + version + tier (public;
  point your uptime checks here).
- `GET /api/platform/metrics` — request counts, error counts, latency (admin).
- `LOG_JSON=1` emits one JSON object per line with request IDs — ship to any
  log aggregator.

## Editions
Same artifact for Lite/Pro/Enterprise; set `TALENTOS_TIER` (or change it live
via `POST /api/platform/tier`). Never build per-edition binaries.
