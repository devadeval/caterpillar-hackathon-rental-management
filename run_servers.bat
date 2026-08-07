@echo off
echo Starting Django Backend...
start cmd /k "cd backend && pip install -r requirements.txt && python manage.py migrate && python manage.py runserver 0.0.0.0:8000"

echo Starting FastAPI ML Service...
start cmd /k "cd ml_service && pip install -r requirements.txt && uvicorn main:app --host 0.0.0.0 --port 8001 --reload"

echo Both servers are starting in separate windows!
