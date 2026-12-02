@echo off
title ZAK ^& AK AI Buddy Server
echo Starting ZAK ^& AK AI Buddy (Kids AI Buddy)...
echo Open http://localhost:8000 on this PC or http://YOUR-PC-IP:8000 on Samsung Galaxy Tab A9!
cd /d "%~dp0backend"
".\.venv\Scripts\uvicorn.exe" app.main:app --host 0.0.0.0 --port 8000
pause
