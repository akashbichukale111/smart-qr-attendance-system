import os
from datetime import timedelta
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _default_db_uri():
    if os.environ.get("VERCEL"):
        return "sqlite:////tmp/qrattend.db"
    return "mysql+pymysql://root:@localhost/qrattend?charset=utf8mb4"


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or _default_db_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = (
        {} if SQLALCHEMY_DATABASE_URI.startswith("sqlite")
        else {"pool_pre_ping": True, "pool_recycle": 280}
    )
    # students log in once; the cookie keeps them signed in for ~6 months
    PERMANENT_SESSION_LIFETIME = timedelta(days=180)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "1" if os.environ.get("VERCEL") else "0") == "1"
    QR_ROTATE_SECONDS = int(os.environ.get("QR_ROTATE_SECONDS", "30"))
    PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
    STUDENT_DEFAULT_PASSWORD = os.environ.get("STUDENT_DEFAULT_PASSWORD", "Viit@2026")
    TEACHER_DEFAULT_PASSWORD = os.environ.get("TEACHER_DEFAULT_PASSWORD", "Teach@2026")
    PASS_PERCENT = 75
