"""Platform API: feature flags, tier management, permissions, plugins,
background jobs, metrics. Everything here is additive to the product APIs."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.observability import metrics
from app.core.security import audit, get_current_user, require_admin
from app.core.tasks import get_job, list_jobs
from app.models.models import DEFAULT_TENANT_ID, Tenant, User
from app.platform import features
from app.platform.permissions import (
    ALL_PERMISSIONS,
    ROLE_PERMISSIONS,
    ROLES,
    canonical_role,
    permissions_for,
)
from app.platform.plugins import registry

router = APIRouter(prefix="/api/platform", tags=["platform"])


# ---------------- features & tier ----------------
@router.get("/features")
def get_features(user: User = Depends(get_current_user)):
    return features.snapshot()


class TierChange(BaseModel):
    tier: str


@router.post("/tier")
def change_tier(payload: TierChange, db: Session = Depends(get_db),
                admin: User = Depends(require_admin)):
    if payload.tier not in features.TIERS:
        raise HTTPException(400, f"Tier must be one of: {', '.join(features.TIERS)}")
    features.set_tier(payload.tier)
    tenant = db.query(Tenant).get(DEFAULT_TENANT_ID)
    if tenant:
        tenant.tier = payload.tier
    audit(db, admin.email, "platform.tier_change", payload.tier)
    db.commit()
    return features.snapshot()


# ---------------- permissions ----------------
@router.get("/permissions")
def my_permissions(user: User = Depends(get_current_user)):
    return {
        "role": canonical_role(user),
        "permissions": sorted(permissions_for(user)),
        "roles": list(ROLES),
        "matrix": {role: sorted(perms) for role, perms in ROLE_PERMISSIONS.items()},
        "all_permissions": ALL_PERMISSIONS,
    }


# ---------------- plugins ----------------
def _plugin_out(p) -> dict:
    return {"key": p.key, "name": p.name, "vendor": p.vendor,
            "category": p.category, "version": p.version, "enabled": p.enabled}


@router.get("/plugins")
def get_plugins(user: User = Depends(get_current_user)):
    return [_plugin_out(p) for p in registry.all()]


class PluginToggle(BaseModel):
    enabled: bool


@router.post("/plugins/{key}")
def toggle_plugin(key: str, payload: PluginToggle, db: Session = Depends(get_db),
                  admin: User = Depends(require_admin)):
    try:
        plugin = registry.set_enabled(key, payload.enabled)
    except KeyError:
        raise HTTPException(404, f"Plugin not found: {key}")
    audit(db, admin.email, "platform.plugin_toggle", f"{key}={payload.enabled}")
    db.commit()
    return _plugin_out(plugin)


# ---------------- background jobs ----------------
@router.get("/jobs")
def background_jobs(_admin: User = Depends(require_admin)):
    return list_jobs()


@router.get("/jobs/{job_id}")
def background_job(job_id: str, _admin: User = Depends(require_admin)):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


# ---------------- metrics ----------------
@router.get("/metrics")
def get_metrics(_admin: User = Depends(require_admin)):
    return metrics.snapshot()
