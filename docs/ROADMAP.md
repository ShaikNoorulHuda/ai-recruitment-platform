# Roadmap

## Now shipped (v3.0 platform)
- Feature-flag framework with Lite/Pro/Enterprise tiers + beta/experimental
  channels; server-side enforcement + auto-hiding UI
- Granular RBAC (6 roles) with legacy role compatibility
- AI provider abstraction (OpenAI, Anthropic, Gemini, Azure, local)
- Plugin architecture with auto-discovery + Slack reference plugin
- Multi-tenancy preparation (tenants table, tenant_id everywhere, per-tenant
  tier/branding)
- Observability (request IDs, structured logs, metrics, deep health check)
- Background job runner with queue-shaped API
- Refresh-token rotation, audit coverage, standardized error envelope

## Next (production hardening)
- [ ] Wire `require_permission` onto all existing write endpoints (additive;
      currently roles are permissive-compatible by design)
- [ ] Move resume parsing + bulk AI analysis onto the background runner with
      progress polling in the UI
- [ ] SMTP delivery for password reset + email automation (currently drafts)
- [ ] Per-tenant request resolution (subdomain/header) + query-layer tenant
      scoping → true multi-tenant SaaS
- [ ] Alembic migrations + managed PostgreSQL option
- [ ] Billing module: Stripe subscription ↔ tenant tier sync
      (`modules/billing` — tier plumbing is already in place)

## Later (enterprise depth)
- [ ] SSO (SAML/OIDC) — promote the `sso` flag from beta
- [ ] Custom branding UI (tenant.branding is stored and ready)
- [ ] Plugin settings schemas, inbound webhooks, OAuth helpers;
      Teams/LinkedIn/Greenhouse/Workday/Zoom/calendar plugins
- [ ] AI agents (autonomous sourcing/screening) — `ai_agents` experimental flag
- [ ] Compliance pack: data retention policies, GDPR export/erasure endpoints
- [ ] Prometheus/OpenTelemetry exporters replacing in-process metrics
- [ ] E2E UI test suite (Playwright)
