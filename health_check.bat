@echo off
REM Verifica as 6 ferramentas forenses usando o Python do ambiente virtual.

setlocal
set "RAIZ=%~dp0"
set "PYTHON=%RAIZ%.venv\Scripts\python.exe"

if not exist "%PYTHON%" (
    echo Ambiente virtual nao encontrado em "%RAIZ%.venv".
    pause
    exit /b 1
)

"%PYTHON%" -m metaforense --health-check
pause
endlocal
