@echo off
REM Windows: double-click after setup. Starts QRMark on http://localhost:5000
if not exist venv (python -m venv venv && venv\Scripts\pip install -r requirements.txt)
venv\Scripts\python app.py
