import time
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import applications, auth, candidates, chat, dashboard, interviews, jobs, v11, v2
from app.core.database import Base, SessionLocal, engine
from app.core.observability import metrics, request_context_middleware, setup_logging
from app.core.seed import seed
from app.platform import features
from app.platform import router as platform_router
from app.platform.plugins import registry as plugin_registry

setup_logging()

app = FastAPI(
    title="TalentOS AI",
    version="3.0.0",
    description="AI recruitment platform. Lite / Pro / Enterprise from one codebase.",
)

# ---------------- v2.0: simple sliding-window rate limiting ----------------
_BUCKETS: dict[str, deque] = defaultdict(deque)
RATE_LIMITS = {"/api/auth/login": (10, 60), "/api/auth/login-json": (10, 60),
               "/api/auth/password-reset/request": (5, 300)}
GLOBAL_LIMIT = (600, 60)  # 600 requests / minute / client


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    client = request.client.host if request.client else "unknown"
    path = request.url.path
    now = time.monotonic()
    limit, window = RATE_LIMITS.get(path, GLOBAL_LIMIT)
    key = f"{client}:{path if path in RATE_LIMITS else '*'}"
    bucket = _BUCKETS[key]
    while bucket and bucket[0] <= now - window:
        bucket.popleft()
    if len(bucket) >= limit:
        return JSONResponse(status_code=429, content={"detail": "Too many requests — slow down."})
    bucket.append(now)
    return await call_next(request)


# ---------------- platform (v3): subscription-tier feature gating ----------------
@app.middleware("http")
async def feature_gate(request: Request, call_next):
    """Enforce the active tier per API path. One place, zero router changes.
    Default tier is enterprise, so every pre-platform deployment is unaffected."""
    if request.method != "OPTIONS":
        key = features.feature_for_path(request.url.path)
        if key and not features.is_enabled(key):
            f = features.FEATURES[key]
            return JSONResponse(
                status_code=403,
                headers={"X-Feature-Gate": key},
                content={
                    "detail": f"'{f.name}' is not included in the "
                              f"{features.current_tier().capitalize()} plan.",
                    "error": {"code": "feature_not_in_plan", "feature": key,
                              "required_tier": f.tier,
                              "current_tier": features.current_tier()},
                },
            )
    return await call_next(request)


# ---------------- platform (v3): request tracing + access log + metrics ----------------
app.middleware("http")(request_context_middleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------- platform (v3): consistent error envelope ----------------
# Backward compatible: the classic {"detail": ...} field is preserved; a
# machine-readable "error" object (code + request_id) is added alongside it.
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        headers=getattr(exc, "headers", None) or {},
        content={
            "detail": exc.detail,
            "error": {
                "code": f"http_{exc.status_code}",
                "message": str(exc.detail),
                "request_id": getattr(request.state, "request_id", None),
            },
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "detail": exc.errors(),
            "error": {
                "code": "validation_error",
                "message": "Request validation failed",
                "request_id": getattr(request.state, "request_id", None),
            },
        },
    )


app.include_router(auth.router)
app.include_router(jobs.router)
app.include_router(candidates.router)
app.include_router(applications.router)
app.include_router(interviews.router)
app.include_router(dashboard.router)
app.include_router(chat.router)
app.include_router(v11.router)
app.include_router(v2.router)
app.include_router(platform_router.router)


# In-place SQLite migrations: add columns older databases lack. tenant_id
# (default 1) partitions every core table by company ahead of multi-tenant
# routing; existing rows all land in the default tenant.
_TENANT_TABLES = [
    "users", "jobs", "candidates", "applications", "interviews", "activities",
    "tasks", "notifications", "chat_messages", "comments", "approvals",
    "email_templates", "email_messages", "talent_pools", "pool_members",
    "documents", "audit_logs",
]
MIGRATIONS: dict[str, list[tuple[str, str]]] = {
    "candidates": [("tags", "TEXT DEFAULT '[]'")],
    "users": [
        ("is_admin", "BOOLEAN DEFAULT 0"),
        ("active", "BOOLEAN DEFAULT 1"),
        ("department", "TEXT DEFAULT ''"),
    ],
    "notifications": [("priority", "TEXT DEFAULT 'normal'")],
}
for _table in _TENANT_TABLES:
    MIGRATIONS.setdefault(_table, []).append(("tenant_id", "INTEGER DEFAULT 1"))

# Hot-path indexes (idempotent)
INDEXES = [
    ("idx_applications_candidate", "applications", "candidate_id"),
    ("idx_applications_job", "applications", "job_id"),
    ("idx_applications_stage", "applications", "stage"),
    ("idx_interviews_application", "interviews", "application_id"),
    ("idx_email_messages_candidate", "email_messages", "candidate_id"),
    ("idx_pool_members_pool", "pool_members", "pool_id"),
    ("idx_comments_entity", "comments", "entity_type, entity_id"),
    ("idx_documents_kind", "documents", "kind"),
]


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    from sqlalchemy import text

    with engine.connect() as conn:
        for table, columns in MIGRATIONS.items():
            existing = [row[1] for row in conn.execute(text(f"PRAGMA table_info({table})"))]
            if not existing:
                continue
            for col, ddl in columns:
                if col not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}"))
        for name, table, cols in INDEXES:
            conn.execute(text(f"CREATE INDEX IF NOT EXISTS {name} ON {table} ({cols})"))
        conn.commit()

    db = SessionLocal()
    try:
        seed(db)
        from app.core.seed_v2 import seed_v2

        seed_v2(db)

        # Default tenant: created on first boot, and its persisted tier is the
        # source of truth for feature gating across restarts.
        from app.core.config import settings
        from app.models.models import DEFAULT_TENANT_ID, Tenant, User

        tenant = db.query(Tenant).get(DEFAULT_TENANT_ID)
        if tenant is None:
            demo = db.query(User).first()
            tenant = Tenant(
                id=DEFAULT_TENANT_ID,
                name=demo.company if demo else "TalentOS Workspace",
                slug="default",
                tier=settings.TALENTOS_TIER,
            )
            db.add(tenant)
            db.commit()
        features.set_tier(tenant.tier if tenant.tier in features.TIERS else "enterprise")

        # Restore a stored OpenAI key so AI features survive restarts
        if not settings.OPENAI_API_KEY:
            user = db.query(User).filter(User.openai_api_key != "").first()
            if user:
                settings.OPENAI_API_KEY = user.openai_api_key
    finally:
        db.close()

    # Discover drop-in integration plugins (app/plugins/*.py)
    plugin_registry.discover()


@app.get("/", include_in_schema=False)
def root():
    """Friendly landing for anyone opening the API host in a browser."""
    return {
        "app": "TalentOS AI backend",
        "message": "This is the API server. The application UI runs at http://localhost:3000",
        "health": "/api/health",
        "docs": "/docs",
        "version": app.version,
    }


@app.get("/api/health")
def health():
    """Liveness + readiness: verifies the database answers."""
    from sqlalchemy import text

    db_ok = True
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "app": "TalentOS AI",
        "version": app.version,
        "tier": features.current_tier(),
        "database": "ok" if db_ok else "unreachable",
        "uptime_seconds": metrics.snapshot()["uptime_seconds"],
    }
