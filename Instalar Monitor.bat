@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==============================================
echo   Instalador - Mouse Battery Monitor
echo ==============================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERRO] Python nao encontrado no PATH.
    echo Instale o Python 3.10+ em https://www.python.org/downloads/ marcando "Add Python to PATH".
    pause
    exit /b 1
)

echo [1/3] Instalando dependencias Python...
python -m pip install --upgrade pip >nul 2>&1
python -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 (
    echo [ERRO] Falha ao instalar dependencias.
    pause
    exit /b 1
)

echo.
echo [2/3] Configurando inicializacao automatica com o Windows...
python -c "import sys; sys.path.insert(0, r'%~dp0'); import app; app.set_autostart(True)"

echo.
echo [3/3] Iniciando Mouse Battery Monitor na bandeja do sistema...
start "" wscript.exe "%~dp0Iniciar Monitor.vbs"

echo.
echo Instalacao concluida! O icone ja deve aparecer na barra de tarefas (ou na setinha ^).
pause
