"""Seed the database with realistic demo data on first run."""

import json
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.models import (
    Activity,
    Application,
    Candidate,
    Interview,
    Job,
    TodoTask,
    User,
)
from app.services import ai_service


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


JOBS = [
    {
        "title": "Senior Data Engineer", "department": "Data", "location": "Berlin, Germany",
        "work_mode": "Hybrid", "seniority": "Senior", "salary_min": 95000, "salary_max": 130000,
        "currency": "EUR", "hiring_manager": "Elena Fischer", "status": "Open",
        "summary": "Own our data platform end-to-end: batch and streaming pipelines feeding analytics and ML across the company.",
        "required_skills": ["Python", "SQL", "Airflow", "Spark", "ETL", "Data Modeling"],
        "preferred_skills": ["dbt", "Snowflake", "Kafka", "AWS"],
        "soft_skills": ["Clear written communication", "Ownership mindset", "Cross-team collaboration"],
        "responsibilities": [
            "Design and operate batch and streaming data pipelines",
            "Model warehouse schemas consumed by analytics and ML teams",
            "Own data quality monitoring and incident response",
            "Partner with product teams on event instrumentation",
            "Mentor mid-level engineers on the data platform",
        ],
        "keywords": ["Data Engineering", "Airflow", "Spark", "Python", "Snowflake"],
        "days_ago": 21,
    },
    {
        "title": "Frontend Engineer (React)", "department": "Engineering", "location": "Remote (EU)",
        "work_mode": "Remote", "seniority": "Mid", "salary_min": 70000, "salary_max": 95000,
        "currency": "EUR", "hiring_manager": "Marcus Webb", "status": "Open",
        "summary": "Build delightful, fast product surfaces in React and TypeScript for our B2B SaaS platform.",
        "required_skills": ["React", "TypeScript", "CSS", "HTML", "JavaScript"],
        "preferred_skills": ["Next.js", "Tailwind", "GraphQL", "Figma"],
        "soft_skills": ["Design sensibility", "Product thinking", "Bias for action"],
        "responsibilities": [
            "Ship user-facing features in React and TypeScript",
            "Collaborate with design on component systems",
            "Improve Core Web Vitals and frontend performance",
            "Write meaningful tests and participate in code review",
        ],
        "keywords": ["React", "TypeScript", "Frontend", "Next.js"],
        "days_ago": 14,
    },
    {
        "title": "Machine Learning Engineer", "department": "Data", "location": "London, UK",
        "work_mode": "Hybrid", "seniority": "Senior", "salary_min": 90000, "salary_max": 135000,
        "currency": "GBP", "hiring_manager": "Priya Sharma", "status": "Open",
        "summary": "Take ML models from notebook to production: recommendation, ranking, and NLP systems at scale.",
        "required_skills": ["Python", "Machine Learning", "PyTorch", "SQL", "Docker"],
        "preferred_skills": ["NLP", "Deep Learning", "Kubernetes", "AWS"],
        "soft_skills": ["Research-to-production mindset", "Stakeholder communication"],
        "responsibilities": [
            "Train, evaluate, and deploy ML models to production",
            "Build feature pipelines and model monitoring",
            "Run A/B tests and quantify model impact",
            "Collaborate with data engineering on infrastructure",
        ],
        "keywords": ["Machine Learning", "PyTorch", "NLP", "MLOps"],
        "days_ago": 30,
    },
    {
        "title": "DevOps Engineer", "department": "Infrastructure", "location": "Amsterdam, Netherlands",
        "work_mode": "Hybrid", "seniority": "Mid", "salary_min": 75000, "salary_max": 100000,
        "currency": "EUR", "hiring_manager": "Jan de Vries", "status": "Open",
        "summary": "Keep our Kubernetes-based platform fast, safe, and boring. IaC everything.",
        "required_skills": ["Kubernetes", "Docker", "Terraform", "CI/CD", "Linux"],
        "preferred_skills": ["AWS", "Python", "Go"],
        "soft_skills": ["Calm under incident pressure", "Documentation habit"],
        "responsibilities": [
            "Operate and evolve our Kubernetes clusters",
            "Own CI/CD pipelines and developer tooling",
            "Drive infrastructure-as-code adoption with Terraform",
            "Participate in a humane on-call rotation",
        ],
        "keywords": ["DevOps", "Kubernetes", "Terraform", "SRE"],
        "days_ago": 10,
    },
    {
        "title": "Product Manager - Growth", "department": "Product", "location": "Remote (Global)",
        "work_mode": "Remote", "seniority": "Senior", "salary_min": 100000, "salary_max": 140000,
        "currency": "USD", "hiring_manager": "Sofia Rossi", "status": "Open",
        "summary": "Own the growth roadmap: activation, onboarding, and monetization experiments across the funnel.",
        "required_skills": ["Product Management", "SQL", "Agile", "Jira"],
        "preferred_skills": ["Tableau", "Figma", "Marketing"],
        "soft_skills": ["Data-driven decision making", "Executive communication"],
        "responsibilities": [
            "Own growth metrics and the experiment backlog",
            "Run discovery with customers and synthesize insights",
            "Prioritize ruthlessly with engineering and design",
            "Report outcomes to leadership monthly",
        ],
        "keywords": ["Product", "Growth", "Experimentation"],
        "days_ago": 7,
    },
    {
        "title": "Junior QA Engineer", "department": "Engineering", "location": "Warsaw, Poland",
        "work_mode": "Onsite", "seniority": "Junior", "salary_min": 35000, "salary_max": 50000,
        "currency": "EUR", "hiring_manager": "Marcus Webb", "status": "Archived",
        "summary": "Entry-level QA role focused on test automation for our web platform.",
        "required_skills": ["JavaScript", "Git", "REST"],
        "preferred_skills": ["TypeScript", "CI/CD"],
        "soft_skills": ["Attention to detail", "Curiosity"],
        "responsibilities": ["Write and maintain automated test suites", "Triage and reproduce bug reports"],
        "keywords": ["QA", "Testing", "Automation"],
        "days_ago": 60,
    },
]

CANDIDATES = [
    {
        "tags": ['High Priority', 'Data Engineer', 'Python Expert'], "name": "Amira Hassan", "email": "amira.hassan@gmail.com", "phone": "+49 176 5551 2340",
        "location": "Berlin", "current_title": "Senior Data Engineer", "current_employer": "Zalando",
        "years_experience": 8, "skills": ["Python", "SQL", "Airflow", "Spark", "dbt", "Snowflake", "AWS", "Kafka", "ETL", "Data Modeling"],
        "education": [{"degree": "M.Sc. Computer Science", "school": "TU Berlin", "year": "2017"}],
        "experience": [
            {"title": "Senior Data Engineer", "company": "Zalando", "start": "2021", "end": "Present", "description": "Led migration of 200+ batch jobs to Airflow; built streaming ingestion on Kafka handling 2B events/day."},
            {"title": "Data Engineer", "company": "Delivery Hero", "start": "2018", "end": "2021", "description": "Built the core warehouse on Snowflake with dbt; owned data quality SLAs."},
        ],
        "projects": [{"name": "open-lineage-viz", "description": "Open-source data lineage visualizer, 800+ GitHub stars."}],
        "certificates": ["AWS Certified Data Analytics - Specialty"],
        "languages": ["English", "Arabic", "German"],
        "github": "https://github.com/amirahassan", "linkedin": "https://linkedin.com/in/amira-hassan-data",
        "visa_status": "EU work permit", "target_jobs": [("Senior Data Engineer", "Interview")],
    },
    {
        "tags": ['Data Engineer', 'Remote'], "name": "Tomás Silva", "email": "tomas.silva@outlook.com", "phone": "+351 912 445 678",
        "location": "Lisbon", "current_title": "Data Engineer", "current_employer": "Farfetch",
        "years_experience": 5, "skills": ["Python", "SQL", "Airflow", "Spark", "AWS", "Docker", "ETL"],
        "education": [{"degree": "B.Sc. Information Systems", "school": "University of Lisbon", "year": "2019"}],
        "experience": [
            {"title": "Data Engineer", "company": "Farfetch", "start": "2021", "end": "Present", "description": "Owns pricing data pipelines; reduced pipeline failures 70% with better testing."},
            {"title": "Analytics Engineer", "company": "OLX Group", "start": "2019", "end": "2021", "description": "Built dbt models powering marketplace analytics."},
        ],
        "projects": [], "certificates": ["Databricks Certified Data Engineer Associate"],
        "languages": ["Portuguese", "English", "Spanish"],
        "github": "https://github.com/tomassilva", "linkedin": "https://linkedin.com/in/tomas-silva-data",
        "visa_status": "EU citizen", "target_jobs": [("Senior Data Engineer", "Screening")],
    },
    {
        "tags": ['Python Expert', 'Visa Required'], "name": "Yuki Tanaka", "email": "yuki.tanaka.dev@gmail.com", "phone": "+44 7700 900123",
        "location": "London", "current_title": "Machine Learning Engineer", "current_employer": "Monzo",
        "years_experience": 6, "skills": ["Python", "Machine Learning", "PyTorch", "NLP", "SQL", "Docker", "Kubernetes", "AWS"],
        "education": [{"degree": "M.Sc. Machine Learning", "school": "UCL", "year": "2019"}],
        "experience": [
            {"title": "ML Engineer", "company": "Monzo", "start": "2021", "end": "Present", "description": "Built transaction categorization models serving 8M customers; owns fraud-detection feature store."},
            {"title": "Data Scientist", "company": "Ocado Technology", "start": "2019", "end": "2021", "description": "Demand forecasting models for grocery fulfilment."},
        ],
        "projects": [{"name": "torch-tabnet-plus", "description": "Improved TabNet implementation for tabular ML."}],
        "certificates": [], "languages": ["Japanese", "English"],
        "github": "https://github.com/yukitanaka", "linkedin": "https://linkedin.com/in/yuki-tanaka-ml",
        "visa_status": "UK Skilled Worker visa", "target_jobs": [("Machine Learning Engineer", "Interview")],
    },
    {
        "tags": ['High Priority', 'Excellent Communication'], "name": "Lena Kowalski", "email": "lena.kowalski@proton.me", "phone": "+48 501 234 567",
        "location": "Warsaw", "current_title": "Frontend Developer", "current_employer": "Allegro",
        "years_experience": 4, "skills": ["React", "TypeScript", "JavaScript", "CSS", "HTML", "Next.js", "Tailwind", "GraphQL"],
        "education": [{"degree": "B.Eng. Computer Science", "school": "Warsaw University of Technology", "year": "2021"}],
        "experience": [
            {"title": "Frontend Developer", "company": "Allegro", "start": "2022", "end": "Present", "description": "Ships checkout experiences used by 20M monthly users; drove LCP improvement from 3.1s to 1.4s."},
            {"title": "Junior Frontend Developer", "company": "CD Projekt", "start": "2021", "end": "2022", "description": "Internal tools in React for game production teams."},
        ],
        "projects": [{"name": "ui-motion-kit", "description": "Framer Motion component library for dashboards."}],
        "certificates": [], "languages": ["Polish", "English"],
        "github": "https://github.com/lenakowalski", "linkedin": "https://linkedin.com/in/lena-kowalski-fe",
        "portfolio": "https://lenak.dev",
        "visa_status": "EU citizen", "target_jobs": [("Frontend Engineer (React)", "Final")],
    },
    {
        "tags": ['Remote'], "name": "Daniel Osei", "email": "daniel.osei@yahoo.com", "phone": "+44 7911 123456",
        "location": "Manchester", "current_title": "Full Stack Developer", "current_employer": "Booking.com",
        "years_experience": 7, "skills": ["React", "TypeScript", "Node.js", "SQL", "GraphQL", "Docker", "AWS", "Next.js"],
        "education": [{"degree": "B.Sc. Software Engineering", "school": "University of Manchester", "year": "2017"}],
        "experience": [
            {"title": "Full Stack Developer", "company": "Booking.com", "start": "2020", "end": "Present", "description": "Owns partner-facing dashboard; led migration from PHP monolith to Next.js."},
            {"title": "Software Engineer", "company": "Sky", "start": "2017", "end": "2020", "description": "Streaming platform web apps in React."},
        ],
        "projects": [], "certificates": ["AWS Certified Developer - Associate"],
        "languages": ["English"],
        "github": "https://github.com/danielosei", "linkedin": "https://linkedin.com/in/daniel-osei",
        "visa_status": "UK citizen", "target_jobs": [("Frontend Engineer (React)", "Interview")],
    },
    {
        "tags": ['High Priority', 'Urgent'], "name": "Ingrid Johansson", "email": "ingrid.johansson@gmail.com", "phone": "+46 70 123 45 67",
        "location": "Stockholm", "current_title": "DevOps Engineer", "current_employer": "Spotify",
        "years_experience": 6, "skills": ["Kubernetes", "Docker", "Terraform", "CI/CD", "Linux", "AWS", "Python", "Go"],
        "education": [{"degree": "M.Sc. Distributed Systems", "school": "KTH Royal Institute of Technology", "year": "2019"}],
        "experience": [
            {"title": "DevOps Engineer", "company": "Spotify", "start": "2021", "end": "Present", "description": "Platform team managing 40+ GKE clusters; built golden-path deployment tooling."},
            {"title": "Site Reliability Engineer", "company": "Klarna", "start": "2019", "end": "2021", "description": "On-call for payments infrastructure; 99.99% uptime."},
        ],
        "projects": [{"name": "tf-module-registry", "description": "Internal Terraform module registry, open-sourced."}],
        "certificates": ["CKA - Certified Kubernetes Administrator", "HashiCorp Terraform Associate"],
        "languages": ["Swedish", "English"],
        "github": "https://github.com/ingridj", "linkedin": "https://linkedin.com/in/ingrid-johansson-devops",
        "visa_status": "EU citizen", "target_jobs": [("DevOps Engineer", "Offer")],
    },
    {
        "tags": ['Visa Required'], "name": "Rajesh Kumar", "email": "rajesh.kumar.eng@gmail.com", "phone": "+91 98765 43210",
        "location": "Bangalore", "current_title": "Senior Software Engineer", "current_employer": "Flipkart",
        "years_experience": 9, "skills": ["Java", "Python", "SQL", "Kafka", "Microservices", "Docker", "Kubernetes", "AWS", "Spark"],
        "education": [{"degree": "B.Tech Computer Science", "school": "IIT Madras", "year": "2016"}],
        "experience": [
            {"title": "Senior Software Engineer", "company": "Flipkart", "start": "2019", "end": "Present", "description": "Order management systems processing 5M orders/day; led team of 4."},
            {"title": "Software Engineer", "company": "Paytm", "start": "2016", "end": "2019", "description": "Payments reconciliation pipelines."},
        ],
        "projects": [], "certificates": [],
        "languages": ["Hindi", "English", "Tamil"],
        "github": "https://github.com/rajeshkumar", "linkedin": "https://linkedin.com/in/rajesh-kumar-eng",
        "visa_status": "Requires visa sponsorship", "target_jobs": [("Senior Data Engineer", "Applied")],
    },
    {
        "tags": ['Excellent Communication'], "name": "Marta García", "email": "marta.garcia@icloud.com", "phone": "+34 612 345 678",
        "location": "Barcelona", "current_title": "Product Manager", "current_employer": "Glovo",
        "years_experience": 7, "skills": ["Product Management", "SQL", "Agile", "Jira", "Tableau", "Figma", "Scrum"],
        "education": [{"degree": "MBA", "school": "IESE Business School", "year": "2019"}, {"degree": "B.Sc. Economics", "school": "Universitat de Barcelona", "year": "2015"}],
        "experience": [
            {"title": "Product Manager - Growth", "company": "Glovo", "start": "2021", "end": "Present", "description": "Owned activation funnel; +18% signup-to-order conversion through 30+ experiments."},
            {"title": "Associate PM", "company": "Typeform", "start": "2019", "end": "2021", "description": "Onboarding and template gallery."},
        ],
        "projects": [], "certificates": ["Certified Scrum Product Owner"],
        "languages": ["Spanish", "English", "French"],
        "linkedin": "https://linkedin.com/in/marta-garcia-pm",
        "visa_status": "EU citizen", "target_jobs": [("Product Manager - Growth", "Interview")],
    },
    {
        "tags": ['Graduate', 'Python Expert'], "name": "Chen Wei", "email": "chen.wei.ml@gmail.com", "phone": "+44 7801 234567",
        "location": "London", "current_title": "Data Scientist", "current_employer": "DeepMind",
        "years_experience": 4, "skills": ["Python", "Machine Learning", "Deep Learning", "PyTorch", "TensorFlow", "NLP", "SQL", "Pandas"],
        "education": [{"degree": "Ph.D. Machine Learning", "school": "University of Cambridge", "year": "2022"}],
        "experience": [
            {"title": "Research Engineer", "company": "DeepMind", "start": "2022", "end": "Present", "description": "Applied research on retrieval-augmented language models."},
        ],
        "projects": [{"name": "rag-bench", "description": "Benchmark suite for RAG systems, used in 3 published papers."}],
        "certificates": [], "languages": ["Mandarin", "English"],
        "github": "https://github.com/chenwei-ml", "linkedin": "https://linkedin.com/in/chen-wei-ml",
        "visa_status": "UK Global Talent visa", "target_jobs": [("Machine Learning Engineer", "Screening")],
    },
    {
        "name": "Fatima Al-Rashid", "email": "fatima.alrashid@gmail.com", "phone": "+971 50 123 4567",
        "location": "Dubai", "current_title": "Frontend Engineer", "current_employer": "Careem",
        "years_experience": 3, "skills": ["React", "JavaScript", "TypeScript", "CSS", "HTML", "Vue"],
        "education": [{"degree": "B.Sc. Computer Science", "school": "American University of Sharjah", "year": "2022"}],
        "experience": [
            {"title": "Frontend Engineer", "company": "Careem", "start": "2022", "end": "Present", "description": "Rider app web views and internal ops dashboards."},
        ],
        "projects": [{"name": "arabic-ui-kit", "description": "RTL-first React component library."}],
        "certificates": [], "languages": ["Arabic", "English"],
        "github": "https://github.com/fatimaalrashid", "linkedin": "https://linkedin.com/in/fatima-alrashid",
        "visa_status": "Requires visa sponsorship for EU", "target_jobs": [("Frontend Engineer (React)", "Applied")],
    },
    {
        "name": "Piotr Nowak", "email": "piotr.nowak@wp.pl", "phone": "+48 600 111 222",
        "location": "Krakow", "current_title": "Junior DevOps Engineer", "current_employer": "Comarch",
        "years_experience": 2, "skills": ["Docker", "Linux", "CI/CD", "Python", "Git"],
        "education": [{"degree": "B.Sc. Computer Science", "school": "AGH University of Science and Technology", "year": "2023"}],
        "experience": [
            {"title": "Junior DevOps Engineer", "company": "Comarch", "start": "2023", "end": "Present", "description": "CI pipeline maintenance, Docker image hygiene, monitoring dashboards."},
        ],
        "projects": [], "certificates": [], "languages": ["Polish", "English"],
        "github": "https://github.com/piotrnowak",
        "visa_status": "EU citizen", "target_jobs": [("DevOps Engineer", "Applied")],
    },
    {
        "name": "Sarah Mitchell", "email": "sarah.mitchell@gmail.com", "phone": "+1 (415) 555-0142",
        "location": "New York", "current_title": "Senior Product Manager", "current_employer": "Stripe",
        "years_experience": 10, "skills": ["Product Management", "SQL", "Agile", "Tableau", "Jira", "Marketing"],
        "education": [{"degree": "B.A. Business Administration", "school": "NYU Stern", "year": "2014"}],
        "experience": [
            {"title": "Senior PM", "company": "Stripe", "start": "2020", "end": "Present", "description": "Billing platform growth; launched usage-based pricing adopted by 40k businesses."},
            {"title": "PM", "company": "Squarespace", "start": "2016", "end": "2020", "description": "Commerce checkout and payments."},
        ],
        "projects": [], "certificates": ["Pragmatic Institute PMC-III"],
        "languages": ["English"],
        "linkedin": "https://linkedin.com/in/sarah-mitchell-pm",
        "visa_status": "US citizen, open to relocation", "target_jobs": [("Product Manager - Growth", "Screening")],
    },
    {
        "name": "Ahmed Ben Ali", "email": "ahmed.benali@gmail.com", "phone": "+33 6 12 34 56 78",
        "location": "Paris", "current_title": "Backend Engineer", "current_employer": "BlaBlaCar",
        "years_experience": 5, "skills": ["Python", "FastAPI", "SQL", "PostgreSQL", "Redis", "Docker", "REST", "Microservices"],
        "education": [{"degree": "M.Sc. Software Engineering", "school": "EPITA", "year": "2020"}],
        "experience": [
            {"title": "Backend Engineer", "company": "BlaBlaCar", "start": "2021", "end": "Present", "description": "Trip search services in Python/FastAPI; 30k RPS at peak."},
            {"title": "Software Engineer", "company": "OVHcloud", "start": "2020", "end": "2021", "description": "Internal billing APIs."},
        ],
        "projects": [{"name": "fastapi-ratelimit", "description": "Redis-backed rate limiting middleware, 1.2k stars."}],
        "certificates": [], "languages": ["French", "Arabic", "English"],
        "github": "https://github.com/ahmedbenali", "linkedin": "https://linkedin.com/in/ahmed-ben-ali",
        "visa_status": "EU work permit", "target_jobs": [("Senior Data Engineer", "Applied"), ("DevOps Engineer", "Screening")],
    },
    {
        "name": "Emma Thompson", "email": "emma.thompson.qa@gmail.com", "phone": "+44 7555 987654",
        "location": "London", "current_title": "ML Engineer", "current_employer": "Faculty AI",
        "years_experience": 3, "skills": ["Python", "Machine Learning", "Scikit-learn", "SQL", "Pandas", "Docker"],
        "education": [{"degree": "M.Sc. Data Science", "school": "Imperial College London", "year": "2023"}],
        "experience": [
            {"title": "ML Engineer", "company": "Faculty AI", "start": "2023", "end": "Present", "description": "Client-facing ML consulting projects: forecasting, churn, NLP classification."},
        ],
        "projects": [], "certificates": [], "languages": ["English", "French"],
        "github": "https://github.com/emmathompson", "linkedin": "https://linkedin.com/in/emma-thompson-ml",
        "visa_status": "UK citizen", "target_jobs": [("Machine Learning Engineer", "Applied")],
    },
]


def seed(db: Session) -> None:
    if db.query(User).count() > 0:
        return

    demo = User(
        email="demo@talentos.ai",
        hashed_password=hash_password("demo1234"),
        full_name="Alex Morgan",
        role="HR Manager",
        company="Nordwind Technologies GmbH",
        avatar_color="#6366f1",
    )
    db.add(demo)

    now = _now()
    job_map: dict[str, Job] = {}
    for spec in JOBS:
        days = spec.pop("days_ago", 14)
        job = Job(
            title=spec["title"], department=spec["department"], location=spec["location"],
            work_mode=spec["work_mode"], seniority=spec["seniority"],
            salary_min=spec["salary_min"], salary_max=spec["salary_max"],
            currency=spec["currency"], hiring_manager=spec["hiring_manager"],
            status=spec["status"], summary=spec["summary"],
            required_skills=json.dumps(spec["required_skills"]),
            preferred_skills=json.dumps(spec["preferred_skills"]),
            soft_skills=json.dumps(spec["soft_skills"]),
            responsibilities=json.dumps(spec["responsibilities"]),
            keywords=json.dumps(spec["keywords"]),
            interview_questions=json.dumps([]),
            salary_suggestion=f"{spec['currency']} {spec['salary_min']:,} - {spec['salary_max']:,}",
            deadline=now + timedelta(days=random.randint(20, 60)),
            created_at=now - timedelta(days=days),
        )
        db.add(job)
        job_map[job.title] = job
    db.flush()

    rng = random.Random(42)
    for spec in CANDIDATES:
        targets = spec.pop("target_jobs", [])
        profile = {
            "name": spec["name"], "current_title": spec["current_title"],
            "current_employer": spec["current_employer"],
            "years_experience": spec["years_experience"],
            "skills": spec["skills"], "education": spec["education"],
            "projects": spec.get("projects", []),
            "certificates": spec.get("certificates", []),
            "github": spec.get("github", ""), "portfolio": spec.get("portfolio", ""),
        }
        analysis = ai_service.analyze_candidate(profile, "")
        cand = Candidate(
            name=spec["name"], email=spec["email"], phone=spec["phone"],
            location=spec["location"], current_title=spec["current_title"],
            current_employer=spec["current_employer"],
            years_experience=spec["years_experience"],
            skills=json.dumps(spec["skills"]),
            experience=json.dumps(spec["experience"]),
            education=json.dumps(spec["education"]),
            projects=json.dumps(spec.get("projects", [])),
            certificates=json.dumps(spec.get("certificates", [])),
            languages=json.dumps(spec.get("languages", [])),
            github=spec.get("github", ""), linkedin=spec.get("linkedin", ""),
            portfolio=spec.get("portfolio", ""), visa_status=spec.get("visa_status", ""),
            resume_filename=f"{spec['name'].replace(' ', '_')}_CV.pdf",
            ai_summary=analysis["ai_summary"],
            strengths=json.dumps(analysis["strengths"]),
            weaknesses=json.dumps(analysis["weaknesses"]),
            recommended_interview=analysis["recommended_interview"],
            risk_analysis=analysis["risk_analysis"],
            tags=json.dumps(spec.get("tags", [])),
            created_at=now - timedelta(days=rng.randint(1, 25)),
        )
        db.add(cand)
        db.flush()

        for job_title, stage in targets:
            job = job_map.get(job_title)
            if not job:
                continue
            match = ai_service.compute_match(
                {"skills": spec["skills"], "years_experience": spec["years_experience"],
                 "education": spec["education"]},
                {"required_skills": json.loads(job.required_skills),
                 "preferred_skills": json.loads(job.preferred_skills),
                 "seniority": job.seniority},
            )
            app_ = Application(
                job_id=job.id, candidate_id=cand.id, stage=stage,
                created_at=now - timedelta(days=rng.randint(1, 20)), **match,
            )
            db.add(app_)
            db.flush()

            if stage in ("Interview", "Final"):
                kit = ai_service.generate_interview_kit(
                    {"title": job.title, "required_skills": json.loads(job.required_skills)},
                    {"name": cand.name}, "Technical",
                )
                db.add(Interview(
                    application_id=app_.id,
                    title=f"{'Final round' if stage == 'Final' else 'Technical interview'} — {cand.name.split()[0]}",
                    interviewer=job.hiring_manager,
                    scheduled_at=now + timedelta(days=rng.randint(1, 7), hours=rng.choice([9, 11, 14, 16]) - now.hour),
                    duration_minutes=60, kind="Technical",
                    technical_questions=json.dumps(kit["technical_questions"]),
                    behavioural_questions=json.dumps(kit["behavioural_questions"]),
                    scenario_questions=json.dumps(kit["scenario_questions"]),
                    rubric=json.dumps(kit["rubric"]),
                ))

    tasks = [
        ("Review Amira Hassan's take-home assignment", "High", 1),
        ("Send offer letter draft to Ingrid Johansson", "High", 0),
        ("Screen 3 new applicants for Frontend Engineer", "Medium", 2),
        ("Sync with Elena Fischer on Data Engineer shortlist", "Medium", 1),
        ("Update careers page with PM Growth role", "Low", 4),
    ]
    for title, prio, days in tasks:
        db.add(TodoTask(title=title, priority=prio, due_date=now + timedelta(days=days)))

    events = [
        ("candidate", "Candidate added: Emma Thompson (Emma_Thompson_CV.pdf)", 0.2),
        ("pipeline", "Ingrid Johansson moved Final → Offer", 0.5),
        ("interview", "Interview scheduled: Yuki Tanaka for Machine Learning Engineer", 1),
        ("ai", "AI ranked 4 candidates for Senior Data Engineer", 1.5),
        ("job", "Job created: Product Manager - Growth", 2),
        ("pipeline", "Lena Kowalski moved Interview → Final", 3),
        ("candidate", "Candidate added: Ahmed Ben Ali (Ahmed_Ben_Ali_CV.pdf)", 4),
        ("job", "Job archived: Junior QA Engineer", 6),
    ]
    for kind, msg, days in events:
        db.add(Activity(kind=kind, message=msg, created_at=now - timedelta(days=days)))

    db.commit()
