import hashlib, hmac, secrets, time
from flask import abort, current_app, request, session


def _key():
    return current_app.config["SECRET_KEY"].encode()


def window():
    return int(time.time() // current_app.config["QR_ROTATE_SECONDS"])


def seconds_left():
    r = current_app.config["QR_ROTATE_SECONDS"]
    return r - (time.time() % r)


def token_for(sid, w):
    return hmac.new(_key(), f"t:{sid}:{w}".encode(), hashlib.sha256).hexdigest()[:20]


def code_for(sid, w):
    d = hmac.new(_key(), f"c:{sid}:{w}".encode(), hashlib.sha256).digest()
    return f"{int.from_bytes(d[:4], 'big') % 1000000:06d}"


def _eq(a, b):
    return hmac.compare_digest(str(a).encode(), str(b).encode())


def valid_token(sid, tok):
    w = window()
    return any(_eq(token_for(sid, x), tok) for x in (w, w - 1))


def valid_code(sid, code):
    w = window()
    return any(_eq(code_for(sid, x), code) for x in (w, w - 1))


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)
    return session["csrf"]


def check_csrf():
    tok = request.form.get("csrf") or request.headers.get("X-CSRF-Token") or ""
    if not tok or not _eq(tok, session.get("csrf", "")):
        abort(400, "Session expired — please refresh the page.")


_fails = {}


def too_many_failures(uid, limit=8, per=60):
    t = time.time()
    _fails[uid] = [x for x in _fails.get(uid, []) if t - x < per]
    return len(_fails[uid]) >= limit


def note_failure(uid):
    _fails.setdefault(uid, []).append(time.time())
