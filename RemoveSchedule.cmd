@echo off
schtasks /Delete /TN "Mohan Job Alerts 7AM IST"
if not errorlevel 1 del "%LOCALAPPDATA%\MohanJobAlerts\gmail.dat"
pause
