# Recruitment Portal (Flask)

## Run (accessible from other PCs on the same network)
    python -m venv venv
    venv\\Scripts\\activate            # Windows   (Linux/Mac: source venv/bin/activate)
    pip install -r requirements.txt
    set SECRET_KEY=long-random-string   # Windows   (Linux/Mac: export ...)
    set ADMIN_PASSWORD=strong-password
    python run.py

`run.py` prints the PC's network address, e.g. `http://192.168.1.20:5000/`. Other PCs open that address.
If they cannot connect, allow the port through the firewall (Windows, run as administrator):
    netsh advfirewall firewall add rule name="Recruitment Portal" dir=in action=allow protocol=TCP localport=5000
Use a different port with `set PORT=8080`. The host PC must stay on, and its IP should be fixed (static or DHCP reservation).

Pages: `/` apply · `/status` check status + PDF · `/cppipr-cms` admin (hidden: no link on the public site; change the path with `set ADMIN_PATH=your-path`).
ORG_NAME, ADVT_NO, ADMIN_PASSWORD env vars are first-run defaults; edit them in the admin panel afterwards.

Data: `portal.db` (SQLite) and `uploads/` (admin-only). Back both up.
Note: this serves plain HTTP, fine on a trusted internal network. For the public internet use HTTPS (Nginx/IIS in front).
