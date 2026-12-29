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
Update `DATABASE_URL` in `backend/.env`, then create the database and load the schema:
```powershell
createdb -U postgres ocean_hazard_analytics
psql -U postgres -d ocean_hazard_analytics -f ..\database\schema.sql
```
*(If `DATABASE_URL` is omitted during local dev, SQLAlchemy falls back to `backend/ocean_hazard.db` SQLite.)*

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

## Running Tests
```powershell
cd backend
pytest -v
```

## External Services & Fallbacks
- **SMTP** (`SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`): optional in dev; password reset links print to the server console when unconfigured.
- **SMS Gateway (Twilio)**: point inbound webhooks to `POST /api/sms/inbound` with form fields `Body` and `From`.
- **Live Feeds (USGS / GDACS)**: refreshed every 15 minutes in the background. When offline, stored seed events are returned with `"offline": true`.
