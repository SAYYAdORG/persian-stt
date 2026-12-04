@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ساخت میانبر روی دسکتاپ...
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Persian STT.lnk'); $s.TargetPath='wscript.exe'; $s.Arguments='\"%~dp0run_hidden.vbs\"'; $s.WorkingDirectory='%~dp0'; $s.IconLocation='shell32.dll,168'; $s.Save()"
echo.
set /p AUTO=آیا برنامه با روشن شدن ویندوز هم خودکار اجرا شود؟ (y/n): 
if /i "%AUTO%"=="y" (
  powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup')+'\Persian STT.lnk'); $s.TargetPath='wscript.exe'; $s.Arguments='\"%~dp0run_hidden.vbs\"'; $s.WorkingDirectory='%~dp0'; $s.Save()"
  echo اجرای خودکار فعال شد.
)
echo.
echo تمام شد. از این به بعد فقط روی «Persian STT» در دسکتاپ دوبار کلیک کنید.
pause
