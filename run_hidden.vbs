' اجرای برنامه در پس‌زمینه، بدون پنجرهٔ سیاه؛ لاگ در app.log ذخیره می‌شود
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = dir
py = "python"
If fso.FileExists(dir & "\venv\Scripts\python.exe") Then py = """" & dir & "\venv\Scripts\python.exe"""
sh.Run "cmd /c " & py & " app.py --open > app.log 2>&1", 0, False
