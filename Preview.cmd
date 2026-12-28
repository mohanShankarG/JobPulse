@echo off
cd /d "D:\Job_Alerts"
set /p "python=" < "%LOCALAPPDATA%\MohanJobAlerts\python.txt"
"%python%" -I alerts.py preview
if not errorlevel 1 start "" "%LOCALAPPDATA%\MohanJobAlerts\latest.html"
pause
