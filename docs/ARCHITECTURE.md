# TalentOS AI — Architecture

One codebase serves three commercial editions — **Lite**, **Pro**, and
**Enterprise** — selected at runtime by configuration, never by build.

```
talentos-ai/
├── backend/                    FastAPI (Python), SQLite via SQLAlchemy
│   ├── app/
│   │   ├── api/                Feature modules (HTTP layer): auth, jobs,
│   │   │                       candidates, applications, interviews,
│   │   │                       dashboard, chat, v11 (pro suite), v2 (enterprise suite)
│   │   ├── services/           Domain logic: ai_service, chat_service,
│   │   │   └── ai/             insights_service · AI provider abstraction
│   │   ├── platform/           Cross-cutting platform layer (v3):
│   │   │                       features (tiers/flags), permissions (RBAC),
│   │   │                       plugins (registry), router (/api/platform)
│   │   ├── plugins/            Drop-in integrations (auto-discovered)
│   │   ├── core/               config, database, security, seed, tasks
│   │   │                       (background jobs), observability
│   │   └── models/             SQLAlchemy models + Pydantic schemas
│   └── tests/                  pytest suites (v1.1, v2, platform)
├── frontend/                   Next.js (App Router, TypeScript)
│   └── src/
│       ├── app/(app)/          One folder per page/feature
│       ├── components/         layout (shell, palette, notifications), ui, chat
│       ├── lib/                api client, features (flag client), types, utils
│       └── store/              auth state
└── docs/                       Architecture & product documentation
```

## Layering

```
HTTP (app/api/*)  →  services (domain logic)  →  models (persistence)
        ↑ cross-cutting: app/platform (tiers, RBAC, plugins)
        ↑ cross-cutting: app/core (config, security, tasks, observability)
```

Rules:
- API modules never import each other — shared logic lives in `services/` or
  `core/`. (`api/deps.py` holds the tiny shared helpers.)
- Business logic never imports a vendor SDK — AI calls go through
  `services/ai/providers.py` (see AI section below).
- The platform layer knows about features and paths, not about domain logic.

## Key architectural decisions (ADR summary)

1. **Tier gating by path-prefix middleware, not per-endpoint decorators.**
   `app/platform/features.py` maps API prefixes → feature keys; one middleware
   in `main.py` enforces the active tier. Zero changes to existing routers,
   one source of truth, and the default tier (*enterprise*) keeps every
   pre-platform deployment fully working. `require_feature()` exists as a
   dependency for endpoints that need finer gating.

2. **Additive error envelope.** The classic FastAPI `{"detail": ...}` shape is
   preserved; a machine-readable `error` object (code, request_id) is added
   alongside. Existing clients keep working; new clients get structure.

3. **Single-table-per-entity with `tenant_id` (default 1).** Multi-tenancy is
   prepared, not switched on: every core table now carries an indexed
   `tenant_id`, a `tenants` table stores tier + branding per company, and all
   existing rows live in the default tenant. Turning on multi-tenant routing
   later is a scoping change, not a schema change.

4. **In-process background jobs with a queue-shaped API.** `core/tasks.py`
   exposes `submit(name, fn, ...)` returning a job record. Single node today
   (ThreadPoolExecutor); swap the executor for Celery/RQ later without
   touching callers.

5. **SQLite + in-place migrations.** Startup applies idempotent
   `ALTER TABLE ... ADD COLUMN` and `CREATE INDEX IF NOT EXISTS` migrations.
   Right-sized for the current deployment model; the SQLAlchemy layer keeps a
   PostgreSQL move mechanical (change `DATABASE_URL`).

6. **Deterministic AI fallback.** Every AI feature has a rule-based local
   implementation. Providers returning `None` (no key, outage) route to it,
   so the product always works end-to-end and never hard-fails on a vendor.

## Request lifecycle

```
CORS → request-context (X-Request-ID, timing, metrics, access log)
     → feature gate (tier enforcement by path)
     → rate limiter (sliding window)
     → router → auth dependency → handler
```

## Editions

| | Lite | Pro | Enterprise |
|---|---|---|---|
| Jobs, candidates, parsing, ranking, pipeline, dashboard | ✅ | ✅ | ✅ |
| Interviews, pools, copilot, emails, analytics, reports, search | — | ✅ | ✅ |
| Admin/RBAC, approvals, comments, documents, audit, plugins, branding | — | — | ✅ |
| SSO (beta), AI agents (experimental) | — | — | flag-gated |

See FEATURE_FLAGS.md for the full registry and MODULE_GUIDE.md for the
module-by-module map.
