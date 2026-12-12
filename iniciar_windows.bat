@echo off
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (set "PY=python") else (set "PY=py")

%PY% -c "import customtkinter, PIL, matplotlib" >nul 2>nul

if errorlevel 1 (
    echo As dependencias precisam ser instaladas.
    echo Execute instalar_dependencias.bat primeiro.
    pause
    exit /b 1
)

%PY% app.py
if errorlevel 1 pause