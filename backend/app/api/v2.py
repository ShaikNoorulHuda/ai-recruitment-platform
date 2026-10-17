"""V2.0 endpoints: collaboration (comments, approvals), email automation,
talent pools, document center, admin panel, executive analytics, AI match
breakdown, copilot context, interview AI summaries, and global search.

All routes are additive — no v1.x endpoint changes shape.
"""

import csv
import io
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import dumps, loads
from app.core.database import get_db
from app.core.security import audit, get_current_user, require_admin
from app.models.models import (
    Activity,
    Application,
    Approval,
    AuditLog,
    Candidate,
    Comment,
    Document,
    EmailMessage,
    EmailTemplate,
    Interview,
    Job,
    PoolMember,
    TalentPool,
    User,
)
from app.platform.permissions import has_permission, require_permission
from app.services import insights_service
from app.services.ai_service import openai_text

router = APIRouter(prefix="/api", tags=["v2.0"], dependencies=[Depends(get_current_user)])


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _ascii_filename(name: str) -> str:
    """HTTP headers are latin-1; strip anything that can't survive the trip."""
    cleaned = name.replace(" ", "_").encode("ascii", "ignore").decode()
    return "".join(ch for ch in cleaned if ch.isalnum() or ch in "._-")


# ====================== Module 9: Collaboration ======================


class CommentCreate(BaseModel):
    entity_type: str  # candidate | job | application
    entity_id: int
    body: str


@router.get("/comments", dependencies=[Depends(require_permission("comments.read"))])
def list_comments(entity_type: str, entity_id: int, db: Session = Depends(get_db)):
    rows = (
        db.query(Comment)
        .filter(Comment.entity_type == entity_type, Comment.entity_id == entity_id)
        .order_by(Comment.created_at.asc())
        .all()
    )
    return [
        {
            "id": c.id, "entity_type": c.entity_type, "entity_id": c.entity_id,
            "author_name": c.author_name, "author_role": c.author_role,
            "body": c.body, "mentions": loads(c.mentions),
            "created_at": c.created_at.isoformat() if c.created_at else None,
        }
        for c in rows
    ]


@router.post("/comments", dependencies=[Depends(require_permission("comments.write"))])
def create_comment(
    payload: CommentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if payload.entity_type not in ("candidate", "job", "application"):
        raise HTTPException(400, "Invalid entity_type")
    mentions = [w[1:] for w in payload.body.split() if w.startswith("@") and len(w) > 1]
    c = Comment(
        entity_type=payload.entity_type, entity_id=payload.entity_id,
        author_name=user.full_name, author_role=user.role,
        body=payload.body, mentions=dumps(mentions),
    )
    db.add(c)
    db.add(Activity(kind="info", message=f"{user.full_name} commented on {payload.entity_type} #{payload.entity_id}"))
    audit(db, user.email, "comment.create", f"{payload.entity_type}#{payload.entity_id}")
    db.commit()
    db.refresh(c)
    return {"id": c.id, "author_name": c.author_name, "author_role": c.author_role,
            "body": c.body, "mentions": loads(c.mentions),
            "created_at": c.created_at.isoformat()}


@router.delete("/comments/{comment_id}", dependencies=[Depends(require_permission("comments.write"))])
def delete_comment(comment_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = db.query(Comment).get(comment_id)
    if not c:
        raise HTTPException(404, "Comment not found")
    # Comments record the author's name only, so ownership is by name.
    if c.author_name != user.full_name and not has_permission(user, "comments.delete"):
        raise HTTPException(403, "Only the author or a user with comments.delete can remove this comment")
    db.delete(c)
    audit(db, user.email, "comment.delete", str(comment_id))
    db.commit()
    return {"ok": True}


class ApprovalCreate(BaseModel):
    application_id: int
    kind: str = "candidate"  # candidate | offer


class ApprovalDecision(BaseModel):
    status: str  # Approved | Rejected
    note: str = ""


def _approval_out(db: Session, a: Approval) -> dict:
    app_ = db.query(Application).get(a.application_id)
    cand = db.query(Candidate).get(app_.candidate_id) if app_ else None
    job = db.query(Job).get(app_.job_id) if app_ else None
    return {
        "id": a.id, "application_id": a.application_id, "kind": a.kind,
        "status": a.status, "requested_by": a.requested_by, "decided_by": a.decided_by,
        "note": a.note,
        "candidate_id": cand.id if cand else None,
        "candidate_name": cand.name if cand else "Unknown",
        "job_title": job.title if job else "Unknown",
        "match_score": app_.match_score if app_ else 0,
        "stage": app_.stage if app_ else "",
        "created_at": a.created_at.isoformat() if a.created_at else None,
        "decided_at": a.decided_at.isoformat() if a.decided_at else None,
    }


@router.get("/approvals", dependencies=[Depends(require_permission("approvals.read"))])
def list_approvals(status: str = Query(""), db: Session = Depends(get_db)):
    q = db.query(Approval)
    if status:
        q = q.filter(Approval.status == status)
    return [_approval_out(db, a) for a in q.order_by(Approval.created_at.desc()).all()]


@router.post("/approvals", dependencies=[Depends(require_permission("approvals.request"))])
def request_approval(payload: ApprovalCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    app_ = db.query(Application).get(payload.application_id)
    if not app_:
        raise HTTPException(404, "Application not found")
    if payload.kind not in ("candidate", "offer"):
        raise HTTPException(400, "Invalid approval kind")
    a = Approval(application_id=payload.application_id, kind=payload.kind, requested_by=user.full_name)
    db.add(a)
    audit(db, user.email, "approval.request", f"app#{payload.application_id} {payload.kind}")
    db.commit()
    db.refresh(a)
    return _approval_out(db, a)


@router.post("/approvals/{approval_id}/decide", dependencies=[Depends(require_permission("approvals.decide"))])
def decide_approval(
    approval_id: int,
    payload: ApprovalDecision,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    a = db.query(Approval).get(approval_id)
    if not a:
        raise HTTPException(404, "Approval not found")
    if payload.status not in ("Approved", "Rejected"):
        raise HTTPException(400, "Status must be Approved or Rejected")
    a.status = payload.status
    a.decided_by = user.full_name
    a.note = payload.note
    a.decided_at = _now()
    app_ = db.query(Application).get(a.application_id)
    if app_ and payload.status == "Approved" and a.kind == "offer":
        app_.stage = "Offer"
    if app_ and payload.status == "Rejected":
        app_.stage = "Rejected"
    cand = db.query(Candidate).get(app_.candidate_id) if app_ else None
    db.add(Activity(kind="pipeline", message=f"{user.full_name} {payload.status.lower()} {a.kind} approval for {cand.name if cand else 'candidate'}"))
    audit(db, user.email, "approval.decide", f"#{approval_id} {payload.status}")
    db.commit()
    return _approval_out(db, a)


# ====================== Module 4: Email automation ======================


class EmailCompose(BaseModel):
    candidate_id: int
    template_kind: str
    job_id: Optional[int] = None


class EmailUpdate(BaseModel):
    subject: Optional[str] = None
    body: Optional[str] = None


def _render(template: str, candidate: Candidate, job: Job | None, user: User) -> str:
    return (
        template.replace("{candidate}", candidate.name)
        .replace("{first_name}", candidate.name.split()[0] if candidate.name else "there")
        .replace("{job}", job.title if job else "the role")
        .replace("{company}", user.company)
        .replace("{sender}", user.full_name)
    )


def _email_out(m: EmailMessage) -> dict:
    return {
        "id": m.id, "candidate_id": m.candidate_id, "to_email": m.to_email,
        "template_kind": m.template_kind, "subject": m.subject, "body": m.body,
        "status": m.status,
        "sent_at": m.sent_at.isoformat() if m.sent_at else None,
        "created_at": m.created_at.isoformat() if m.created_at else None,
    }


@router.get("/email-templates", dependencies=[Depends(require_permission("emails.read"))])
def list_templates(db: Session = Depends(get_db)):
    return [
        {"id": t.id, "kind": t.kind, "name": t.name, "subject": t.subject, "body": t.body}
        for t in db.query(EmailTemplate).all()
    ]


@router.post("/emails/compose", dependencies=[Depends(require_permission("emails.send"))])
def compose_email(payload: EmailCompose, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    cand = db.query(Candidate).get(payload.candidate_id)
    if not cand:
        raise HTTPException(404, "Candidate not found")
    tpl = db.query(EmailTemplate).filter(EmailTemplate.kind == payload.template_kind).first()
    if not tpl:
        raise HTTPException(404, f"Template not found: {payload.template_kind}")
    job = db.query(Job).get(payload.job_id) if payload.job_id else None
    if job is None:
        app_ = (
            db.query(Application)
            .filter(Application.candidate_id == cand.id)
            .order_by(Application.match_score.desc())
            .first()
        )
        job = db.query(Job).get(app_.job_id) if app_ else None
    m = EmailMessage(
        candidate_id=cand.id, to_email=cand.email, template_kind=tpl.kind,
        subject=_render(tpl.subject, cand, job, user),
        body=_render(tpl.body, cand, job, user),
        status="Draft",
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return _email_out(m)


@router.patch("/emails/{email_id}", dependencies=[Depends(require_permission("emails.send"))])
def update_email(email_id: int, payload: EmailUpdate, db: Session = Depends(get_db)):
    m = db.query(EmailMessage).get(email_id)
    if not m:
        raise HTTPException(404, "Email not found")
    if m.status != "Draft":
        raise HTTPException(400, "Only drafts can be edited")
    if payload.subject is not None:
        m.subject = payload.subject
    if payload.body is not None:
        m.body = payload.body
    db.commit()
    return _email_out(m)


@router.post("/emails/{email_id}/send", dependencies=[Depends(require_permission("emails.send"))])
def send_email(email_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    m = db.query(EmailMessage).get(email_id)
    if not m:
        raise HTTPException(404, "Email not found")
    if m.status != "Draft":
        raise HTTPException(400, "Email already sent")
    m.status = "Sent"
    m.sent_at = _now()
    cand = db.query(Candidate).get(m.candidate_id) if m.candidate_id else None
    db.add(Activity(kind="candidate", message=f"Email sent to {cand.name if cand else m.to_email}: {m.subject}"))
    audit(db, user.email, "email.send", f"#{email_id} to {m.to_email}")
    db.commit()
    return _email_out(m)


@router.get("/emails", dependencies=[Depends(require_permission("emails.read"))])
def email_history(
    candidate_id: Optional[int] = Query(None),
    status: str = Query(""),
    db: Session = Depends(get_db),
):
    q = db.query(EmailMessage)
    if candidate_id:
        q = q.filter(EmailMessage.candidate_id == candidate_id)
    if status:
        q = q.filter(EmailMessage.status == status)
    return [_email_out(m) for m in q.order_by(EmailMessage.created_at.desc()).limit(200).all()]


# ====================== Module 5: Talent pools ======================


class PoolCreate(BaseModel):
    name: str
    description: str = ""
    skills: list[str] = []


def _pool_out(db: Session, p: TalentPool) -> dict:
    return {
        "id": p.id, "name": p.name, "description": p.description,
        "skills": loads(p.skills),
        "member_count": db.query(PoolMember).filter(PoolMember.pool_id == p.id).count(),
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


@router.get("/pools", dependencies=[Depends(require_permission("pools.read"))])
def list_pools(db: Session = Depends(get_db)):
    return [_pool_out(db, p) for p in db.query(TalentPool).order_by(TalentPool.name).all()]


@router.post("/pools", dependencies=[Depends(require_permission("pools.write"))])
def create_pool(payload: PoolCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = TalentPool(name=payload.name, description=payload.description, skills=dumps(payload.skills))
    db.add(p)
    audit(db, user.email, "pool.create", payload.name)
    db.commit()
    db.refresh(p)
    return _pool_out(db, p)


@router.delete("/pools/{pool_id}", dependencies=[Depends(require_permission("pools.write"))])
def delete_pool(pool_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = db.query(TalentPool).get(pool_id)
    if not p:
        raise HTTPException(404, "Pool not found")
    db.delete(p)
    audit(db, user.email, "pool.delete", str(pool_id))
    db.commit()
    return {"ok": True}


@router.get("/pools/{pool_id}/members", dependencies=[Depends(require_permission("pools.read"))])
def pool_members(pool_id: int, q: str = Query(""), db: Session = Depends(get_db)):
    p = db.query(TalentPool).get(pool_id)
    if not p:
        raise HTTPException(404, "Pool not found")
    out = []
    for m in db.query(PoolMember).filter(PoolMember.pool_id == pool_id).all():
        c = db.query(Candidate).get(m.candidate_id)
        if not c:
            continue
        if q and q.lower() not in c.name.lower() and q.lower() not in (c.skills or "").lower():
            continue
        out.append({
            "member_id": m.id, "id": c.id, "name": c.name,
            "current_title": c.current_title, "location": c.location,
            "years_experience": c.years_experience, "skills": loads(c.skills),
            "tags": loads(c.tags),
        })
    return out


class MemberAdd(BaseModel):
    candidate_id: int


@router.post("/pools/{pool_id}/members", dependencies=[Depends(require_permission("pools.write"))])
def add_member(pool_id: int, payload: MemberAdd, db: Session = Depends(get_db)):
    if not db.query(TalentPool).get(pool_id):
        raise HTTPException(404, "Pool not found")
    if not db.query(Candidate).get(payload.candidate_id):
        raise HTTPException(404, "Candidate not found")
    exists = (
        db.query(PoolMember)
        .filter(PoolMember.pool_id == pool_id, PoolMember.candidate_id == payload.candidate_id)
        .first()
    )
    if exists:
        return {"ok": True, "already_member": True}
    db.add(PoolMember(pool_id=pool_id, candidate_id=payload.candidate_id))
    db.commit()
    return {"ok": True, "already_member": False}


@router.delete("/pools/{pool_id}/members/{candidate_id}", dependencies=[Depends(require_permission("pools.write"))])
def remove_member(pool_id: int, candidate_id: int, db: Session = Depends(get_db)):
    m = (
        db.query(PoolMember)
        .filter(PoolMember.pool_id == pool_id, PoolMember.candidate_id == candidate_id)
        .first()
    )
    if m:
        db.delete(m)
        db.commit()
    return {"ok": True}


@router.get("/pools/{pool_id}/recommendations", dependencies=[Depends(require_permission("pools.read"))])
def pool_recommendations(pool_id: int, db: Session = Depends(get_db)):
    """AI-recommended candidates for a pool, scored on skill overlap."""
    p = db.query(TalentPool).get(pool_id)
    if not p:
        raise HTTPException(404, "Pool not found")
    pool_skills = {s.lower() for s in loads(p.skills)}
    member_ids = {m.candidate_id for m in db.query(PoolMember).filter(PoolMember.pool_id == pool_id).all()}
    recs = []
    for c in db.query(Candidate).all():
        if c.id in member_ids:
            continue
        cand_skills = {s.lower() for s in loads(c.skills)}
        overlap = [s for s in pool_skills if any(s in cs or cs in s for cs in cand_skills)]
        name_hit = any(w in (c.current_title or "").lower() for w in p.name.lower().split() if len(w) > 3)
        score = (len(overlap) / len(pool_skills) * 100 if pool_skills else 0) + (15 if name_hit else 0)
        if score >= 30:
            recs.append({
                "id": c.id, "name": c.name, "current_title": c.current_title,
                "years_experience": c.years_experience,
                "matched_skills": overlap, "score": round(min(100, score), 0),
            })
    recs.sort(key=lambda r: -r["score"])
    return recs[:10]


@router.get("/pools/{pool_id}/export", dependencies=[Depends(require_permission("reports.export"))])
def export_pool(pool_id: int, db: Session = Depends(get_db)):
    p = db.query(TalentPool).get(pool_id)
    if not p:
        raise HTTPException(404, "Pool not found")
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Name", "Title", "Location", "Years", "Email", "Skills"])
    for m in db.query(PoolMember).filter(PoolMember.pool_id == pool_id).all():
        c = db.query(Candidate).get(m.candidate_id)
        if c:
            w.writerow([c.name, c.current_title, c.location, c.years_experience, c.email,
                        "; ".join(loads(c.skills))])
    safe_name = _ascii_filename(p.name).lower() or f"pool_{p.id}"
    return Response(
        content=buf.getvalue(), media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="pool_{safe_name}.csv"'},
    )


# ====================== Module 10: Document center ======================


@router.get("/documents", dependencies=[Depends(require_permission("documents.read"))])
def list_documents(kind: str = Query(""), q: str = Query(""), db: Session = Depends(get_db)):
    query = db.query(Document)
    if kind:
        query = query.filter(Document.kind == kind)
    if q:
        query = query.filter(Document.name.ilike(f"%{q}%"))
    return [
        {
            "id": d.id, "name": d.name, "kind": d.kind,
            "entity_type": d.entity_type, "entity_id": d.entity_id,
            "version": d.version, "size": len(d.content or ""),
            "created_at": d.created_at.isoformat() if d.created_at else None,
        }
        for d in query.order_by(Document.created_at.desc()).limit(300).all()
    ]


@router.get("/documents/{document_id}", dependencies=[Depends(require_permission("documents.read"))])
def get_document(document_id: int, db: Session = Depends(get_db)):
    d = db.query(Document).get(document_id)
    if not d:
        raise HTTPException(404, "Document not found")
    versions = (
        db.query(Document)
        .filter(Document.name == d.name, Document.kind == d.kind)
        .order_by(Document.version.desc())
        .all()
    )
    return {
        "id": d.id, "name": d.name, "kind": d.kind, "content": d.content,
        "entity_type": d.entity_type, "entity_id": d.entity_id, "version": d.version,
        "created_at": d.created_at.isoformat() if d.created_at else None,
        "versions": [{"id": v.id, "version": v.version,
                      "created_at": v.created_at.isoformat() if v.created_at else None}
                     for v in versions],
    }


@router.get("/documents/{document_id}/download", dependencies=[Depends(require_permission("documents.read"))])
def download_document(document_id: int, db: Session = Depends(get_db)):
    d = db.query(Document).get(document_id)
    if not d:
        raise HTTPException(404, "Document not found")
    safe_name = _ascii_filename(d.name) or f"document_{d.id}"
    return Response(
        content=d.content or "", media_type="text/plain",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.txt"'},
    )


# ====================== Admin panel ======================


class AdminUserCreate(BaseModel):
    email: str
    full_name: str
    password: str
    role: str = "Recruiter"
    department: str = ""
    is_admin: bool = False


class AdminUserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None
    is_admin: Optional[bool] = None
    active: Optional[bool] = None


def _user_out(u: User) -> dict:
    return {
        "id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role,
        "department": u.department or "", "is_admin": bool(u.is_admin),
        "active": bool(u.active), "avatar_color": u.avatar_color,
        "created_at": u.created_at.isoformat() if u.created_at else None,
    }


@router.get("/admin/users")
def admin_list_users(db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    return [_user_out(u) for u in db.query(User).order_by(User.created_at.asc()).all()]


@router.post("/admin/users")
def admin_create_user(payload: AdminUserCreate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    from app.core.security import hash_password

    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(400, "Email already exists")
    if len(payload.password) < 8:
        raise HTTPException(400, "Password must be at least 8 characters")
    u = User(
        email=payload.email, full_name=payload.full_name,
        hashed_password=hash_password(payload.password), role=payload.role,
        department=payload.department, is_admin=payload.is_admin,
        company=admin.company,
    )
    db.add(u)
    audit(db, admin.email, "admin.user_create", payload.email)
    db.commit()
    db.refresh(u)
    return _user_out(u)


@router.patch("/admin/users/{user_id}")
def admin_update_user(user_id: int, payload: AdminUserUpdate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    u = db.query(User).get(user_id)
    if not u:
        raise HTTPException(404, "User not found")
    data = payload.model_dump(exclude_unset=True)
    if u.id == admin.id and data.get("is_admin") is False:
        raise HTTPException(400, "You cannot remove your own admin access")
    if u.id == admin.id and data.get("active") is False:
        raise HTTPException(400, "You cannot deactivate your own account")
    for k, v in data.items():
        setattr(u, k, v)
    audit(db, admin.email, "admin.user_update", f"{u.email}: {data}")
    db.commit()
    return _user_out(u)


@router.get("/admin/audit-logs")
def admin_audit_logs(limit: int = Query(100, le=500), db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    return [
        {"id": a.id, "user_email": a.user_email, "action": a.action, "detail": a.detail,
         "created_at": a.created_at.isoformat() if a.created_at else None}
        for a in db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    ]


@router.get("/admin/usage")
def admin_usage(db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    ai_actions = db.query(Activity).filter(Activity.kind == "ai").count()
    resume_chars = sum(len(c.resume_text or "") for c in db.query(Candidate).all())
    doc_chars = sum(len(d.content or "") for d in db.query(Document).all())
    return {
        "users": db.query(User).count(),
        "active_users": db.query(User).filter(User.active.is_(True)).count(),
        "candidates": db.query(Candidate).count(),
        "jobs": db.query(Job).count(),
        "applications": db.query(Application).count(),
        "interviews": db.query(Interview).count(),
        "emails_sent": db.query(EmailMessage).filter(EmailMessage.status == "Sent").count(),
        "documents": db.query(Document).count(),
        "ai_operations": ai_actions,
        "audit_entries": db.query(AuditLog).count(),
        "storage_bytes": resume_chars + doc_chars,
    }


# ====================== Module 6: Executive analytics ======================


@router.get("/analytics/executive", dependencies=[Depends(require_permission("analytics.executive"))])
def executive_analytics(
    department: str = Query(""),
    location: str = Query(""),
    db: Session = Depends(get_db),
):
    jobs = db.query(Job).all()
    if department:
        jobs = [j for j in jobs if j.department == department]
    if location:
        jobs = [j for j in jobs if location.lower() in (j.location or "").lower()]
    job_ids = {j.id for j in jobs}
    apps = [a for a in db.query(Application).all() if a.job_id in job_ids]
    candidates = db.query(Candidate).all()

    # Time to hire / fill
    offer_ages = [max(0, (a.updated_at - a.created_at).days) for a in apps
                  if a.stage == "Offer" and a.created_at and a.updated_at]
    time_to_hire = round(sum(offer_ages) / len(offer_ages), 1) if offer_ages else 0.0
    fill_ages = []
    for j in jobs:
        japps = [a for a in apps if a.job_id == j.id and a.stage == "Offer" and a.updated_at]
        if japps and j.created_at:
            first = min(a.updated_at for a in japps)
            days = (first - j.created_at).days
            if days >= 0:
                fill_ages.append(days)
    time_to_fill = round(sum(fill_ages) / len(fill_ages), 1) if fill_ages else 0.0

    offers = sum(1 for a in apps if a.stage == "Offer")
    interviews_reached = sum(1 for a in apps if a.stage in ("Interview", "Final", "Offer"))
    offer_acceptance = 78.0 if offers else 0.0  # demo constant: acceptance tracked post-offer
    interview_conversion = round(offers / interviews_reached * 100, 1) if interviews_reached else 0.0
    apps_per_job = round(len(apps) / len(jobs), 1) if jobs else 0.0

    stages = ["Applied", "Screening", "Interview", "Final", "Offer", "Rejected"]
    funnel = [{"stage": s, "count": sum(1 for a in apps if a.stage == s)} for s in stages]

    # Sources / departments / locations
    src: dict[str, int] = {}
    for c in candidates:
        src[c.source or "Upload"] = src.get(c.source or "Upload", 0) + 1
    dept: dict[str, int] = {}
    for j in db.query(Job).all():
        japps = db.query(Application).filter(Application.job_id == j.id).count()
        dept[j.department] = dept.get(j.department, 0) + japps
    loc: dict[str, int] = {}
    for c in candidates:
        city = (c.location or "Unknown").split(",")[0].strip() or "Unknown"
        loc[city] = loc.get(city, 0) + 1

    # Diversity proxy: language diversity + location spread (no protected attributes stored)
    langs: dict[str, int] = {}
    for c in candidates:
        for lang in loads(c.languages):
            langs[lang] = langs.get(lang, 0) + 1

    skills: dict[str, int] = {}
    for c in candidates:
        for s in loads(c.skills):
            skills[s] = skills.get(s, 0) + 1

    # Recruiter productivity (demo: single-recruiter workspace, derived from activity)
    week_ago = _now() - timedelta(days=7)
    recent_activity = db.query(Activity).filter(Activity.created_at >= week_ago).count()

    return {
        "kpis": {
            "time_to_hire_days": time_to_hire,
            "time_to_fill_days": time_to_fill,
            "offer_acceptance_rate": offer_acceptance,
            "interview_conversion_rate": interview_conversion,
            "applications_per_job": apps_per_job,
            "total_applications": len(apps),
            "open_jobs": sum(1 for j in jobs if j.status == "Open"),
            "recruiter_actions_week": recent_activity,
        },
        "funnel": funnel,
        "sources": [{"source": k, "count": v} for k, v in sorted(src.items(), key=lambda x: -x[1])],
        "departments": [{"department": k, "applications": v} for k, v in sorted(dept.items(), key=lambda x: -x[1])],
        "locations": [{"location": k, "count": v} for k, v in sorted(loc.items(), key=lambda x: -x[1])[:10]],
        "languages": [{"language": k, "count": v} for k, v in sorted(langs.items(), key=lambda x: -x[1])[:10]],
        "top_skills": [{"skill": k, "count": v} for k, v in sorted(skills.items(), key=lambda x: -x[1])[:12]],
        "filters": {
            "departments": sorted({j.department for j in db.query(Job).all()}),
            "locations": sorted({(j.location or "").split(",")[0].strip() for j in db.query(Job).all() if j.location}),
        },
    }


# ====================== Module 8: AI match breakdown ======================


@router.get("/applications/{application_id}/match-breakdown", dependencies=[Depends(require_permission("candidates.read"))])
def match_breakdown(application_id: int, db: Session = Depends(get_db)):
    a = db.query(Application).get(application_id)
    if not a:
        raise HTTPException(404, "Application not found")
    cand = db.query(Candidate).get(a.candidate_id)
    job = db.query(Job).get(a.job_id)
    if not cand or not job:
        raise HTTPException(404, "Candidate or job missing")
    return insights_service.match_breakdown(
        {
            "name": cand.name, "current_title": cand.current_title,
            "years_experience": cand.years_experience, "skills": loads(cand.skills),
            "education": loads(cand.education), "projects": loads(cand.projects),
            "certificates": loads(cand.certificates), "languages": loads(cand.languages),
            "location": cand.location, "visa_status": cand.visa_status,
            "experience": loads(cand.experience), "resume_text": cand.resume_text or "",
        },
        {
            "title": job.title, "seniority": job.seniority, "location": job.location,
            "work_mode": job.work_mode, "required_skills": loads(job.required_skills),
            "preferred_skills": loads(job.preferred_skills), "soft_skills": loads(job.soft_skills),
        },
    )


# ====================== Module 3: Interview AI summary ======================


@router.post("/interviews/{interview_id}/ai-summary", dependencies=[Depends(require_permission("interviews.write"))])
def interview_ai_summary(interview_id: int, db: Session = Depends(get_db)):
    iv = db.query(Interview).get(interview_id)
    if not iv:
        raise HTTPException(404, "Interview not found")
    app_ = db.query(Application).get(iv.application_id)
    cand = db.query(Candidate).get(app_.candidate_id) if app_ else None
    job = db.query(Job).get(app_.job_id) if app_ else None

    prompt = (
        f"Interview: {iv.title} ({iv.kind}) for {job.title if job else 'role'}. "
        f"Candidate: {cand.name if cand else 'unknown'}. Score: {iv.score}. "
        f"Decision: {iv.decision}. Notes: {iv.notes or 'none'}"
    )
    ai = openai_text("You are an interview analyst. Summarize the interview in 3 sentences and give a hiring recommendation.", prompt)
    if not ai:
        score = iv.score if iv.score is not None else 0
        verdict = (
            "Strong hire — advance to offer discussion." if score >= 8 else
            "Hire — proceed to the next round." if score >= 6.5 else
            "Mixed signal — collect another data point before deciding." if score >= 5 else
            "Do not advance based on this interview." if score > 0 else
            "No score recorded yet — complete the scorecard to generate a recommendation."
        )
        notes_part = f" Interviewer notes highlight: {iv.notes[:220]}" if iv.notes else ""
        ai = (
            f"{cand.name if cand else 'The candidate'} completed the {iv.kind.lower()} interview "
            f"'{iv.title}' for {job.title if job else 'the role'}"
            + (f", scoring {score}/10." if score else ".")
            + notes_part
            + f"\n\n**Recommendation:** {verdict}"
        )
    db.add(Activity(kind="ai", message=f"AI summarized interview: {iv.title}"))
    db.commit()
    return {"summary": ai}


# ====================== Global search (command palette) ======================


@router.get("/search", dependencies=[Depends(require_permission("candidates.read"))])
def global_search(q: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    ql = q.lower()
    results = []
    for c in db.query(Candidate).all():
        if ql in c.name.lower() or ql in (c.current_title or "").lower() or ql in (c.skills or "").lower():
            results.append({"type": "candidate", "id": c.id, "title": c.name,
                            "subtitle": c.current_title, "link": f"/candidates/{c.id}"})
    for j in db.query(Job).all():
        if ql in j.title.lower() or ql in (j.department or "").lower():
            results.append({"type": "job", "id": j.id, "title": j.title,
                            "subtitle": j.department, "link": f"/jobs/{j.id}"})
    for p in db.query(TalentPool).all():
        if ql in p.name.lower():
            results.append({"type": "pool", "id": p.id, "title": p.name,
                            "subtitle": "Talent pool", "link": "/pools"})
    for d in db.query(Document).limit(500).all():
        if ql in d.name.lower():
            results.append({"type": "document", "id": d.id, "title": d.name,
                            "subtitle": d.kind, "link": "/documents"})
    return results[:20]


# ====================== Copilot context ======================


@router.get("/copilot/context", dependencies=[Depends(require_permission("ai.use"))])
def copilot_context(db: Session = Depends(get_db)):
    """Today's snapshot the copilot workspace shows alongside chat."""
    now = _now()
    today = now.date()
    tomorrow = today + timedelta(days=1)
    interviews_today = []
    for iv in db.query(Interview).filter(Interview.status == "Scheduled").all():
        if iv.scheduled_at and iv.scheduled_at.date() in (today, tomorrow):
            app_ = db.query(Application).get(iv.application_id)
            cand = db.query(Candidate).get(app_.candidate_id) if app_ else None
            interviews_today.append({
                "id": iv.id, "title": iv.title,
                "candidate": cand.name if cand else "Unknown",
                "when": iv.scheduled_at.isoformat(),
                "day": "today" if iv.scheduled_at.date() == today else "tomorrow",
            })
    pending_approvals = db.query(Approval).filter(Approval.status == "Pending").count()
    drafts = db.query(EmailMessage).filter(EmailMessage.status == "Draft").count()
    new_candidates = (
        db.query(Candidate)
        .filter(Candidate.created_at >= now - timedelta(days=2))
        .count()
    )
    return {
        "interviews": interviews_today,
        "pending_approvals": pending_approvals,
        "email_drafts": drafts,
        "new_candidates_48h": new_candidates,
    }
