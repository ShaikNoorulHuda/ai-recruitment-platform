# Module Guide

Each product capability is an independent module: an API router (HTTP layer),
optional service (domain logic), models, and a frontend page. Modules never
import each other's routers; shared logic lives in `services/` and `core/`.

| Module | Backend router | Service | Frontend | Min tier |
|---|---|---|---|---|
| Authentication | `api/auth.py` | `core/security.py` | `/login`, auth store | lite |
| Jobs | `api/jobs.py` | `ai_service.generate_job_description` | `/jobs`, `/jobs/generate` | lite |
| Candidates | `api/candidates.py` | `ai_service.analyze_candidate`, parsing | `/candidates`, `/ranking`, `/pipeline` | lite |
| Applications | `api/applications.py` | `ai_service.compute_match` | `/pipeline` | lite |
| Interviews | `api/interviews.py` + v2 ai-summary | `ai_service.generate_interview_kit` | `/interviews` | pro |
| Dashboard | `api/dashboard.py` + v11 extras | — | `/dashboard` | lite |
| AI Copilot | `api/chat.py`, v2 copilot context | `chat_service.py` | `/copilot`, chat panel | pro |
| Comparison / Insights / Timeline | `api/v11.py` | `insights_service.py` | `/compare`, profile tabs | pro |
| Notifications | `api/v11.py` | — | topbar bell | lite |
| Reports (PDF) | `api/v11.py` | — | export buttons | pro |
| Talent Pools | `api/v2.py` | — | `/pools` | pro |
| Email Automation | `api/v2.py` | — | `/emails` | pro |
| Documents | `api/v2.py` | — | `/documents` | enterprise |
| Collaboration (comments/approvals) | `api/v2.py` | — | profile/portal | enterprise |
| Admin & RBAC | `api/v2.py` (admin), `platform/permissions.py` | — | `/admin` | enterprise |
| Executive Analytics | `api/v2.py` | — | `/analytics` | pro |
| Global Search | `api/v2.py` | — | command palette | pro |
| Platform | `platform/router.py` | `platform/*` | `lib/features.tsx` | — |

## Adding a new module

1. Create `backend/app/api/<module>.py` with an `APIRouter` and register it in
   `main.py`.
2. Put domain logic in `backend/app/services/<module>_service.py` — routers
   stay thin.
3. Declare the feature in `app/platform/features.py` with its minimum tier and
   the API path prefixes to gate. That single entry drives backend enforcement
   *and* UI visibility.
4. Frontend: add the page under `src/app/(app)/<module>/page.tsx` and a NAV
   entry in `components/layout/shell.tsx` with the same `feature` key.
5. Add tests in `backend/tests/test_<module>.py`.

## Conventions

- Routers depend on `get_current_user` (or stricter: `require_admin`,
  `require_permission`, `require_feature`).
- JSON-in-TEXT columns are read/written via `api/deps.py` `loads`/`dumps`.
- Long-running work goes through `core/tasks.submit()` — never block a request.
- Emit integration events via `platform.plugins.emit(event, payload)`.
