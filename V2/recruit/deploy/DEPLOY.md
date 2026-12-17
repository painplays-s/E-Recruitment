# Deployment guide

## Requirements
Server (Linux recommended; Windows works), 2 CPU / 2 GB RAM, disk for uploads (~5-20 GB per 1,000 applicants),
Python 3.10+, a domain/sub-domain pointing to the server, HTTPS certificate, ports 80/443 open.

## A. Ubuntu + Nginx + HTTPS
    sudo apt update && sudo apt install -y python3-venv nginx certbot python3-certbot-nginx
    sudo mkdir -p /opt/recruitment /var/lib/recruitment && sudo chown -R www-data:www-data /var/lib/recruitment
    # copy the project files to /opt/recruitment, then:
    cd /opt/recruitment && sudo python3 -m venv venv && sudo venv/bin/pip install -r requirements.txt
    sudo cp deploy/.env.example .env && sudo nano .env        # fill SECRET_KEY, ADMIN_PASSWORD, ORG_NAME ...
    sudo chmod 600 .env
    sudo cp deploy/recruitment.service /etc/systemd/system/ && sudo systemctl enable --now recruitment
    sudo cp deploy/nginx.conf /etc/nginx/sites-available/recruitment      # edit server_name
    sudo ln -s /etc/nginx/sites-available/recruitment /etc/nginx/sites-enabled/ && sudo nginx -t
    sudo certbot --nginx -d recruit.yourinstitute.in && sudo systemctl reload nginx
    sudo ufw allow 'Nginx Full'
Open `https://recruit.yourinstitute.in/` (applicants) and `https://recruit.yourinstitute.in/cppipr-cms` (admin).

## B. Windows Server (simple)
    python -m venv venv & venv\Scripts\activate & pip install -r requirements.txt
    copy deploy\.env.example .env     (edit; set DB_PATH/UPLOAD_DIR to local folders, DATA_DIR too)
    python run.py                      (Waitress on port 5000)
Run it as a service with NSSM (`nssm install RecruitmentPortal "<path>\venv\Scripts\python.exe" "<path>\run.py"`).
For HTTPS put IIS (URL Rewrite + ARR reverse proxy) or Caddy in front, forwarding to http://127.0.0.1:5000,
and keep `COOKIE_SECURE=1`, `BEHIND_PROXY=1`.

## C. Docker
    docker build -t recruitment .
    docker run -d --name recruitment -p 127.0.0.1:8000:8000 -v recruit_data:/data --env-file .env recruitment
Put Nginx/Caddy with HTTPS in front.

## After going live
1. Log in at `/cppipr-cms`, then **Change password** and set the organisation name / Advt. No. in **Settings**.
2. Schedule `deploy/backup.sh` (Linux cron) or copy `portal.db` + `uploads/` regularly to another machine.
3. Test: submit a sample application, download its PDF, log in as admin, delete the sample.
4. Updating: replace the code files (keep `.env`, `portal.db`, `uploads/`) and `sudo systemctl restart recruitment`.

## Built-in protections
HTTPS-only secure cookies, CSRF tokens, admin login lockout (5 wrong passwords = 15 min block), lockout on status lookups,
file type + content checks, admin-only access to uploads, 2-hour admin sessions, security headers, no debug mode.
