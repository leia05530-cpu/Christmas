@echo off
powershell -NoProfile -WindowStyle Hidden -Command "$exe = Get-ChildItem -LiteralPath '%~dp0' -Filter '*.exe' | Select-Object -First 1; if ($exe) { Start-Process -FilePath $exe.FullName -WorkingDirectory '%~dp0' }"
exit /b 0
