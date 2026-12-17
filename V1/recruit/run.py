"""Start the portal so other PCs on the network can open it:  python run.py"""
import os, socket
from app import app, ADMIN_PREFIX

def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1)); return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()

if __name__ == "__main__":
    port, ip = int(os.environ.get("PORT", 5000)), lan_ip()
    print(f"\n  Applicants : http://{ip}:{port}/\n  Admin      : http://{ip}:{port}{ADMIN_PREFIX}\n  (Ctrl+C to stop)\n")
    try:
        from waitress import serve
        serve(app, host="0.0.0.0", port=port, threads=8)
    except ImportError:
        app.run(host="0.0.0.0", port=port)
