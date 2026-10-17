import logging
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    audit,
    create_access_token,
    create_refresh_token,
    get_current_user,
    hash_password,
    rotate_refresh_token,
    verify_password,
)
from app.models.models import User
from app.models.schemas import (
    LoginRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshRequest,
    Token,
    UserOut,
    UserUpdate,
)
from app.platform.permissions import has_permission, permissions_for, role_permissions

router = APIRouter(prefix="/api/auth", tags=["auth"])
logger = logging.getLogger("talentos.auth")

# Demo-safe in-memory reset tokens: {token: (email, expires)}
_RESET_TOKENS: dict[str, tuple[str, datetime]] = {}

# Roles a user may pick for themselves on the Settings page, and only when the
# pick grants nothing they lack; anything else is assigned by an admin.
SELF_SERVICE_ROLES = {"Recruiter", "HR Manager", "Hiring Manager"}


def _login(db: Session, email: str, password: str) -> Token:
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if getattr(user, "active", True) is False:
        raise HTTPException(status_code=403, detail="Account is deactivated")
    token = create_access_token({"sub": user.email})
    refresh = create_refresh_token(db, user.id)
    audit(db, user.email, "auth.login")
    db.commit()
    return Token(access_token=token, refresh_token=refresh, user=UserOut.model_validate(user))


@router.post("/login", response_model=Token)
def login_form(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    return _login(db, form.username, form.password)


@router.post("/login-json", response_model=Token)
def login_json(payload: LoginRequest, db: Session = Depends(get_db)):
    return _login(db, payload.email, payload.password)


@router.post("/refresh", response_model=Token)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    """v2.0: rotate a refresh token into a fresh access + refresh pair."""
    result = rotate_refresh_token(db, payload.refresh_token)
    if not result:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    user, new_refresh = result
    token = create_access_token({"sub": user.email})
    return Token(access_token=token, refresh_token=new_refresh, user=UserOut.model_validate(user))


@router.post("/password-reset/request")
def password_reset_request(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    """v2.0: issue a reset token. There is no SMTP in the demo build, so the token
    goes to the server log for the operator - never into the HTTP response, which
    would let anyone reset any account knowing only its email."""
    user = db.query(User).filter(User.email == payload.email).first()
    # Always respond identically to avoid email enumeration; only issue a token when the user exists.
    if not user:
        return {"ok": True}
    token = secrets.token_urlsafe(24)
    _RESET_TOKENS[token] = (
        user.email,
        datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=30),
    )
    logger.warning("Password reset token for %s (valid 30 min): %s", user.email, token)
    audit(db, user.email, "auth.password_reset_requested")
    db.commit()
    return {"ok": True}


@router.post("/password-reset/confirm")
def password_reset_confirm(payload: PasswordResetConfirm, db: Session = Depends(get_db)):
    entry = _RESET_TOKENS.pop(payload.token, None)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if not entry or entry[1] < now:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    if len(payload.new_password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    user = db.query(User).filter(User.email == entry[0]).first()
    if not user:
        raise HTTPException(status_code=400, detail="User no longer exists")
    user.hashed_password = hash_password(payload.new_password)
    audit(db, user.email, "auth.password_reset_completed")
    db.commit()
    return {"ok": True}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserOut)
def update_me(
    payload: UserUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)
    role = data.get("role")
    # A self-chosen role may never add a permission: stepping down is fine,
    # Recruiter -> Hiring Manager would let a recruiter approve their own requests.
    if role is not None and role != user.role and (
        role not in SELF_SERVICE_ROLES or not role_permissions(role) <= permissions_for(user)
    ):
        raise HTTPException(
            status_code=403,
            detail=f"Role '{role}' can only be assigned by an administrator",
        )
    # The key is applied server-wide below, so it is a workspace setting.
    if "openai_api_key" in data and not has_permission(user, "settings.workspace"):
        raise HTTPException(status_code=403, detail="Requires permission: settings.workspace")
    for field, value in data.items():
        setattr(user, field, value)
    if "openai_api_key" in data:
        # Apply immediately so AI features switch engines without a restart
        from app.core.config import settings as app_settings

        app_settings.OPENAI_API_KEY = data["openai_api_key"] or ""
    db.commit()
    db.refresh(user)
    return user
