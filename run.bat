@echo off
cd /d "%~dp0"
REM pythonw abre la GUI sin ventana de consola. start la desacopla del .bat
REM para que esa consola se cierre al instante. El & del directorio va entre comillas.
where pythonw >nul 2>&1
if %errorlevel%==0 (
    start "" pythonw "%~dp0ds4_bridge.py"
    exit /b 0
)
python "%~dp0ds4_bridge.py"
if errorlevel 1 pause
