@echo off
cd /d "%~dp0"
set PORT=8080
python -m pip install -r requirements.txt -q
echo.
echo  Local Loan Document Tracker
echo  Open: http://127.0.0.1:%PORT%
echo  (Ctrl+C to stop)
echo.
python -m uvicorn main:app --host 127.0.0.1 --port %PORT%
pause