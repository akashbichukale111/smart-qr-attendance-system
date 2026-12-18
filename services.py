"""Attendance maths shared by student / teacher / admin pages."""
from sqlalchemy import func
from models import db, User, Subject, Slot, ClassSession, Attendance


def pct(a, h):
    return round(100 * a / h) if h else None


def held_by_subject():
    rows = (db.session.query(Slot.subject_id, func.count(ClassSession.id))
            .join(ClassSession, ClassSession.slot_id == Slot.id).group_by(Slot.subject_id).all())
    return dict(rows)


def attended_by_student_subject(student_id=None):
    q = (db.session.query(Attendance.student_id, Slot.subject_id, func.count(Attendance.id))
         .join(ClassSession, Attendance.session_id == ClassSession.id)
         .join(Slot, ClassSession.slot_id == Slot.id))
    if student_id:
        q = q.filter(Attendance.student_id == student_id)
    return {(s, sub): n for s, sub, n in q.group_by(Attendance.student_id, Slot.subject_id).all()}


def student_stats(student):
    held = held_by_subject()
    att = attended_by_student_subject(student.id)
    rows, ta, th = [], 0, 0
    for sub in Subject.query.order_by(Subject.id).all():
        h, a = held.get(sub.id, 0), att.get((student.id, sub.id), 0)
        rows.append(dict(subject=sub, held=h, att=a, pct=pct(a, h)))
        if sub.kind != "activity":
            ta, th = ta + a, th + h
    return rows, dict(att=ta, held=th, pct=pct(ta, th))


def class_matrix(mentor_id=None):
    q = User.query.filter_by(role="student", active=True)
    if mentor_id:
        q = q.filter_by(mentor_id=mentor_id)
    students = q.order_by(User.roll_no).all()
    subjects = Subject.query.order_by(Subject.id).all()
    held, att = held_by_subject(), attended_by_student_subject()
    rows = []
    for s in students:
        per, ta, th = {}, 0, 0
        for sub in subjects:
            h, a = held.get(sub.id, 0), att.get((s.id, sub.id), 0)
            per[sub.id] = dict(att=a, held=h, pct=pct(a, h))
            if sub.kind != "activity":
                ta, th = ta + a, th + h
        rows.append(dict(student=s, per=per, att=ta, held=th, pct=pct(ta, th)))
    return subjects, rows


def session_counts():
    return dict(db.session.query(Attendance.session_id, func.count(Attendance.id))
                .group_by(Attendance.session_id).all())


def subject_report(subject_id):
    sessions = (ClassSession.query.join(Slot, ClassSession.slot_id == Slot.id)
                .filter(Slot.subject_id == subject_id).order_by(ClassSession.date.desc(), ClassSession.id.desc()).all())
    ids = [s.id for s in sessions]
    counts = session_counts()
    att = {}
    if ids:
        for sid, n in (db.session.query(Attendance.student_id, func.count(Attendance.id))
                       .filter(Attendance.session_id.in_(ids)).group_by(Attendance.student_id).all()):
            att[sid] = n
    students = User.query.filter_by(role="student", active=True).order_by(User.roll_no).all()
    held = len(ids)
    rows = [dict(student=s, att=att.get(s.id, 0), held=held, pct=pct(att.get(s.id, 0), held)) for s in students]
    return sessions, counts, rows
