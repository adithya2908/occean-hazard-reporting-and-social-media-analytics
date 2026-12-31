# Ocean Hazard Analytics

Local coastal hazard reporting, live alert monitoring, hotspot forecasting, analytics, and offline SMS warning platform built with **FastAPI**, **SQLAlchemy 2**, **PostgreSQL**, and static HTML/CSS/vanilla JS.

## Setup (Windows PowerShell)

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

### Database (PostgreSQL)
For local development, the example environment uses the existing SQLite database.
To use PostgreSQL locally, set `DATABASE_URL` in `backend/.env` and create the database:
```powershell
createdb -U postgres ocean_hazard_analytics
psql -U postgres -d ocean_hazard_analytics -f ..\database\schema.sql
```
The app also creates missing SQLAlchemy tables at startup. Existing SQLite data is not
automatically copied to PostgreSQL; keep the SQLite file as-is and plan any data migration
separately before switching databases.

### Seed Demo Data (Idempotent)
```powershell
python -m app.utils.seed_data
```

Demo accounts (**DEMO ONLY — change before production**):
- **Admin:** `responder@oceanhazard.org` (username `ocean_analyst`) — password `OceanDemo2026`
- **Officer:** `officer@oceanhazard.org` (username `field_officer`) — password `OceanDemo2026`

Create extra users with:
```powershell
python -m app.utils.create_user <username> <email> <password> [--admin]
```

### Run the App
```powershell
uvicorn main:app --reload
```
- Web app: http://localhost:8000 (starts at `/index.html`, sign in at `/login.html`)
- API docs: http://localhost:8000/docs
- API health: http://localhost:8000/api/health

## Running Tests
```powershell
cd backend
pytest -v
```

## External Services & Fallbacks
- **SMTP** (`SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`): optional in dev; password reset links print to the server console when unconfigured.
- **SMS Gateway (Twilio)**: point inbound webhooks to `POST /api/sms/inbound` with form fields `Body` and `From`.
- **Live Feeds (USGS / GDACS)**: refreshed every 15 minutes in the background. When offline, stored seed events are returned with `"offline": true`.

## Render Deployment

The root [`render.yaml`](./render.yaml) configures a Python web service with
`backend/` as its root, Python 3.12, the existing `uvicorn main:app` entry point,
and the Render-provided `$PORT`. The static frontend uses the same-origin `/api`
path, so it works both locally and when served by the backend; no production
`localhost` URL is embedded in the frontend.

The current Render service URL is
`https://occean-hazard-reporting-and-social-media.onrender.com` (note the
double `c` in `occean`). Render's `RENDER_EXTERNAL_URL` is automatically added to
the CORS allowlist; `render.yaml` also uses this URL for CORS and password-reset links.

When creating or linking the Blueprint in Render, provide the existing PostgreSQL
database connection as the secret `DATABASE_URL` and set a unique, random
`JWT_SECRET` of at least 32 characters. Do not put either value in Git. Configure
`CORS_ORIGINS` with the deployed frontend origin if the frontend is hosted on a
different domain. The production app rejects the development JWT secret, a
non-PostgreSQL database URL, and wildcard CORS origins. Render does not migrate
the existing SQLite data automatically.

After deployment, verify `/api/health` returns HTTP 200 and `/docs` loads the
Swagger UI.
