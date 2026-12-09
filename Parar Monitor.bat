@echo off
chcp 65001 >nul
echo Encerrando Mouse Battery Monitor...
powershell -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'Mouse Battery Monitor\\app\.pyw' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>&1
echo Monitor encerrado com sucesso.
pause
