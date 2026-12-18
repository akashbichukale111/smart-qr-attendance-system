from datetime import datetime, timedelta, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
IST = timezone(timedelta(hours=5, minutes=30))


def now():
    """Current India time (naive) - all DB times are IST."""
    return datetime.now(IST).replace(tzinfo=None)


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, index=True)
    name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(10), nullable=False)            # student | teacher
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    must_change = db.Column(db.Boolean, default=True, nullable=False)
    active = db.Column(db.Boolean, default=True, nullable=False)
    roll_no = db.Column(db.Integer, unique=True)
    short_code = db.Column(db.String(10))
    phone = db.Column(db.String(20))
    mentor_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=now)
    mentor = db.relationship("User", remote_side=[id], backref="mentees")


class Subject(db.Model):
    __tablename__ = "subjects"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    kind = db.Column(db.String(12), nullable=False, default="theory")  # theory|practical|project|activity


class Slot(db.Model):
    """One cell of the weekly timetable."""
    __tablename__ = "timetable_slots"
    id = db.Column(db.Integer, primary_key=True)
    day = db.Column(db.Integer, nullable=False)       # 0=Mon .. 5=Sat
    period = db.Column(db.Integer, nullable=False)    # 1..6
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    co_teacher_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    room = db.Column(db.String(40))
    note = db.Column(db.String(60))
    subject = db.relationship("Subject")
    teacher = db.relationship("User", foreign_keys=[teacher_id])
    co_teacher = db.relationship("User", foreign_keys=[co_teacher_id])


class ClassSession(db.Model):
    """A lecture or custom session (Class/Lecture/Lab/Function) on a date."""
    __tablename__ = "class_sessions"
    id = db.Column(db.Integer, primary_key=True)
    slot_id = db.Column(db.Integer, db.ForeignKey("timetable_slots.id"), nullable=True)
    custom_title = db.Column(db.String(120))
    custom_kind = db.Column(db.String(30))
    date = db.Column(db.Date, nullable=False)
    opened_at = db.Column(db.DateTime, nullable=False, default=now)
    closes_at = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(8), nullable=False, default="open")   # open | closed
    opened_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    slot = db.relationship("Slot")
    starter = db.relationship("User", foreign_keys=[opened_by])
    __table_args__ = (db.UniqueConstraint("slot_id", "date", name="uq_slot_date"),)

    @property
    def display_title(self):
        return self.slot.subject.name if self.slot else (self.custom_title or "Custom Session")

    @property
    def display_sub(self):
        if self.slot:
            s = f"{self.slot.start_time.strftime('%I:%M').lstrip('0')} – {self.slot.end_time.strftime('%I:%M').lstrip('0')}"
            return f"{s} · {self.slot.room}" if self.slot.room else s
        parts = [p for p in (self.custom_kind or "Session", self.starter.name if self.starter else "") if p]
        return " · ".join(parts)

    def is_open(self):
        return self.status == "open" and now() < self.closes_at


class Attendance(db.Model):
    """Only PRESENT rows are stored; everyone else is automatically absent."""
    __tablename__ = "attendance"
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("class_sessions.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    marked_at = db.Column(db.DateTime, nullable=False, default=now)
    method = db.Column(db.String(10), nullable=False, default="qr")   # qr | code | manual
    session = db.relationship("ClassSession")
    student = db.relationship("User")
    __table_args__ = (db.UniqueConstraint("session_id", "student_id", name="uq_session_student"),)
