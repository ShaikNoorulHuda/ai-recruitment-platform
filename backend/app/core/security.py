from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
import bcrypt
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode()[:72], hashed.encode())
    except ValueError:
        return False


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode()[:72], bcrypt.gensalt()).decode()


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


# ---------------- v2.0: refresh tokens, RBAC, audit ----------------
import secrets

REFRESH_TOKEN_EXPIRE_DAYS = 14


def create_refresh_token(db: Session, user_id: int) -> str:
    from app.models.models import RefreshToken

    token = secrets.token_urlsafe(48)
    db.add(RefreshToken(
        user_id=user_id,
        token=token,
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
    ))
    db.commit()
    return token


def rotate_refresh_token(db: Session, token: str):
    """Validate a refresh token; revoke it and return (user, new_token) or None."""
    from app.models.models import RefreshToken, User

    rt = db.query(RefreshToken).filter(RefreshToken.token == token).first()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if not rt or rt.revoked or rt.expires_at < now:
        return None
    rt.revoked = True
    user = db.query(User).get(rt.user_id)
    if not user or not user.active:
        db.commit()
        return None
    new_token = secrets.token_urlsafe(48)
    db.add(RefreshToken(
        user_id=user.id, token=new_token,
        expires_at=now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
    ))
    db.commit()
    return user, new_token


def audit(db: Session, user_email: str, action: str, detail: str = "") -> None:
    """Write an audit-log entry. Callers commit."""
    from app.models.models import AuditLog

    db.add(AuditLog(user_email=user_email, action=action, detail=detail[:2000]))


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    from app.models.models import User

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception
    if getattr(user, "active", True) is False:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is deactivated")
    return user


def require_admin(user=Depends(get_current_user)):
    """RBAC guard: admin-only endpoints."""
    if not getattr(user, "is_admin", False):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin access required")
    return user


def require_role(*roles: str):
    """RBAC guard factory: allow only listed roles (admins always pass)."""

    def dep(user=Depends(get_current_user)):
        if getattr(user, "is_admin", False) or user.role in roles:
            return user
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"Requires role: {', '.join(roles)}")

    return dep
