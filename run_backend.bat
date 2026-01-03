@echo off
cd /d "j:\HOTEL BOOKING AGENT"
call venv\Scripts\activate
uvicorn backend:app --port 8000 --reload
pause
