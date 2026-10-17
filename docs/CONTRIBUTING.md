# Contributing

## Ground rules
- **Never break backward compatibility.** APIs evolve additively; the classic
  `{"detail": ...}` error field, existing response shapes, and existing pages
  stay intact.
- Every feature is declared in the flag registry
  (`app/platform/features.py`) with a tier — even lite features. UI visibility
  and backend enforcement follow from that one entry.
- Routers stay thin; domain logic lives in `services/`; vendor SDK calls go
  through `services/ai/providers.py` only.
- Long-running work goes through `core/tasks.submit()`.
- Sensitive actions call `audit(db, user.email, "domain.action", detail)`.

## Workflow
1. Read MODULE_GUIDE.md and follow "Adding a new module".
2. Write tests alongside the change (`backend/tests/test_<module>.py`).
3. Run the gates below — all must pass before review.

```bash
# backend
cd backend && python -m pytest tests -q

# frontend
cd frontend && npx tsc --noEmit && npm run lint && npm run build
```

## Style
- Python: FastAPI + SQLAlchemy idioms as in the existing routers; type hints
  on new code; module docstring stating purpose and design intent.
- TypeScript: strict mode, no `any` unless unavoidable; components in
  `components/`, data access via `lib/api.ts` only.
- Comments explain constraints and intent, not mechanics.

## Tests
- Endpoint tests use the shared `client`/`auth` fixtures (`tests/conftest.py`)
  against a throwaway SQLite DB with full seeding.
- Platform behaviours (tier gating, RBAC, plugins) are covered in
  `tests/test_platform.py` — extend it when touching the platform layer.
- If a test changes the runtime tier, restore it (see the `_restore_tier`
  fixture pattern).

## Docs
Ship documentation with the change: CHANGELOG.md entry, and updates to the
relevant `docs/*.md` (FEATURE_FLAGS.md for new flags, PERMISSIONS.md for new
permissions, PLUGIN_GUIDE.md for new events).
