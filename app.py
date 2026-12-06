import os, re, time, smtplib, threading
from datetime import datetime
from email.message import EmailMessage
from functools import wraps
from flask import (Flask, render_template, request, redirect, url_for,
                   flash, abort, send_from_directory)
from flask_sqlalchemy import SQLAlchemy
from flask_login import (LoginManager, UserMixin, login_user, logout_user,
                         login_required, current_user)
from sqlalchemy import or_
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-key")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///portal.db"
app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "uploads")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB limit
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
serializer = URLSafeTimedSerializer(app.config["SECRET_KEY"])

DOMAINS = ["Web Development", "AI / Machine Learning", "Data Science", "Mobile Apps",
           "IoT / Embedded", "Cybersecurity", "Cloud / DevOps", "UI / UX Design"]
ALLOWED = {"png", "jpg", "jpeg", "pdf"}
FREE_MAIL = ["gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "rediffmail.com"]


# ---------- DATABASE TABLES ----------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    company = db.relationship("Company", backref="user", uselist=False)
    profile = db.relationship("Profile", backref="user", uselist=False)


class Profile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    full_name = db.Column(db.String(100), default="")
    college = db.Column(db.String(150), default="")
    skills = db.Column(db.String(300), default="")
    bio = db.Column(db.Text, default="")


class Company(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    name = db.Column(db.String(150))
    cin = db.Column(db.String(30))
    gst = db.Column(db.String(30))
    website = db.Column(db.String(150))
    sign_name = db.Column(db.String(100))
    sign_role = db.Column(db.String(100))
    reg_doc = db.Column(db.String(200), default="")
    sign_doc = db.Column(db.String(200), default="")
    extra_doc = db.Column(db.String(200), default="")
    logo = db.Column(db.String(200), default="")
    status = db.Column(db.String(20), default="pending")  # pending/verified/rejected/more_info
    reason = db.Column(db.String(300), default="")
    jobs = db.relationship("Internship", backref="company")


class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    title = db.Column(db.String(150))
    description = db.Column(db.Text)
    domain = db.Column(db.String(60))
    link = db.Column(db.String(300), default="")
    file = db.Column(db.String(200), default="")


class Internship(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("company.id"))
    title = db.Column(db.String(150))
    domain = db.Column(db.String(60))
    skills = db.Column(db.String(300), default="")
    duration = db.Column(db.String(60))
    description = db.Column(db.Text)


class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    internship_id = db.Column(db.Integer, db.ForeignKey("internship.id"))
    project_id = db.Column(db.Integer, db.ForeignKey("project.id"))
    status = db.Column(db.String(20), default="applied")
    reason = db.Column(db.String(300), default="")
    score = db.Column(db.Integer, default=0)
    student = db.relationship("User")
    internship = db.relationship("Internship")
    project = db.relationship("Project")


class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    message = db.Column(db.String(400))
    is_read = db.Column(db.Boolean, default=False)
    created = db.Column(db.DateTime, default=datetime.utcnow)


class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    admin_email = db.Column(db.String(120))
    company_name = db.Column(db.String(150))
    action = db.Column(db.String(60))
    reason = db.Column(db.String(300), default="")
    created = db.Column(db.DateTime, default=datetime.utcnow)


@login_manager.user_loader
def load_user(uid):
    return db.session.get(User, int(uid))


# ---------- HELPERS ----------
def role_required(role):
    def deco(f):
        @wraps(f)
        def wrapper(*a, **k):
            if not current_user.is_authenticated:
                return login_manager.unauthorized()
            if current_user.role != role:
                abort(403)
            return f(*a, **k)
        return wrapper
    return deco


def save_file(f):
    if f and f.filename:
        ext = f.filename.rsplit(".", 1)[-1].lower()
        if ext in ALLOWED:
            name = f"{int(time.time())}_{secure_filename(f.filename)}"
            f.save(os.path.join(app.config["UPLOAD_FOLDER"], name))
            return name
    return ""


def send_email(to, subject, body):
    """Sends a real email if MAIL_USER and MAIL_PASS are set. Otherwise does nothing."""
    user, pw = os.environ.get("MAIL_USER"), os.environ.get("MAIL_PASS")
    if not (user and pw):
        return
    def work():
        try:
            msg = EmailMessage()
            msg["From"], msg["To"], msg["Subject"] = user, to, subject
            msg.set_content(body)
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as s:
                s.login(user, pw)
                s.send_message(msg)
        except Exception as e:
            print("Email failed:", e)
    threading.Thread(target=work, daemon=True).start()


def notify(user_id, message):
    """In-app notification (always) + email (if configured). Caller must commit."""
    u = db.session.get(User, user_id)
    if u:
        db.session.add(Notification(user_id=user_id, message=message))
        send_email(u.email, "InternBridge update", message)


def match_score(project, job):
    """Percent of the internship's required skills found in the project text."""
    text = f"{project.title} {project.description}".lower()
    skills = [s.strip().lower() for s in (job.skills or "").split(",") if s.strip()]
    if not skills:
        return 0, []
    hit = [s for s in skills if s in text]
    return round(100 * len(hit) / len(skills)), hit


def run_checks(c):
    site = (c.website or "").lower().replace("https://", "").replace("http://", "")
    site = site.replace("www.", "").split("/")[0]
    domain = c.user.email.split("@")[1].lower()
    return [
        ("Company name provided", len(c.name or "") > 2),
        ("CIN format is valid", bool(re.fullmatch(r"[LU]\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6}", c.cin or ""))),
        ("GSTIN format is valid", bool(re.fullmatch(r"\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]", c.gst or ""))),
        ("Official email (not Gmail/Yahoo etc.)", domain not in FREE_MAIL),
        ("Email domain matches website", domain == site),
        ("Registration certificate uploaded", bool(c.reg_doc)),
        ("Signatory named + ID/authorization uploaded", bool(c.sign_name) and bool(c.sign_doc)),
    ]


app.jinja_env.globals["run_checks"] = run_checks


@app.context_processor
def inject():
    unread = 0
    if current_user.is_authenticated:
        unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return dict(DOMAINS=DOMAINS, unread=unread)


@app.errorhandler(413)
def too_big(e):
    flash("File too large. Maximum size is 5 MB.", "error")
    return redirect(request.referrer or url_for("home"))


def verified_company():
    c = current_user.company
    if not c or c.status != "verified":
        flash("Your company must be verified first.", "error")
        return None
    return c


# ---------- PUBLIC PAGES ----------
@app.route("/")
def home():
    return render_template("home.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        role = request.form["role"]
        if role not in ("student", "company"):
            abort(400)
        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
        elif User.query.filter_by(email=email).first():
            flash("That email is already registered.", "error")
        else:
            u = User(email=email, password_hash=generate_password_hash(password), role=role)
            db.session.add(u)
            db.session.commit()
            login_user(u)
            return redirect(url_for("dashboard"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = User.query.filter_by(email=request.form["email"].strip().lower()).first()
        if u and check_password_hash(u.password_hash, request.form["password"]):
            login_user(u)
            return redirect(url_for("dashboard"))
        flash("Wrong email or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    logout_user()
    return redirect(url_for("home"))


@app.route("/forgot", methods=["GET", "POST"])
def forgot():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        if User.query.filter_by(email=email).first():
            link = url_for("reset", token=serializer.dumps(email, salt="reset"), _external=True)
            send_email(email, "Reset your InternBridge password",
                       f"Click this link to set a new password (valid for 1 hour):\n{link}")
            print("Password reset link:", link)  # visible in the server log for demos
        flash("If that email is registered, a reset link has been sent.", "ok")
        return redirect(url_for("login"))
    return render_template("forgot.html")


@app.route("/reset/<token>", methods=["GET", "POST"])
def reset(token):
    try:
        email = serializer.loads(token, salt="reset", max_age=3600)
    except (BadSignature, SignatureExpired):
        flash("That reset link is invalid or expired.", "error")
        return redirect(url_for("forgot"))
    if request.method == "POST":
        pw = request.form["password"]
        if len(pw) < 6:
            flash("Password must be at least 6 characters.", "error")
        else:
            u = User.query.filter_by(email=email).first()
            u.password_hash = generate_password_hash(pw)
            db.session.commit()
            flash("Password changed. Please log in.", "ok")
            return redirect(url_for("login"))
    return render_template("reset.html")


@app.route("/dashboard")
@login_required
def dashboard():
    return redirect(url_for({"company": "company_dashboard", "student": "student_dashboard",
                             "admin": "admin"}[current_user.role]))


@app.route("/files/<name>")
@login_required
def files(name):
    return send_from_directory(app.config["UPLOAD_FOLDER"], name)


@app.route("/notifications")
@login_required
def notifications():
    items = (Notification.query.filter_by(user_id=current_user.id)
             .order_by(Notification.id.desc()).limit(30).all())
    shown = [(n.message, n.created, n.is_read) for n in items]
    for n in items:
        n.is_read = True
    db.session.commit()
    return render_template("notifications.html", items=shown)


# ---------- COMPANY ----------
@app.route("/company")
@role_required("company")
def company_dashboard():
    c = current_user.company
    if not c:
        return redirect(url_for("company_register"))
    counts = {j.id: Application.query.filter_by(internship_id=j.id).count() for j in c.jobs}
    selected = (Application.query.join(Internship)
                .filter(Internship.company_id == c.id, Application.status == "selected").count())
    return render_template("company_dashboard.html", c=c, counts=counts,
                           total=sum(counts.values()), selected=selected)


@app.route("/company/register", methods=["GET", "POST"])
@role_required("company")
def company_register():
    if current_user.company:
        return redirect(url_for("company_dashboard"))
    if request.method == "POST":
        f = request.form
        c = Company(user_id=current_user.id, name=f["name"].strip(),
                    cin=f["cin"].strip().upper(), gst=f["gst"].strip().upper(),
                    website=f["website"].strip(), sign_name=f["sign_name"].strip(),
                    sign_role=f["sign_role"].strip(),
                                reg_doc=save_file(request.files.get("reg_doc")),
                    sign_doc=save_file(request.files.get("sign_doc")),
                    logo=save_file(request.files.get("logo")))
        db.session.add(c)
        for ad in User.query.filter_by(role="admin"):
            notify(ad.id, f"New company waiting for verification: {c.name}")
        db.session.commit()
        flash("Submitted for verification.", "ok")
        return redirect(url_for("company_dashboard"))
    return render_template("company_register.html")


@app.route("/company/resubmit", methods=["POST"])
@role_required("company")
def company_resubmit():
    c = current_user.company
    if not c or c.status != "more_info":
        abort(403)
    name = save_file(request.files.get("extra_doc"))
    if not name:
        flash("Please attach a PNG, JPG or PDF file.", "error")
        return redirect(url_for("company_dashboard"))
    c.extra_doc, c.status = name, "pending"
    for ad in User.query.filter_by(role="admin"):
        notify(ad.id, f"{c.name} sent the extra documents you asked for.")
    db.session.commit()
    flash("Sent to the admin for review.", "ok")
    return redirect(url_for("company_dashboard"))


@app.route("/company/post", methods=["GET", "POST"])
@role_required("company")
def post_job():
    c = verified_company()
    if not c:
        return redirect(url_for("company_dashboard"))
    if request.method == "POST":
        f = request.form
        db.session.add(Internship(company_id=c.id, title=f["title"], domain=f["domain"],
                                  skills=f["skills"], duration=f["duration"],
                                  description=f["description"]))
        db.session.commit()
        flash("Internship published.", "ok")
        return redirect(url_for("company_dashboard"))
    return render_template("post_job.html")


@app.route("/company/applicants")
@role_required("company")
def applicants():
    c = verified_company()
    if not c:
        return redirect(url_for("company_dashboard"))
    apps = (Application.query.join(Internship)
            .filter(Internship.company_id == c.id)
            .order_by(Application.score.desc()).all())
    return render_template("applicants.html", apps=apps)


@app.route("/application/<int:aid>/<status>", methods=["POST"])
@role_required("company")
def update_application(aid, status):
    a = db.session.get(Application, aid) or abort(404)
    if a.internship.company.user_id != current_user.id:
        abort(403)
    if status not in ("shortlisted", "selected", "rejected"):
        abort(400)
    reason = request.form.get("reason", "").strip()
    if status == "rejected" and not reason:
        flash("Please give a reason so the student can improve.", "error")
        return redirect(url_for("applicants"))
    a.status, a.reason = status, reason
    notify(a.student_id, f"Your application for {a.internship.title} is now {status}."
                         + (f" Feedback: {reason}" if reason else ""))
    db.session.commit()
    return redirect(url_for("applicants"))


# ---------- STUDENT ----------
@app.route("/student", methods=["GET", "POST"])
@role_required("student")
def student_dashboard():
    if request.method == "POST":
        f = request.form
        link = f.get("link", "").strip()
        if link and not link.startswith(("http://", "https://")):
            link = ""
        db.session.add(Project(student_id=current_user.id, title=f["title"], domain=f["domain"],
                               description=f["description"], link=link,
                               file=save_file(request.files.get("file"))))
        db.session.commit()
        flash("Project saved.", "ok")
        return redirect(url_for("student_dashboard"))
    projects = Project.query.filter_by(student_id=current_user.id).all()
    return render_template("student_dashboard.html", projects=projects)


@app.route("/profile", methods=["GET", "POST"])
@role_required("student")
def profile():
    p = current_user.profile
    if request.method == "POST":
        if not p:
            p = Profile(user_id=current_user.id)
            db.session.add(p)
        f = request.form
        p.full_name, p.college = f["full_name"].strip(), f["college"].strip()
        p.skills, p.bio = f["skills"].strip(), f["bio"].strip()
        db.session.commit()
        flash("Profile saved.", "ok")
        return redirect(url_for("profile"))
    return render_template("profile.html", p=p)


@app.route("/jobs")
@role_required("student")
def jobs():
    q = request.args.get("q", "").strip()
    domain = request.args.get("domain", "").strip()
    query = Internship.query.join(Company).filter(Company.status == "verified")
    if domain:
        query = query.filter(Internship.domain == domain)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Internship.title.ilike(like), Internship.skills.ilike(like),
                                 Internship.description.ilike(like)))
    projects = Project.query.filter_by(student_id=current_user.id).all()
    applied = {a.internship_id: a for a in Application.query.filter_by(student_id=current_user.id)}
    rows = []
    for j in query.order_by(Internship.id.desc()).all():
        matches = [p for p in projects if p.domain == j.domain]
        best = None
        for p in matches:
            sc, hit = match_score(p, j)
            if best is None or sc > best[0]:
                best = (sc, hit, p)
        rows.append(dict(job=j, matches=matches, best=best, applied=applied.get(j.id)))
    return render_template("jobs.html", rows=rows, q=q, domain=domain)


@app.route("/apply/<int:job_id>", methods=["POST"])
@role_required("student")
def apply(job_id):
    job = db.session.get(Internship, job_id) or abort(404)
    if job.company.status != "verified":
        abort(403)
    p = db.session.get(Project, int(request.form.get("project_id", 0)))
    if not p or p.student_id != current_user.id or p.domain != job.domain:
        flash("You need a project in this internship's domain.", "error")
    elif Application.query.filter_by(student_id=current_user.id, internship_id=job.id).first():
        flash("You already applied.", "error")
    else:
        sc, _ = match_score(p, job)
        db.session.add(Application(student_id=current_user.id, internship_id=job.id,
                                   project_id=p.id, score=sc))
        who = current_user.profile.full_name if current_user.profile and current_user.profile.full_name else current_user.email
        notify(job.company.user_id, f"New application for {job.title} from {who} (match {sc}%).")
        db.session.commit()
        flash("Applied successfully!", "ok")
    return redirect(url_for("jobs"))


@app.route("/my-applications")
@role_required("student")
def my_applications():
    apps = Application.query.filter_by(student_id=current_user.id).order_by(Application.id.desc()).all()
    return render_template("my_applications.html", apps=apps)


# ---------- ADMIN ----------
@app.route("/admin")
@role_required("admin")
def admin():
    companies = Company.query.order_by(Company.id.desc()).all()
    stats = dict(
        companies=Company.query.count(),
        verified=Company.query.filter_by(status="verified").count(),
        pending=Company.query.filter(Company.status.in_(["pending", "more_info"])).count(),
        students=User.query.filter_by(role="student").count(),
        internships=Internship.query.count(),
        applications=Application.query.count(),
        selected=Application.query.filter_by(status="selected").count())
    log = AuditLog.query.order_by(AuditLog.id.desc()).limit(15).all()
    return render_template("admin.html", companies=companies, stats=stats, log=log)


@app.route("/admin/company/<int:cid>/<action>", methods=["POST"])
@role_required("admin")
def admin_action(cid, action):
    c = db.session.get(Company, cid) or abort(404)
    reason = request.form.get("reason", "").strip()
    if action == "approve":
        c.status, c.reason, label = "verified", "", "approved"
        msg = f"🎉 {c.name} is verified. You can now post internships."
    elif action in ("reject", "request"):
        if not reason:
            flash("Please write a reason.", "error")
            return redirect(url_for("admin"))
        c.reason = reason
        if action == "reject":
            c.status, label = "rejected", "rejected"
            msg = f"Your company was rejected: {reason}"
        else:
            c.status, label = "more_info", "requested more documents"
            msg = f"The admin needs more information: {reason}"
    else:
        abort(400)
    db.session.add(AuditLog(admin_email=current_user.email, company_name=c.name,
                            action=label, reason=reason))
    notify(c.user_id, msg)
    db.session.commit()
    return redirect(url_for("admin"))


# ---------- START ----------
with app.app_context():
    db.create_all()
    if not User.query.filter_by(role="admin").first():
        db.session.add(User(email="admin@portal.com", role="admin",
                            password_hash=generate_password_hash(os.environ.get("ADMIN_PASSWORD", "admin123"))))
        db.session.commit()

if __name__ == "__main__":
    app.run(debug=True)