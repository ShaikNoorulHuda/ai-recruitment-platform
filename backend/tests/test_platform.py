"""Platform tests: subscription tiers, feature gating, RBAC, plugins,
AI provider factory, observability, background jobs, error envelope."""

import pytest

from app.platform import features
from app.platform.permissions import (
    ADMINISTRATOR,
    HIRING_MANAGER,
    READ_ONLY,
    RECRUITER,
    canonical_role,
    has_permission,
)


class FakeUser:
    def __init__(self, role="Recruiter", is_admin=False):
        self.role = role
        self.is_admin = is_admin


@pytest.fixture(autouse=True)
def _restore_tier():
    yield
    features.set_tier("enterprise")


# ---------- feature registry ----------
def test_registry_tiers_are_valid():
    for f in features.FEATURES.values():
        assert f.tier in features.TIERS
        assert f.channel in features.CHANNELS


def test_tier_hierarchy():
    assert features.is_enabled("jobs", "lite")
    assert not features.is_enabled("talent_pools", "lite")
    assert features.is_enabled("talent_pools", "pro")
    assert not features.is_enabled("admin_panel", "pro")
    assert features.is_enabled("admin_panel", "enterprise")


def test_channel_gating():
    # sso is internal_beta: hidden even on enterprise unless the channel is on
    assert not features.is_enabled("sso", "enterprise")
    assert not features.is_enabled("ai_agents", "enterprise")


def test_path_mapping_longest_prefix_wins():
    assert features.feature_for_path("/api/candidates/compare") == "candidate_comparison"
    assert features.feature_for_path("/api/candidates/1") == "candidates"
    assert features.feature_for_path("/api/pools/3/members") == "talent_pools"
    assert features.feature_for_path("/api/auth/login") is None


# ---------- feature endpoints + middleware enforcement ----------
def test_features_endpoint(client, auth):
    body = client.get("/api/platform/features", headers=auth).json()
    assert body["tier"] == "enterprise"
    assert body["features"]["talent_pools"]["enabled"] is True
    assert body["features"]["sso"]["enabled"] is False  # beta channel off


def test_tier_downgrade_blocks_pro_apis(client, auth):
    res = client.post("/api/platform/tier", json={"tier": "lite"}, headers=auth)
    assert res.status_code == 200 and res.json()["tier"] == "lite"

    # Pro feature now blocked with a machine-readable envelope
    res = client.get("/api/pools", headers=auth)
    assert res.status_code == 403
    assert res.headers["x-feature-gate"] == "talent_pools"
    assert res.json()["error"]["code"] == "feature_not_in_plan"
    assert res.json()["error"]["required_tier"] == "pro"

    # Enterprise feature blocked too
    assert client.get("/api/documents", headers=auth).status_code == 403
    # Lite features keep working
    assert client.get("/api/jobs", headers=auth).status_code == 200
    assert client.get("/api/candidates", headers=auth).status_code == 200
    assert client.get("/api/dashboard", headers=auth).status_code == 200

    # Pro tier unlocks pro but not enterprise
    client.post("/api/platform/tier", json={"tier": "pro"}, headers=auth)
    assert client.get("/api/pools", headers=auth).status_code == 200
    assert client.get("/api/admin/users", headers=auth).status_code == 403

    # Restore
    res = client.post("/api/platform/tier", json={"tier": "enterprise"}, headers=auth)
    assert res.status_code == 200
    assert client.get("/api/admin/users", headers=auth).status_code == 200


def test_tier_change_requires_admin(client):
    res = client.post("/api/auth/login-json",
                      json={"email": "recruiter@talentos.ai", "password": "demo1234"})
    non_admin = {"Authorization": f"Bearer {res.json()['access_token']}"}
    assert client.post("/api/platform/tier", json={"tier": "lite"},
                       headers=non_admin).status_code == 403


def test_invalid_tier_rejected(client, auth):
    assert client.post("/api/platform/tier", json={"tier": "platinum"},
                       headers=auth).status_code == 400


# ---------- RBAC ----------
def test_canonical_role_mapping():
    assert canonical_role(FakeUser(is_admin=True)) == ADMINISTRATOR
    assert canonical_role(FakeUser(role="HR Manager")) == "HR Director"
    assert canonical_role(FakeUser(role="Hiring Manager")) == HIRING_MANAGER
    assert canonical_role(FakeUser(role="Viewer")) == READ_ONLY
    # unknown legacy strings keep historical behaviour (recruiter powers)
    assert canonical_role(FakeUser(role="Growth Ninja")) == RECRUITER


def test_permission_matrix():
    admin = FakeUser(is_admin=True)
    recruiter = FakeUser(role="Recruiter")
    interviewer = FakeUser(role="Interviewer")
    readonly = FakeUser(role="Read Only")

    assert has_permission(admin, "admin.users")
    assert has_permission(recruiter, "candidates.write")
    assert not has_permission(recruiter, "admin.users")
    assert has_permission(interviewer, "interviews.write")
    assert not has_permission(interviewer, "jobs.write")
    assert has_permission(readonly, "jobs.read")
    assert not has_permission(readonly, "candidates.write")


def test_permissions_endpoint(client, auth):
    body = client.get("/api/platform/permissions", headers=auth).json()
    assert body["role"] == ADMINISTRATOR  # demo user is admin
    assert "admin.users" in body["permissions"]
    assert set(body["matrix"]) == set(body["roles"])


# ---------- plugins ----------
def test_plugin_discovery_and_toggle(client, auth):
    plugins = client.get("/api/platform/plugins", headers=auth).json()
    slack = next(p for p in plugins if p["key"] == "slack")
    assert slack["enabled"] is False  # off by default

    res = client.post("/api/platform/plugins/slack", json={"enabled": True}, headers=auth)
    assert res.status_code == 200 and res.json()["enabled"] is True
    res = client.post("/api/platform/plugins/slack", json={"enabled": False}, headers=auth)
    assert res.json()["enabled"] is False

    assert client.post("/api/platform/plugins/nonexistent", json={"enabled": True},
                       headers=auth).status_code == 404


def test_plugin_events_never_raise():
    from app.platform.plugins import PluginRegistry, TalentOSPlugin

    class Exploding(TalentOSPlugin):
        key = "exploding"
        name = "Exploding"
        enabled_by_default = True

        def on_event(self, event, payload):
            raise RuntimeError("boom")

    registry = PluginRegistry()
    registry.register(Exploding())
    registry.emit("candidate.created", {"name": "Test"})  # must not raise


# ---------- AI provider factory ----------
def test_provider_factory():
    from app.services.ai.providers import (
        AnthropicProvider,
        AzureOpenAIProvider,
        GeminiProvider,
        LocalProvider,
        OllamaProvider,
        OpenAIProvider,
        get_provider,
    )

    assert isinstance(get_provider("openai"), OpenAIProvider)
    assert isinstance(get_provider("anthropic"), AnthropicProvider)
    assert isinstance(get_provider("gemini"), GeminiProvider)
    assert isinstance(get_provider("azure"), AzureOpenAIProvider)
    assert isinstance(get_provider("ollama"), OllamaProvider)
    assert isinstance(get_provider("local"), LocalProvider)
    assert isinstance(get_provider("unknown-vendor"), OpenAIProvider)  # safe default


def test_unconfigured_providers_return_none():
    from app.services.ai.providers import get_provider

    local = get_provider("local")
    assert local.text("s", "u") is None and local.json("s", "u") is None
    # Anthropic/Gemini without keys degrade to None (deterministic fallback path)
    assert get_provider("anthropic").text("s", "u") is None
    assert get_provider("gemini").json("s", "u") is None


def test_ai_fallback_still_works_via_shim():
    from app.services.ai_service import generate_job_description

    jd = generate_job_description("We need a senior data engineer with Python and SQL")
    assert jd["title"] and jd["required_skills"]


# ---------- multi-tenancy prep ----------
def test_default_tenant_and_tenant_columns(client, auth):
    from sqlalchemy import text

    from app.core.database import engine

    with engine.connect() as conn:
        tenants = list(conn.execute(text("SELECT id, slug, tier FROM tenants")))
        assert tenants and tenants[0][0] == 1
        for table in ("users", "jobs", "candidates", "applications"):
            cols = [row[1] for row in conn.execute(text(f"PRAGMA table_info({table})"))]
            assert "tenant_id" in cols, table


# ---------- observability ----------
def test_health_extended(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["version"].startswith("3.")
    assert body["tier"] in ("lite", "pro", "enterprise")


def test_request_id_header(client, auth):
    res = client.get("/api/jobs", headers=auth)
    assert res.headers.get("x-request-id")
    # inbound id is honoured for distributed tracing
    res = client.get("/api/jobs", headers={**auth, "X-Request-ID": "trace-123"})
    assert res.headers["x-request-id"] == "trace-123"


def test_metrics_admin_only(client, auth):
    body = client.get("/api/platform/metrics", headers=auth).json()
    assert body["requests_total"] > 0
    assert client.get("/api/platform/metrics").status_code == 401


# ---------- background jobs ----------
def test_background_job_lifecycle(client, auth):
    import time

    from app.core.tasks import get_job, submit

    ran = []
    job = submit("tests.noop", lambda: ran.append(1))
    for _ in range(50):
        if get_job(job["id"])["status"] == "done":
            break
        time.sleep(0.05)
    assert get_job(job["id"])["status"] == "done" and ran == [1]

    jobs = client.get("/api/platform/jobs", headers=auth).json()
    assert any(j["id"] == job["id"] for j in jobs)


# ---------- error envelope ----------
def test_error_envelope_additive(client, auth):
    res = client.get("/api/candidates/99999", headers=auth)
    assert res.status_code == 404
    body = res.json()
    assert body["detail"]  # classic field preserved
    assert body["error"]["code"] == "http_404"
    assert body["error"]["request_id"]


def test_validation_error_envelope(client, auth):
    res = client.post("/api/platform/tier", json={}, headers=auth)
    assert res.status_code == 422
    body = res.json()
    assert isinstance(body["detail"], list)  # classic FastAPI shape preserved
    assert body["error"]["code"] == "validation_error"
