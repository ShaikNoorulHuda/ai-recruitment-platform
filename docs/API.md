# API

Base URL `http://localhost:8000`. Interactive OpenAPI docs: `/docs`
(Swagger UI) and `/redoc`; machine-readable spec at `/openapi.json`.

## Conventions

- **Auth**: `Authorization: Bearer <access_token>` on everything except
  `/api/auth/login*`, `/api/auth/refresh`, `/api/auth/password-reset/*`,
  `/api/health`.
- **Versioning**: additive evolution. v1 endpoints never changed shape; the
  pro suite shipped in `v11.py`, the enterprise suite in `v2.py`, platform in
  `/api/platform/*`. Breaking changes would mount under `/api/v2/...` — none
  exist.
- **Validation**: Pydantic request models; responses use `response_model` or
  documented dict shapes; invalid input → 422.
- **Errors** (additive envelope; `detail` is the pre-v3 field):

```json
{
  "detail": "Candidate not found",
  "error": {"code": "http_404", "message": "Candidate not found",
            "request_id": "a1b2c3d4e5f6"}
}
```

Machine-readable codes: `http_<status>`, `validation_error`,
`feature_not_in_plan` (with `feature`, `required_tier`, `current_tier` and an
`X-Feature-Gate` response header).

- **Tracing**: every response carries `X-Request-ID` (inbound header honoured).
- **Rate limits**: login 10/min, password reset 5/5 min, 600/min global per
  client → `429`.

## Surface map

| Prefix | Module (min tier) |
|---|---|
| `/api/auth` | login, refresh, password reset, profile |
| `/api/jobs` | jobs + AI JD writer (lite) |
| `/api/candidates` | CRUD, parsing, ranking, bulk, NL search, compare*, insights* (lite; *pro) |
| `/api/applications` | pipeline stages (lite) |
| `/api/interviews` | toolkit + AI summary (pro) |
| `/api/dashboard` | overview + extras (lite) |
| `/api/chat`, `/api/copilot` | AI copilot (pro) |
| `/api/notifications` | notification center (lite) |
| `/api/reports` | PDF exports (pro) |
| `/api/pools` | talent pools (pro) |
| `/api/emails`, `/api/email-templates` | email automation (pro) |
| `/api/analytics/executive` | executive analytics (pro) |
| `/api/search` | global search (pro) |
| `/api/comments`, `/api/approvals` | collaboration (enterprise) |
| `/api/documents` | document center (enterprise) |
| `/api/admin` | users, audit, usage (enterprise, admin role) |
| `/api/platform` | features, tier, permissions, plugins, jobs, metrics |
| `/api/health` | liveness/readiness (public) |

Full request/response schemas live in the OpenAPI spec — kept accurate
automatically by FastAPI.
