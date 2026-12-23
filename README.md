# AI Recruitment Platform (TalentOS AI)

An AI-assisted applicant tracking system: jobs, candidates, applications, interviews
and an AI recruiting assistant, with role-based access control and three product
editions (Lite, Pro, Enterprise) switched by configuration. Runs fully on your own
machine; AI features use a local Ollama model or a cloud provider.

## Architecture

```mermaid
flowchart LR
    UI["Next.js frontend<br/>React 19 · TypeScript"] -->|REST + JWT| API["FastAPI routers<br/>auth · jobs · candidates · interviews · chat"]
    API --> PLAT["Platform layer<br/>tiers · RBAC · plugins"]
    API --> SVC["Domain services<br/>AI · insights · chat"]
    SVC --> AI["AI provider abstraction<br/>Ollama · OpenAI · Anthropic · Gemini · Azure"]
    SVC --> DB[("SQLite<br/>SQLAlchemy")]
    SVC --> DOCS["CV parsing + export<br/>PyMuPDF · python-docx · fpdf2"]
    style AI fill:#0b5d63,color:#fff,stroke:#08454a
```

- Every request passes the platform middleware, which enforces the active edition and the user's role permissions.
- Business logic never calls a vendor SDK directly. All model calls go through one provider interface, so the AI backend can change without code changes.
- Full design notes: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Tools and technology

| Area | Technology |
|---|---|
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4, Radix UI, Zustand, React Hook Form + Zod, Recharts, Framer Motion |
| Backend | Python, FastAPI, Uvicorn, Pydantic Settings, SQLAlchemy, SQLite |
| AI / LLM | Pluggable providers: Ollama (local, e.g. `qwen2.5:7b`), OpenAI, Anthropic Claude, Google Gemini, Azure OpenAI; built-in rule engine fallback |
| Security | JWT auth (python-jose), bcrypt password hashing (passlib), role-based access control |
| Documents | PyMuPDF and python-docx for CV parsing, fpdf2 for PDF export |
| Testing | pytest, httpx |

## Quick start

```bat
setup.bat            :: one time: installs backend and frontend libraries
start-backend.bat    :: API on http://localhost:8000
start-frontend.bat   :: app on http://localhost:3000
```

Demo login: `demo@talentos.ai` / `demo1234`. Demo data is seeded on first start.

Optional local AI: install [Ollama](https://ollama.com) and run `ollama pull qwen2.5:7b`.

## Documentation

[User guide](docs/USER_GUIDE.md) · [API](docs/API.md) · [Database](docs/DATABASE.md) ·
[Permissions](docs/PERMISSIONS.md) · [Security](docs/SECURITY.md) · [Deployment](docs/DEPLOYMENT.md) ·
[Roadmap](docs/ROADMAP.md)

## Author

**Noorulhuda Shaik**, AI Engineer · [LinkedIn](https://www.linkedin.com/in/nooruls) · [GitHub](https://github.com/ShaikNoorulHuda)
