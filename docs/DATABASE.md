# Database

SQLite via SQLAlchemy (`DATABASE_URL`, default `sqlite:///./talentos.db`).
The ORM layer keeps a PostgreSQL migration mechanical when scale demands it.

## Tables

| Table | Purpose |
|---|---|
| `tenants` | Company workspaces: tier, branding, settings (v3) |
| `users` | Accounts: role, admin flag, department, per-user AI key |
| `jobs` | Job postings with JSON skill lists |
| `candidates` | Parsed profiles: skills, experience, education, tags |
| `applications` | Candidate↔job with stage + match scores |
| `interviews` | Sessions: AI question kits, rubric, scorecard |
| `activities`, `tasks`, `notifications` | Dashboard feed, todos, alerts |
| `chat_messages` | Copilot history |
| `comments`, `approvals` | Collaboration + workflow (v2) |
| `email_templates`, `email_messages` | Email automation (v2) |
| `talent_pools`, `pool_members` | Pools (v2) |
| `documents` | Versioned generated documents (v2) |
| `audit_logs` | Compliance trail (v2) |
| `refresh_tokens` | Rotating refresh tokens (v2) |

List-valued fields are JSON stored in TEXT columns, accessed through
`api/deps.py` `loads`/`dumps` — a deliberate SQLite-friendly denormalization.
On PostgreSQL these become JSONB.

## Migrations

Startup (`main.py on_startup`) applies idempotent, in-place migrations:
1. `Base.metadata.create_all` creates missing tables.
2. `ALTER TABLE ... ADD COLUMN` for columns older DBs lack
   (v1.1 `candidates.tags`; v2 user columns; v3 `tenant_id` everywhere).
3. `CREATE INDEX IF NOT EXISTS` for hot paths: applications by
   candidate/job/stage, interviews by application, emails by candidate,
   pool members by pool, comments by entity, documents by kind.

Data is always preserved — columns are only ever added, with defaults.
When the schema outgrows this (Postgres, destructive changes), adopt Alembic;
the models are already Alembic-ready.

## Multi-tenancy

Every core table carries `tenant_id INTEGER DEFAULT 1` (indexed via the
migration). The `tenants` table stores per-company tier, branding JSON, and
settings JSON. Today everything lives in the default tenant (id=1) and the
platform runs single-tenant; enabling isolation means resolving the tenant per
request (subdomain/header) and adding a `tenant_id` filter at the query layer
— no schema change. Storage isolation (uploads) follows the same key.
