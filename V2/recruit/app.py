import os, re, io, csv, json, sqlite3, secrets
from datetime import datetime, date, timedelta
from functools import wraps
from flask import (Flask, g, render_template, request, redirect, url_for,
                   session, flash, abort, send_from_directory, Response)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

BASE = os.path.dirname(os.path.abspath(__file__))
def _load_env(path):  # tiny .env reader (KEY=VALUE); real environment variables win
    try:
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line: continue
            k, v = line.split("=", 1); v = v.strip().strip('"').strip("'")
            if v and k.strip() not in os.environ: os.environ[k.strip()] = v
    except OSError:
        pass
_load_env(os.path.join(BASE, ".env"))

def _secret_key():
    k = os.environ.get("SECRET_KEY")
    if k: return k
    path = os.path.join(os.environ.get("DATA_DIR", BASE), ".secret_key")
    try:
        with open(path, "x") as fh: fh.write(secrets.token_hex(32))
        os.chmod(path, 0o600)
    except (FileExistsError, OSError):
        pass
    try: return open(path).read().strip()
    except OSError: return secrets.token_hex(32)

app = Flask(__name__)
app.config.update(
    SECRET_KEY=_secret_key(),
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
    MAX_CONTENT_LENGTH=30 * 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
if os.environ.get("BEHIND_PROXY") == "1":  # running behind Nginx/IIS/Caddy
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE, "portal.db"))
UPLOAD_DIR = os.environ.get("UPLOAD_DIR", os.path.join(BASE, "uploads"))
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Defaults only. Org name, Advt. No. and admin password are managed from the admin panel.
DEFAULT_ORG = os.environ.get("ORG_NAME", "Your Organisation Name")
DEFAULT_ADVT = os.environ.get("ADVT_NO", "Advt. No. 01/2021")
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
DEFAULT_HASH = generate_password_hash(os.environ.get("ADMIN_PASSWORD", "admin123"))
ADMIN_PREFIX = "/" + os.environ.get("ADMIN_PATH", "cppipr-cms").strip("/")
COUNTRIES = ['India'] + ['Afghanistan', 'Albania', 'Algeria', 'Andorra', 'Angola', 'Antigua and Barbuda', 'Argentina', 'Armenia', 'Australia', 'Austria', 'Azerbaijan', 'Bahamas', 'Bahrain', 'Bangladesh', 'Barbados', 'Belarus', 'Belgium', 'Belize', 'Benin', 'Bhutan', 'Bolivia', 'Bosnia and Herzegovina', 'Botswana', 'Brazil', 'Brunei', 'Bulgaria', 'Burkina Faso', 'Burundi', 'Cabo Verde', 'Cambodia', 'Cameroon', 'Canada', 'Central African Republic', 'Chad', 'Chile', 'China', 'Colombia', 'Comoros', 'Congo (Democratic Republic of the)', 'Congo (Republic of the)', 'Costa Rica', "Cote d'Ivoire", 'Croatia', 'Cuba', 'Cyprus', 'Czechia', 'Denmark', 'Djibouti', 'Dominica', 'Dominican Republic', 'Ecuador', 'Egypt', 'El Salvador', 'Equatorial Guinea', 'Eritrea', 'Estonia', 'Eswatini', 'Ethiopia', 'Fiji', 'Finland', 'France', 'Gabon', 'Gambia', 'Georgia', 'Germany', 'Ghana', 'Greece', 'Grenada', 'Guatemala', 'Guinea', 'Guinea-Bissau', 'Guyana', 'Haiti', 'Holy See', 'Honduras', 'Hungary', 'Iceland', 'Indonesia', 'Iran', 'Iraq', 'Ireland', 'Israel', 'Italy', 'Jamaica', 'Japan', 'Jordan', 'Kazakhstan', 'Kenya', 'Kiribati', 'Kuwait', 'Kyrgyzstan', 'Laos', 'Latvia', 'Lebanon', 'Lesotho', 'Liberia', 'Libya', 'Liechtenstein', 'Lithuania', 'Luxembourg', 'Madagascar', 'Malawi', 'Malaysia', 'Maldives', 'Mali', 'Malta', 'Marshall Islands', 'Mauritania', 'Mauritius', 'Mexico', 'Micronesia', 'Moldova', 'Monaco', 'Mongolia', 'Montenegro', 'Morocco', 'Mozambique', 'Myanmar', 'Namibia', 'Nauru', 'Nepal', 'Netherlands', 'New Zealand', 'Nicaragua', 'Niger', 'Nigeria', 'North Korea', 'North Macedonia', 'Norway', 'Oman', 'Pakistan', 'Palau', 'Palestine', 'Panama', 'Papua New Guinea', 'Paraguay', 'Peru', 'Philippines', 'Poland', 'Portugal', 'Qatar', 'Romania', 'Russia', 'Rwanda', 'Saint Kitts and Nevis', 'Saint Lucia', 'Saint Vincent and the Grenadines', 'Samoa', 'San Marino', 'Sao Tome and Principe', 'Saudi Arabia', 'Senegal', 'Serbia', 'Seychelles', 'Sierra Leone', 'Singapore', 'Slovakia', 'Slovenia', 'Solomon Islands', 'Somalia', 'South Africa', 'South Korea', 'South Sudan', 'Spain', 'Sri Lanka', 'Sudan', 'Suriname', 'Sweden', 'Switzerland', 'Syria', 'Tajikistan', 'Tanzania', 'Thailand', 'Timor-Leste', 'Togo', 'Tonga', 'Trinidad and Tobago', 'Tunisia', 'Turkey', 'Turkmenistan', 'Tuvalu', 'Uganda', 'Ukraine', 'United Arab Emirates', 'United Kingdom', 'United States', 'Uruguay', 'Uzbekistan', 'Vanuatu', 'Venezuela', 'Vietnam', 'Yemen', 'Zambia', 'Zimbabwe'] + ['Other']
DECLARATION = 'I have carefully gone through the vacancy circular/advertisement and I am well aware that the selection committee will also assess the Curriculum Vitae duly supported by documents submitted by me at the time of selection for the post. I also hereby solemnly declare and undertake that all information furnished by me is true and complete to the best of my knowledge and belief. I undertake that if at any stage of selection or even after selection/ appointment, any of the information furnished by me is found to be false/ incorrect/ misleading/ non-conforming with the eligibility criteria mentioned in the advertisement, then my candidature/appointment/services will stand canceled/terminated without assigning any reasons thereof. I also hereby solemnly declare and undertake that I am aware that the aforesaid post for which I am applying is a temporary contractual post, and if got selected for the post, I will never claim the status of a regular/ permanent employee of CPP-IPR based on merely working in the aforesaid temporary contractual post.'
FOOTER = "Developed By: Somendra Sarkar, PSO-IT at CPP-IPR"

STATUSES = ["Pending", "Shortlisted", "Selected", "Rejected"]
CATEGORIES = ["General", "OBC", "SC", "ST", "EWS"]
# key: (label, required, images_only)
DOCS = {"photo": ("Passport-size photograph", True, True),
        "signature": ("Signature", True, True),
        "age": ("Age proof", True, False),
        "marksheet": ("Marksheet(s)", True, False),
        "expcert": ("Experience certificate", False, False),
        "other": ("Other (e.g. diploma)", False, False),
        "payment": ("Payment receipt (application fee)", True, False)}
MAX_FILE = 2 * 1024 * 1024
EXT_IMG, EXT_ALL = {"jpg", "jpeg", "png"}, {"jpg", "jpeg", "png", "pdf"}
ADDR = ["house", "area", "city", "pin", "state"]

# ---------- database ----------
def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH, timeout=15)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(_):
    d = g.pop("db", None)
    if d: d.close()

def init_db():
    c = sqlite3.connect(DB_PATH, timeout=15)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("""CREATE TABLE IF NOT EXISTS applications(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ref TEXT UNIQUE, advt TEXT,
        name TEXT, guardian TEXT, dob TEXT, gender TEXT, category TEXT, marital TEXT,
        mobile TEXT, email TEXT, nationality TEXT,
        c_addr TEXT, p_addr TEXT, quals TEXT, exps TEXT, docs TEXT,
        status TEXT DEFAULT 'Pending', remarks TEXT DEFAULT '',
        submitted_at TEXT, updated_at TEXT, UNIQUE(advt, email))""")
    if "post_code" not in [r[1] for r in c.execute("PRAGMA table_info(applications)")]:
        c.execute("ALTER TABLE applications ADD COLUMN post_code TEXT DEFAULT ''")
    c.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS login_fail(k TEXT, at TEXT)")
    c.commit(); c.close()
init_db()

def get_setting(k, default=""):
    r = db().execute("SELECT value FROM settings WHERE key=?", (k,)).fetchone()
    return r["value"] if r else default

def set_setting(k, v):
    db().execute("INSERT INTO settings(key,value) VALUES(?,?) "
                 "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v))
    db().commit()

def current_org(): return get_setting("org_name", DEFAULT_ORG)
def current_advt(): return get_setting("advt_no", DEFAULT_ADVT)
def admin_hash(): return get_setting("admin_hash") or DEFAULT_HASH
def using_default_password(): return not get_setting("admin_hash") and "ADMIN_PASSWORD" not in os.environ

LOCK_MIN = 15
def too_many(key, limit):
    cutoff = (datetime.now() - timedelta(minutes=LOCK_MIN)).isoformat()
    db().execute("DELETE FROM login_fail WHERE at < ?", (cutoff,))
    return db().execute("SELECT COUNT(*) FROM login_fail WHERE k=?", (key,)).fetchone()[0] >= limit
def record_fail(key):
    db().execute("INSERT INTO login_fail VALUES(?,?)", (key, datetime.now().isoformat())); db().commit()
def clear_fails(key):
    db().execute("DELETE FROM login_fail WHERE k=?", (key,)); db().commit()

# ---------- CSRF + helpers ----------
@app.before_request
def csrf_protect():
    if request.method == "POST":
        if not secrets.compare_digest(request.form.get("_csrf", ""), session.get("_csrf", "x")):
            abort(400, "Invalid or expired form. Go back and reload the page.")

@app.context_processor
def inject():
    if "_csrf" not in session: session["_csrf"] = secrets.token_hex(16)
    return dict(csrf=session["_csrf"], ORG=current_org(), ADVT=current_advt(), FOOTER=FOOTER, DEFAULT_PW=bool(session.get("admin")) and using_default_password(), COUNTRIES=COUNTRIES, DECLARATION=DECLARATION, STATUSES=STATUSES,
                CATEGORIES=CATEGORIES, DOCS=DOCS)

@app.after_request
def security_headers(r):
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "DENY"
    r.headers["Referrer-Policy"] = "same-origin"
    if app.config["SESSION_COOKIE_SECURE"]:
        r.headers["Strict-Transport-Security"] = "max-age=31536000"
    if request.path.startswith(ADMIN_PREFIX):
        r.headers["Cache-Control"] = "no-store"; r.headers["X-Robots-Tag"] = "noindex, nofollow"
    elif request.path.startswith("/pdf/"):
        r.headers["Cache-Control"] = "no-store"
    return r

MESSAGES = {400: "The request could not be processed. Please go back, reload the page and try again.",
            403: "Access denied.", 404: "The page you are looking for does not exist.",
            413: "The upload is too large. Total size of all files must be under 30 MB.",
            429: "Too many attempts. Please try again later.", 500: "Something went wrong on our side. Please try again later."}
def error_page(e):
    code = getattr(e, "code", 500) or 500
    msg = e.description if code == 400 and getattr(e, "description", None) and "Invalid or expired" in e.description else MESSAGES.get(code, "Error")
    if code == 500: app.logger.exception("Unhandled error")
    return render_template("error.html", code=code, msg=msg), code
for _c in (400, 403, 404, 413, 429, 500): app.register_error_handler(_c, error_page)

def admin_required(f):
    @wraps(f)
    def w(*a, **k):
        if not session.get("admin"): return redirect(url_for("login", next=request.path))
        return f(*a, **k)
    return w

def addr_from(form, p):
    return {k: form.get(f"{p}_{k}", "").strip() for k in ADDR}

def rows_from(form, keys):
    cols = [form.getlist(k) for k in keys]
    out = [dict(zip(keys, v)) for v in zip(*cols)]
    return [{k: v.strip() for k, v in r.items()} for r in out if any(v.strip() for v in r.values())]

def save_file(f, key, images_only):
    ext = secure_filename(f.filename).rsplit(".", 1)[-1].lower() if "." in f.filename else ""
    if ext not in (EXT_IMG if images_only else EXT_ALL):
        raise ValueError(f"{DOCS[key][0]}: only {', '.join(sorted(EXT_IMG if images_only else EXT_ALL))} allowed.")
    f.seek(0, 2); size = f.tell(); f.seek(0)
    if size > MAX_FILE: raise ValueError(f"{DOCS[key][0]}: file is larger than 2 MB.")
    head = f.read(8); f.seek(0)
    if not (head.startswith(b"\x89PNG") if ext == "png" else head.startswith(b"\xff\xd8\xff") if ext in ("jpg", "jpeg") else head.startswith(b"%PDF")):
        raise ValueError(f"{DOCS[key][0]}: the file is not a valid {ext.upper()} file.")
    name = f"{key}_{secrets.token_hex(8)}.{ext}"
    f.save(os.path.join(UPLOAD_DIR, name))
    return name

def remove_files(docs):
    for v in docs.values():
        for n in (v if isinstance(v, list) else [v]):
            try: os.remove(os.path.join(UPLOAD_DIR, n))
            except OSError: pass

# ---------- applicant routes ----------
@app.get("/")
def index():
    return render_template("apply.html", f={}, qrows=[{}], erows=[])

@app.post("/apply")
def apply():
    f = request.form
    req = {"post_code": "Post code", "name": "Applicant name", "guardian": "Father's/Guardian's/Husband's name",
           "dob": "Date of birth", "gender": "Gender", "category": "Category",
           "marital": "Marital status", "nationality": "Nationality",
           "mobile": "Mobile number", "email": "Email"}
    errs = [f"{l} is required." for k, l in req.items() if not f.get(k, "").strip()]
    if f.get("mobile") and not re.fullmatch(r"\d{10}", f["mobile"].strip()): errs.append("Mobile must be 10 digits.")
    if f.get("email") and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", f["email"].strip()): errs.append("Email is invalid.")
    try:
        dob = datetime.strptime(f.get("dob", ""), "%Y-%m-%d").date()
        if dob >= date.today(): errs.append("Date of birth must be in the past.")
    except ValueError:
        if f.get("dob"): errs.append("Date of birth is invalid.")
    if f.get("category") not in CATEGORIES: errs.append("Choose a valid category.")
    if f.get("nationality") and f["nationality"] not in COUNTRIES: errs.append("Choose a valid nationality.")
    if not f.get("declaration"): errs.append("Please accept the declaration.")
    quals = rows_from(f, ["q_level", "q_stream", "q_board", "q_year", "q_div", "q_pct"])
    if not quals: errs.append("Add at least one qualification.")
    exps = rows_from(f, ["e_org", "e_desig", "e_from", "e_to", "e_sal", "e_work"])

    saved = {}
    if not errs:
        try:
            for key, (label, required, img) in DOCS.items():
                if key == "other":  # multiple files allowed
                    fl = [x for x in request.files.getlist("other") if x and x.filename]
                    if len(fl) > 5: raise ValueError("A maximum of 5 'Other' documents is allowed.")
                    saved["other"] = []
                    for x in fl: saved["other"].append(save_file(x, "other", img))
                    if not saved["other"]: del saved["other"]
                    continue
                file = request.files.get(key)
                if file and file.filename: saved[key] = save_file(file, key, img)
                elif required: errs.append(f"{label} is required.")
        except ValueError as e:
            errs.append(str(e))
    if not errs and db().execute("SELECT 1 FROM applications WHERE advt=? AND email=?",
                                 (current_advt(), f["email"].strip().lower())).fetchone():
        errs.append("An application with this email already exists for this advertisement.")
    if errs:
        remove_files(saved)
        for e in errs: flash(e, "err")
        return render_template("apply.html", f=f, qrows=quals or [{}], erows=exps), 400

    now = datetime.now().isoformat(timespec="seconds")
    cur = db().execute(
        """INSERT INTO applications(advt,post_code,name,guardian,dob,gender,category,marital,mobile,email,
           nationality,c_addr,p_addr,quals,exps,docs,submitted_at,updated_at)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (current_advt(), f["post_code"].strip().upper()[:30], f["name"].strip().upper(), f["guardian"].strip().upper(), f["dob"], f["gender"],
         f["category"], f.get("marital", ""), f["mobile"].strip(), f["email"].strip().lower(),
         f.get("nationality", "Indian").strip(), json.dumps(addr_from(f, "c")),
         json.dumps(addr_from(f, "p")), json.dumps(quals), json.dumps(exps),
         json.dumps(saved), now, now))
    ref = f"APP{date.today().year}{cur.lastrowid:05d}"
    db().execute("UPDATE applications SET ref=? WHERE id=?", (ref, cur.lastrowid))
    db().commit()
    session["refs"] = session.get("refs", []) + [ref]
    return redirect(url_for("success", ref=ref))

@app.get("/success/<ref>")
def success(ref):
    return render_template("success.html", ref=ref)

@app.route("/status", methods=["GET", "POST"])
def status():
    a = None
    if request.method == "POST":
        key = "status:" + (request.remote_addr or "")
        if too_many(key, 10):
            flash(f"Too many attempts. Please try again after {LOCK_MIN} minutes.", "err")
            return render_template("status.html", a=None), 429
        a = db().execute("SELECT * FROM applications WHERE ref=? AND mobile=?",
                         (request.form.get("ref", "").strip().upper(),
                          request.form.get("mobile", "").strip())).fetchone()
        if not a: record_fail(key); flash("No application found for that reference number and mobile.", "err")
        else: session["refs"] = list(set(session.get("refs", []) + [a["ref"]]))
    return render_template("status.html", a=a)

# ---------- admin routes ----------
@app.route(ADMIN_PREFIX + "/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        key = "login:" + (request.remote_addr or "")
        if too_many(key, 5):
            flash(f"Too many failed attempts. Please try again after {LOCK_MIN} minutes.", "err")
            return render_template("login.html"), 429
        ok_user = secrets.compare_digest(request.form.get("username", ""), ADMIN_USER)
        if check_password_hash(admin_hash(), request.form.get("password", "")) and ok_user:
            clear_fails(key); session.clear(); session["admin"] = True; session.permanent = True
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith(ADMIN_PREFIX) else url_for("admin"))
        record_fail(key); app.logger.warning("Failed admin login from %s", request.remote_addr)
        flash("Invalid credentials.", "err")
    return render_template("login.html")

@app.post(ADMIN_PREFIX + "/logout")
def logout():
    session.clear(); return redirect(url_for("login"))

def filtered():
    q, s, c = (request.args.get(k, "").strip() for k in ("q", "status", "category"))
    sql, p = "SELECT * FROM applications WHERE 1=1", []
    if q:
        sql += " AND (name LIKE ? OR email LIKE ? OR mobile LIKE ? OR ref LIKE ? OR post_code LIKE ?)"
        p += [f"%{q}%"] * 5
    if s in STATUSES: sql += " AND status=?"; p.append(s)
    if c in CATEGORIES: sql += " AND category=?"; p.append(c)
    return db().execute(sql + " ORDER BY id DESC", p).fetchall()

@app.get(ADMIN_PREFIX)
@admin_required
def admin():
    counts = {r["status"]: r["n"] for r in db().execute(
        "SELECT status, COUNT(*) n FROM applications GROUP BY status")}
    return render_template("admin.html", apps=filtered(), counts=counts, args=request.args)

@app.get(ADMIN_PREFIX + "/<int:aid>")
@admin_required
def detail(aid):
    a = db().execute("SELECT * FROM applications WHERE id=?", (aid,)).fetchone() or abort(404)
    return render_template("detail.html", a=a, c=json.loads(a["c_addr"]), p=json.loads(a["p_addr"]),
                           quals=json.loads(a["quals"]), exps=json.loads(a["exps"]), docs=json.loads(a["docs"]))

@app.post(ADMIN_PREFIX + "/<int:aid>/status")
@admin_required
def set_status(aid):
    s = request.form.get("status")
    if s not in STATUSES: abort(400)
    db().execute("UPDATE applications SET status=?, remarks=?, updated_at=? WHERE id=?",
                 (s, request.form.get("remarks", "")[:1000], datetime.now().isoformat(timespec="seconds"), aid))
    db().commit(); flash(f"Status set to {s}.", "ok")
    return redirect(url_for("detail", aid=aid))

@app.post(ADMIN_PREFIX + "/<int:aid>/delete")
@admin_required
def delete(aid):
    a = db().execute("SELECT docs FROM applications WHERE id=?", (aid,)).fetchone() or abort(404)
    remove_files(json.loads(a["docs"]))
    db().execute("DELETE FROM applications WHERE id=?", (aid,)); db().commit()
    flash("Application deleted.", "ok"); return redirect(url_for("admin"))

@app.get(ADMIN_PREFIX + "/file/<name>")
@admin_required
def admin_file(name):
    return send_from_directory(UPLOAD_DIR, secure_filename(name))

@app.get(ADMIN_PREFIX + "/export.csv")
@admin_required
def export():
    out = io.StringIO(); w = csv.writer(out)
    w.writerow(["Ref", "Post Code", "Name", "Guardian", "DOB", "Gender", "Category", "Marital", "Mobile", "Email",
                "City", "State", "Qualifications", "Status", "Remarks", "Submitted"])
    for a in filtered():
        c = json.loads(a["c_addr"])
        qs = "; ".join(f'{q["q_level"]} {q["q_stream"]} {q["q_pct"]}%' for q in json.loads(a["quals"]))
        w.writerow([a["ref"], a["post_code"], a["name"], a["guardian"], a["dob"], a["gender"], a["category"], a["marital"],
                    a["mobile"], a["email"], c["city"], c["state"], qs, a["status"], a["remarks"], a["submitted_at"]])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=applications.csv"})

# ---------- PDF ----------
def build_pdf(a):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, Image, KeepTogether
    from xml.sax.saxutils import escape
    c, p = json.loads(a["c_addr"]), json.loads(a["p_addr"])
    quals, exps, docs = json.loads(a["quals"]), json.loads(a["exps"]), json.loads(a["docs"])
    ss = getSampleStyleSheet()
    N = ParagraphStyle("n", parent=ss["Normal"], fontSize=9, leading=11)
    H = ParagraphStyle("h", parent=ss["Normal"], fontSize=14, leading=17, alignment=1, fontName="Helvetica-Bold")
    C = ParagraphStyle("c", parent=N, alignment=1)
    P = lambda t, st=N: Paragraph(escape(str(t or "")) or "&nbsp;", st)
    B = lambda t: Paragraph("<b>%s</b>" % escape(str(t)), N)

    def img(name, w, h):
        try:
            im = Image(os.path.join(UPLOAD_DIR, name)); im._restrictSize(w, h); im.hAlign = "LEFT"; return im
        except Exception:
            return P("(image unavailable)")

    W = 180 * mm
    grid = TableStyle([("GRID", (0, 0), (-1, -1), .5, colors.grey), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                       ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)])
    story = [P(current_org(), H), P(a["advt"], C), P("APPLICATION FORM · Ref: " + a["ref"], C), Spacer(1, 8)]

    det = [("Post Code", a["post_code"]), ("Applicant's Name", a["name"]), ("Father's/Guardian's/Husband's name", a["guardian"]),
           ("Date of Birth", a["dob"]), ("Gender", a["gender"]), ("Category", a["category"]),
           ("Marital status", a["marital"]), ("Mobile No.", a["mobile"]), ("Email", a["email"]),
           ("Nationality", a["nationality"])]
    rows = [[B(k), P(v), ""] for k, v in det]
    rows[0][2] = img(docs["photo"], 32 * mm, 40 * mm) if docs.get("photo") else ""
    t = Table(rows, colWidths=[55 * mm, 90 * mm, 35 * mm])
    t.setStyle(grid); t.setStyle(TableStyle([("SPAN", (2, 0), (2, -1)), ("ALIGN", (2, 0), (2, 0), "CENTER")]))
    story += [t, Spacer(1, 8)]

    lab = [("House Name/Number/Society", "house"), ("Place/Area/Village/Town", "area"), ("City", "city"),
           ("Pincode", "pin"), ("State", "state")]
    rows = [[B(""), B("Correspondence Address"), B("Permanent Address")]] + \
           [[B(l), P(c[k]), P(p[k])] for l, k in lab]
    t = Table(rows, colWidths=[55 * mm, 62.5 * mm, 62.5 * mm]); t.setStyle(grid)
    story += [t, Spacer(1, 8)]

    hdr = ["Qualification", "Stream", "Board/University", "Passing year", "Division", "% marks"]
    rows = [[B(h) for h in hdr]] + [[P(q[k]) for k in ("q_level", "q_stream", "q_board", "q_year", "q_div", "q_pct")] for q in quals]
    t = Table(rows, colWidths=[28 * mm, 32 * mm, 52 * mm, 24 * mm, 22 * mm, 22 * mm], repeatRows=1); t.setStyle(grid)
    story += [t, Spacer(1, 8)]

    if exps:
        hdr = ["Organization", "Designation", "From", "To", "Salary / mo", "Nature of work"]
        rows = [[B(h) for h in hdr]] + [[P(e[k]) for k in ("e_org", "e_desig", "e_from", "e_to", "e_sal", "e_work")] for e in exps]
        t = Table(rows, colWidths=[44 * mm, 30 * mm, 22 * mm, 22 * mm, 24 * mm, 38 * mm], repeatRows=1); t.setStyle(grid)
        story += [t, Spacer(1, 8)]

    story += [P("Documents uploaded: " + ", ".join(DOCS[k][0] for k in DOCS if docs.get(k))), Spacer(1, 16)]
    sig = img(docs["signature"], 45 * mm, 18 * mm) if docs.get("signature") else ""
    DS = ParagraphStyle("d", parent=N, fontSize=8, leading=10.5, alignment=4)
    story += [KeepTogether([B("Declaration"), Spacer(1, 3), P(DECLARATION, DS), Spacer(1, 4),
                            P("The applicant has read and agreed to the above declaration."), Spacer(1, 12),
                            sig, P("Signature of applicant"), P("Date: " + (a["submitted_at"] or "")[:10])])]

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm,
                      bottomMargin=16 * mm, title="Application " + a["ref"]).build(story)
    return buf.getvalue()

@app.get("/pdf/<ref>")
def pdf(ref):
    if not (session.get("admin") or ref in session.get("refs", [])):
        flash("Verify your reference number and mobile number to download your form.", "err")
        return redirect(url_for("status"))
    a = db().execute("SELECT * FROM applications WHERE ref=?", (ref,)).fetchone() or abort(404)
    return Response(build_pdf(a), mimetype="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename={ref}.pdf"})

# ---------- admin settings ----------
@app.route(ADMIN_PREFIX + "/settings", methods=["GET", "POST"])
@admin_required
def settings():
    if request.method == "POST":
        org, advt = request.form.get("org_name", "").strip()[:150], request.form.get("advt_no", "").strip()[:60]
        if not org or not advt:
            flash("Both fields are required.", "err")
        else:
            set_setting("org_name", org); set_setting("advt_no", advt)
            flash("Settings saved.", "ok"); return redirect(url_for("settings"))
    return render_template("settings.html", org=current_org(), advt=current_advt())

@app.route(ADMIN_PREFIX + "/password", methods=["GET", "POST"])
@admin_required
def change_password():
    if request.method == "POST":
        cur, new, conf = (request.form.get(k, "") for k in ("current", "new", "confirm"))
        if not check_password_hash(admin_hash(), cur): flash("Current password is incorrect.", "err")
        elif len(new) < 8: flash("New password must be at least 8 characters.", "err")
        elif new != conf: flash("New password and confirmation do not match.", "err")
        elif new == cur: flash("New password must be different from the current one.", "err")
        else:
            set_setting("admin_hash", generate_password_hash(new))
            flash("Password changed.", "ok"); return redirect(url_for("admin"))
    return render_template("password.html")

if __name__ == "__main__":  # development only; use run.py / gunicorn for hosting
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)),
            debug=os.environ.get("FLASK_DEBUG") == "1")
