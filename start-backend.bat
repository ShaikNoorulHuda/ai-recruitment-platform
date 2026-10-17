@echo off
REM TalentOS AI - backend (FastAPI on http://localhost:8000)
cd /d "%~dp0backend"
venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
pause
