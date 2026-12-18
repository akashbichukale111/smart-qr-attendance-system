# QRMark — Smart QR Code-Based Attendance (VIIT, MCA-I, Batch 2025-27)

- **Live Deployment (Vercel):** https://qrattend-lovat.vercel.app
- **GitHub Repository:** https://github.com/akashbichukale111/smart-qr-attendance-system
- **Local Development URL:** http://localhost:5000

Flask + MySQL. Real data from the mentor-mentee list and the Semester-I timetable is pre-loaded:
**61 students, 8 faculty, 18 subjects, 37 timetable slots, 4 mentor groups.**

## How attendance works (automatic)
1. Teacher logs in → **Today** page shows *their* lectures taken from the timetable.
2. Click **▶ Start attendance** on the lecture → a QR + 6-digit code appears (use **Fullscreen** for the projector).
   The QR **changes every 30 s** (signed token), so a photo sent to a friend stops working.
3. Student scans with the in-app scanner, **or with the normal phone camera** — the link opens and attendance is marked immediately (login is remembered ~6 months).
4. Anyone who did not scan is **automatically Absent**. Teacher can still toggle individual students manually, extend time, close, export CSV.
5. Student sees subject-wise %, history, shortage (<75%). Teachers see subject reports + their **mentees**. HoD (admin) sees dashboard, shortage list, student×subject report, user management, timetable editor.

## Setup (Windows / Linux / Mac) — about 5 minutes
```bash
# 1. MySQL: create the database (or run schema.sql)
mysql -u root -proot -e "CREATE DATABASE IF NOT EXISTS qrattend CHARACTER SET utf8mb4;"

# 2. Python
python -m venv venv
venv\Scripts\activate          # Linux/Mac: source venv/bin/activate
pip install -r requirements.txt

# 3. Config
copy .env.example .env         # Linux/Mac: cp .env.example .env
#   edit .env  ->  SECRET_KEY and DATABASE_URL (e.g. mysql+pymysql://root:root@localhost/qrattend?charset=utf8mb4)

# 4. Create tables + load MCA-I data
python seed.py

# 5. Run
python app.py                  # http://localhost:5000
```
No MySQL yet? For a quick trial set `DATABASE_URL=sqlite:///dev.db` in `.env`.

## Deployment (Vercel)
The repository includes `vercel.json` and `api/index.py` for serverless deployment on Vercel:
```bash
vercel --prod --yes
```
* **Without `DATABASE_URL` set on Vercel:** automatically initializes and seeds an ephemeral SQLite database in `/tmp/qrattend.db` for instant demoing.
* **With `DATABASE_URL` set on Vercel:** connects to your persistent cloud MySQL database (e.g., Aiven, TiDB Cloud, Railway) and sets `COOKIE_SECURE=1` automatically over HTTPS.

## Logins (first login forces a password change)
| Who | Username | Password |
|---|---|---|
| Student | `mca01` … `mca61` (roll no.; typing just `1` also works) | `Viit@2026` |
| Faculty | `pravin`, `namrata`, `payal`, `anil`, `ajit`, `pallavi`, `reshma` | `Teach@2026` |
| HoD / Admin | `mayank` | `Teach@2026` |

Change defaults in `.env` before running `seed.py`. Admin → **Users** can reset any password.

## IMPORTANT: camera needs HTTPS
Phones only allow camera on **https** (or localhost). Options:
* **Test on your laptop + phones:** run the app, then `ngrok http 5000` (or `cloudflared tunnel --url http://localhost:5000`) and put the https URL in `.env` as `PUBLIC_BASE_URL=https://xxxx.ngrok-free.app`, `COOKIE_SECURE=1`.
* **Real college deployment:** PythonAnywhere (free MySQL + https), Render, Railway, or a college server with nginx + Let's Encrypt. Point WSGI to `wsgi.py` (`gunicorn wsgi:app`).
`PUBLIC_BASE_URL` must be the public https address — it is written inside the QR code.

## Project layout
```
app.py        routes (student / teacher / admin / QR marking API)
models.py     users, subjects, timetable_slots, class_sessions, attendance
security.py   rotating QR tokens, 6-digit codes, CSRF, rate-limit
services.py   attendance percentage queries
seed_data.py REAL MCA-I data (students, mentors, subjects, timetable)  <-- edit here for new batches
seed.py       creates tables + loads data
schema.sql    MySQL DDL (optional)
templates/ static/   UI (desktop + mobile backgrounds, glass design)
```

## Notes on the source data
* Timetable cells for T&P, SDA/Guest Session, Library, Mentoring and Sports have no named faculty; they are assigned to the class coordinator (Prof. Anil Shrivastava). Change in **Admin → Edit TT**.
* Monday 11:30 has two parallel practicals (DSAL / PPL) — both appear; each teacher starts their own.
* In the mentor list, **Patil Aditya Datta appears twice (roll 46 and 47)** — kept as-is; correct in `seed_data.py` or **Admin → Users** if one is a typo.
* Attendance % excludes “activity” subjects (Sports, Library, T&P, SDA, Mentoring); admin can see them separately.
* Anti-proxy: rotating signed QR (30 s), login required, one attendance per student per lecture (DB unique constraint), time-boxed session.
