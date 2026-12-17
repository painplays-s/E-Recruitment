# Recruitment Portal (Flask)

Applicants: `/`  ·  Status check + PDF: `/status`  ·  Admin (hidden path): `/cppipr-cms`

## Quick start (local / LAN testing)
    python -m venv venv && venv\Scripts\activate        (Linux/Mac: source venv/bin/activate)
    pip install -r requirements.txt
    python run.py            # prints the network address for other PCs

## Hosting
See **deploy/DEPLOY.md** (Ubuntu + Nginx + HTTPS, Windows, Docker), `deploy/.env.example` for settings,
and `deploy/backup.sh` for backups. Settings come from environment variables or a `.env` file.

Data lives in `portal.db` and `uploads/` (admin-only). Back both up.
