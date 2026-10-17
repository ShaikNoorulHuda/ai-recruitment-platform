"""Feature flag & subscription tier framework.

One codebase serves TalentOS Lite, Pro, and Enterprise. Every product feature
is declared here with the minimum tier that unlocks it plus a release channel
(ga / internal_beta / experimental). The active tier is resolved at runtime:

    1. the default tenant's `tier` column (set via POST /api/platform/tier), else
    2. the TALENTOS_TIER environment variable (default: enterprise).

Defaulting to *enterprise* keeps every pre-platform deployment fully working —
gating only kicks in when an operator deliberately lowers the tier.

Enforcement happens in two places:
    - `feature_gate_middleware` (main.py) maps API path prefixes to feature
      keys and returns 403 for features outside the active tier, without any
      changes to the existing routers.
    - `require_feature("key")` is a FastAPI dependency for new endpoints.

The UI consumes GET /api/platform/features and hides gated navigation.
"""

from dataclasses import dataclass, field

from fastapi import HTTPException

from app.core.config import settings

TIERS = ("lite", "pro", "enterprise")
TIER_RANK = {t: i for i, t in enumerate(TIERS)}
CHANNELS = ("ga", "internal_beta", "experimental")


@dataclass(frozen=True)
class Feature:
    key: str
    name: str
    tier: str  # minimum tier: lite | pro | enterprise
    channel: str = "ga"  # ga | internal_beta | experimental
    description: str = ""
    paths: tuple[str, ...] = field(default_factory=tuple)  # API prefixes to gate


# ---------------------------------------------------------------------------
# Feature registry — the single source of truth for packaging.
# `paths` are API prefixes enforced by the middleware (longest match wins).
# Features without paths are UI-only or enforced by explicit dependencies.
# ---------------------------------------------------------------------------
FEATURES: dict[str, Feature] = {f.key: f for f in [
    # ---- Lite: basic recruitment ----
    Feature("dashboard", "Dashboard", "lite", paths=("/api/dashboard",),
            description="Hiring overview, weekly metrics, quick actions"),
    Feature("jobs", "Jobs & AI Job Writer", "lite", paths=("/api/jobs",),
            description="Job management and AI job description generation"),
    Feature("candidates", "Candidates & Resume Parsing", "lite",
            paths=("/api/candidates", "/api/applications"),
            description="Candidate database, CV parsing, AI ranking, pipeline"),
    Feature("notifications", "Smart Notifications", "lite", paths=("/api/notifications",),
            description="Derived notification center"),
    Feature("settings", "Settings", "lite",
            description="Workspace and profile settings"),

    # ---- Pro: power recruiting ----
    Feature("interview_toolkit", "Interview Toolkit", "pro", paths=("/api/interviews",),
            description="AI question kits, rubrics, scorecards, AI summaries"),
    Feature("talent_pools", "Talent Pools", "pro", paths=("/api/pools",),
            description="Skill-tagged pools with AI recommendations"),
    Feature("ai_copilot", "AI Copilot", "pro", paths=("/api/chat", "/api/copilot"),
            description="Recruiter copilot chat and daily context workspace"),
    Feature("email_automation", "Email Automation", "pro",
            paths=("/api/emails", "/api/email-templates"),
            description="Templates, drafts, send flow, history"),
    Feature("advanced_analytics", "Advanced Analytics", "pro",
            paths=("/api/analytics/executive",),
            description="Executive KPIs, funnel, diversity, filters"),
    Feature("candidate_comparison", "AI Candidate Comparison", "pro",
            paths=("/api/candidates/compare",),
            description="Side-by-side AI comparison of 2-5 candidates"),
    Feature("ai_insights", "AI Resume Insights", "pro",
            description="Capability scores, red flags, growth prediction"),
    Feature("pdf_reports", "PDF Reports", "pro", paths=("/api/reports",),
            description="Candidate, job, pipeline, interview, analytics PDFs"),
    Feature("global_search", "Global Search", "pro", paths=("/api/search",),
            description="Command-palette search across all entities"),
    Feature("manager_portal", "Hiring Manager Portal", "pro",
            description="Read-optimized view for hiring managers"),

    # ---- Enterprise: governance & extensibility ----
    Feature("admin_panel", "Admin Panel & RBAC", "enterprise", paths=("/api/admin",),
            description="User management, roles, audit logs, usage"),
    Feature("collaboration", "Comments & Mentions", "enterprise", paths=("/api/comments",),
            description="Threaded comments with @mentions"),
    Feature("workflow_automation", "Approval Workflows", "enterprise",
            paths=("/api/approvals",),
            description="Candidate/offer approval chains"),
    Feature("document_center", "Document Center", "enterprise", paths=("/api/documents",),
            description="Versioned offer letters, contracts, reports"),
    Feature("audit_logs", "Audit Logs", "enterprise",
            description="Compliance trail of every sensitive action"),
    Feature("api_integrations", "Plugins & Integrations", "enterprise",
            paths=("/api/platform/plugins",),
            description="Installable integrations (Slack, Teams, ATS, calendars)"),
    Feature("custom_branding", "Custom Branding", "enterprise",
            description="Per-tenant logo, colors, and product name"),
    Feature("sso", "Single Sign-On", "enterprise", channel="internal_beta",
            description="SAML/OIDC SSO (beta)"),
    Feature("ai_agents", "AI Agents", "enterprise", channel="experimental",
            description="Autonomous sourcing/screening agents (experimental)"),
]}

# Longest-prefix-first list for the middleware
_PATH_INDEX: list[tuple[str, str]] = sorted(
    ((path, f.key) for f in FEATURES.values() for path in f.paths),
    key=lambda pair: -len(pair[0]),
)

# Runtime tier override (persisted on the default tenant; cached here)
_tier_override: str | None = None


def _enabled_channels() -> set[str]:
    extra = {c.strip() for c in settings.TALENTOS_FLAGS.split(",") if c.strip()}
    return {"ga"} | (extra & {"internal_beta", "experimental"})


def current_tier() -> str:
    tier = _tier_override or settings.TALENTOS_TIER
    return tier if tier in TIERS else "enterprise"


def set_tier(tier: str) -> None:
    """Set the active tier at runtime (also persisted by the platform router)."""
    global _tier_override
    if tier not in TIERS:
        raise ValueError(f"Unknown tier: {tier}")
    _tier_override = tier


def is_enabled(key: str, tier: str | None = None) -> bool:
    f = FEATURES.get(key)
    if f is None:
        return True  # unknown keys never block (fail open for forward compat)
    tier = tier or current_tier()
    if TIER_RANK[tier] < TIER_RANK[f.tier]:
        return False
    return f.channel in _enabled_channels()


def feature_for_path(path: str) -> str | None:
    for prefix, key in _PATH_INDEX:
        if path == prefix or path.startswith(prefix + "/"):
            return key
    return None


def snapshot() -> dict:
    """Full feature map for the UI (GET /api/platform/features)."""
    tier = current_tier()
    return {
        "tier": tier,
        "tiers": list(TIERS),
        "channels": sorted(_enabled_channels()),
        "features": {
            f.key: {
                "name": f.name,
                "description": f.description,
                "tier": f.tier,
                "channel": f.channel,
                "enabled": is_enabled(f.key, tier),
            }
            for f in FEATURES.values()
        },
    }


def require_feature(key: str):
    """FastAPI dependency: 403 with a machine-readable code when gated."""

    def dep():
        if not is_enabled(key):
            f = FEATURES.get(key)
            raise HTTPException(
                status_code=403,
                detail=f"'{f.name if f else key}' is not included in the "
                       f"{current_tier().capitalize()} plan.",
                headers={"X-Feature-Gate": key},
            )

    return dep
