"""V2.0 enterprise demo data: 50+ jobs, 500+ candidates, interviews, emails,
comments, approvals, pools, documents, notifications, users, audit history.

Idempotent: runs once (skips when talent pools already exist)."""

import json
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.security import hash_password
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
    Notification,
    PoolMember,
    TalentPool,
    User,
)
from app.services import ai_service

rng = random.Random(42)


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


FIRST = ["James", "Olivia", "Liam", "Emma", "Noah", "Ava", "Ethan", "Sophia", "Lucas", "Mia",
         "Mateo", "Isabella", "Leon", "Hannah", "Felix", "Clara", "Jonas", "Lea", "Louis", "Emilia",
         "Hugo", "Alice", "Arthur", "Chloe", "Marco", "Giulia", "Luca", "Sofia", "Diego", "Lucia",
         "Aiden", "Priya", "Rohan", "Ananya", "Arjun", "Zara", "Omar", "Layla", "Yusuf", "Amina",
         "Kenji", "Sakura", "Hiro", "Yuna", "Minjun", "Seo-yeon", "Wei", "Xin", "Adebayo", "Chioma"]
LAST = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Martinez",
        "Muller", "Schmidt", "Schneider", "Fischer", "Weber", "Wagner", "Becker", "Hoffmann",
        "Dubois", "Moreau", "Laurent", "Rossi", "Ferrari", "Ricci", "Silva", "Santos", "Costa",
        "Kowalski", "Nowak", "Ivanov", "Petrov", "Yamamoto", "Tanaka", "Kim", "Park", "Chen",
        "Wang", "Singh", "Patel", "Sharma", "Ahmed", "Hassan", "Ali", "Okafor", "Mensah", "Osei"]

CITIES = ["Berlin, Germany", "London, UK", "Amsterdam, Netherlands", "Paris, France",
          "Madrid, Spain", "Lisbon, Portugal", "Warsaw, Poland", "Dublin, Ireland",
          "Stockholm, Sweden", "Munich, Germany", "Edinburgh, Scotland", "Glasgow, Scotland",
          "Zurich, Switzerland", "Vienna, Austria", "Copenhagen, Denmark", "Barcelona, Spain",
          "Prague, Czechia", "Milan, Italy", "Manchester, UK", "Hamburg, Germany"]

ROLES = {
    "Data Engineer": (["Python", "SQL", "Airflow", "Spark", "ETL", "Data Modeling", "dbt", "Snowflake", "Kafka", "AWS"], "Data"),
    "Frontend Engineer": (["React", "TypeScript", "JavaScript", "CSS", "HTML", "Next.js", "Tailwind", "GraphQL"], "Engineering"),
    "Backend Engineer": (["Python", "FastAPI", "SQL", "REST", "Microservices", "Docker", "Redis", "PostgreSQL"], "Engineering"),
    "Full Stack Developer": (["React", "TypeScript", "Node.js", "SQL", "REST", "Docker", "AWS"], "Engineering"),
    "Machine Learning Engineer": (["Python", "Machine Learning", "PyTorch", "Deep Learning", "NLP", "SQL", "Docker"], "Data"),
    "DevOps Engineer": (["Kubernetes", "Docker", "Terraform", "CI/CD", "Linux", "AWS", "Go"], "Infrastructure"),
    "Data Scientist": (["Python", "Machine Learning", "SQL", "Pandas", "NumPy", "Scikit-learn", "Tableau"], "Data"),
    "Product Manager": (["Product Management", "Agile", "Jira", "SQL", "Figma"], "Product"),
    "QA Engineer": (["JavaScript", "TypeScript", "CI/CD", "Git", "REST"], "Engineering"),
    "Cloud Architect": (["AWS", "Azure", "GCP", "Terraform", "Kubernetes", "Microservices"], "Infrastructure"),
    "Data Analyst": (["SQL", "Excel", "Tableau", "Power BI", "Python"], "Data"),
    "Mobile Engineer": (["Swift", "Kotlin", "TypeScript", "REST", "CI/CD"], "Engineering"),
    "Security Engineer": (["Linux", "Python", "AWS", "Kubernetes", "CI/CD"], "Infrastructure"),
    "AI Engineer": (["Python", "Machine Learning", "NLP", "Deep Learning", "PyTorch", "TensorFlow"], "Data"),
    "Platform Engineer": (["Kubernetes", "Go", "Terraform", "Docker", "Linux", "CI/CD"], "Infrastructure"),
}

COMPANIES = ["Spotify", "Zalando", "Klarna", "Revolut", "Adyen", "Booking.com", "Delivery Hero",
             "N26", "Wise", "Monzo", "Datadog", "Elastic", "GitLab", "HelloFresh", "Bolt",
             "Personio", "Celonis", "UiPath", "Miro", "Figma", "Canva", "Stripe", "Shopify"]

UNIS = ["TU Berlin", "TU Munich", "ETH Zurich", "University of Edinburgh", "Imperial College London",
        "TU Delft", "KTH Stockholm", "Sorbonne", "Politecnico di Milano", "University of Warsaw",
        "Trinity College Dublin", "University of Amsterdam", "IIT Madras", "University of Glasgow"]

DEGREES = ["B.Sc. Computer Science", "M.Sc. Computer Science", "B.Eng. Software Engineering",
           "M.Sc. Data Science", "B.Sc. Information Systems", "M.Sc. Artificial Intelligence",
           "B.Sc. Mathematics", "M.Eng. Electrical Engineering"]

SOURCES = ["Upload", "LinkedIn", "Referral", "Job Board", "Agency", "Career Site"]

TEMPLATES = [
    ("invitation", "Interview Invitation", "Interview invitation — {job}",
     "Dear {first_name},\n\nThank you for applying for the {job} position at {company}. We were impressed by your background and would love to invite you to a 60-minute interview.\n\nPlease reply with two or three time slots that suit you this week or next.\n\nBest regards,\n{sender}\n{company} Recruiting"),
    ("follow_up", "Follow Up", "Following up on your {job} application",
     "Dear {first_name},\n\nJust a quick note to let you know your application for {job} is still under active review. We expect to have an update for you within the next few days.\n\nThank you for your patience.\n\nBest regards,\n{sender}"),
    ("offer", "Offer Letter", "Your offer from {company} — {job}",
     "Dear {first_name},\n\nWe are delighted to offer you the position of {job} at {company}. The full terms are attached; we would love your response within five working days.\n\nWe can't wait to work with you.\n\nWarm regards,\n{sender}"),
    ("rejection", "Rejection", "Update on your application — {job}",
     "Dear {first_name},\n\nThank you for the time you invested in applying for {job}. After careful consideration we have decided to move forward with other candidates whose experience more closely matches our current needs.\n\nWe would be glad to keep your profile on file for future openings.\n\nBest regards,\n{sender}"),
    ("reminder", "Reminder", "Reminder: your interview for {job}",
     "Dear {first_name},\n\nA friendly reminder about your upcoming interview for {job}. Please make sure your setup works and have questions ready for us too.\n\nSee you soon!\n\n{sender}"),
    ("document_request", "Document Request", "Documents needed — {job} application",
     "Dear {first_name},\n\nTo progress your application for {job}, could you please send us: proof of right to work, and two professional references.\n\nA reply to this email is fine.\n\nThank you!\n{sender}"),
    ("thank_you", "Thank You", "Thank you for interviewing with {company}",
     "Dear {first_name},\n\nThank you for taking the time to interview for {job} today. The team really enjoyed the conversation. We will be in touch with next steps within a few days.\n\nBest regards,\n{sender}"),
]

POOLS = [
    ("Python Developers", ["Python", "FastAPI", "Django"]),
    ("Data Engineers", ["Python", "SQL", "Airflow", "Spark", "ETL"]),
    ("AI Engineers", ["Machine Learning", "Deep Learning", "NLP", "PyTorch"]),
    ("Frontend", ["React", "TypeScript", "CSS", "Next.js"]),
    ("Backend", ["Python", "REST", "Microservices", "SQL"]),
    ("Graduates", []),
    ("DevOps & Platform", ["Kubernetes", "Terraform", "Docker", "CI/CD"]),
    ("Product & Analytics", ["Product Management", "SQL", "Tableau"]),
]

COMMENT_BODIES = [
    "Really strong portfolio — @Elena please take a look before Friday.",
    "Spoke on the phone, great communicator. Moving to screening.",
    "Salary expectations are at the top of our band; flagging for @Alex.",
    "Take-home submission was excellent. Recommend fast-tracking.",
    "Second interviewer had concerns about system design depth.",
    "Visa sponsorship needed — checked with legal, we can support it.",
    "Referred by the platform team; strong internal signal.",
    "CV shows a 1-year gap in 2024 — asked, was parental leave. Non-issue.",
]


def _resume_text(name: str, role: str, skills: list[str], company: str, years: float) -> str:
    return (
        f"{name}\n{role} — {company}\n\n"
        f"PROFILE\nExperienced {role.lower()} with {years:.0f} years across product companies. "
        f"Deep hands-on expertise in {', '.join(skills[:4])}.\n\n"
        f"SKILLS\n{', '.join(skills)}\n\n"
        f"EXPERIENCE\n{role} at {company} — led delivery of core systems, collaborated with "
        f"cross-functional stakeholders, mentored junior engineers, owned production reliability.\n"
    )


def seed_v2(db: Session) -> None:
    if db.query(TalentPool).count() > 0:
        return  # already seeded

    now = _now()

    # ---------- users: admin flag + hiring manager + extra recruiters ----------
    demo = db.query(User).filter(User.email == "demo@talentos.ai").first()
    if demo:
        demo.is_admin = True
    extra_users = [
        ("manager@talentos.ai", "Elena Fischer", "Hiring Manager", "Data", False),
        ("recruiter@talentos.ai", "Marcus Webb", "Recruiter", "Engineering", False),
        ("admin@talentos.ai", "Sofia Rossi", "HR Manager", "People", True),
    ]
    for email, name, role, dept, is_admin in extra_users:
        if not db.query(User).filter(User.email == email).first():
            db.add(User(
                email=email, full_name=name, role=role, department=dept,
                is_admin=is_admin, hashed_password=hash_password("demo1234"),
                company=demo.company if demo else "Nordwind Technologies GmbH",
                avatar_color=rng.choice(["#6366f1", "#0ea5e9", "#10b981", "#f59e0b"]),
            ))

    # ---------- email templates ----------
    for kind, name, subject, body in TEMPLATES:
        if not db.query(EmailTemplate).filter(EmailTemplate.kind == kind).first():
            db.add(EmailTemplate(kind=kind, name=name, subject=subject, body=body))
    db.flush()

    # ---------- jobs: top up to 50+ ----------
    existing_jobs = db.query(Job).count()
    new_jobs: list[Job] = []
    role_names = list(ROLES.keys())
    seniorities = ["Junior", "Mid", "Senior"]
    i = 0
    while existing_jobs + len(new_jobs) < 52:
        role = role_names[i % len(role_names)]
        skills, dept = ROLES[role]
        seniority = seniorities[i % 3]
        city = CITIES[i % len(CITIES)]
        factor = {"Junior": 0.7, "Mid": 1.0, "Senior": 1.3}[seniority]
        smin = int(60000 * factor // 1000 * 1000)
        smax = int(95000 * factor // 1000 * 1000)
        status = "Open" if i % 5 else "Closed"
        title = f"{seniority} {role}" if seniority != "Mid" else role
        new_jobs.append(Job(
            title=title, department=dept, location=city,
            work_mode=rng.choice(["Remote", "Hybrid", "Onsite"]),
            seniority=seniority, status=status,
            salary_min=smin, salary_max=smax, currency="EUR",
            hiring_manager=rng.choice(["Elena Fischer", "Marcus Webb", "Sofia Rossi", "Jan de Vries"]),
            summary=f"We are hiring a {title} to join our {dept} team in {city.split(',')[0]}.",
            required_skills=json.dumps(skills[:6]),
            preferred_skills=json.dumps(skills[6:10]),
            soft_skills=json.dumps(["Clear communication", "Ownership", "Collaboration"]),
            keywords=json.dumps(skills[:5] + [role]),
            created_at=now - timedelta(days=rng.randint(3, 120)),
        ))
        i += 1
    db.add_all(new_jobs)
    db.flush()

    all_jobs = db.query(Job).all()
    open_jobs = [j for j in all_jobs if j.status == "Open"]

    # ---------- candidates: top up to 500+ ----------
    existing = db.query(Candidate).count()
    target = 510
    used_names = {c.name for c in db.query(Candidate).all()}
    candidates: list[Candidate] = []
    n = 0
    while existing + len(candidates) < target:
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        if name in used_names:
            name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
            if name in used_names:
                n += 1
                name = f"{name.split()[0]} {rng.choice(LAST)}-{rng.choice(LAST)}"
        used_names.add(name)
        role = rng.choice(role_names)
        base_skills, _dept = ROLES[role]
        years = round(rng.uniform(0.5, 15), 1)
        n_skills = min(len(base_skills), rng.randint(4, 9))
        skills = rng.sample(base_skills, n_skills)
        company = rng.choice(COMPANIES)
        city = rng.choice(CITIES)
        grad_year = int(now.year - years - rng.randint(0, 3))
        level = "Senior " if years >= 8 else ("Junior " if years < 2.5 else "")
        title = f"{level}{role}"
        experience = [
            {"title": title, "company": company, "start": str(int(now.year - min(years, 4))),
             "end": "Present", "description": f"Core {role.lower()} work with {', '.join(skills[:3])}."},
        ]
        if years > 4:
            experience.append({
                "title": role, "company": rng.choice(COMPANIES), "start": str(int(now.year - years)),
                "end": str(int(now.year - 4)), "description": f"Built and operated systems using {skills[0]}."})
        profile = {
            "name": name, "current_title": title, "current_employer": company,
            "years_experience": years, "skills": skills,
            "education": [{"degree": rng.choice(DEGREES), "school": rng.choice(UNIS), "year": str(grad_year)}],
            "projects": [], "certificates": [], "github": "", "portfolio": "",
        }
        analysis = ai_service.analyze_candidate(profile, "")
        resume = _resume_text(name, title, skills, company, years)
        tags = []
        if years < 2.5:
            tags.append("Graduate")
        if rng.random() < 0.12:
            tags.append("High Priority")
        if rng.random() < 0.1:
            tags.append("Remote")
        if "Python" in skills and rng.random() < 0.3:
            tags.append("Python Expert")
        candidates.append(Candidate(
            name=name,
            email=f"{name.lower().replace(' ', '.').replace('--', '-')}@example.com",
            phone=f"+49 1{rng.randint(50, 79)} {rng.randint(1000000, 9999999)}",
            location=city, current_title=title, current_employer=company,
            years_experience=years,
            skills=json.dumps(skills),
            experience=json.dumps(experience),
            education=json.dumps(profile["education"]),
            projects=json.dumps([]), certificates=json.dumps([]),
            languages=json.dumps(rng.sample(["English", "German", "French", "Spanish", "Polish", "Italian", "Mandarin", "Hindi"], rng.randint(1, 3))),
            visa_status=rng.choice(["EU work permit", "UK citizen", "Needs sponsorship", ""]),
            resume_filename=f"{name.replace(' ', '_')}_CV.pdf",
            resume_text=resume,
            ai_summary=analysis["ai_summary"],
            strengths=json.dumps(analysis["strengths"]),
            weaknesses=json.dumps(analysis["weaknesses"]),
            recommended_interview=analysis["recommended_interview"],
            risk_analysis=analysis["risk_analysis"],
            source=rng.choice(SOURCES),
            tags=json.dumps(tags),
            created_at=now - timedelta(days=rng.randint(0, 180), hours=rng.randint(0, 23)),
        ))
    db.add_all(candidates)
    db.flush()

    # ---------- applications + interviews ----------
    stages_weighted = (["Applied"] * 5 + ["Screening"] * 3 + ["Interview"] * 2 +
                       ["Final"] + ["Offer"] + ["Rejected"] * 3)
    interviews: list[Interview] = []
    apps_created = 0
    for c in candidates:
        if rng.random() > 0.55:
            continue  # not everyone is in a pipeline
        cand_skills = json.loads(c.skills)
        # pick the best-matching open job by shared skills
        scored = []
        for j in open_jobs:
            req = set(json.loads(j.required_skills))
            overlap = len(req & set(cand_skills))
            if overlap:
                scored.append((overlap, j))
        if not scored:
            continue
        scored.sort(key=lambda x: -x[0])
        for _overlap, job in scored[: rng.randint(1, min(2, len(scored)))]:
            match = ai_service.compute_match(
                {"skills": cand_skills, "years_experience": c.years_experience,
                 "education": json.loads(c.education)},
                {"required_skills": json.loads(job.required_skills),
                 "preferred_skills": json.loads(job.preferred_skills),
                 "seniority": job.seniority},
            )
            stage = rng.choice(stages_weighted)
            created = c.created_at + timedelta(days=rng.randint(0, 5))
            app = Application(
                job_id=job.id, candidate_id=c.id, stage=stage, **match,
                created_at=created,
                updated_at=created + timedelta(days=rng.randint(1, 21)),
            )
            db.add(app)
            db.flush()
            apps_created += 1
            if stage in ("Interview", "Final", "Offer") and rng.random() < 0.8:
                sched = now + timedelta(days=rng.randint(-20, 14), hours=rng.randint(8, 17) - 8)
                done = sched < now
                interviews.append(Interview(
                    application_id=app.id,
                    title=f"{'Final round' if stage in ('Final', 'Offer') else 'Technical interview'} — {c.name.split()[0]}",
                    interviewer=rng.choice(["Elena Fischer", "Marcus Webb", "Priya Sharma", "Jan de Vries", "Sofia Rossi"]),
                    scheduled_at=sched, duration_minutes=rng.choice([45, 60, 90]),
                    kind=rng.choice(["Technical", "Behavioural", "Scenario"]),
                    status="Completed" if done else "Scheduled",
                    score=round(rng.uniform(4.5, 9.5), 1) if done else None,
                    decision=rng.choice(["Advance", "Hold", "Hire"]) if done else "Pending",
                    notes="Strong problem decomposition; verify production depth in next round." if done and rng.random() < 0.6 else "",
                ))
    db.add_all(interviews)
    db.flush()

    # ---------- comments + approvals ----------
    sample_cands = rng.sample(candidates, min(40, len(candidates)))
    authors = [("Alex Morgan", "HR Manager"), ("Elena Fischer", "Hiring Manager"), ("Marcus Webb", "Recruiter")]
    for c in sample_cands:
        for _ in range(rng.randint(1, 3)):
            author = rng.choice(authors)
            db.add(Comment(
                entity_type="candidate", entity_id=c.id,
                author_name=author[0], author_role=author[1],
                body=rng.choice(COMMENT_BODIES),
                mentions=json.dumps([]),
                created_at=now - timedelta(days=rng.randint(0, 20), hours=rng.randint(0, 20)),
            ))
    offer_apps = db.query(Application).filter(Application.stage.in_(["Final", "Offer"])).limit(12).all()
    for a in offer_apps:
        decided = rng.random() < 0.6
        db.add(Approval(
            application_id=a.id, kind="offer" if a.stage == "Offer" else "candidate",
            status=rng.choice(["Approved", "Rejected"]) if decided else "Pending",
            requested_by="Alex Morgan",
            decided_by="Elena Fischer" if decided else "",
            note="Approved within band." if decided else "",
            created_at=now - timedelta(days=rng.randint(0, 10)),
            decided_at=now - timedelta(days=rng.randint(0, 5)) if decided else None,
        ))

    # ---------- emails ----------
    tpl_map = {t.kind: t for t in db.query(EmailTemplate).all()}
    email_cands = rng.sample(candidates, min(60, len(candidates)))
    company = demo.company if demo else "Nordwind Technologies GmbH"
    for c in email_cands:
        kind = rng.choice(list(tpl_map.keys()))
        tpl = tpl_map[kind]
        sent = rng.random() < 0.8
        subject = tpl.subject.replace("{job}", c.current_title).replace("{company}", company)
        body = (tpl.body.replace("{first_name}", c.name.split()[0])
                .replace("{candidate}", c.name).replace("{job}", c.current_title)
                .replace("{company}", company).replace("{sender}", "Alex Morgan"))
        created = now - timedelta(days=rng.randint(0, 30))
        db.add(EmailMessage(
            candidate_id=c.id, to_email=c.email, template_kind=kind,
            subject=subject, body=body,
            status=rng.choice(["Sent", "Sent", "Opened"]) if sent else "Draft",
            sent_at=created + timedelta(minutes=5) if sent else None,
            created_at=created,
        ))

    # ---------- talent pools ----------
    for name, skills in POOLS:
        pool = TalentPool(
            name=name, skills=json.dumps(skills),
            description=f"Reusable pool of {name.lower()} sourced across all channels.",
        )
        db.add(pool)
        db.flush()
        members = []
        for c in candidates:
            cs = {s.lower() for s in json.loads(c.skills)}
            if name == "Graduates":
                if c.years_experience < 2.5:
                    members.append(c.id)
            elif skills and sum(1 for s in skills if s.lower() in cs) >= max(1, len(skills) // 2):
                members.append(c.id)
        for cid in rng.sample(members, min(len(members), rng.randint(8, 25))):
            db.add(PoolMember(pool_id=pool.id, candidate_id=cid))

    # ---------- documents ----------
    for j in all_jobs:
        db.add(Document(
            name=f"JD — {j.title}", kind="Job Description", entity_type="job", entity_id=j.id,
            content=f"{j.title}\n\n{j.summary}\n\nRequired: {', '.join(json.loads(j.required_skills))}",
            created_at=j.created_at,
        ))
    for c in rng.sample(candidates, min(80, len(candidates))):
        db.add(Document(
            name=f"CV — {c.name}", kind="CV", entity_type="candidate", entity_id=c.id,
            content=c.resume_text, created_at=c.created_at,
        ))
    for a in offer_apps[:6]:
        cand = db.query(Candidate).get(a.candidate_id)
        job = db.query(Job).get(a.job_id)
        if cand and job:
            for v in (1, 2):
                db.add(Document(
                    name=f"Offer Letter — {cand.name}", kind="Offer Letter",
                    entity_type="application", entity_id=a.id, version=v,
                    content=f"Offer letter v{v} for {cand.name}, {job.title}. Salary: EUR {job.salary_max:,}.",
                    created_at=now - timedelta(days=6 - v * 2),
                ))

    # ---------- notifications + audit ----------
    db.add(Notification(kind="candidate", title="Weekly digest ready",
                        body="Your weekly hiring summary has been generated.", link="/analytics",
                        priority="normal", created_at=now - timedelta(hours=6)))
    db.add(Notification(kind="offer", title="Offer approval pending",
                        body="An offer approval has been waiting for more than 3 days.", link="/portal",
                        priority="high", created_at=now - timedelta(hours=2)))
    for i, action in enumerate(["auth.login", "email.send", "approval.decide", "pool.create", "admin.user_update"]):
        db.add(AuditLog(user_email="demo@talentos.ai", action=action,
                        detail="seed history", created_at=now - timedelta(days=i)))

    db.add(Activity(kind="info", message="Workspace upgraded to TalentOS AI 2.0"))
    db.commit()
