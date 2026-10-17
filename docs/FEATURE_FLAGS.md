# Feature Flags & Subscription Tiers

Single source of truth: `backend/app/platform/features.py` (`FEATURES` dict).

## Model

Every feature declares:
- **key** — stable identifier used by backend gating and frontend `useFeature`.
- **tier** — minimum tier: `lite` < `pro` < `enterprise`.
- **channel** — `ga` (default), `internal_beta`, or `experimental`. Non-GA
  features stay hidden on every tier until their channel is switched on.
- **paths** — API prefixes the gate middleware enforces (longest match wins).

## Configuring

| Setting | Meaning | Default |
|---|---|---|
| `TALENTOS_TIER` | Deployment tier: `lite` / `pro` / `enterprise` | `enterprise` |
| `TALENTOS_FLAGS` | Extra channels, comma-separated: `internal_beta,experimental` | *(empty)* |

Runtime change (persisted on the default tenant, admin only):

```
POST /api/platform/tier   {"tier": "pro"}
```

The default is **enterprise** so upgrading an existing deployment changes
nothing until an operator deliberately lowers the tier.

## Enforcement

- **Backend** — `feature_gate` middleware in `main.py` returns
  `403 {"error": {"code": "feature_not_in_plan", "feature", "required_tier"}}`
  plus an `X-Feature-Gate` header for any gated path. For endpoint-level
  gating use `Depends(require_feature("key"))`.
- **Frontend** — `FeaturesProvider` (in the app shell) loads
  `GET /api/platform/features`; `useFeature("key")` / `<FeatureGate feature="key">`
  hide UI. The sidebar hides nav entries automatically via each item's
  `feature` key. The client fails open if the endpoint is unreachable.

## Current packaging

**Lite** — dashboard, jobs + AI job writer, candidates + parsing + ranking +
pipeline, notifications, settings.

**Pro** — Lite + interview toolkit, talent pools, AI copilot, email
automation, advanced analytics, candidate comparison, AI insights, PDF
reports, global search, manager portal.

**Enterprise** — Pro + admin panel/RBAC, comments, approval workflows,
document center, audit logs, plugins/integrations, custom branding, and the
flag-gated SSO (beta) / AI agents (experimental).

## Adding a flag

Add one `Feature(...)` entry to the registry — enforcement, the features API,
and UI visibility all follow from it. Ship risky work under
`channel="experimental"` and promote to `ga` when ready.
