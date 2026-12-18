import base64, csv, io, os
from datetime import timedelta
from functools import wraps

import qrcode
from flask import (Flask, Response, abort, flash, g, jsonify, redirect, render_template,
                   request, session, url_for)
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash

import services as svc
from config import Config
from models import Attendance, ClassSession, Slot, Subject, User, db, now
from security import (check_csrf, code_for, csrf_token, note_failure, seconds_left,
                      token_for, too_many_failures, valid_code, valid_token, window)

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]


def qr_data_url(text):
    img = qrcode.make(text, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def base_url(app):
    return app.config["PUBLIC_BASE_URL"] or request.host_url.rstrip("/")


def home_for(u):
    if u.is_admin:
        return url_for("admin_home")
    return url_for("student_home") if u.role == "student" else url_for("teacher_home")


def needs(role=None, admin=False):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            if not g.user:
                if request.path.startswith("/api/"):
                    return jsonify(status="fail", message="Please log in first."), 401
                return redirect(url_for("login", next=request.full_path.rstrip("?")))
            if admin and not g.user.is_admin:
                abort(403)
            if role and g.user.role != role:
                abort(403)
            return f(*a, **k)
        return w
    return deco


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
    db.init_app(app)
    app.jinja_env.globals["PASS"] = app.config["PASS_PERCENT"]

    # ------------------------------------------------------------------ hooks
    @app.before_request
    def load_user():
        g.user = None
        uid = session.get("uid")
        if uid:
            u = db.session.get(User, uid)
            if u and u.active:
                g.user = u
            else:
                session.pop("uid", None)
        if request.method == "POST" and request.endpoint != "static":
            check_csrf()
        if (g.user and g.user.must_change
                and request.endpoint not in ("profile", "logout", "static")):
            return redirect(url_for("profile"))

    @app.context_processor
    def inject():
        return dict(csrf_token=csrf_token, DAYS=DAYS, now=now, PASS=app.config["PASS_PERCENT"],
                    home_url=home_for(g.user) if g.user else "/")

    @app.template_filter("hm")
    def hm_filter(t):
        return t.strftime("%I:%M").lstrip("0") if t else ""

    @app.errorhandler(403)
    def e403(e):
        return render_template("error.html", code=403, msg="You do not have permission to access this page."), 403

    @app.errorhandler(404)
    def e404(e):
        return render_template("error.html", code=404, msg="Page not found."), 404

    @app.errorhandler(400)
    def e400(e):
        return render_template("error.html", code=400, msg=getattr(e, "description", "Invalid request.")), 400

    # ------------------------------------------------------------------ public
    @app.route("/")
    def landing():
        if g.user:
            return redirect(home_for(g.user))
        return render_template("landing.html", qr=qr_data_url(base_url(app) + "/login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.user:
            return redirect(home_for(g.user))
        if request.method == "POST":
            nxt = request.args.get("next", "")
            if not nxt.startswith("/") or nxt.startswith("//"):
                nxt = ""
            if request.form.get("mode") == "gmail":
                email = request.form.get("email", "").strip().lower()
                if "@" not in email or "." not in email.split("@")[-1]:
                    flash("Please enter a valid Gmail address.", "error")
                    return render_template("login.html")
                u = User.query.filter_by(email=email, role="student", active=True).first()
                if u:
                    session.clear()
                    session.permanent = True
                    session["uid"] = u.id
                    csrf_token()
                    return redirect(nxt or home_for(u))
                session["pending_email"] = email
                if nxt:
                    session["next_url"] = nxt
                return redirect(url_for("select_student"))
            uname = request.form.get("username", "").strip().lower()
            if uname.isdigit():
                uname = f"mca{int(uname):02d}"
            u = User.query.filter_by(username=uname).first()
            if u and u.active and check_password_hash(u.password_hash, request.form.get("password", "")):
                session.clear()
                session.permanent = True
                session["uid"] = u.id
                csrf_token()
                return redirect(nxt or home_for(u))
            flash("Invalid username or password.", "error")
        return render_template("login.html")

    @app.route("/login/select-student", methods=["GET", "POST"])
    def select_student():
        if g.user:
            return redirect(home_for(g.user))
        email = session.get("pending_email")
        if not email:
            return redirect(url_for("login"))
        students = User.query.filter_by(role="student", active=True).order_by(User.roll_no).all()
        if request.method == "POST":
            stu = db.session.get(User, request.form.get("student_id", type=int))
            if not stu or stu.role != "student" or not stu.active:
                flash("Please select your name from the list.", "error")
            elif stu.email and stu.email != email:
                flash("This student is already linked to another Gmail. Contact HoD/teacher to unlink.", "error")
            else:
                stu.email = email
                stu.must_change = False
                db.session.commit()
                nxt = session.pop("next_url", "")
                session.clear()
                session.permanent = True
                session["uid"] = stu.id
                csrf_token()
                flash(f"Welcome {stu.name}! Your Gmail is linked.", "ok")
                return redirect(nxt or url_for("student_home"))
        return render_template("select_student.html", email=email, students=students)

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.route("/profile", methods=["GET", "POST"])
    @needs()
    def profile():
        if request.method == "POST":
            old, new, new2 = (request.form.get(k, "") for k in ("old", "new", "new2"))
            if not check_password_hash(g.user.password_hash, old):
                flash("Current password is incorrect.", "error")
            elif len(new) < 6 or new != new2:
                flash("New password must be at least 6 characters and match in both fields.", "error")
            else:
                g.user.password_hash = generate_password_hash(new)
                g.user.must_change = False
                db.session.commit()
                flash("Password updated ✅", "ok")
                return redirect(home_for(g.user))
        return render_template("profile.html")

    @app.route("/timetable")
    @needs()
    def timetable():
        slots = Slot.query.order_by(Slot.day, Slot.period, Slot.id).all()
        grid = {}
        for s in slots:
            grid.setdefault((s.day, s.period), []).append(s)
        times = {s.period: (s.start_time, s.end_time) for s in slots}
        return render_template("timetable.html", grid=grid, times=times, today=now().weekday())

    # ------------------------------------------------------------------ marking
    def do_mark(student, sid, token=None, code=None):
        cs = db.session.get(ClassSession, sid)
        if not cs:
            return "fail", "Lecture session not found.", None
        if too_many_failures(student.id):
            return "fail", "Too many invalid attempts. Please wait 1 minute.", cs
        if not cs.is_open():
            return "fail", "This QR code has expired or attendance is closed ⏰", cs
        ok = valid_token(sid, token) if token is not None else valid_code(sid, code or "")
        if not ok:
            note_failure(student.id)
            return "fail", "QR / code has expired. Please scan the latest QR shown on screen.", cs
        if Attendance.query.filter_by(session_id=sid, student_id=student.id).first():
            return "dup", "Attendance already marked ✅", cs
        try:
            db.session.add(Attendance(session_id=sid, student_id=student.id, method="qr" if token else "code"))
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return "dup", "Attendance already marked ✅", cs
        return "ok", "Attendance marked! 🎉", cs

    @app.route("/a/<int:sid>/<token>")
    @needs()
    def qr_landing(sid, token):
        """Opened when a student scans the QR with the normal phone camera."""
        if g.user.role != "student":
            return render_template("mark_result.html", status="fail", msg="Only students can mark attendance.", cs=None)
        status, msg, cs = do_mark(g.user, sid, token=token)
        return render_template("mark_result.html", status=status, msg=msg, cs=cs)

    @app.post("/api/mark")
    @needs("student")
    def api_mark():
        d = request.get_json(silent=True) or {}
        if d.get("code"):
            code = str(d["code"]).strip()
            open_now = ClassSession.query.filter_by(date=now().date(), status="open").all()
            for cs in open_now:
                if cs.is_open() and valid_code(cs.id, code):
                    st, msg, cs = do_mark(g.user, cs.id, code=code)
                    break
            else:
                note_failure(g.user.id)
                st, msg, cs = "fail", "Invalid or expired code.", None
        else:
            try:
                sid = int(d.get("sid"))
            except (TypeError, ValueError):
                return jsonify(status="fail", message="Invalid QR code."), 400
            st, msg, cs = do_mark(g.user, sid, token=str(d.get("token", "")))
        return jsonify(status=st, message=msg,
                       subject=cs.display_title if cs else None)

    # ------------------------------------------------------------------ student
    @app.route("/student")
    @needs("student")
    def student_home():
        today = now().date()
        wd = today.weekday()
        slots = Slot.query.filter_by(day=wd).order_by(Slot.period, Slot.id).all() if wd < 6 else []
        sess = {c.slot_id: c for c in ClassSession.query.filter_by(date=today)}
        mine = {a.session_id for a in Attendance.query.filter_by(student_id=g.user.id)}
        t = now().time()
        items = []
        for s in slots:
            cs = sess.get(s.id)
            if cs and cs.is_open():
                state = "live"
            elif cs and cs.id in mine:
                state = "present"
            elif cs:
                state = "absent"
            elif t > s.end_time:
                state = "missed"
            elif s.start_time <= t <= s.end_time:
                state = "now"
            else:
                state = "later"
            items.append(dict(slot=s, cs=cs, state=state, marked=bool(cs and cs.id in mine)))
        rows, total = svc.student_stats(g.user)
        live_sessions = [
            dict(id=i["cs"].id, title=i["slot"].subject.name, sub=i["slot"].teacher.name if i["slot"].teacher else "")
            for i in items if i["state"] == "live" and not i["marked"]
        ]
        for cs in ClassSession.query.filter_by(slot_id=None, date=today, status="open").order_by(ClassSession.id.desc()):
            if cs.is_open() and cs.id not in mine:
                live_sessions.append(dict(id=cs.id, title=cs.display_title, sub=cs.display_sub))
        return render_template("student_home.html", items=items, total=total, wd=wd,
                               live=live_sessions)

    @app.route("/student/scan")
    @needs("student")
    def student_scan():
        return render_template("student_scan.html")

    @app.route("/student/attendance")
    @needs("student")
    def student_attendance():
        rows, total = svc.student_stats(g.user)
        hist = (db.session.query(Attendance, ClassSession, Slot)
                .join(ClassSession, Attendance.session_id == ClassSession.id)
                .outerjoin(Slot, ClassSession.slot_id == Slot.id)
                .filter(Attendance.student_id == g.user.id)
                .order_by(Attendance.marked_at.desc()).limit(40).all())
        return render_template("student_attendance.html", rows=rows, total=total, hist=hist)

    # ------------------------------------------------------------------ teacher
    def can_run(slot):
        return g.user.is_admin or g.user.id in (slot.teacher_id, slot.co_teacher_id)

    @app.route("/teacher")
    @needs("teacher")
    def teacher_home():
        today = now().date()
        wd = today.weekday()
        slots = []
        if wd < 6:
            slots = (Slot.query.filter_by(day=wd)
                     .filter(or_(Slot.teacher_id == g.user.id, Slot.co_teacher_id == g.user.id))
                     .order_by(Slot.period, Slot.id).all())
        sess = {c.slot_id: c for c in ClassSession.query.filter_by(date=today)}
        counts = svc.session_counts()
        t = now().time()
        items = []
        for s in slots:
            cs = sess.get(s.id)
            if cs and cs.is_open():
                state = "live"
            elif cs:
                state = "done"
            elif s.start_time <= t <= s.end_time:
                state = "now"
            elif t > s.end_time:
                state = "missed"
            else:
                state = "later"
            items.append(dict(slot=s, cs=cs, state=state, n=counts.get(cs.id, 0) if cs else 0))
        total = User.query.filter_by(role="student", active=True).count()
        cq = ClassSession.query.filter_by(slot_id=None, date=today)
        if not g.user.is_admin:
            cq = cq.filter_by(opened_by=g.user.id)
        custom_sessions = [dict(cs=c, n=counts.get(c.id, 0)) for c in cq.order_by(ClassSession.id.desc()).all()]
        return render_template("teacher_home.html", items=items, total=total, wd=wd,
                               custom_sessions=custom_sessions)

    @app.post("/teacher/custom-qr")
    @needs("teacher")
    def teacher_custom_qr():
        title = (request.form.get("title") or "").strip()
        kind = (request.form.get("kind") or "Class").strip()
        try:
            mins = max(1, min(180, int(request.form.get("minutes", 10))))
        except ValueError:
            mins = 10
        if not title:
            flash("Please enter a name/title for the session (e.g. Python Lab, Function).", "error")
            return redirect(url_for("teacher_home"))
        cs = ClassSession(slot_id=None, custom_title=title, custom_kind=kind, date=now().date(),
                          opened_at=now(), closes_at=now() + timedelta(minutes=mins), opened_by=g.user.id)
        db.session.add(cs)
        db.session.commit()
        return redirect(url_for("teacher_session", sid=cs.id))

    @app.post("/teacher/start/<int:slot_id>")
    @needs("teacher")
    def teacher_start(slot_id):
        slot = db.session.get(Slot, slot_id) or abort(404)
        if not can_run(slot):
            abort(403)
        try:
            mins = max(1, min(60, int(request.form.get("minutes", 10))))
        except ValueError:
            mins = 10
        today = now().date()
        cs = ClassSession.query.filter_by(slot_id=slot.id, date=today).first()
        if cs:
            cs.status, cs.closes_at = "open", now() + timedelta(minutes=mins)
        else:
            cs = ClassSession(slot_id=slot.id, date=today, opened_at=now(),
                              closes_at=now() + timedelta(minutes=mins), opened_by=g.user.id)
            db.session.add(cs)
        db.session.commit()
        return redirect(url_for("teacher_session", sid=cs.id))

    def get_session(sid):
        cs = db.session.get(ClassSession, sid) or abort(404)
        if cs.slot:
            if not can_run(cs.slot):
                abort(403)
        elif not (g.user.is_admin or cs.opened_by == g.user.id):
            abort(403)
        return cs

    @app.route("/teacher/session/<int:sid>")
    @needs("teacher")
    def teacher_session(sid):
        cs = get_session(sid)
        return render_template("teacher_session.html", cs=cs)

    @app.get("/api/session/<int:sid>/live")
    @needs("teacher")
    def api_live(sid):
        cs = get_session(sid)
        w = window()
        is_open = cs.is_open()
        present = {a.student_id: a for a in Attendance.query.filter_by(session_id=sid)}
        students = User.query.filter_by(role="student", active=True).order_by(User.roll_no).all()
        data = dict(
            open=is_open,
            remaining=max(0, int((cs.closes_at - now()).total_seconds())) if is_open else 0,
            w=w, rotate=round(seconds_left(), 1), count=len(present), total=len(students),
            students=[dict(id=s.id, roll=s.roll_no, name=s.name, present=s.id in present,
                           at=present[s.id].marked_at.strftime("%I:%M:%S %p") if s.id in present else "",
                           method=present[s.id].method if s.id in present else "")
                      for s in students])
        if is_open and request.args.get("w", type=int) != w:
            url = f"{base_url(app)}/a/{sid}/{token_for(sid, w)}"
            data["qr"], data["code"] = qr_data_url(url), code_for(sid, w)
        return jsonify(data)

    @app.post("/api/session/<int:sid>/toggle")
    @needs("teacher")
    def api_toggle(sid):
        cs = get_session(sid)
        stu = db.session.get(User, (request.get_json(silent=True) or {}).get("student_id"))
        if not stu or stu.role != "student":
            abort(400)
        a = Attendance.query.filter_by(session_id=cs.id, student_id=stu.id).first()
        if a:
            db.session.delete(a)
        else:
            db.session.add(Attendance(session_id=cs.id, student_id=stu.id, method="manual"))
        db.session.commit()
        return jsonify(ok=True)

    @app.post("/api/session/<int:sid>/extend")
    @needs("teacher")
    def api_extend(sid):
        cs = get_session(sid)
        mins = int((request.get_json(silent=True) or {}).get("minutes", 5))
        base = max(now(), cs.closes_at) if cs.status == "open" else now()
        cs.status, cs.closes_at = "open", base + timedelta(minutes=max(1, min(60, mins)))
        db.session.commit()
        return jsonify(ok=True)

    @app.post("/teacher/session/<int:sid>/close")
    @needs("teacher")
    def teacher_close(sid):
        cs = get_session(sid)
        cs.status = "closed"
        db.session.commit()
        flash("Attendance closed. Students who did not scan are automatically marked Absent.", "ok")
        return redirect(url_for("teacher_home"))

    @app.route("/teacher/session/<int:sid>/export.csv")
    @needs("teacher")
    def session_csv(sid):
        cs = get_session(sid)
        present = {a.student_id: a for a in Attendance.query.filter_by(session_id=sid)}
        out = io.StringIO()
        w = csv.writer(out)
        w.writerow(["Roll", "Name", "Status", "Time", "Method"])
        for s in User.query.filter_by(role="student", active=True).order_by(User.roll_no):
            a = present.get(s.id)
            w.writerow([s.roll_no, s.name, "Present" if a else "Absent",
                        a.marked_at.strftime("%H:%M:%S") if a else "", a.method if a else ""])
        code = cs.slot.subject.code if cs.slot else (cs.custom_kind or "session")
        name = f"{code}_{cs.date}.csv"
        return Response(out.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": f"attachment; filename={name}"})

    @app.route("/teacher/subjects")
    @needs("teacher")
    def teacher_subjects():
        q = Subject.query.join(Slot, Slot.subject_id == Subject.id)
        if not g.user.is_admin:
            q = q.filter(or_(Slot.teacher_id == g.user.id, Slot.co_teacher_id == g.user.id))
        subs = q.distinct().order_by(Subject.id).all()
        held = svc.held_by_subject()
        return render_template("teacher_subjects.html", subs=subs, held=held)

    @app.route("/teacher/subject/<int:subject_id>")
    @needs("teacher")
    def teacher_subject(subject_id):
        sub = db.session.get(Subject, subject_id) or abort(404)
        sessions, counts, rows = svc.subject_report(subject_id)
        return render_template("teacher_subject.html", sub=sub, sessions=sessions, counts=counts, rows=rows)

    @app.route("/teacher/subject/<int:subject_id>.csv")
    @needs("teacher")
    def subject_csv(subject_id):
        sub = db.session.get(Subject, subject_id) or abort(404)
        _, _, rows = svc.subject_report(subject_id)
        out = io.StringIO()
        w = csv.writer(out)
        w.writerow(["Roll", "Name", "Attended", "Held", "Percent"])
        for r in rows:
            w.writerow([r["student"].roll_no, r["student"].name, r["att"], r["held"], r["pct"] if r["pct"] is not None else ""])
        return Response(out.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": f"attachment; filename={sub.code}_attendance.csv"})

    @app.route("/teacher/mentees")
    @needs("teacher")
    def teacher_mentees():
        subjects, rows = svc.class_matrix(mentor_id=g.user.id)
        return render_template("teacher_mentees.html", rows=rows)

    # ------------------------------------------------------------------ admin
    @app.route("/admin")
    @needs(admin=True)
    def admin_home():
        subjects, rows = svc.class_matrix()
        today = now().date()
        live = [c for c in ClassSession.query.filter_by(date=today, status="open") if c.is_open()]
        counts = svc.session_counts()
        low = sorted([r for r in rows if r["pct"] is not None and r["pct"] < app.config["PASS_PERCENT"]],
                     key=lambda r: r["pct"])
        held = sum(svc.held_by_subject().values())
        avg = round(sum(r["pct"] for r in rows if r["pct"] is not None) / max(1, len([r for r in rows if r["pct"] is not None]))) if rows else 0
        return render_template("admin_home.html", n_students=len(rows), n_staff=User.query.filter_by(role="teacher").count(),
                               held=held, avg=avg, live=live, counts=counts, low=low[:10], n_low=len(low))

    @app.route("/admin/reports")
    @needs(admin=True)
    def admin_reports():
        mentor = request.args.get("mentor", type=int)
        subjects, rows = svc.class_matrix(mentor_id=mentor)
        mentors = User.query.filter_by(role="teacher").order_by(User.name).all()
        return render_template("admin_reports.html", subjects=subjects, rows=rows, mentors=mentors, mentor=mentor)

    @app.route("/admin/reports.csv")
    @needs(admin=True)
    def admin_reports_csv():
        subjects, rows = svc.class_matrix(mentor_id=request.args.get("mentor", type=int))
        out = io.StringIO()
        w = csv.writer(out)
        w.writerow(["Roll", "Name", "Mentor"] + [s.code for s in subjects] + ["Overall %"])
        for r in rows:
            w.writerow([r["student"].roll_no, r["student"].name, r["student"].mentor.name if r["student"].mentor else ""]
                       + [("" if r["per"][s.id]["pct"] is None else r["per"][s.id]["pct"]) for s in subjects]
                       + ["" if r["pct"] is None else r["pct"]])
        return Response(out.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=mca1_attendance.csv"})

    @app.route("/admin/users", methods=["GET", "POST"])
    @needs(admin=True)
    def admin_users():
        if request.method == "POST":
            f = request.form
            uname = f.get("username", "").strip().lower()
            if not uname or not f.get("name", "").strip():
                flash("Name and username are required.", "error")
            elif User.query.filter_by(username=uname).first():
                flash("This username already exists.", "error")
            else:
                role = f.get("role", "student")
                pw = app.config["STUDENT_DEFAULT_PASSWORD" if role == "student" else "TEACHER_DEFAULT_PASSWORD"]
                db.session.add(User(username=uname, name=f["name"].strip(), role=role,
                                    roll_no=f.get("roll_no", type=int) or None,
                                    mentor_id=f.get("mentor_id", type=int) or None,
                                    short_code=f.get("short_code") or None, phone=f.get("phone") or None,
                                    is_admin=bool(f.get("is_admin")), password_hash=generate_password_hash(pw)))
                db.session.commit()
                flash(f"Added {uname}. Default password: {pw}", "ok")
            return redirect(url_for("admin_users"))
        q = request.args.get("q", "").strip()
        qs = User.query
        if q:
            qs = qs.filter(or_(User.name.ilike(f"%{q}%"), User.username.ilike(f"%{q}%")))
        users = qs.order_by(User.role.desc(), User.roll_no, User.name).all()
        mentors = User.query.filter_by(role="teacher").order_by(User.name).all()
        return render_template("admin_users.html", users=users, mentors=mentors, q=q)

    @app.post("/admin/users/<int:uid>/<action>")
    @needs(admin=True)
    def admin_user_action(uid, action):
        u = db.session.get(User, uid) or abort(404)
        if action == "reset":
            pw = app.config["STUDENT_DEFAULT_PASSWORD" if u.role == "student" else "TEACHER_DEFAULT_PASSWORD"]
            u.password_hash, u.must_change = generate_password_hash(pw), True
            flash(f"Password for {u.username} reset to '{pw}'.", "ok")
        elif action == "toggle" and u.id != g.user.id:
            u.active = not u.active
            flash(f"{u.username} {'active' if u.active else 'disabled'}.", "ok")
        elif action == "unlink":
            u.email = None
            flash(f"Unlinked Gmail for {u.username}.", "ok")
        db.session.commit()
        return redirect(request.referrer or url_for("admin_users"))

    @app.route("/admin/timetable", methods=["GET", "POST"])
    @needs(admin=True)
    def admin_timetable():
        if request.method == "POST":
            s = db.session.get(Slot, request.form.get("slot_id", type=int)) or abort(404)
            s.subject_id = request.form.get("subject_id", type=int)
            s.teacher_id = request.form.get("teacher_id", type=int) or None
            s.co_teacher_id = request.form.get("co_teacher_id", type=int) or None
            s.room = request.form.get("room") or None
            db.session.commit()
            flash("Timetable updated ✅", "ok")
            return redirect(url_for("admin_timetable"))
        slots = Slot.query.order_by(Slot.day, Slot.period, Slot.id).all()
        return render_template("admin_timetable.html", slots=slots,
                               subjects=Subject.query.order_by(Subject.id).all(),
                               teachers=User.query.filter_by(role="teacher").order_by(User.name).all())

    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        print("Tables created.")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=os.environ.get("FLASK_DEBUG") == "1")
