@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==============================================
echo   Desinstalador - Mouse Battery Monitor
echo ==============================================
echo.

echo [1/3] Encerrando processos em execucao...
powershell -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'Mouse Battery Monitor\\app\.pyw' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>&1

echo [2/3] Removendo inicializacao automatica do Windows...
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "MouseBatteryMonitor" /f >nul 2>&1
if exist "%LOCALAPPDATA%\MouseBatteryMonitor" rmdir /s /q "%LOCALAPPDATA%\MouseBatteryMonitor"

echo [3/3] Limpando arquivos de estado locais...
if exist "%~dp0config.json" del /f /q "%~dp0config.json"
if exist "%~dp0mouse_battery.log" del /f /q "%~dp0mouse_battery.log"

echo.
echo Desinstalacao concluida com sucesso!
pause
