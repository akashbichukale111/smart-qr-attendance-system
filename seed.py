"""Create tables and load the real MCA-I data.   Run:  python seed.py   (safe to re-run)"""
from datetime import time as T
from werkzeug.security import generate_password_hash
from app import create_app
from models import db, User, Subject, Slot
import seed_data as D


def hm(s):
    h, m = s.split(":")
    return T(int(h), int(m))


def run(app=None):
    app = app or create_app()
    with app.app_context():
        db.create_all()
        if User.query.count():
            print("Database already has data - nothing to do. (Drop the tables to reseed.)")
            return
        tp = app.config["TEACHER_DEFAULT_PASSWORD"]
        sp = app.config["STUDENT_DEFAULT_PASSWORD"]

        fac = {}
        for uname, name, short, phone, adm in D.FACULTY:
            u = User(username=uname, name=name, role="teacher", is_admin=adm, short_code=short,
                     phone=phone, password_hash=generate_password_hash(tp))
            db.session.add(u)
            fac[short] = u
        db.session.flush()

        for i, name in enumerate(D.STUDENTS, start=1):
            mentor = next(fac[k] for k, (a, b) in D.MENTOR_RANGES.items() if a <= i <= b)
            db.session.add(User(username=f"mca{i:02d}", name=name, role="student", roll_no=i,
                                mentor_id=mentor.id, password_hash=generate_password_hash(sp)))

        subj = {}
        for code, name, kind in D.SUBJECTS:
            s = Subject(code=code, name=name, kind=kind)
            db.session.add(s)
            subj[code] = s
        db.session.flush()

        for day, per, sc, t, co, room, note in D.TIMETABLE:
            a, b = D.PERIODS[per]
            db.session.add(Slot(day=day, period=per, start_time=hm(a), end_time=hm(b),
                                subject_id=subj[sc].id, teacher_id=fac[t].id,
                                co_teacher_id=fac[co].id if co else None, room=room, note=note))
        db.session.commit()
        print(f"Done: {len(D.FACULTY)} faculty, {len(D.STUDENTS)} students, "
              f"{len(D.SUBJECTS)} subjects, {len(D.TIMETABLE)} timetable slots.")
        print("Student login : mca01 ... mca61   password:", sp)
        print("Teacher login : mayank / ajit / anil / pallavi / reshma / pravin / namrata / payal   password:", tp)


if __name__ == "__main__":
    run()
