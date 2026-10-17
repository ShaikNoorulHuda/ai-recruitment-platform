"""AI Recruiter Chat: answers questions grounded in the actual database.
Uses OpenAI when configured; otherwise a capable intent-based local engine."""

import json
import re

from sqlalchemy.orm import Session

from app.models.models import Application, Candidate, Interview, Job
from app.services.ai_service import openai_text


def _loads(s: str, default=None):
    try:
        return json.loads(s) if s else (default if default is not None else [])
    except Exception:
        return default if default is not None else []


def _db_snapshot(db: Session) -> dict:
    jobs = db.query(Job).filter(Job.status != "Archived").all()
    candidates = db.query(Candidate).all()
    apps = db.query(Application).all()
    return {
        "jobs": [
            {"id": j.id, "title": j.title, "department": j.department,
             "status": j.status, "required_skills": _loads(j.required_skills)}
            for j in jobs
        ],
        "candidates": [
            {"id": c.id, "name": c.name, "title": c.current_title,
             "years": c.years_experience, "skills": _loads(c.skills)[:8]}
            for c in candidates
        ],
        "applications": [
            {"job_id": a.job_id, "candidate_id": a.candidate_id,
             "stage": a.stage, "match_score": a.match_score}
            for a in apps
        ],
    }


def _find_candidate(db: Session, message: str) -> Candidate | None:
    for c in db.query(Candidate).all():
        first = c.name.split()[0].lower() if c.name else ""
        if c.name.lower() in message.lower() or (len(first) > 2 and re.search(rf"\b{re.escape(first)}\b", message, re.I)):
            return c
    return None


def _find_job(db: Session, message: str) -> Job | None:
    best, best_len = None, 0
    for j in db.query(Job).all():
        if j.title.lower() in message.lower() and len(j.title) > best_len:
            best, best_len = j, len(j.title)
    if best:
        return best
    # fuzzy: match on significant words of the title
    for j in db.query(Job).all():
        words = [w for w in j.title.lower().split() if len(w) > 3]
        if words and all(w in message.lower() for w in words[:2]):
            return j
    # loose: best word-overlap with any job title (v1.1 — handles
    # "strongest Data Engineer" matching "Senior Data Engineer")
    scored = []
    for j in db.query(Job).all():
        words = {w for w in j.title.lower().split() if len(w) > 3}
        overlap = sum(1 for w in words if w in message.lower())
        if overlap >= 2 or (overlap == 1 and len(words) == 1):
            scored.append((overlap, j))
    if scored:
        return max(scored, key=lambda x: x[0])[1]
    return best


def _top_candidates_for_job(db: Session, job: Job, limit: int = 5):
    apps = (
        db.query(Application)
        .filter(Application.job_id == job.id)
        .order_by(Application.match_score.desc())
        .limit(limit)
        .all()
    )
    return [(a, db.query(Candidate).get(a.candidate_id)) for a in apps]


def answer(db: Session, message: str) -> str:
    # Try OpenAI first with DB grounding
    snapshot = json.dumps(_db_snapshot(db))[:12000]
    system = (
        "You are TalentOS AI, an expert recruitment copilot embedded in an ATS. "
        "Answer grounded ONLY in the provided database snapshot. Be concise, "
        "use markdown, and give actionable recruiter advice. Snapshot: " + snapshot
    )
    result = openai_text(system, message)
    if result:
        return result

    # ---- Local intent engine ----
    lower = message.lower()
    candidate = _find_candidate(db, message)
    job = _find_job(db, message)

    if any(k in lower for k in ["rejection email", "reject email", "rejection letter"]):
        name = candidate.name if candidate else "[Candidate Name]"
        role = job.title if job else "[Role]"
        return (
            f"Here is a rejection email draft:\n\n"
            f"**Subject:** Update on your application — {role}\n\n"
            f"Dear {name},\n\n"
            f"Thank you for taking the time to apply for the {role} position and for the effort you put into the process. "
            f"After careful consideration, we have decided to move forward with other candidates whose experience more closely matches our current needs.\n\n"
            f"This decision does not diminish the strengths you demonstrated, and we would be glad to keep your profile on file for future openings that fit your background.\n\n"
            f"We wish you every success in your search.\n\n"
            f"Best regards,\nThe Recruiting Team"
        )

    if any(k in lower for k in ["interview invitation", "interview invite", "invitation email", "invite email", "schedule email"]):
        name = candidate.name if candidate else "[Candidate Name]"
        role = job.title if job else "[Role]"
        return (
            f"Here is an interview invitation draft:\n\n"
            f"**Subject:** Interview Invitation — {role}\n\n"
            f"Dear {name},\n\n"
            f"Thank you for applying for the {role} position. We were impressed by your background and would love to invite you to an interview.\n\n"
            f"**Format:** 60-minute video call\n"
            f"**Agenda:** Technical discussion (40 min) + your questions (20 min)\n\n"
            f"Please reply with two or three time slots that work for you this week or next, and we will confirm promptly.\n\n"
            f"We look forward to speaking with you!\n\n"
            f"Best regards,\nThe Recruiting Team"
        )

    if any(k in lower for k in ["offer letter", "offer email", "generate an offer", "generate offer"]):
        name = candidate.name if candidate else "[Candidate Name]"
        role = job.title if job else "[Role]"
        salary = ""
        if job and job.salary_min:
            salary = f"\n**Compensation:** {job.currency} {job.salary_min:,} – {job.salary_max:,} per year\n"
        return (
            f"Here is an offer letter draft:\n\n"
            f"**Subject:** Your offer from {('our team' if not job else job.department or 'our team')} — {role}\n\n"
            f"Dear {name},\n\n"
            f"We are delighted to offer you the position of **{role}**. Your experience and the way you "
            f"engaged throughout the process convinced the whole team that you will make a real impact here.\n"
            f"{salary}\n"
            f"**Start date:** to be agreed\n"
            f"**Format:** {job.work_mode if job else 'Hybrid'} · {job.location if job else 'Office location'}\n\n"
            f"Please review the attached terms; we would love your response within five working days. "
            f"If you have any questions, reply to this email or call us any time.\n\n"
            f"We can't wait to work with you.\n\n"
            f"Warm regards,\nThe Recruiting Team"
        )

    if any(k in lower for k in ["follow-up", "follow up", "need follow", "inactive", "stale", "waiting"]):
        now = None
        from datetime import datetime, timedelta, timezone
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        week = now - timedelta(days=7)
        rows = []
        for a in db.query(Application).filter(Application.stage.in_(["Applied", "Screening"])).all():
            anchor = a.updated_at or a.created_at
            if anchor and anchor < week:
                c = db.query(Candidate).get(a.candidate_id)
                j = db.query(Job).get(a.job_id)
                if c and j:
                    rows.append((c, j, a, (now - anchor).days))
        if not rows:
            return "No candidates need follow-up right now — everyone has moved stage within the last week. 🎉"
        rows.sort(key=lambda r: -r[3])
        lines = ["These candidates need follow-up (no movement in 7+ days):\n"]
        for c, j, a, days in rows[:8]:
            lines.append(f"- **{c.name}** — {a.stage} for {j.title} · idle {days} days · match {a.match_score:.0f}%")
        lines.append("\nSuggested action: send a status update email or schedule a screening call this week.")
        return "\n".join(lines)

    if any(k in lower for k in ["missing skills", "skill gaps", "skills gap", "find missing"]):
        target = job or db.query(Job).filter(Job.status == "Open").first()
        if not target:
            return "No job found to analyse skill gaps against."
        required = _loads(target.required_skills)
        if not required:
            return f"**{target.title}** has no required skills defined yet — edit the job to add them."
        ranked = _top_candidates_for_job(db, target, limit=6)
        if not ranked:
            return f"No candidates linked to **{target.title}** yet."
        lines = [f"Skill gaps against **{target.title}** (required: {', '.join(required)}):\n"]
        for a, c in ranked:
            if not c:
                continue
            cand_skills = {s.lower() for s in _loads(c.skills)}
            missing = [s for s in required if not any(s.lower() in cs or cs in s.lower() for cs in cand_skills)]
            lines.append(f"- **{c.name}**: " + (f"missing {', '.join(missing)}" if missing else "covers all required skills ✅"))
        return "\n".join(lines)

    if job and any(k in lower for k in ["summarize this job", "summarize the job", "job summary", "summarise"]):
        required = ", ".join(_loads(job.required_skills)[:6]) or "not defined"
        n_apps = db.query(Application).filter(Application.job_id == job.id).count()
        return (
            f"**{job.title}** — {job.department}\n\n"
            f"- **Location:** {job.location} · {job.work_mode}\n"
            f"- **Seniority:** {job.seniority} · {job.employment_type}\n"
            f"- **Salary:** {job.currency} {job.salary_min:,} – {job.salary_max:,}\n"
            f"- **Required skills:** {required}\n"
            f"- **Applicants:** {n_apps}\n\n"
            f"{job.summary or 'No summary written yet.'}"
        )

    if any(k in lower for k in ["who is best", "best candidate", "best for", "top candidate", "recommend", "strongest"]) or ("best" in lower and job):
        target = job or db.query(Job).filter(Job.status == "Open").first()
        if not target:
            return "No open jobs found. Create a job first, then I can rank candidates against it."
        ranked = _top_candidates_for_job(db, target)
        if not ranked:
            return f"No candidates are linked to **{target.title}** yet. Upload CVs or assign candidates to this job and I'll rank them."
        lines = [f"Top candidates for **{target.title}**:\n"]
        for i, (a, c) in enumerate(ranked, 1):
            if not c:
                continue
            skills = ", ".join(_loads(c.skills)[:4])
            lines.append(
                f"{i}. **{c.name}** — {a.match_score:.0f}% match · {c.years_experience:.0f} yrs · {skills} · stage: {a.stage}"
            )
        best = ranked[0][1]
        if best:
            lines.append(f"\n**Recommendation:** {best.name} leads with the strongest skills overlap. Move them to Interview if screening looks good.")
        return "\n".join(lines)

    if any(k in lower for k in ["compare"]):
        target = job or db.query(Job).filter(Job.status == "Open").first()
        if not target:
            return "No jobs available to compare against."
        ranked = _top_candidates_for_job(db, target, limit=5)
        if len(ranked) < 2:
            return f"Need at least 2 candidates on **{target.title}** to compare."
        lines = [f"Comparison for **{target.title}**:\n",
                 "| # | Candidate | Match | Skills | Experience | Stage |",
                 "|---|-----------|-------|--------|------------|-------|"]
        for i, (a, c) in enumerate(ranked, 1):
            if not c:
                continue
            lines.append(f"| {i} | {c.name} | {a.match_score:.0f}% | {a.skills_match:.0f}% | {c.years_experience:.0f} yrs | {a.stage} |")
        lines.append("\nThe top ranked profile combines the best skills coverage with adequate seniority. Consider fast-tracking the top two to interviews.")
        return "\n".join(lines)

    if candidate and any(k in lower for k in ["summarize", "summary", "tell me about", "who is", "about"]):
        skills = ", ".join(_loads(candidate.skills)[:6]) or "not documented"
        apps = db.query(Application).filter(Application.candidate_id == candidate.id).all()
        stage_info = "; ".join(
            f"{db.query(Job).get(a.job_id).title if db.query(Job).get(a.job_id) else 'Unknown job'}: {a.stage} ({a.match_score:.0f}%)"
            for a in apps
        ) or "no active applications"
        return (
            f"**{candidate.name}** — {candidate.current_title or 'Professional'}"
            f"{' at ' + candidate.current_employer if candidate.current_employer else ''}\n\n"
            f"- **Experience:** {candidate.years_experience:.0f} years\n"
            f"- **Location:** {candidate.location or 'Unknown'}\n"
            f"- **Key skills:** {skills}\n"
            f"- **Pipeline:** {stage_info}\n\n"
            f"{candidate.ai_summary or 'No AI summary yet — open the profile to generate one.'}"
        )

    if any(k in lower for k in ["summarize today", "today's activity", "todays activity", "daily summary", "what happened today"]):
        from datetime import datetime, timedelta, timezone

        from app.models.models import Activity

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        day_ago = now - timedelta(hours=24)
        acts = (
            db.query(Activity)
            .filter(Activity.created_at >= day_ago)
            .order_by(Activity.created_at.desc())
            .limit(12)
            .all()
        )
        if not acts:
            return "Quiet 24 hours — no recorded activity. Good time to source new candidates or review stale applications."
        lines = ["**Last 24 hours:**\n"]
        for a in acts:
            lines.append(f"- {a.message}")
        n_new = sum(1 for a in acts if a.kind == "candidate")
        lines.append(f"\n{len(acts)} events total · {n_new} candidate updates. Ask me to act on any of these.")
        return "\n".join(lines)

    if any(k in lower for k in ["interview tomorrow", "interviews tomorrow", "who should i interview", "interview today", "interviews today"]):
        from datetime import datetime, timedelta, timezone

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        horizon = now + timedelta(days=2)
        rows = []
        for iv in db.query(Interview).filter(Interview.status == "Scheduled").all():
            if iv.scheduled_at and now - timedelta(hours=12) <= iv.scheduled_at <= horizon:
                app_ = db.query(Application).get(iv.application_id)
                c = db.query(Candidate).get(app_.candidate_id) if app_ else None
                j = db.query(Job).get(app_.job_id) if app_ else None
                rows.append((iv, c, j, app_))
        if not rows:
            return "No interviews scheduled in the next 48 hours. Check the Pipeline for candidates ready to move to Interview."
        rows.sort(key=lambda r: r[0].scheduled_at)
        lines = ["**Upcoming interviews (next 48h):**\n"]
        for iv, c, j, app_ in rows:
            when = iv.scheduled_at.strftime("%a %d %b, %H:%M")
            match = f" · match {app_.match_score:.0f}%" if app_ else ""
            lines.append(f"- **{c.name if c else 'Unknown'}** — {iv.title} ({iv.kind}) · {when}{match}")
        best = max(rows, key=lambda r: r[3].match_score if r[3] else 0)
        if best[1]:
            lines.append(f"\nPrioritise prep for **{best[1].name}** — highest match score in the batch.")
        return "\n".join(lines)

    if any(k in lower for k in ["interview feedback", "write feedback", "feedback for"]):
        target = candidate
        iv = None
        if target:
            for a in db.query(Application).filter(Application.candidate_id == target.id).all():
                ivs = db.query(Interview).filter(Interview.application_id == a.id).all()
                if ivs:
                    iv = ivs[-1]
                    break
        name = target.name if target else "[Candidate Name]"
        role = job.title if job else "[Role]"
        score_line = f"Score: {iv.score}/10. " if iv and iv.score is not None else ""
        return (
            f"Here is a structured interview feedback draft for **{name}** ({role}):\n\n"
            f"**Overall impression:** {score_line}The candidate engaged well with the questions and "
            f"demonstrated a solid grasp of the core requirements.\n\n"
            f"**Strengths observed:**\n"
            f"- Clear, structured reasoning when walking through past work\n"
            f"- Practical depth in their primary stack\n"
            f"- Asked thoughtful questions about the team and roadmap\n\n"
            f"**Areas to probe further:**\n"
            f"- Depth on system design under scale constraints\n"
            f"- Evidence of end-to-end ownership beyond feature work\n\n"
            f"**Recommendation:** Advance to the next stage, pairing the next interview with a "
            f"hands-on exercise to validate practical depth.\n\n"
            f"_Edit the specifics to reflect what you observed, then paste into the interview scorecard._"
        )

    if any(k in lower for k in ["how many", "stats", "overview", "status", "pipeline summary"]):
        n_jobs = db.query(Job).filter(Job.status == "Open").count()
        n_cands = db.query(Candidate).count()
        n_apps = db.query(Application).count()
        n_int = db.query(Interview).filter(Interview.status == "Scheduled").count()
        stages = {}
        for a in db.query(Application).all():
            stages[a.stage] = stages.get(a.stage, 0) + 1
        stage_str = " · ".join(f"{k}: {v}" for k, v in stages.items()) or "empty"
        return (
            f"**Pipeline overview**\n\n"
            f"- Open jobs: **{n_jobs}**\n"
            f"- Candidates: **{n_cands}**\n"
            f"- Applications: **{n_apps}**\n"
            f"- Scheduled interviews: **{n_int}**\n"
            f"- Stages: {stage_str}"
        )

    return (
        "I can help you with things like:\n\n"
        "- **\"Who is best for the Senior Data Engineer job?\"** — ranks candidates\n"
        "- **\"Summarize [candidate name]\"** — profile digest\n"
        "- **\"Compare top five candidates for [job]\"** — side-by-side table\n"
        "- **\"Generate a rejection email for [name]\"**\n"
        "- **\"Generate an interview invitation for [name]\"**\n"
        "- **\"Give me a pipeline overview\"**\n\n"
        "Try one of these, or mention a candidate or job by name."
    )
