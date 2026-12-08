# LearnIQ

Learning that adapts to every student. LearnIQ is a full-stack adaptive learning platform for college students. This repository is the final-year project setup: a Next.js frontend and a FastAPI backend that talk only over HTTP.

Phase 1 gives you a running skeleton and a MySQL connection. Sign-up, lessons, quizzes, and the adaptive engine come in later phases.

## Prerequisites

- Windows with PowerShell
- Python 3.11 or newer (this project was set up with Python 3.14)
- Node.js 20 or newer and npm
- MySQL 8 running locally

Create an empty database before starting the API:

```sql
CREATE DATABASE learniq CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

## Backend

Open PowerShell:

```powershell
cd E:\LearnIQ\backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend\.env`. Set `DATABASE_URL` to your MySQL user, password, host, and database name. Leave `FRONTEND_ORIGIN` as `http://localhost:3000` while developing.

If PowerShell blocks the activate script, allow it for this window only, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

Start the API (keep this window open):

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

You can also start it without activating the virtual environment:

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Health: http://127.0.0.1:8000/api/health
- Interactive docs: http://127.0.0.1:8000/docs

`GET /api/health` returns `{"status":"ok","database":"ok"}` when MySQL answers. If the database is down or `DATABASE_URL` is wrong, it returns HTTP 503 with a `detail` message. The password from the URL is not included in that message.

The browser is allowed to call the API only from `FRONTEND_ORIGIN`.

## Frontend

Open a second PowerShell window:

```powershell
cd E:\LearnIQ\frontend
Copy-Item .env.local.example .env.local
npm install
npm run dev
```

Open http://localhost:3000. The home page calls `GET /api/health` and shows whether the API and database responded.

`frontend\.env.local` is gitignored. The only value in it is the public API URL. Do not put the LLM key or database password in the frontend.

## What is not built yet

Authentication, database tables, lessons, quizzes, the adaptive engine, and the rest of the product pages. Those follow the phases in `PROJECT_BRIEF.md`.
