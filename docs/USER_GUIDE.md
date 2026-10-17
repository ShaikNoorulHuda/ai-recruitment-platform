# TalentOS AI — Complete User Guide (No Technical Knowledge Needed)

This guide explains everything in plain language: how to start the app, how to
use every feature, how to show the three versions (Lite / Pro / Enterprise),
how the AI runs privately on your own computer with Ollama, and how to check
that everything is healthy.

---

## 1. What is TalentOS AI?

TalentOS AI is a recruitment app that runs entirely on your own computer.
It helps you:

- post **jobs** (the AI can write the whole job description for you),
- collect and read **candidate CVs** automatically,
- **rank** candidates against jobs with match scores,
- run **interviews** with AI-prepared questions and scorecards,
- send **emails**, manage **talent pools**, view **analytics**, and more.

Nothing is sent to the internet. The database is a file on your disk, and the
AI runs on your machine through **Ollama**.

---

## 2. One-time check (already done for you)

These are already installed and configured on this computer:

| Thing | What it is | Status |
|---|---|---|
| Backend | The app's engine | ✅ ready in `E:\talentos-ai\backend` |
| Frontend | The website you click around in | ✅ ready in `E:\talentos-ai\frontend` |
| Database | File `talentos.db` with demo data | ✅ created automatically |
| Ollama | Local AI engine | ✅ installed, model `qwen2.5:7b` downloaded |
| AI setting | App is configured to use Ollama | ✅ set in `backend\.env` |

You don't need to install anything else.

---

## 3. Starting the app (every day)

**Step 1.** Open the folder `E:\talentos-ai` in File Explorer.

**Step 2.** Double-click **`start-backend.bat`**.
A black window opens and shows text. Leave it open — this is the engine.
Wait until you see a line containing `Application startup complete`.

**Step 3.** Double-click **`start-frontend.bat`**.
A second black window opens. Leave it open too.
Wait for a line saying `Ready` (takes ~10 seconds).

**Step 4.** Open your web browser (Chrome/Edge) and go to:

> **http://localhost:3000**

**Step 5.** Log in:

- Email: `demo@talentos.ai`
- Password: `demo1234`

(This account is the administrator. Other demo accounts:
`manager@talentos.ai`, `recruiter@talentos.ai`, `admin@talentos.ai` — same
password.)

**To stop the app:** simply close both black windows.
Your data is saved automatically — nothing is lost.

> ⚠️ The two black windows must stay open while you use the app. If the
> website says "can't connect", one of them was closed — just double-click the
> .bat file again.

---

## 4. Tour of the app (what each menu item does)

The left sidebar is your menu:

**Workspace**
- **Dashboard** — today's overview: hiring numbers, recent activity, an AI
  recommendation, quick actions.
- **AI Copilot** — a chat assistant that knows your data. Ask things like
  *"who is my strongest data engineer?"* or *"which candidates need follow-up?"*
- **Manager Portal** — simplified read-only view for hiring managers.

**Recruit**
- **Jobs** — your open positions. Click a job to see details and applicants.
- **AI Job Writer** — type one sentence like *"I need a junior data analyst
  with SQL"* and the AI writes the full job post: description,
  responsibilities, skills, salary range, interview questions.
- **Candidates** — everyone who applied. Upload CV files here (PDF/Word) and
  the app reads them automatically: name, skills, experience, education.
- **Ranking** — candidates scored against a job (0–100 match score with an
  explanation).
- **Compare** — pick 2–5 candidates, AI compares them side by side and says
  who leads and why.
- **Pipeline** — drag candidates through stages: Applied → Screening →
  Interview → Final → Offer.
- **Interviews** — create an interview and the AI prepares technical,
  behavioural, and scenario questions plus a scoring rubric. After the
  interview, type your notes, give a score, and click **AI Summary** for a
  written recommendation.
- **Talent Pools** — folders of candidates by theme (e.g. "Python experts").
  The AI recommends who else should join a pool.

**Manage**
- **Emails** — pick a candidate and a template (invitation, rejection,
  offer…); the app writes the email with their name and job filled in.
  Click **Send via Gmail** and your own Gmail opens in a new tab with the
  recipient, subject, and message already filled — you just press Send there.
  (**Email app** does the same using your computer's default mail program.)
  Note: demo candidates have made-up addresses — replace the recipient with a
  real one before sending.
- **Documents** — offer letters, contracts, and reports with version history.
- **Analytics** — executive charts: time-to-hire, funnel, sources, top skills.
- **Admin** — manage user accounts, see the audit trail, view usage stats.
- **Settings** — your profile, theme, and AI key settings.

**Top bar**: 🔍 search everything (press Ctrl+K), 🔔 notifications,
🌙 dark mode, 🤖 AI chat.

---

## 5. Showing the three versions (Lite / Pro / Enterprise)

Same app, three commercial editions. Switching is instant — no restart.

**Easiest method — from a command window:**

1. Press the Windows key, type `cmd`, press Enter.
2. Copy-paste this line and press Enter (it logs in and saves your key):

```
curl -s -X POST http://localhost:8000/api/auth/login-json -H "Content-Type: application/json" -d "{\"email\":\"demo@talentos.ai\",\"password\":\"demo1234\"}" > %TEMP%\tos.json && for /f "usebackq tokens=2 delims=:," %a in (`findstr access_token %TEMP%\tos.json`) do @set TOK=%~a
```

3. Now switch versions with ONE of these lines:

```
curl -s -X POST http://localhost:8000/api/platform/tier -H "Content-Type: application/json" -H "Authorization: Bearer %TOK%" -d "{\"tier\":\"lite\"}"
curl -s -X POST http://localhost:8000/api/platform/tier -H "Content-Type: application/json" -H "Authorization: Bearer %TOK%" -d "{\"tier\":\"pro\"}"
curl -s -X POST http://localhost:8000/api/platform/tier -H "Content-Type: application/json" -H "Authorization: Bearer %TOK%" -d "{\"tier\":\"enterprise\"}"
```

4. **Refresh the browser** after each switch and watch the sidebar change:

| Version | Menu shows |
|---|---|
| **Lite** | Dashboard, Jobs, AI Job Writer, Candidates, Ranking, Pipeline, Settings |
| **Pro** | everything above **+** Interviews, Talent Pools, AI Copilot, Compare, Emails, Analytics, Manager Portal, global search |
| **Enterprise** | everything above **+** Documents, Admin panel |

This is real enforcement, not cosmetics: on Lite, even a direct request to a
Pro feature is refused by the server with "not included in the Lite plan."
The chosen version is remembered even after restarting.

**Alternative method (no commands):** open `E:\talentos-ai\backend\.env` in
Notepad, change the line `TALENTOS_TIER=enterprise` to `lite` or `pro`, save,
and restart the backend window.

---

## 6. Your AI runs on Ollama (private, free, offline)

The app is **already configured** to use Ollama — the AI engine installed on
this computer. No API key, no cost, no data leaving your machine.

How it works: the file `E:\talentos-ai\backend\.env` contains

```
AI_PROVIDER=ollama
OLLAMA_MODEL=qwen2.5:7b
```

Ollama starts automatically with Windows. If AI answers ever seem missing,
open cmd and type `ollama list` — if it prints a model name, Ollama is awake.

### Changing the AI model (optional)

You already run `qwen2.5:7b` — a strong model that suits this computer
(16 GB RAM, NVIDIA GPU). To try another model:

1. Open cmd and download it once, e.g. `ollama pull llama3.1:8b`
2. Open `E:\talentos-ai\backend\.env` in Notepad and change the
   `OLLAMA_MODEL=` line to that name.
3. Restart the backend (close its window, double-click `start-backend.bat`).

Smaller = faster but simpler answers (`llama3.2:1b` is still installed);
bigger = better writing but slower.

### Safety net

If Ollama is off or a model is missing, the app does **not** break: it
automatically falls back to a built-in rule-based engine, so every feature
still works. You'd just notice more "template-like" text.

### Other AI options (optional)

The same switch works for cloud AI: set `AI_PROVIDER=openai` (or `anthropic`,
`gemini`, `azure`) in `.env` together with that provider's API key. See
`docs/DEPLOYMENT.md` for the exact variable names.

---

## 7. Checking that everything works

**Quick check (10 seconds).** With the backend running, open this address in
your browser:

> **http://localhost:8000/api/health**

Healthy looks like:

```
{"status":"ok","app":"TalentOS AI","version":"3.0.0","tier":"enterprise","database":"ok",...}
```

- `"status":"ok"` → engine running
- `"database":"ok"` → database fine
- `"tier"` → which version is active

**AI check (30 seconds).** In the app, go to **AI Job Writer**, type
*"I need a junior data analyst with SQL and Excel"* and click generate. If a
full job post appears, the AI pipeline works.

**Full check (1 minute, 60 automated tests).** Open cmd:

```
cd /d E:\talentos-ai\backend
venv\Scripts\python.exe -m pytest tests -q
```

At the end you should read **`60 passed`** — that covers the database, every
API, the AI layer, security, and the three-version system.

---

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| Browser says "can't connect to localhost:3000" | Frontend window closed — double-click `start-frontend.bat` |
| Every page shows an error / won't load data | Backend window closed — double-click `start-backend.bat` |
| Login says invalid password | Use `demo@talentos.ai` / `demo1234` exactly |
| A menu item disappeared | You're on Lite or Pro — switch back to enterprise (section 5) |
| AI text looks generic/templated | Ollama asleep or model missing — run `ollama list` in cmd; consider a bigger model (section 6) |
| "Too many requests" message | Rate limit protection — wait a minute |
| Want to start over with fresh demo data | Close backend, delete `E:\talentos-ai\backend\talentos.db`, start backend again (rebuilds and reseeds automatically) |

---

## 9. Where things live (for reference)

| What | Where |
|---|---|
| The whole app | `E:\talentos-ai` |
| Start buttons | `start-backend.bat`, `start-frontend.bat` |
| Your data (database) | `backend\talentos.db` — back this file up to keep your data |
| Settings (AI, version) | `backend\.env` (open with Notepad) |
| All documentation | `docs\` folder |

---

## 10. Looking inside the database (SQL)

All your data lives in **one file**: `E:\talentos-ai\backend\talentos.db`.
It's an SQLite database — the same technology used by phones and browsers.
**DB Browser for SQLite** is installed on this computer for exploring it.

### Opening it

1. Press the Windows key, type **DB Browser for SQLite**, press Enter.
2. Click **Open Database** (top left).
3. Navigate to `E:\talentos-ai\backend` and pick **talentos.db**.

### What you can do

- **Browse Data** tab → pick a table from the dropdown (e.g. `candidates`,
  `jobs`, `applications`, `interviews`, `audit_logs`) and scroll through rows
  like a spreadsheet. There's a filter box above every column.
- **Execute SQL** tab → type queries and press the ▶ play button. Try:

```sql
-- every candidate with their experience
SELECT name, current_title, years_experience, location FROM candidates;

-- how many applicants per job
SELECT j.title, COUNT(a.id) AS applicants
FROM jobs j LEFT JOIN applications a ON a.job_id = j.id
GROUP BY j.title ORDER BY applicants DESC;

-- everything the audit trail recorded today
SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 50;
```

- **Database Structure** tab → see every table and its columns.

### Two safety rules

1. **Look freely, edit carefully.** Browsing and SELECT queries can't break
   anything. If you change data, the app won't know until you press
   **Write Changes** — and a wrong edit can confuse the app. Prefer making
   changes inside the app itself.
2. **Close before deleting.** Never delete `talentos.db` while the backend
   window is open. To reset all data: close the backend, delete the file,
   start the backend again — it rebuilds itself with fresh demo data.

**Backup** = copy that one file somewhere safe. **Restore** = copy it back.

---

## 11. Sending the app to a friend (before deploying)

One click builds a package on your Desktop:

1. Double-click **`make-share-package.bat`** in `E:\talentos-ai`.
2. A file **`TalentOS-AI-share.zip`** (under 1 MB) appears on your Desktop.
3. Send it to your friend any way you like — email, WhatsApp, Drive.

The package contains all the code, the start buttons, this manual, and a
`README-FRIEND.txt` with their instructions. It deliberately does **not**
contain your database (their copy creates its own fresh demo data), your
installed libraries (they re-download automatically), or anything private.

### What your friend does (it's in their README too)

1. Install two free things (one time): **Python** from python.org — ticking
   *"Add Python to PATH"* — and **Node.js LTS** from nodejs.org.
2. Unzip the package anywhere.
3. Double-click **`setup.bat`** once — it prepares everything automatically
   (a few minutes; it even tells them if Python/Node are missing).
4. Double-click `start-backend.bat`, then `start-frontend.bat`.
5. Open http://localhost:3000 and log in with `demo@talentos.ai` / `demo1234`.

Their AI features work immediately through the built-in engine; if they also
install Ollama and pull a model, they get the full local-AI experience.

### Rebuilding the package

Made changes and want to share again? Just double-click
`make-share-package.bat` again — it overwrites the zip with the latest code.
