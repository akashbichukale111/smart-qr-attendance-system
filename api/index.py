import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from seed import run as seed_run

if os.environ.get("VERCEL") and not os.environ.get("DATABASE_URL"):
    seed_run(app)
