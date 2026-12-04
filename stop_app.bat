@echo off
chcp 65001 >nul
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":7860 " ^| findstr LISTENING') do taskkill /f /pid %%a >nul 2>&1
echo برنامه متوقف شد.
pause
