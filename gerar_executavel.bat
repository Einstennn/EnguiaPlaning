@echo off
title Gerador do executavel - EnguiaPlaning
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (set "PY=python") else (set "PY=py")

echo ==========================================
echo        ENGUIAPLANING - COMPILACAO
echo ==========================================

echo.
echo Instalando dependencias...
%PY% -m pip install -r requirements.txt
if errorlevel 1 goto erro

echo.
echo Instalando PyInstaller...
%PY% -m pip install "pyinstaller>=6,<7"
if errorlevel 1 goto erro

echo.
echo Executando testes automatizados...
%PY% -m unittest -v
if errorlevel 1 goto erro

echo.
echo Gerando executavel...
%PY% -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onedir ^
    --windowed ^
    --name EnguiaPlaning ^
    --icon "assets\logo_light.ico" ^
    --collect-data customtkinter ^
    --add-data "coefficients.json:." ^
    --add-data "assets:assets" ^
    app.py

if errorlevel 1 goto erro

echo.
echo ==========================================
echo Executavel gerado com sucesso!
echo dist\EnguiaPlaning\EnguiaPlaning.exe
echo ==========================================

explorer "%~dp0dist\EnguiaPlaning"
pause
exit /b 0

:erro
echo.
echo ERRO: Nao foi possivel concluir o processo.
pause
exit /b 1